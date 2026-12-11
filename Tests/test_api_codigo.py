"""Pruebas de endpoints de codigo, referentes de arquitectura, mapa y puntaje."""

from pathlib import Path

from Api.servidor import enrutador
from Backend import base_datos, rutas
from Modulos.Mcp import servidor_mcp
from Tests.test_api import ClienteEnProceso


def test_referentes_arquitectura_y_comparador(tmp_path: Path, monkeypatch) -> None:
    """Valida catalogo base, comparador con recomendacion y CRUD de referentes de arquitectura."""
    db_temporal = tmp_path / "test_arq_refs.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    with ClienteEnProceso(enrutador) as cliente:
        r_lista = cliente.get("/api/codigo/referentes-arquitectura")
        assert r_lista.status_code == 200
        refs = r_lista.json()["referentes"]
        assert len(refs) >= 8
        assert all("estructura" in r and "capas" in r and "patrones" in r for r in refs)

        r_comp_eq = cliente.get(
            "/api/codigo/referentes-arquitectura/comparar",
            params={"tipo_proyecto": "api_backend", "escenario": "equilibrado"},
        )
        assert r_comp_eq.status_code == 200
        assert r_comp_eq.json()["recomendada"]["patron"] == "monolito_modular"
        assert r_comp_eq.json()["motivo_recomendacion"]

        r_comp_hc = cliente.get(
            "/api/codigo/referentes-arquitectura/comparar",
            params={"tipo_proyecto": "api_backend", "escenario": "alta_complejidad"},
        )
        assert r_comp_hc.status_code == 200
        assert r_comp_hc.json()["recomendada"]["patron"] == "hexagonal"

        r_nuevo = cliente.post(
            "/api/codigo/referentes-arquitectura",
            json={
                "nombre": "Micro-nucleo Plugins",
                "tipo_proyecto": "api_backend",
                "patron": "microkernel",
                "estructura": ["core/", "plugins/"],
                "capas": ["Nucleo", "Extensiones"],
                "patrones": ["Plugin Registry"],
                "ventajas": ["Extensible sin tocar nucleo"],
                "desventajas": ["Requiere contrato de plugins"],
                "cuando_usar": "Cuando terceros anaden conectores.",
            },
        )
        assert r_nuevo.status_code == 201
        nuevo_id = r_nuevo.json()["referente"]["id"]

        assert cliente.post(
            "/api/codigo/referentes-arquitectura",
            json={"nombre": "X", "tipo_proyecto": "desconocido", "patron": "x"},
        ).status_code == 400

        r_del = cliente.delete(f"/api/codigo/referentes-arquitectura/{nuevo_id}")
        assert r_del.status_code == 200
        assert r_del.json()["eliminada"] is True

