"""Pruebas para grafos visuales documentales y de archivos (Backend, API y CLI)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from Api import cli, rutas_auditoria
from Api.enrutador import Enrutador, Peticion
from Modulos.Codigo import propositor_documentacion


def _crear_proyecto_demo(base: Path) -> Path:
    raiz = base / "demo_app"
    (raiz / "Api").mkdir(parents=True)
    (raiz / "Backend").mkdir(parents=True)
    (raiz / "Ui").mkdir(parents=True)
    (raiz / "Documentacion" / "adr").mkdir(parents=True)
    (raiz / "Documentacion" / "planes").mkdir(parents=True)
    (raiz / "docs").mkdir(parents=True)  # duplicada con Documentacion/
    (raiz / "skills" / "demo").mkdir(parents=True)
    (raiz / "carpeta_olvidada").mkdir(parents=True)  # huerfana
    (raiz / "carpeta_vacia").mkdir(parents=True)  # vacia -> alerta

    (raiz / "Api" / "servidor.py").write_text("# api\n", encoding="utf-8")
    (raiz / "Backend" / "datos.py").write_text("# back\n", encoding="utf-8")
    (raiz / "Ui" / "App.tsx").write_text("export const App = () => null;\n", encoding="utf-8")
    (raiz / "docs" / "extra.md").write_text("# Extra\n", encoding="utf-8")
    (raiz / "carpeta_olvidada" / "viejo.txt").write_text("resto\n", encoding="utf-8")
    (raiz / "borrador_suelto.txt").write_text("archivo suelto en raiz\n", encoding="utf-8")

    (raiz / "README.md").write_text(
        "# Demo\n\nVer [Programa](Documentacion/1_PROGRAMA.md) y `AGENTS.md`.\n"
        "Codigo en `Api/` y `Backend/`.\n",
        encoding="utf-8",
    )
    (raiz / "AGENTS.md").write_text(
        "# AGENTS\n\nPendientes en `Documentacion/planes/PENDIENTES.md`.\n"
        "Interfaz en `Ui/`.\n",
        encoding="utf-8",
    )
    (raiz / "Documentacion" / "1_PROGRAMA.md").write_text(
        "# Programa\n\nVer ADR `Documentacion/adr/0001-base.md`.\n",
        encoding="utf-8",
    )
    (raiz / "Documentacion" / "adr" / "0001-base.md").write_text(
        "# ADR 0001\n\nDecision sobre `Backend/`.\n",
        encoding="utf-8",
    )
    (raiz / "Documentacion" / "planes" / "PENDIENTES.md").write_text(
        "# Pendientes\n\n- P-001 | abierto | 2026-01-01 | Demo | Ok\n",
        encoding="utf-8",
    )
    (raiz / "skills" / "demo" / "SKILL.md").write_text(
        "# Skill Demo\n\nConsulta `README.md`.\n",
        encoding="utf-8",
    )
    # Falta llms.txt a proposito para validar nodo faltante
    return raiz


def test_construir_grafo_documental_y_archivos(tmp_path: Path) -> None:
    proyecto = _crear_proyecto_demo(tmp_path)
    resultado = propositor_documentacion.construir_grafo_documental_y_archivos(str(proyecto))

    assert resultado["ok"] is True
    assert resultado["nombre_proyecto"] == proyecto.name

    nodos_doc = {n["id"]: n for n in resultado["grafo_documental"]["nodos"]}
    assert nodos_doc["doc:README.md"]["categoria"] == "raiz_doc"
    assert nodos_doc["doc:README.md"]["estado"] == "ok"
    assert nodos_doc["doc:Documentacion/1_PROGRAMA.md"]["categoria"] == "manual"
    assert nodos_doc["doc:Documentacion/adr/0001-base.md"]["categoria"] == "adr"
    assert nodos_doc["doc:Documentacion/planes/PENDIENTES.md"]["categoria"] == "plan"
    assert nodos_doc["doc:skills/demo/SKILL.md"]["categoria"] == "skill"
    assert nodos_doc["doc:llms.txt"]["categoria"] == "faltante"
    assert nodos_doc["doc:llms.txt"]["estado"] == "faltante"
    assert "dir:Api" in nodos_doc
    assert "dir:Backend" in nodos_doc
    assert "dir:Ui" in nodos_doc

    aristas_doc = {
        (a["origen"], a["destino"], a["tipo"])
        for a in resultado["grafo_documental"]["aristas"]
    }
    assert ("doc:README.md", "doc:Documentacion/1_PROGRAMA.md", "referencia_doc") in aristas_doc
    assert ("doc:README.md", "doc:AGENTS.md", "referencia_doc") in aristas_doc
    assert ("doc:README.md", "dir:Api", "referencia_codigo") in aristas_doc
    assert ("doc:AGENTS.md", "dir:Ui", "referencia_codigo") in aristas_doc
    assert ("doc:Documentacion/1_PROGRAMA.md", "doc:Documentacion/adr/0001-base.md", "referencia_doc") in aristas_doc

    nodos_arch = {n["id"]: n for n in resultado["grafo_archivos"]["nodos"]}
    assert nodos_arch["raiz"]["tipo"] == "raiz"
    assert nodos_arch["carpeta:Api"]["estado"] == "ok"
    assert nodos_arch["carpeta:Documentacion"]["estado"] == "duplicada"
    assert nodos_arch["carpeta:docs"]["estado"] == "duplicada"
    assert nodos_arch["carpeta:carpeta_olvidada"]["estado"] == "huerfana"
    assert nodos_arch["carpeta:carpeta_vacia"]["estado"] == "alerta"
    assert nodos_arch["archivo:borrador_suelto.txt"]["estado"] == "alerta"
    assert nodos_arch["archivo:borrador_suelto.txt"]["tipo"] == "archivo_suelto"

    aristas_arch = {
        (a["origen"], a["destino"], a["tipo"])
        for a in resultado["grafo_archivos"]["aristas"]
    }
    assert ("raiz", "carpeta:Api", "contiene") in aristas_arch
    assert ("raiz", "archivo:borrador_suelto.txt", "suelto_raiz") in aristas_arch

    resumen = resultado["resumen"]
    assert resumen["total_docs_detectados"] == 6
    assert resumen["total_docs_faltantes"] == 1
    assert resumen["sueltos_raiz"] == 1
    assert resumen["carpetas_con_alerta"] >= 4
    assert len(resultado["propuestas"]) >= 3


def test_endpoint_y_cli_grafo_documental(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    proyecto = _crear_proyecto_demo(tmp_path)

    enrutador = Enrutador()
    rutas_auditoria.registrar_rutas(enrutador)
    respuesta = enrutador.despachar(
        Peticion(
            metodo="GET",
            ruta="/api/codigo/grafo-documental",
            query={"ruta_app": [str(proyecto)]},
            cabeceras={"Host": "127.0.0.1:8765"},
        )
    )
    assert respuesta.estado == 200
    assert respuesta.cuerpo["ok"] is True
    assert respuesta.cuerpo["resumen"]["total_docs_detectados"] == 6

    rc = cli.main(["codigo", "grafo-docs", "--ruta", str(proyecto), "--json"])
    assert rc == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["ok"] is True
    assert salida["resumen"]["total_docs_faltantes"] == 1
    assert any(n["id"] == "archivo:borrador_suelto.txt" for n in salida["grafo_archivos"]["nodos"])
