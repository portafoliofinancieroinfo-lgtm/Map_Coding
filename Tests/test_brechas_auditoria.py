"""Tests unitarios para brechas de auditoria en examen_pisa."""

from __future__ import annotations

import json
from pathlib import Path

from Modulos.Auditoria import examen_pisa


def _buscar_pregunta_back(raiz: Path, id_pregunta: str) -> dict:
    pisa = examen_pisa.ejecutar_examen_pisa(raiz, alcance=["back"])
    for item in pisa["preguntas"]:
        if item["id"] == id_pregunta:
            return item
    raise AssertionError(f"No se encontro la pregunta {id_pregunta} en back")


def test_back_dependencias_fijadas_sin_manifiestos(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("print('ok')\n", encoding="utf-8")

    pregunta = _buscar_pregunta_back(tmp_path, "back_dependencias_fijadas")

    assert pregunta["aprobado"] is True
    assert pregunta["peso"] == 3
    assert "Sin manifiestos de dependencias" in pregunta["que_si"]


def test_back_dependencias_fijadas_con_lockfile(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"name": "demo", "dependencies": {"react": "latest"}}),
        encoding="utf-8",
    )
    (tmp_path / "package-lock.json").write_text("{}", encoding="utf-8")

    pregunta = _buscar_pregunta_back(tmp_path, "back_dependencias_fijadas")

    assert pregunta["aprobado"] is True
    assert "lockfile" in pregunta["que_si"].lower()
    assert "package-lock.json" in pregunta["evidencia"]


def test_back_dependencias_fijadas_reprueba_comodines_package_json(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps(
            {
                "name": "demo",
                "dependencies": {"react": "^19.0.0", "lodash": "*"},
                "devDependencies": {"vite": "latest"},
            }
        ),
        encoding="utf-8",
    )

    pregunta = _buscar_pregunta_back(tmp_path, "back_dependencias_fijadas")

    assert pregunta["aprobado"] is False
    assert "lodash@*" in pregunta["que_no"]
    assert "vite@latest" in pregunta["que_no"]


def test_back_dependencias_fijadas_requirements_txt(tmp_path: Path) -> None:
    req = tmp_path / "requirements.txt"
    req.write_text(
        "# comentario inicial\n"
        "-r base.txt\n"
        "--extra-index-url https://pypi.org/simple\n"
        "fastapi==0.115.0  # pin exacto\n"
        "uvicorn\n",
        encoding="utf-8",
    )

    pregunta_fail = _buscar_pregunta_back(tmp_path, "back_dependencias_fijadas")
    assert pregunta_fail["aprobado"] is False
    assert "uvicorn" in pregunta_fail["que_no"]

    req.write_text(
        "# comentario inicial\n"
        "-r base.txt\n"
        "--extra-index-url https://pypi.org/simple\n"
        "fastapi==0.115.0  # pin exacto\n"
        "uvicorn>=0.30.0\n",
        encoding="utf-8",
    )

    pregunta_ok = _buscar_pregunta_back(tmp_path, "back_dependencias_fijadas")
    assert pregunta_ok["aprobado"] is True


def test_back_dependencias_fijadas_en_map_coding() -> None:
    raiz = Path(__file__).resolve().parent.parent
    pregunta = _buscar_pregunta_back(raiz, "back_dependencias_fijadas")

    assert pregunta["aprobado"] is True


def _buscar_pregunta(raiz: Path, id_pregunta: str, alcance: list[str] | None = None) -> dict:
    pisa = examen_pisa.ejecutar_examen_pisa(raiz, alcance=alcance)
    for item in pisa["preguntas"]:
        if item["id"] == id_pregunta:
            return item
    raise AssertionError(f"No se encontro la pregunta {id_pregunta} en alcance={alcance}")