def test_codigo_mapa_proyecto(tmp_path: Path, monkeypatch) -> None:
    """Valida POST /api/codigo/mapa: indexacion Front/Back/SQL, conexiones, filtro, cache y MCP."""

    db_temporal = tmp_path / "test_mapa.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)

    proyecto = tmp_path / "app_mapa"
    (proyecto / "Ui" / "src").mkdir(parents=True)
    (proyecto / "Api").mkdir(parents=True)
    (proyecto / "Backend").mkdir(parents=True)
    (proyecto / "node_modules" / "pkg").mkdir(parents=True)

    (proyecto / "Ui" / "src" / "App.tsx").write_text(
        'import { Panel } from "./Panel";\n'
        'export function App() {\n'
        '  fetch("/api/usuarios");\n'
        '  fetch("/api/fantasma");\n'
        '  return <Panel />;\n'
        '}\n',
        encoding="utf-8",
    )
    (proyecto / "node_modules" / "pkg" / "ignorado.tsx").write_text(
        'fetch("/api/ignorado");\n',
        encoding="utf-8",
    )
    (proyecto / "Api" / "rutas.py").write_text(
        '@app.get("/api/usuarios")\n'
        'def listar_usuarios():\n'
        '    return []\n\n'
        '@app.post("/api/ordenes")\n'
        'async def crear_orden():\n'
        '    return {}\n',
        encoding="utf-8",
    )
    (proyecto / "Backend" / "esquema.sql").write_text(
        "CREATE TABLE IF NOT EXISTS usuarios (id INTEGER PRIMARY KEY);\n"
        "CREATE TABLE ordenes (id INTEGER PRIMARY KEY);\n",
        encoding="utf-8",
    )

    with ClienteEnProceso(enrutador) as cliente:
        # 1) Primera llamada: genera mapa sin cache
        resp = cliente.post("/api/codigo/mapa", json={"ruta_app": str(proyecto)})
        assert resp.status_code == 200
        mapa = resp.json()
        assert mapa["ok"] is True
        assert mapa["cacheado"] is False
        assert mapa["resumen"]["total_front"] == 1
        assert mapa["resumen"]["total_endpoints_back"] == 2
        assert mapa["resumen"]["total_esquemas_sql"] == 2
        assert mapa["resumen"]["conectadas"] == 1
        assert mapa["resumen"]["sin_consumidor"] == 1
        assert mapa["resumen"]["sin_handler"] == 1

        front_item = mapa["front"][0]
        assert front_item["archivo"] == "Ui/src/App.tsx"
        assert "./Panel" in front_item["imports"]
        assert "/api/usuarios" in front_item["llamadas_api"]

        estados_con = {c["ruta"]: c["estado"] for c in mapa["conexiones"]}
        assert estados_con["/api/usuarios"] == "conectada"
        assert estados_con["/api/ordenes"] == "sin_consumidor"
        assert estados_con["/api/fantasma"] == "sin_handler"

        tablas = {s["tabla"] for s in mapa["esquemas_sql"]}
        assert tablas == {"usuarios", "ordenes"}

        # 2) Segunda llamada sin cambios: viene cacheada desde SQLite
        resp_cache = cliente.post("/api/codigo/mapa", json={"ruta_app": str(proyecto)})
        assert resp_cache.status_code == 200
        assert resp_cache.json()["cacheado"] is True

        # 3) Filtro case-insensitive + forzar=True
        resp_filtro = cliente.post(
            "/api/codigo/mapa",
            json={"ruta_app": str(proyecto), "filtro": "ORDENES", "forzar": True},
        )
        assert resp_filtro.status_code == 200
        filtrado = resp_filtro.json()
        assert filtrado["cacheado"] is False
        assert filtrado["filtro"] == "ORDENES"
        assert filtrado["resumen"]["total_endpoints_back"] == 1
        assert filtrado["endpoints_back"][0]["funcion"] == "crear_orden"
        assert filtrado["resumen"]["total_esquemas_sql"] == 1
        assert filtrado["esquemas_sql"][0]["tabla"] == "ordenes"

        # 4) Ruta inexistente -> 400
        resp_err = cliente.post("/api/codigo/mapa", json={"ruta_app": str(tmp_path / "no_existe")})
        assert resp_err.status_code == 400

        # 5) Integracion en auto-analizar (cartografia_resumen) y herramienta MCP
        resp_auto = cliente.post("/api/codigo/auto-analizar", json={"ruta_app": str(proyecto)})
        assert resp_auto.status_code == 200
        assert resp_auto.json()["cartografia_resumen"]["total_endpoints_back"] == 2

        mcp_res = servidor_mcp.ejecutar_herramienta_mcp(
            "generar_mapa_proyecto",
            {"ruta_app": str(proyecto), "filtro": "usuarios"},
        )
        assert mcp_res["ok"] is True
        assert mcp_res["resumen"]["total_esquemas_sql"] == 1

