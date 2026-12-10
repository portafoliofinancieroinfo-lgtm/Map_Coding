"""Pruebas de persistencia de sesiones MCP en SQLite y endpoint GET /api/ia/estado."""

import pytest

from Api.enrutador import Peticion
from Api.servidor import enrutador
from Backend import base_datos
from Modulos.Mcp import servidor_mcp


@pytest.fixture(autouse=True)
def _limpiar_sesion_mcp():
    servidor_mcp._SESION_IA_ACTUAL = None
    yield
    servidor_mcp._SESION_IA_ACTUAL = None


def _inicializar_claude() -> dict:
    respuesta = servidor_mcp.manejar_mensaje_mcp(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "clientInfo": {"name": "Claude", "version": "1.2.3"},
            },
        }
    )
    assert respuesta is not None
    assert "result" in respuesta
    return respuesta


def test_initialize_crea_fila_en_sesiones_ia() -> None:
    respuesta = _inicializar_claude()
    instrucciones = respuesta["result"].get("instructions", "")
    assert "mundo_resumen" in instrucciones
    assert "<contenido_externo>" in instrucciones

    with base_datos.obtener_conexion() as conn:
        filas = conn.execute(
            "SELECT id, cliente, version_cliente, protocolo, proceso_id FROM sesiones_ia"
        ).fetchall()

    assert len(filas) == 1
    fila = dict(filas[0])
    assert fila["cliente"] == "Claude"
    assert fila["version_cliente"] == "1.2.3"
    assert fila["protocolo"] == "2024-11-05"
    assert fila["proceso_id"] > 0
    assert servidor_mcp._SESION_IA_ACTUAL == fila["id"]


def test_mensaje_posterior_actualiza_ultimo_latido() -> None:
    _inicializar_claude()

    with base_datos.obtener_conexion() as conn:
        conn.execute(
            "UPDATE sesiones_ia SET ultimo_latido = datetime('now', '-30 seconds') WHERE id = ?",
            (servidor_mcp._SESION_IA_ACTUAL,),
        )
        latido_anterior = conn.execute(
            "SELECT ultimo_latido FROM sesiones_ia WHERE id = ?",
            (servidor_mcp._SESION_IA_ACTUAL,),
        ).fetchone()["ultimo_latido"]

    resp_tools = servidor_mcp.manejar_mensaje_mcp(
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
    )
    assert resp_tools is not None
    assert "result" in resp_tools

    with base_datos.obtener_conexion() as conn:
        latido_nuevo = conn.execute(
            "SELECT ultimo_latido FROM sesiones_ia WHERE id = ?",
            (servidor_mcp._SESION_IA_ACTUAL,),
        ).fetchone()["ultimo_latido"]

    assert latido_nuevo > latido_anterior


def test_endpoint_estado_ia_devuelve_conectada_y_config_mcp() -> None:
    _inicializar_claude()

    respuesta = enrutador.despachar(Peticion("GET", "/api/ia/estado"))
    assert respuesta.estado == 200
    cuerpo = respuesta.cuerpo
    assert cuerpo["conectada"] is True
    assert len(cuerpo["clientes"]) == 1
    assert cuerpo["clientes"][0]["cliente"] == "Claude"
    assert cuerpo["clientes"][0]["version"] == "1.2.3"
    assert "config_mcp" in cuerpo
    assert "antigravity" in cuerpo["config_mcp"]
    assert cuerpo["config_mcp"]["antigravity"]["archivo"] == "~/.gemini/config/mcp_config.json"
    assert "claude_code" in cuerpo["config_mcp"]
    assert cuerpo["config_mcp"]["claude_code"]["archivo"] == ".mcp.json"
    assert "gemini_cli" in cuerpo["config_mcp"]
    assert "claude_desktop" in cuerpo["config_mcp"]

    mcp_clientes = servidor_mcp.ejecutar_herramienta_mcp("obtener_config_mcp_clientes", {})
    assert mcp_clientes["ok"] is True
    assert "antigravity" in mcp_clientes
    assert "claude_code" in mcp_clientes
    assert "claude_desktop" in mcp_clientes
    assert "gemini_cli" in mcp_clientes


def test_sesion_expirada_devuelve_conectada_false() -> None:
    _inicializar_claude()

    with base_datos.obtener_conexion() as conn:
        conn.execute("UPDATE sesiones_ia SET ultimo_latido = datetime('now', '-180 seconds')")

    respuesta = enrutador.despachar(Peticion("GET", "/api/ia/estado"))
    assert respuesta.estado == 200
    assert respuesta.cuerpo["conectada"] is False
    assert respuesta.cuerpo["clientes"] == []


def test_cerrar_sesion_ia_vuelve_conectada_false() -> None:
    _inicializar_claude()
    assert servidor_mcp.obtener_estado_ia()["conectada"] is True

    servidor_mcp.cerrar_sesion_ia()

    assert servidor_mcp._SESION_IA_ACTUAL is None
    estado = servidor_mcp.obtener_estado_ia()
    assert estado["conectada"] is False
    assert estado["clientes"] == []
