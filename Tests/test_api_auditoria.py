"""Pruebas de endpoints de auditoria, backend, MCP y examen PISA."""

from pathlib import Path

from Api.servidor import enrutador
from Backend import base_datos, rutas
from Modulos.Mcp import servidor_mcp
from Tests.test_api import ClienteEnProceso


def test_auditoria_ejecutar_y_mcp(monkeypatch) -> None:
    """Valida /api/auditoria/ejecutar con subprocess mockeado y las herramientas MCP nuevas."""
    from Modulos.Auditoria import auditor

    monkeypatch.delenv("MAP_CODING_AUDITORIA_ANIDADA", raising=False)
    llamadas: list[object] = []

    def _falso_correr(comando, cwd, timeout, shell=False):
        llamadas.append(comando)
        return True, "10 passed in 1s"

    monkeypatch.setattr(auditor, "_correr", _falso_correr)
    with ClienteEnProceso(enrutador) as cliente:
        datos = cliente.post(
            "/api/auditoria/ejecutar", json={"incluir_ui": True, "analizar_con_ia": False}
        ).json()
        nombres = [c["nombre"] for c in datos["checks"]]
        assert nombres == [
            "pytest",
            "fronteras_arquitectura",
            "salud_datos",
            "cohesion_y_poda",
            "deriva_egm",
            "rendimiento_artefactos",
            "ui_build",
        ]
        assert len(llamadas) == 2 and 0 <= datos["puntaje"] <= 100 and datos["timestamp"]
        assert all({"nombre", "ok", "detalle", "duracion_ms"} <= set(c) for c in datos["checks"])
        assert datos["checks"][1]["ok"], datos["checks"][1]["detalle"]

        sin_ui = cliente.post("/api/auditoria/ejecutar", json={"incluir_ui": False}).json()
        assert "ui_build" not in [c["nombre"] for c in sin_ui["checks"]]

        mcp = servidor_mcp.ejecutar_herramienta_mcp("obtener_config_mcp_clientes", {})
        assert mcp["ok"] and "gemini_cli" in mcp
        mcp_aud = servidor_mcp.ejecutar_herramienta_mcp("auditar_estudio", {"incluir_ui": False})
        assert "puntaje" in mcp_aud

def test_backend_explorador_auditoria_externa_bd_y_entorno(tmp_path: Path, monkeypatch) -> None:
    """Valida auditoria externa, explorador seguro (bloqueo de .env y ../) e inspeccion de BD/entorno."""
    (tmp_path / "app.py").write_text("print('hola')", encoding="utf-8")
    (tmp_path / ".env").write_text("SECRETO=no_debe_verse", encoding="utf-8")
    db_temporal = tmp_path / "test_entorno.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    with ClienteEnProceso(enrutador) as cliente:
        res_exp = cliente.post("/api/codigo/explorar", json={"ruta_app": str(tmp_path)})
        assert res_exp.status_code == 200
        assert any(e["ruta"] == "app.py" for e in res_exp.json()["entradas"])

        res_ok = cliente.post("/api/codigo/leer-archivo", json={"ruta_app": str(tmp_path), "ruta_relativa": "app.py"})
        assert res_ok.status_code == 200 and "hola" in res_ok.json()["contenido"]

        res_env = cliente.post("/api/codigo/leer-archivo", json={"ruta_app": str(tmp_path), "ruta_relativa": ".env"})
        assert res_env.status_code == 400

        res_trav = cliente.post("/api/codigo/leer-archivo", json={"ruta_app": str(tmp_path), "ruta_relativa": "../algo.txt"})
        assert res_trav.status_code == 400

        res_aud = cliente.post("/api/auditoria/ejecutar", json={"ruta_app": str(tmp_path), "incluir_ui": False})
        assert res_aud.status_code == 200 and res_aud.json()["ok"] is True

        res_bd = cliente.get("/api/backend/bd")
        assert res_bd.status_code == 200
        assert any(t["nombre"] == "referentes_web" for t in res_bd.json()["tablas"])

        res_ent = cliente.get("/api/backend/entorno")
        assert res_ent.status_code == 200
        assert "python" in res_ent.json() and "herramientas" in res_ent.json()
        assert "SECRETO=no_debe_verse" not in str(res_ent.json())