def test_estandares_diagnostico_y_puntaje_proyecto(tmp_path: Path, monkeypatch) -> None:
    """Valida estandares de documentacion, nuevos patrones, diagnostico de estructura y scorecard 3 pilares."""
    db_temporal = tmp_path / "test_scorecard.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    proyecto = tmp_path / "mi_app"
    (proyecto / "Api").mkdir(parents=True)
    (proyecto / "Api" / "servidor.py").write_text(
        "@app.get('/api/items')\ndef listar():\n    return []\n",
        encoding="utf-8",
    )
    (proyecto / "Modulos" / "Items").mkdir(parents=True)
    (proyecto / "Modulos" / "Items" / "logica.py").write_text("def ok():\n    return True\n", encoding="utf-8")
    (proyecto / "Backend").mkdir(parents=True)
    (proyecto / "Backend" / "base_datos.py").write_text("# db\n", encoding="utf-8")
    (proyecto / "Backend" / "esquema.sql").write_text("CREATE TABLE items (id INTEGER PRIMARY KEY);\n", encoding="utf-8")
    (proyecto / "README.md").write_text("# Mi App\n", encoding="utf-8")
    (proyecto / "AGENTS.md").write_text("# AGENTS\n", encoding="utf-8")
    (proyecto / "docs" / "adr").mkdir(parents=True)

    with ClienteEnProceso(enrutador) as cliente:
        r_refs = cliente.get("/api/codigo/referentes-arquitectura")
        assert r_refs.status_code == 200
        patrones = {r["patron"] for r in r_refs.json()["referentes"]}
        assert {"screaming", "vertical_slice", "fsd"} <= patrones

        r_est = cliente.get("/api/codigo/estandares-documentacion")
        assert r_est.status_code == 200
        ids_est = {e["id"] for e in r_est.json()["estandares"]}
        assert {
            "agents_md",
            "diataxis",
            "adr",
            "arc42",
            "skill_md",
            "llms_txt",
            "owasp_asvs",
            "openapi_contratos",
            "runbook_operacion",
            "design_system_docs",
        } <= ids_est

        r_diag = cliente.post(
            "/api/codigo/diagnosticar-estructura",
            json={"ruta_app": str(proyecto), "patron_objetivo": "monolito_modular"},
        )
        assert r_diag.status_code == 200
        diag = r_diag.json()
        assert "Tests/" in diag["carpetas_faltantes"]
        assert 0 <= diag["puntaje_organizacion"] <= 100
        assert 0 <= diag["puntaje_documentacion"] <= 100
        assert 0 <= diag["puntaje_documentacion_y_estructura"] <= 100
        assert diag["movimientos_sugeridos"]

        r_score = cliente.post(
            "/api/codigo/puntaje-proyecto",
            json={
                "ruta_app": str(proyecto),
                "patron_objetivo": "monolito_modular",
                "contexto_app": "herramienta_dev",
            },
        )
        assert r_score.status_code == 200
        score = r_score.json()
        assert 0 <= score["puntaje_global"] <= 100
        assert 0 <= score["puntaje_back"] <= 100
        assert 0 <= score["puntaje_front"] <= 100
        assert 0 <= score["puntaje_documentacion_y_estructura"] <= 100
        assert 0 <= score["puntaje_originalidad"] <= 100
        assert set(score["desglose"].keys()) == {
            "back",
            "front",
            "documentacion_y_estructura",
            "originalidad",
        }
        assert isinstance(score["mejoras_priorizadas"], list)
        if score["mejoras_priorizadas"]:
            assert set(score["mejoras_priorizadas"][0].keys()) == {
                "eje",
                "titulo",
                "detalle",
                "impacto_puntos",
            }