def test_doc_contrato_api_coherente_sin_api(tmp_path: Path) -> None:
    (tmp_path / "servicio.py").write_text("def sumar(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")

    pregunta = _buscar_pregunta(tmp_path, "doc_contrato_api_coherente", alcance=["documentacion"])

    assert pregunta["aprobado"] is True
    assert pregunta["peso"] == 3
    assert "Sin rutas API ni contrato OpenAPI" in pregunta["que_si"]


def test_doc_contrato_api_coherente_con_openapi_coherente(tmp_path: Path) -> None:
    (tmp_path / "api.py").write_text(
        "@app.get('/api/usuarios')\ndef listar_usuarios():\n    return []\n",
        encoding="utf-8",
    )
    (tmp_path / "openapi.json").write_text(
        json.dumps(
            {
                "openapi": "3.1.0",
                "info": {"title": "Demo", "version": "1.0.0"},
                "paths": {"/api/usuarios": {"get": {"summary": "Listar"}}},
            }
        ),
        encoding="utf-8",
    )

    pregunta = _buscar_pregunta(tmp_path, "doc_contrato_api_coherente", alcance=["documentacion"])

    assert pregunta["aprobado"] is True
    assert "openapi.json" in pregunta["evidencia"]


def test_doc_contrato_api_coherente_desalineado_y_sin_contrato(tmp_path: Path) -> None:
    (tmp_path / "api.py").write_text(
        "@app.post('/api/pedidos')\ndef crear_pedido():\n    return {}\n",
        encoding="utf-8",
    )

    sin_contrato = _buscar_pregunta(tmp_path, "doc_contrato_api_coherente", alcance=["documentacion"])
    assert sin_contrato["aprobado"] is False

    (tmp_path / "openapi.yaml").write_text(
        "openapi: 3.0.3\ninfo:\n  title: Demo\npaths:\n  /api/otro:\n    get:\n      summary: Otro\n",
        encoding="utf-8",
    )

    desalineado = _buscar_pregunta(tmp_path, "doc_contrato_api_coherente", alcance=["documentacion"])
    assert desalineado["aprobado"] is False
    assert "openapi.yaml" in desalineado["evidencia"]


def test_seg_back_autenticacion_y_roles_sin_mutantes(tmp_path: Path) -> None:
    (tmp_path / "api.py").write_text(
        "@app.get('/api/salud')\ndef salud():\n    return {'ok': True}\n",
        encoding="utf-8",
    )

    pregunta = _buscar_pregunta(tmp_path, "seg_back_autenticacion_y_roles", alcance=["back"])

    assert pregunta["aprobado"] is True
    assert pregunta["peso"] == 4
    assert pregunta["pilar_asociado"] == "back"
    assert "Sin endpoints mutantes" in pregunta["que_si"]


def test_seg_back_autenticacion_y_roles_mutantes_sin_y_con_auth(tmp_path: Path) -> None:
    api_py = tmp_path / "api.py"
    api_py.write_text(
        "@app.post('/api/items')\ndef crear_item():\n    return {'ok': True}\n",
        encoding="utf-8",
    )

    sin_auth = _buscar_pregunta(tmp_path, "seg_back_autenticacion_y_roles", alcance=["back"])
    assert sin_auth["aprobado"] is False
    assert "sin guardias" in sin_auth["que_no"].lower()

    api_py.write_text(
        "def verificar_bearer(token: str):\n    return token.startswith('Bearer ')\n\n"
        "@app.post('/api/items')\ndef crear_item(usuario=Depends(verificar_bearer)):\n    return {'ok': True}\n",
        encoding="utf-8",
    )

    con_auth = _buscar_pregunta(tmp_path, "seg_back_autenticacion_y_roles", alcance=["back"])
    assert con_auth["aprobado"] is True


def test_nuevas_reglas_api_y_auth_en_map_coding() -> None:
    raiz = Path(__file__).resolve().parent.parent
    doc_p = _buscar_pregunta(raiz, "doc_contrato_api_coherente", alcance=["documentacion"])
    seg_p = _buscar_pregunta(raiz, "seg_back_autenticacion_y_roles", alcance=["back"])

    assert doc_p["aprobado"] is True
    assert seg_p["aprobado"] is True