def test_mcp_validacion_esquema_y_auditoria(tmp_path: Path, monkeypatch) -> None:
    """Valida JSON Schema estricto y auditoria SQLite de herramientas MCP."""
    from Modulos.Mcp import servidor_mcp

    db_temporal = tmp_path / "test_mcp_aud.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    assert servidor_mcp.es_herramienta_escritura("generar_app_estructurada") is True
    assert servidor_mcp.es_herramienta_escritura("obtener_config_mcp_clientes") is False

    res_extra = servidor_mcp.ejecutar_herramienta_mcp("obtener_config_mcp_clientes", {"campo_no_permitido": 1})
    assert res_extra["ok"] is False and "no permitidos" in res_extra["error"].lower()

    res_enum = servidor_mcp.ejecutar_herramienta_mcp(
        "generar_app_estructurada",
        {"nombre": "Demo", "ruta_destino": str(tmp_path), "arquetipo": "arquetipo_invalido"},
    )
    assert res_enum["ok"] is False and "arquetipo" in res_enum["error"].lower()

    res_ok = servidor_mcp.ejecutar_herramienta_mcp("obtener_config_mcp_clientes", {})
    assert res_ok["ok"] is True

    with ClienteEnProceso(enrutador) as cliente:
        res_aud = cliente.get("/api/mcp/auditoria")
        assert res_aud.status_code == 200
        registros = res_aud.json()["auditoria"]
        assert len(registros) >= 3
        assert any(r["herramienta"] == "obtener_config_mcp_clientes" and r["ok"] is True for r in registros)

def test_validar_carpeta_y_motores_mcp(tmp_path: Path, monkeypatch) -> None:
    """Valida /api/sistema/validar-carpeta y activar/desactivar motores MCP."""
    db_temporal = tmp_path / "test_motores.db"
    datos_tmp = tmp_path / "Datos"
    datos_tmp.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "DATOS", datos_tmp)
    base_datos.inicializar_bd(db_temporal)

    carpeta_ok = tmp_path / "ProyectoDemo"
    carpeta_ok.mkdir()
    carpeta_no = tmp_path / "NoExiste"

    with ClienteEnProceso(enrutador) as cliente:
        r_ok = cliente.post("/api/sistema/validar-carpeta", json={"ruta": str(carpeta_ok)})
        assert r_ok.status_code == 200
        assert r_ok.json()["valida"] is True

        r_no = cliente.post("/api/sistema/validar-carpeta", json={"ruta": str(carpeta_no)})
        assert r_no.status_code == 200
        assert r_no.json()["valida"] is False

        r_auto_bad = cliente.post(
            "/api/codigo/auto-analizar",
            json={"ruta_app": str(carpeta_no)},
        )
        assert r_auto_bad.status_code == 404

        motores = cliente.get("/api/mcp/motores").json()["motores"]
        assert any(m["id"] == "codigo" and m["activo"] is True for m in motores)

        off = cliente.patch("/api/mcp/motores/codigo", json={"activo": False})
        assert off.status_code == 200
        assert off.json()["motor"]["activo"] is False
        assert off.json()["motor"]["estado"] == "desactivado"

        res_bloq = servidor_mcp.ejecutar_herramienta_mcp("leer_archivo_proyecto", {"ruta_relativa": "a.py"})
        assert res_bloq["ok"] is False

        on = cliente.patch("/api/mcp/motores/codigo", json={"activo": True})
        assert on.status_code == 200
        assert on.json()["motor"]["activo"] is True

def test_auditoria_incluye_cohesion_y_poda(tmp_path: Path, monkeypatch) -> None:
    """Verifica que la auto-auditoria evalua cohesion_y_poda (limite de vistas y huerfanos) y pasa."""
    from Modulos.Auditoria import auditor

    monkeypatch.setattr(auditor, "_correr", lambda comando, cwd, timeout, shell=False: (True, "ok"))
    db_temporal = tmp_path / "test_cohesion.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    res = auditor.ejecutar_auto_auditoria(incluir_ui=False, analizar_con_ia=False)
    nombres = {c["nombre"]: c for c in res["checks"]}
    assert "cohesion_y_poda" in nombres
    assert nombres["cohesion_y_poda"]["ok"] is True, nombres["cohesion_y_poda"]["detalle"]

def _proyecto_demo(tmp_path: Path) -> Path:
    (tmp_path / "Api").mkdir()
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    (tmp_path / "Api" / "mod.py").write_text("VALOR = 1\n", encoding="utf-8")
    return tmp_path