def test_scorecard_interconexiones_y_puntaje_por_alcance(tmp_path: Path, monkeypatch) -> None:
    """Valida scorecard/interconexiones en referentes y puntaje-proyecto por alcance."""
    db_temporal = tmp_path / "test_scorecard_alcance.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "DATOS", tmp_path / "Datos")
    base_datos.inicializar_bd(db_temporal)

    proyecto = tmp_path / "app_alcance"
    (proyecto / "Api").mkdir(parents=True)
    (proyecto / "Modulos" / "Demo").mkdir(parents=True)
    (proyecto / "Backend").mkdir(parents=True)
    (proyecto / "Ui" / "Src").mkdir(parents=True)
    (proyecto / "Api" / "servidor.py").write_text(
        "@app.get('/api/demo')\ndef demo(): return {'ok': True}\n",
        encoding="utf-8",
    )
    (proyecto / "Ui" / "Src" / "App.tsx").write_text(
        "export function App() { return <main><button>Demo</button></main>; }\n",
        encoding="utf-8",
    )

    repo_web = tmp_path / "ref_web_score"
    repo_web.mkdir()
    (repo_web / "styles.css").write_text(
        ":root { --bg: #0B1220; --pri: #3B82F6; }\n"
        "body { font-family: 'Inter', sans-serif; display: grid; }\n",
        encoding="utf-8",
    )

    with ClienteEnProceso(enrutador) as cliente:
        r_ref_web = cliente.post(
            "/api/referentes",
            json={
                "nombre": "Ref Web Score",
                "origen": str(repo_web),
                "tipo": "local",
                "etiquetas": ["dashboard"],
                "contexto_app": "saas_dashboard",
            },
        )
        assert r_ref_web.status_code == 201
        ref_id = r_ref_web.json()["referente"]["id"]
        cliente.post(f"/api/referentes/{ref_id}/analizar")

        refs_web = cliente.get("/api/referentes").json()["referentes"]
        assert refs_web
        for ref in refs_web:
            sc = ref["scorecard"]
            assert isinstance(sc["puntaje"], int) and 0 <= sc["puntaje"] <= 100
            assert sc["criterios"] and all({"nombre", "ok"} <= set(c.keys()) for c in sc["criterios"])
            assert {"front", "back", "documentacion"} <= set(sc["interconexiones"].keys())

        refs_arq = cliente.get("/api/codigo/referentes-arquitectura").json()["referentes"]
        assert refs_arq
        for arq in refs_arq:
            assert {"puntaje_base", "criterios", "ideal_para"} <= set(arq["scorecard"].keys())
            assert {"front", "back", "documentacion"} <= set(arq["interconexiones"].keys())

        r_arq_nueva = cliente.post(
            "/api/codigo/referentes-arquitectura",
            json={
                "nombre": "Eventos Modulares",
                "tipo_proyecto": "api_backend",
                "patron": "event_modular",
                "estructura": ["events/", "handlers/"],
                "capas": ["Eventos", "Handlers"],
                "patrones": ["Pub/Sub"],
            },
        )
        assert r_arq_nueva.status_code == 201
        arq_creada = r_arq_nueva.json()["referente"]
        assert {"puntaje_base", "criterios", "ideal_para"} <= set(arq_creada["scorecard"].keys())
        assert {"front", "back", "documentacion"} <= set(arq_creada["interconexiones"].keys())
        r_arq_del = cliente.delete(f"/api/codigo/referentes-arquitectura/{arq_creada['id']}")
        assert r_arq_del.status_code == 200
        assert "scorecard" in r_arq_del.json() and "interconexiones" in r_arq_del.json()

        estandares = cliente.get("/api/codigo/estandares-documentacion").json()["estandares"]
        assert estandares
        for est in estandares:
            assert {"puntaje_referencia", "criterios", "impacto_si_falta"} <= set(est["scorecard"].keys())
            assert {"front", "back"} <= set(est["interconexiones"].keys())

        r_front = cliente.post(
            "/api/codigo/puntaje-proyecto",
            json={
                "ruta_app": str(proyecto),
                "contexto_app": "saas_dashboard",
                "alcance": ["front"],
            },
        )
        assert r_front.status_code == 200
        front_data = r_front.json()
        assert front_data["alcance"] == ["front"]
        assert front_data["puntaje_front"] == front_data["puntaje_global"]
        assert front_data["puntaje_back"] is None
        assert front_data["puntaje_documentacion_y_estructura"] is None
        assert set(front_data["desglose"].keys()) == {"front"}
        assert "componentes_recomendados" in front_data["desglose"]["front"]
        assert "diseno_recomendado" in front_data["desglose"]["front"]
        assert all(m["eje"] == "front" for m in front_data["mejoras_priorizadas"])
        assert "# Scorecard de Proyecto" in front_data["texto_para_ia"]

        r_todo = cliente.post(
            "/api/codigo/puntaje-proyecto",
            json={
                "ruta_app": str(proyecto),
                "patron_objetivo": "monolito_modular",
                "contexto_app": "saas_dashboard",
                "alcance": ["documentacion", "front", "back"],
            },
        )
        assert r_todo.status_code == 200
        todo = r_todo.json()
        assert todo["alcance"] == ["documentacion", "front", "back"]
        assert set(todo["desglose"].keys()) == {"back", "front", "documentacion_y_estructura"}
        assert "cartografia_resumen" in todo["desglose"]["back"]
        assert "componentes_recomendados" in todo["desglose"]["front"]
        assert "diseno_recomendado" in todo["desglose"]["front"]
        assert {"carpetas_faltantes", "documentacion_faltante", "movimientos_sugeridos"} <= set(
            todo["desglose"]["documentacion_y_estructura"].keys()
        )
        impactos = [m["impacto_puntos"] for m in todo["mejoras_priorizadas"]]
        assert impactos == sorted(impactos, reverse=True)
        assert "## Back" in todo["texto_para_ia"]
        assert "## Front" in todo["texto_para_ia"]
        assert "## Documentacion y Estructura" in todo["texto_para_ia"]
        assert "## Seguridad" in todo["texto_para_ia"]
        assert "examen_pisa" in todo and todo["examen_pisa"]["total_preguntas"] >= 28
        assert {"documentacion", "front", "back"} <= set(todo["seguridad_por_pilar"].keys())


