"""Pruebas del Limpiador de API (internas, SDKs, variables, externas, HTTP y CLI)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from Api import cli, rutas_auditoria
from Api.enrutador import Enrutador, Peticion
from Modulos.Codigo import limpiador_api


def test_limpiador_api_detecta_hallazgos_completos(tmp_path: Path) -> None:
    proyecto = tmp_path / "app_sucia"
    (proyecto / "Api").mkdir(parents=True)
    (proyecto / "Modulos").mkdir(parents=True)
    (proyecto / "Ui" / "Src").mkdir(parents=True)

    # Backend con duplicadas, huerfanas (CLI vs muerta) y legacy
    (proyecto / "Api" / "rutas_a.py").write_text(
        'import httpx\n'
        'URL_PAGOS = "https://api.stripe.com/v1/charges"\n'
        '@app.get("/api/usuarios")\n'
        'def listar_usuarios():\n'
        '    return []\n'
        '@app.get("/api/huerfana-muerta")\n'
        'def endpoint_muerto():\n'
        '    return {}\n'
        '@app.get("/api/huerfana-cli")\n'
        'def endpoint_interno_cli():\n'
        '    return {}\n'
        '@app.get("/api/mcp/viejo")\n'
        'def mcp_legacy():\n'
        '    return {}\n'
        '@app.get("/api/debug")\n'
        'def debug_endpoint():\n'
        '    return {}\n',
        encoding="utf-8",
    )
    (proyecto / "Api" / "rutas_b.py").write_text(
        '@app.get("/api/usuarios")\n'
        'def listar_usuarios_dup():\n'
        '    return []\n',
        encoding="utf-8",
    )
    # CLI interna que referencia endpoint_interno_cli y llama al mismo dominio externo
    (proyecto / "Api" / "cli_local.py").write_text(
        'import os\n'
        'TOKEN = os.getenv("STRIPE_TOKEN")\n'
        'URL_CLIENTES = "https://api.stripe.com/v1/customers"\n'
        'def ejecutar():\n'
        '    return endpoint_interno_cli()\n',
        encoding="utf-8",
    )

    # Front que llama /api/usuarios (ok) y /api/no-existe (rota)
    (proyecto / "Ui" / "Src" / "panel.tsx").write_text(
        'export async function cargar() {\n'
        '  await fetch("/api/usuarios");\n'
        '  await fetch("/api/no-existe");\n'
        '}\n',
        encoding="utf-8",
    )

    # Manifiestos con SDKs sin uso (requests, axios) y en uso (httpx)
    (proyecto / "requirements.txt").write_text(
        "httpx==0.28.0\n"
        "requests==2.32.3\n",
        encoding="utf-8",
    )
    (proyecto / "Ui" / "package.json").write_text(
        json.dumps(
            {
                "name": "ui-demo",
                "dependencies": {
                    "react": "^19.0.0",
                    "axios": "^1.7.0",
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # .env.example con variable usada (STRIPE_TOKEN) y sin uso (OPENAI_API_KEY)
    (proyecto / ".env.example").write_text(
        "STRIPE_TOKEN=\n"
        "OPENAI_API_KEY=\n",
        encoding="utf-8",
    )

    res = limpiador_api.analizar_limpieza_api(proyecto)
    assert res["ok"] is True
    assert 0 <= res["puntaje_limpieza_api"] < 100

    # 1. Rutas duplicadas
    assert res["resumen"]["total_rutas_duplicadas"] == 1
    assert res["rutas_duplicadas"][0]["metodo"] == "GET"
    assert res["rutas_duplicadas"][0]["ruta_normalizada"] == "/api/usuarios"
    assert res["rutas_duplicadas"][0]["cantidad"] == 2

    # 2. Endpoints huerfanos (distinguiendo CLI/interno vs posible muerto)
    huerfanos_por_ruta = {h["ruta"]: h for h in res["endpoints_huerfanos"]}
    assert "/api/huerfana-muerta" in huerfanos_por_ruta
    assert huerfanos_por_ruta["/api/huerfana-muerta"]["tipo_huerfano"] == "posible_muerto"
    assert "/api/huerfana-cli" in huerfanos_por_ruta
    assert huerfanos_por_ruta["/api/huerfana-cli"]["tipo_huerfano"] == "cli_o_interno"
    assert huerfanos_por_ruta["/api/huerfana-cli"]["cobertura_interna"] is True

    # 3. Llamadas Front rotas
    assert res["resumen"]["total_llamadas_rotas"] == 1
    assert res["llamadas_rotas"][0]["ruta"] == "/api/no-existe"
    assert any("Ui/Src/panel.tsx:" in u for u in res["llamadas_rotas"][0]["ubicaciones"])

    # 4. Rutas legacy
    rutas_legacy = {item["ruta"] for item in res["rutas_legacy"]}
    assert "/api/mcp/viejo" in rutas_legacy
    assert "/api/debug" in rutas_legacy

    # 5. SDKs en uso vs sin uso
    sdks_uso = {s["paquete"] for s in res["sdks_en_uso"]}
    sdks_sin = {s["paquete"] for s in res["sdks_sin_uso"]}
    assert "httpx" in sdks_uso
    assert "requests" in sdks_sin
    assert "axios" in sdks_sin

    # 6. Variables API sin uso vs en uso
    vars_uso = {v["variable"] for v in res["variables_api_en_uso"]}
    vars_sin = {v["variable"] for v in res["variables_api_sin_uso"]}
    assert "STRIPE_TOKEN" in vars_uso
    assert "OPENAI_API_KEY" in vars_sin

    # 7. API externa dispersa
    dominios_disp = {d["dominio"] for d in res["apis_externas_dispersas"]}
    assert "api.stripe.com" in dominios_disp

    # 8. Plan de limpieza dry-run seguro y texto para IA
    tipos_plan = {p["tipo"] for p in res["plan_limpieza"]}
    assert {
        "ruta_duplicada",
        "llamada_rota",
        "ruta_legacy",
        "sdk_sin_uso",
        "variable_api_sin_uso",
        "api_externa_dispersa",
        "endpoint_huerfano",
    }.issubset(tipos_plan)
    assert all(p["segura"] is True for p in res["plan_limpieza"])
    assert "Plan Limpiador de API" in res["texto_para_ia"]


def test_limpiador_api_proyecto_limpio_puntaje_100(tmp_path: Path) -> None:
    proyecto = tmp_path / "app_limpia"
    (proyecto / "Api").mkdir(parents=True)
    (proyecto / "Ui").mkdir(parents=True)

    (proyecto / "Api" / "rutas.py").write_text(
        '@app.get("/api/salud")\n'
        'def salud():\n'
        '    return {"ok": True}\n',
        encoding="utf-8",
    )
    (proyecto / "Ui" / "app.tsx").write_text(
        'export const ping = () => fetch("/api/salud");\n',
        encoding="utf-8",
    )

    res = limpiador_api.analizar_limpieza_api(proyecto)
    assert res["ok"] is True
    assert res["puntaje_limpieza_api"] == 100
    assert res["plan_limpieza"] == []


def test_limpiador_api_http_y_cli(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    proyecto = tmp_path / "app_cli_http"
    (proyecto / "Api").mkdir(parents=True)
    (proyecto / "Api" / "rutas.py").write_text(
        '@app.get("/api/items")\n'
        'def listar():\n'
        '    return []\n',
        encoding="utf-8",
    )
    (proyecto / "requirements.txt").write_text("requests==2.32.3\n", encoding="utf-8")

    enrutador = Enrutador()
    rutas_auditoria.registrar_rutas(enrutador)

    resp = enrutador.despachar(
        Peticion(
            metodo="GET",
            ruta="/api/codigo/limpiar-api",
            query={"ruta_app": [str(proyecto)]},
            cabeceras={"Host": "127.0.0.1:8765"},
        )
    )
    assert resp.estado == 200
    assert resp.cuerpo["ok"] is True
    assert resp.cuerpo["resumen"]["total_sdks_sin_uso"] == 1

    codigo = cli.main(["codigo", "limpiar-api", "--ruta", str(proyecto), "--json"])
    assert codigo == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["ok"] is True
    assert salida["sdks_sin_uso"][0]["paquete"] == "requests"