def test_auditoria_ui_externa_y_ejecutar_profunda(tmp_path: Path, monkeypatch) -> None:
    """Valida POST /api/auditoria/ui y POST /api/auditoria/ejecutar con incluir_ui_profunda=True."""
    db_temporal = tmp_path / "test_aud_ui.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    proyecto = tmp_path / "app_ui"
    (proyecto / "Base").mkdir(parents=True)
    (proyecto / "ModuloA").mkdir()
    (proyecto / "ModuloB").mkdir()

    (proyecto / "estilos.css").write_text(
        "/* comentario */\n"
        "button { cursor: pointer; }\n"
        ".activa { color: #ff00aa; font-family: Inter, sans-serif; }\n"
        ".clase_muerta { display: none; }\n"
        "#id_muerto { margin: 0; }\n",
        encoding="utf-8",
    )
    (proyecto / "Base" / "componentes.tsx").write_text(
        "export function BotonBase() { return <button>Ok</button>; }\n",
        encoding="utf-8",
    )
    jsx_repetido = (
        'import { BotonBase } from "../Base/componentes";\n'
        "export function TarjetaUsuario() {\n"
        '  return <section className="activa"><div><h2>Hola</h2><p>Txt</p><BotonBase /><input /></div></section>;\n'
        "}\n"
    )
    (proyecto / "ModuloA" / "VistaA.tsx").write_text(jsx_repetido, encoding="utf-8")
    (proyecto / "ModuloB" / "VistaB.tsx").write_text(
        "export function TarjetaUsuario() {\n"
        '  return <section className="activa"><div><h2>Hola</h2><p>Txt</p><button>Ir</button><input /></div></section>;\n'
        "}\n",
        encoding="utf-8",
    )

    with ClienteEnProceso(enrutador) as cliente:
        # 1) Endpoint dedicado /api/auditoria/ui
        resp_ui = cliente.post(
            "/api/auditoria/ui",
            json={"ruta_app": str(proyecto), "incluir_proporciones": True},
        )
        assert resp_ui.status_code == 200
        datos_ui = resp_ui.json()
        assert datos_ui["ok"] is False
        assert datos_ui["css_muerto"]["total_muertos"] == 2
        clases_muertas = {c["nombre"] for c in datos_ui["css_muerto"]["clases_muertas"]}
        ids_muertos = {i["nombre"] for i in datos_ui["css_muerto"]["ids_muertos"]}
        assert clases_muertas == {"clase_muerta"}
        assert ids_muertos == {"id_muerto"}
        assert any(d["nombre"] == "TarjetaUsuario" for d in datos_ui["duplicados_jsx"]["nombres_repetidos"])
        assert len(datos_ui["duplicados_jsx"]["similitud_estructural"]) >= 1
        assert datos_ui["paridad_estilos"]["ok"] is False
        assert datos_ui["usos_componentes"]["etiquetas_crudas"]["button"] == 1
        assert datos_ui["usos_componentes"]["etiquetas_crudas"]["input"] == 2
        assert datos_ui["proporciones_responsive"]["ejecutado"] is False

        checks_ui = {c["nombre"]: c for c in datos_ui["checks"]}
        assert checks_ui["ui_css_muerto"]["ok"] is False
        assert checks_ui["ui_duplicados_jsx"]["ok"] is False
        assert checks_ui["ui_paridad_estilos"]["ok"] is False
        assert checks_ui["ui_proporciones_responsive"]["ok"] is True

        # 2) Validacion de url_app no local -> rechazado
        resp_url_bad = cliente.post(
            "/api/auditoria/ui",
            json={"ruta_app": str(proyecto), "url_app": "https://externo.ejemplo.com"},
        )
        assert resp_url_bad.status_code == 422

        # 3) Integracion en /api/auditoria/ejecutar con incluir_ui_profunda=True
        resp_exec = cliente.post(
            "/api/auditoria/ejecutar",
            json={
                "ruta_app": str(proyecto),
                "incluir_ui": False,
                "incluir_ui_profunda": True,
                "url_app": "http://127.0.0.1:59999",
            },
        )
        assert resp_exec.status_code == 200
        datos_exec = resp_exec.json()
        nombres_exec = {c["nombre"]: c for c in datos_exec["checks"]}
        assert "estructura_proyecto" in nombres_exec
        assert "ui_css_muerto" in nombres_exec
        assert "ui_duplicados_jsx" in nombres_exec
        assert "ui_proporciones_responsive" in nombres_exec
        assert nombres_exec["ui_css_muerto"]["ok"] is False
        assert datos_exec["ok"] is False