def test_back_observabilidad_logs_sin_y_con_logger(tmp_path: Path) -> None:
    srv = tmp_path / "srv.py"
    srv.write_text("def saludar():\n    print('hola')\n", encoding="utf-8")

    sin_obs = _buscar_pregunta(tmp_path, "back_observabilidad_logs", alcance=["back"])
    assert sin_obs["aprobado"] is False

    srv.write_text(
        "import logging\nlogger = logging.getLogger(__name__)\ndef saludar():\n    logger.info('hola')\n",
        encoding="utf-8",
    )
    con_obs = _buscar_pregunta(tmp_path, "back_observabilidad_logs", alcance=["back"])
    assert con_obs["aprobado"] is True


def test_back_cicd_despliegue_sin_y_con_workflow(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("x = 1\n", encoding="utf-8")

    sin_ci = _buscar_pregunta(tmp_path, "back_cicd_despliegue", alcance=["back"])
    assert sin_ci["aprobado"] is False

    wf_dir = tmp_path / ".github" / "workflows"
    wf_dir.mkdir(parents=True)
    (wf_dir / "ci.yml").write_text("name: CI\non: [push]\n", encoding="utf-8")

    con_ci = _buscar_pregunta(tmp_path, "back_cicd_despliegue", alcance=["back"])
    assert con_ci["aprobado"] is True
    assert ".github/workflows/ci.yml" in con_ci["evidencia"]


def test_front_seo_metadatos_sin_y_con_meta(tmp_path: Path) -> None:
    html = tmp_path / "index.html"
    html.write_text("<html><body><h1>Hola</h1></body></html>", encoding="utf-8")

    sin_seo = _buscar_pregunta(tmp_path, "front_seo_metadatos", alcance=["front"])
    assert sin_seo["aprobado"] is False

    html.write_text(
        "<html><head><title>App</title><meta name='description' content='Desc'></head><body></body></html>",
        encoding="utf-8",
    )
    con_seo = _buscar_pregunta(tmp_path, "front_seo_metadatos", alcance=["front"])
    assert con_seo["aprobado"] is True


def test_front_estado_y_routing_sin_y_con_estados(tmp_path: Path) -> None:
    app = tmp_path / "App.tsx"
    app.write_text("export function App() { return <main>Hola</main>; }\n", encoding="utf-8")

    sin_estado = _buscar_pregunta(tmp_path, "front_estado_y_routing", alcance=["front"])
    assert sin_estado["aprobado"] is False

    app.write_text(
        "export function App() {\n"
        "  const [isLoading] = useState(false);\n"
        "  return <main>{isLoading ? 'Cargando' : 'Listo'}</main>;\n"
        "}\n",
        encoding="utf-8",
    )
    con_estado = _buscar_pregunta(tmp_path, "front_estado_y_routing", alcance=["front"])
    assert con_estado["aprobado"] is True


def test_front_i18n_sin_y_con_intl(tmp_path: Path) -> None:
    app = tmp_path / "App.tsx"
    app.write_text("export function App() { return <main>Hola</main>; }\n", encoding="utf-8")

    sin_i18n = _buscar_pregunta(tmp_path, "front_i18n", alcance=["front"])
    assert sin_i18n["aprobado"] is False

    app.write_text(
        "export function App() { return <main>{new Intl.NumberFormat('es-CO').format(1)}</main>; }\n",
        encoding="utf-8",
    )
    con_i18n = _buscar_pregunta(tmp_path, "front_i18n", alcance=["front"])
    assert con_i18n["aprobado"] is True


def test_back_migraciones_sin_y_con_version_de_esquema(tmp_path: Path) -> None:
    (tmp_path / "esquema.sql").write_text("CREATE TABLE t (id INTEGER);\n", encoding="utf-8")

    sin_mig = _buscar_pregunta(tmp_path, "back_migraciones", alcance=["back"])
    assert sin_mig["aprobado"] is False

    (tmp_path / "migrations").mkdir()
    (tmp_path / "migrations" / "0001_inicial.sql").write_text("CREATE TABLE t (id INTEGER);\n", encoding="utf-8")
    con_mig = _buscar_pregunta(tmp_path, "back_migraciones", alcance=["back"])
    assert con_mig["aprobado"] is True


def test_back_respaldos_sin_y_con_backup(tmp_path: Path) -> None:
    (tmp_path / "esquema.sql").write_text("CREATE TABLE t (id INTEGER);\n", encoding="utf-8")

    sin_respaldo = _buscar_pregunta(tmp_path, "back_respaldos", alcance=["back"])
    assert sin_respaldo["aprobado"] is False

    (tmp_path / "respaldo.py").write_text(
        "def respaldar(origen, destino):\n    origen.backup(destino)\n", encoding="utf-8"
    )
    con_respaldo = _buscar_pregunta(tmp_path, "back_respaldos", alcance=["back"])
    assert con_respaldo["aprobado"] is True


def test_back_auditoria_dependencias_sin_y_con_dependabot(tmp_path: Path) -> None:
    (tmp_path / "requirements.txt").write_text("requests==2.32.0\n", encoding="utf-8")

    sin_auditoria = _buscar_pregunta(tmp_path, "back_auditoria_dependencias", alcance=["back"])
    assert sin_auditoria["aprobado"] is False

    (tmp_path / ".github").mkdir()
    (tmp_path / ".github" / "dependabot.yml").write_text("version: 2\nupdates: []\n", encoding="utf-8")
    con_auditoria = _buscar_pregunta(tmp_path, "back_auditoria_dependencias", alcance=["back"])
    assert con_auditoria["aprobado"] is True


def test_front_pruebas_ui_sin_y_con_spec(tmp_path: Path) -> None:
    (tmp_path / "App.tsx").write_text("export function App() { return <main>Hola</main>; }\n", encoding="utf-8")

    sin_pruebas = _buscar_pregunta(tmp_path, "front_pruebas_ui", alcance=["front"])
    assert sin_pruebas["aprobado"] is False

    (tmp_path / "App.test.tsx").write_text("test('ok', () => {});\n", encoding="utf-8")
    con_pruebas = _buscar_pregunta(tmp_path, "front_pruebas_ui", alcance=["front"])
    assert con_pruebas["aprobado"] is True


def test_back_metricas_trazas_sin_y_con_endpoint(tmp_path: Path) -> None:
    srv = tmp_path / "servidor.py"
    srv.write_text("def saludar():\n    print('hola')\n", encoding="utf-8")

    sin_metricas = _buscar_pregunta_back(tmp_path, "back_metricas_trazas")
    assert sin_metricas["aprobado"] is False

    srv.write_text("@app.get('/metrics')\ndef metricas():\n    return {}\n", encoding="utf-8")
    con_metricas = _buscar_pregunta_back(tmp_path, "back_metricas_trazas")
    assert con_metricas["aprobado"] is True


def test_select_asterisco_solo_marca_listados(tmp_path: Path) -> None:
    (tmp_path / "datos.py").write_text(
        'def uno(c):\n    return c.execute("SELECT * FROM t WHERE id = ?", (1,)).fetchone()\n\n'
        'def clave(c):\n    f = c.execute(\n        """\n        SELECT * FROM t\n        WHERE a = ? AND b = ?\n        """,\n        (1, 2),\n    ).fetchone()\n    return f\n',
        encoding="utf-8",
    )
    assert _buscar_pregunta(tmp_path, "back_consultas_sin_select_asterisco", alcance=["back"])["aprobado"] is True
    (tmp_path / "datos.py").write_text(
        'def todos(c):\n    return c.execute("SELECT * FROM t ORDER BY id").fetchall()\n', encoding="utf-8"
    )
    assert _buscar_pregunta(tmp_path, "back_consultas_sin_select_asterisco", alcance=["back"])["aprobado"] is False
