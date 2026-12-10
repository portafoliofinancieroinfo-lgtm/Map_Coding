"""Pruebas de las mejoras de Anti-Gravity: rutas JS, temas :root en el Sello y perfiles ligeros."""

from Modulos.Auditoria import sello
from Modulos.Codigo import cartografia, referentes_arquitectura


def test_rutas_js_con_variables_de_ruta_comunes():
    lineas = [
        'if (urlPath === "/api/a") return a();',
        'if (reqPath === "/api/b") return b();',
        "if (pathname === '/api/c') return c();",
        'if (path === "/api/d") return d();',
        'if (ruta === "/api/e") return e();',
        'if (req.url === "/api/f") return f();',
        'if (otra === "/api/g") return g();',
    ]
    eps = cartografia._analizar_js_back("server.js", lineas)
    assert sorted(e["ruta"] for e in eps) == [f"/api/{c}" for c in "abcdef"]


def test_archivos_js_se_escanean_y_aportan_endpoints_back(tmp_path):
    (tmp_path / "server.js").write_text('if (urlPath === "/api/estado") return ok();\n', encoding="utf-8")
    nombres = [rel for rel, _, _ in cartografia._escanear_archivos_relevantes(tmp_path)]
    assert "server.js" in nombres
    mapa = cartografia.generar_mapa_proyecto(str(tmp_path), forzar=True)
    assert "/api/estado" in {e["ruta"] for e in mapa["endpoints_back"]}


def test_sello_ignora_colores_en_root_con_selector_de_tema():
    css = (
        ':root[data-theme="dark"] { --fondo: #101010; }\n'
        ":root:not([data-theme]) { --fondo: #ffffff; }\n"
        ".caja { color: var(--fondo); }\n"
    )
    assert sello._detectar_p01([("Src/estilo.css", css)], []) == []
    assert sello._detectar_p01([("Src/estilo.css", ".caja { color: #123456; }")], []) != []


def test_diagnostico_detecta_catalogo_de_docs_sin_api(tmp_path):
    (tmp_path / "skills").mkdir()
    (tmp_path / "rules").mkdir()
    r = referentes_arquitectura.diagnosticar_estructura_proyecto(str(tmp_path))
    assert r["patron_objetivo"] == "catalogo_docs"
    assert r["carpetas_faltantes"] == []


def test_diagnostico_detecta_app_ligera_sin_backend(tmp_path):
    (tmp_path / "App").mkdir()
    r = referentes_arquitectura.diagnosticar_estructura_proyecto(str(tmp_path))
    assert r["patron_objetivo"] == "app_ligera"
    assert r["carpetas_faltantes"] == []


def test_diagnostico_mantiene_monolito_si_existe_api(tmp_path):
    (tmp_path / "Api").mkdir()
    (tmp_path / "skills").mkdir()
    (tmp_path / "rules").mkdir()
    r = referentes_arquitectura.diagnosticar_estructura_proyecto(str(tmp_path))
    assert r["patron_objetivo"] == "monolito_modular"