def test_examen_pisa_seguridad_siembra_base_y_proponer_frontends(tmp_path: Path, monkeypatch) -> None:
    """Valida Examen PISA (XSS + SQL f-string), siembra de 6 referentes, catalogo ampliado y 3 propuestas UI."""
    from Modulos.Auditoria import examen_pisa

    db_temporal = tmp_path / "test_pisa_propuestas.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "DATOS", tmp_path / "Datos")
    base_datos.inicializar_bd(db_temporal)

    proyecto_riesgo = tmp_path / "app_riesgo"
    (proyecto_riesgo / "Api").mkdir(parents=True)
    (proyecto_riesgo / "Modulos" / "Core").mkdir(parents=True)
    (proyecto_riesgo / "Backend").mkdir(parents=True)
    (proyecto_riesgo / "Ui" / "Src").mkdir(parents=True)
    (proyecto_riesgo / "README.md").write_text("# App Riesgo\nProyecto de prueba para Examen PISA.\n" * 2, encoding="utf-8")
    (proyecto_riesgo / "Ui" / "Src" / "App.tsx").write_text(
        "export function App({ html }: { html: string }) {\n"
        "  return <div dangerouslySetInnerHTML={{ __html: html }} />;\n"
        "}\n",
        encoding="utf-8",
    )
    (proyecto_riesgo / "Api" / "servidor.py").write_text(
        "def buscar(conn, uid: str):\n"
        "    return conn.execute(f\"SELECT * FROM usuarios WHERE id = '{uid}'\").fetchall()\n",
        encoding="utf-8",
    )

    pisa = examen_pisa.ejecutar_examen_pisa(proyecto_riesgo)
    assert pisa["total_preguntas"] >= 28
    assert pisa["aprobadas"] + pisa["reprobadas"] == pisa["total_preguntas"]
    assert 0 <= pisa["puntaje_pisa"] <= 100
    assert 0 <= pisa["puntaje_seguridad"] < 100
    assert set(pisa["seguridad_por_pilar"].keys()) == {"documentacion", "front", "back"}

    por_id = {q["id"]: q for q in pisa["preguntas"]}
    assert por_id["seg_front_sin_xss"]["aprobado"] is False
    assert any("App.tsx:2" in ev for ev in por_id["seg_front_sin_xss"]["evidencia"])
    assert por_id["seg_back_sql_parametrizado"]["aprobado"] is False
    assert any("servidor.py:2" in ev for ev in por_id["seg_back_sql_parametrizado"]["evidencia"])

    with ClienteEnProceso(enrutador) as cliente:
        r_puntaje = cliente.post(
            "/api/codigo/puntaje-proyecto",
            json={"ruta_app": str(proyecto_riesgo), "alcance": ["documentacion", "front", "back"]},
        )
        assert r_puntaje.status_code == 200
        pdata = r_puntaje.json()
        assert "examen_pisa" in pdata and "puntaje_seguridad" in pdata and "seguridad_por_pilar" in pdata
        assert any("Seguridad" in m["titulo"] for m in pdata["mejoras_priorizadas"])
        assert "## Seguridad" in pdata["texto_para_ia"]

        r_sembrar_1 = cliente.post("/api/referentes/sembrar-base")
        assert r_sembrar_1.status_code == 200
        s1 = r_sembrar_1.json()
        assert s1["ok"] is True
        assert s1["insertados"] == 6
        assert s1["total"] >= 6

        r_sembrar_2 = cliente.post("/api/referentes/sembrar-base")
        assert r_sembrar_2.status_code == 200
        s2 = r_sembrar_2.json()
        assert s2["insertados"] == 0 and s2["existentes"] == 6

        r_prop = cliente.post(
            "/api/frontend/proponer-frontends",
            json={
                "ruta_app": str(proyecto_riesgo),
                "contexto_app": "herramienta_dev",
                "nombre_app": "<script>alert(1)</script>DemoApp",
            },
        )
        assert r_prop.status_code == 200
        prop_data = r_prop.json()
        assert len(prop_data["propuestas"]) == 3
        for p in prop_data["propuestas"]:
            assert {"id", "nombre", "tema", "descripcion", "paleta", "tipografia", "pantallas", "html_preview"} <= set(p.keys())
            assert p["pantallas"] and all({"nombre", "botones", "componentes"} <= set(v.keys()) for v in p["pantallas"])
            html_lower = p["html_preview"].lower()
            assert "<script" not in html_lower
            assert "onerror=" not in html_lower and "onclick=" not in html_lower

        refs_arq = {r["patron"]: r for r in cliente.get("/api/codigo/referentes-arquitectura").json()["referentes"]}
        for patron in ("monorepo_turborepo", "event_driven", "clean_onion", "bff", "jamstack_ssr"):
            assert patron in refs_arq
            assert {"scorecard", "seguridad", "interconexiones"} <= set(refs_arq[patron].keys())

        ests = {e["id"]: e for e in cliente.get("/api/codigo/estandares-documentacion").json()["estandares"]}
        for est_id in ("owasp_asvs", "openapi_contratos", "runbook_operacion", "design_system_docs"):
            assert est_id in ests
            assert {"scorecard", "seguridad", "interconexiones"} <= set(ests[est_id].keys())




