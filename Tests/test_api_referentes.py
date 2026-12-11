"""Pruebas de endpoints de referentes, templates, tokens y catalogo vivo."""

import json
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

from Api.servidor import enrutador
from Backend import base_datos, rutas
from Tests.test_api import ClienteEnProceso


class _RespuestaHttpMock:
    """Simula un objeto response de urllib.request.urlopen."""

    def __init__(self, payload: dict) -> None:
        self._contenido = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._contenido

    def __enter__(self) -> "_RespuestaHttpMock":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

def test_referente_git_rechaza_opciones_y_transportes() -> None:
    from Modulos.Referentes import ingestor

    assert ingestor._es_url_git("https://github.com/org/repo")
    assert ingestor._es_url_git("https://gitlab.com/org/repo.git")
    for malicioso in (
        "--upload-pack=calc.exe x.git",
        "-uX x.git",
        "ext::sh -c calc x.git",
        "file:///C:/repo.git",
        "https://ejemplo.com/a b.git",
    ):
        assert not ingestor._es_url_git(malicioso), malicioso

def test_referente_url_web_valida_y_paleta() -> None:
    from Modulos.Referentes import ingestor

    assert ingestor._es_url_web("https://www.questrade.com")
    for no_valida in ("http://localhost:8765", "http://127.0.0.1/a", "http://192.168.1.5", "file:///C:/x.html", "ftp://a.com", "https://a.com/a b"):
        assert not ingestor._es_url_web(no_valida), no_valida

    assert ingestor._rgb_a_hex("rgb(13, 4, 58)") == "#0D043A"
    assert ingestor._rgb_a_hex("rgba(0, 0, 0, 0)") is None

    # El fondo es el mas oscuro y el texto el mas claro, sin importar el orden de aparicion.
    paleta = ingestor.asignar_paleta(["#FAFAFA", "#206FE3", "#0D043A", "#F9AFED"])
    assert paleta["fondo"] == "#0D043A"
    assert paleta["texto"] == "#FAFAFA"
    assert paleta["primario"] != paleta["acento"]
    # Sin contraste suficiente se cae a texto blanco o a la paleta M13.
    gris = ingestor.asignar_paleta(["#888888", "#8A8A8A"])
    assert ingestor._contraste(
        ingestor._parsear_hex(gris["fondo"]), ingestor._parsear_hex(gris["texto"])
    ) >= 4.5
    assert ingestor.asignar_paleta([]) == ingestor._PALETA_DEFECTO

    fuentes = ingestor.elegir_fuentes(["var(--f)", "sans-serif", "Space Grotesk", "Inter"])
    assert fuentes == {"principal": "Space Grotesk", "secundaria": "Inter"}

def test_capturar_sitio_web_con_navegador() -> None:
    import pytest

    pytest.importorskip("playwright")
    from Modulos.Referentes import ingestor

    pagina = (
        "<style>body{background:rgb(13,4,58);color:#fff;font-family:Inter,sans-serif}"
        ".hero{display:grid;background:#F9AFED}</style>"
        "<header>x</header><section class='hero'>y</section>"
    )
    try:
        resumen = ingestor.capturar_sitio_web("data:text/html," + urllib.parse.quote(pagina))
    except Exception as exc:  # navegador Chromium no instalado
        pytest.skip(f"Chromium no disponible: {exc}")
    assert resumen["colores"][0] == "#0D043A" or "#0D043A" in resumen["colores"]
    assert "#F9AFED" in resumen["colores"]
    assert "Inter" in resumen["fuentes"]
    assert {"grid", "hero"} <= set(resumen["patrones"])
    assert {"header", "section"} <= set(resumen["secciones"])

def test_capturar_sitio_web_detecta_pagina_de_bloqueo() -> None:
    import pytest

    pytest.importorskip("playwright")
    from Modulos.Referentes import ingestor

    try:
        with pytest.raises(RuntimeError, match="bloquea"):
            ingestor.capturar_sitio_web("data:text/html,<title>Attention Required! | Cloudflare</title>")
    except Exception as exc:
        pytest.skip(f"Chromium no disponible: {exc}")

def test_errores_globales_y_playwright_ausente(monkeypatch) -> None:
    """ValueError->400, LookupError->404, RuntimeError->503 sin try/except por endpoint."""
    from Modulos.Referentes import ingestor

    def sin_playwright(*_args, **_kwargs):
        raise RuntimeError("Playwright no esta instalado")

    monkeypatch.setattr(ingestor, "extraer_y_guardar_template", sin_playwright)
    with ClienteEnProceso(enrutador) as cliente:
        resp = cliente.post("/api/templates-extraidos/extraer", json={"origen": "https://example.com"})
        assert resp.status_code == 503
        assert "Playwright" in resp.json()["detail"]
        assert cliente.post("/api/frontend/tokens/contraste", json={"color_a": "mal", "color_b": "#000000"}).status_code == 400
        assert cliente.post("/api/referentes/99999/analizar").status_code == 404

def test_escaneo_local_ignora_node_modules(tmp_path: Path) -> None:
    """El escaneo no entra en carpetas ignoradas aunque contengan CSS."""
    from Modulos.Referentes import ingestor

    (tmp_path / "node_modules" / "paquete").mkdir(parents=True)
    (tmp_path / "node_modules" / "paquete" / "malo.css").write_text("a{color:#ABCDEF}", encoding="utf-8")
    (tmp_path / "estilos.css").write_text("a{color:#112233}", encoding="utf-8")
    resumen = ingestor.escanear_directorio_local(tmp_path)
    assert resumen["archivos_analizados"] == 1
    assert "#112233" in resumen["colores"] and "#ABCDEF" not in resumen["colores"]

def _publicar_con_red_falsa(monkeypatch, tmp_path: Path, canal: str, nombre: str, contenido: bytes, respuestas, **extra):
    """Ejecuta publicar_en_canal con credenciales falsas y _solicitar registrando las llamadas."""
    from Modulos.Publicacion import canales

    exportaciones = tmp_path / "Exportaciones"
    exportaciones.mkdir(exist_ok=True)
    archivo = exportaciones / nombre
    archivo.write_bytes(contenido)
    monkeypatch.setattr(rutas, "EXPORTACIONES", exportaciones)
    monkeypatch.setattr(rutas, "RAIZ", tmp_path)
    for var, valor in {
        "META_ACCESS_TOKEN": "tok",
        "META_PAGE_ID": "PAG",
        "META_IG_USER_ID": "IG",
        "WA_PHONE_NUMBER_ID": "WA",
        "YOUTUBE_ACCESS_TOKEN": "yt",
        "TIKTOK_ACCESS_TOKEN": "tt",
    }.items():
        monkeypatch.setenv(var, valor)
    monkeypatch.setattr(canales, "_ESPERA_INSTAGRAM", (0.0, 3))

    llamadas: list[dict] = []

    def falsa(url, cuerpo=None, cabeceras=None, metodo="POST", timeout=30.0):
        leido = cuerpo.read() if hasattr(cuerpo, "read") else cuerpo
        llamadas.append({"url": url, "cuerpo": leido, "cab": cabeceras or {}, "metodo": metodo})
        for patron, (datos, cab) in respuestas.items():
            if patron in url:
                return datos, cab
        return {}, {}

    monkeypatch.setattr(canales, "_solicitar", falsa)
    resultado = canales.publicar_en_canal(
        canal, "Titulo", "Copy", ruta_archivo=str(archivo), destino="+573001112233", **extra
    )
    return resultado, llamadas

def test_frontend_tokens_wcag_y_exportacion(tmp_path: Path, monkeypatch) -> None:
    """Valida GET/PUT /api/frontend/tokens, calculo WCAG y exportacion CSS/Tailwind."""
    monkeypatch.setattr(rutas, "DATOS", tmp_path)

    with ClienteEnProceso(enrutador) as cliente:
        res_get = cliente.get("/api/frontend/tokens")
        assert res_get.status_code == 200
        tokens_iniciales = res_get.json()["tokens"]
        assert "paleta_m13" in tokens_iniciales

        tokens_iniciales["paleta_m13"]["azul_primario"] = "#1D4ED8"
        res_put = cliente.put("/api/frontend/tokens", json={"tokens": tokens_iniciales})
        assert res_put.status_code == 200
        assert res_put.json()["tokens"]["paleta_m13"]["azul_primario"] == "#1D4ED8"

        res_wcag_ok = cliente.post("/api/frontend/tokens/contraste", json={"color_a": "#FFFFFF", "color_b": "#0D043A"})
        assert res_wcag_ok.status_code == 200
        assert res_wcag_ok.json()["aaa_normal"] is True

        res_wcag_mal = cliente.post("/api/frontend/tokens/contraste", json={"color_a": "#777777", "color_b": "#888888"})
        assert res_wcag_mal.status_code == 200
        assert res_wcag_mal.json()["aa_normal"] is False

        res_css = cliente.post("/api/frontend/tokens/exportar", json={"formato": "css"})
        assert res_css.status_code == 200 and ":root" in res_css.json()["codigo"]
        res_tw = cliente.post("/api/frontend/tokens/exportar", json={"formato": "tailwind"})
        assert res_tw.status_code == 200 and "module.exports" in res_tw.json()["codigo"]

def test_referentes_tarjetas_y_templates_multi_framework(tmp_path: Path, monkeypatch) -> None:
    """Valida etiquetas/guardado en referentes, extraccion completa de template y exportacion a 4 frameworks."""
    db_temporal = tmp_path / "test_templates.db"
    capturas_tmp = tmp_path / "CapturasReferentes"
    capturas_tmp.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "CAPTURAS_REFERENTES", capturas_tmp)
    base_datos.inicializar_bd(db_temporal)

    carpeta_tpl = tmp_path / "LandingDemo"
    carpeta_tpl.mkdir()
    (carpeta_tpl / "index.html").write_text(
        "<header class='top'><nav>Menu</nav></header><main id='hero'><section class='bento'><img src='logo.png' /></section></main><footer>Pie</footer>",
        encoding="utf-8",
    )
    (carpeta_tpl / "styles.css").write_text(
        ":root { --primario: #206FE3; } body { background: #0D043A; color: #FFFFFF; font-family: Inter, sans-serif; }",
        encoding="utf-8",
    )
    (carpeta_tpl / "app.js").write_text("console.log('ok');", encoding="utf-8")

    with ClienteEnProceso(enrutador) as cliente:
        r_ref = cliente.post(
            "/api/referentes",
            json={
                "nombre": "Ref Tarjeta",
                "origen": str(carpeta_tpl),
                "tipo": "local",
                "etiquetas": ["saas", "oscuro"],
            },
        )
        assert r_ref.status_code == 201
        ref = r_ref.json()["referente"]
        assert ref["etiquetas"] == ["saas", "oscuro"]
        assert ref["guardado"] is False

        r_patch = cliente.patch(
            f"/api/referentes/{ref['id']}",
            json={"guardado": True, "etiquetas": ["saas", "bento"]},
        )
        assert r_patch.status_code == 200
        assert r_patch.json()["referente"]["guardado"] is True
        assert r_patch.json()["referente"]["etiquetas"] == ["saas", "bento"]

        assert cliente.get("/api/referentes/capturas/..%2Fmap_studio.db").status_code in (400, 404)

        r_ext = cliente.post(
            "/api/templates-extraidos/extraer",
            json={
                "origen": str(carpeta_tpl),
                "nombre": "Landing Bento",
                "licencia": "MIT",
                "etiquetas": ["bento", "landing"],
            },
        )
        assert r_ext.status_code == 201
        tpl = r_ext.json()["template"]
        assert "<header" in tpl["html"]
        assert "#206FE3" in tpl["css"]
        assert "console.log('ok')" in tpl["js"]
        assert any(a["ruta"] == "logo.png" for a in tpl["assets"])
        assert "#206FE3" in tpl["tokens"]["colores"]
        assert any(c["etiqueta"] == "header" for c in tpl["componentes"])
        assert tpl["licencia"] == "MIT"

        for fw in ("html", "react", "vue", "svelte"):
            r_exp = cliente.post(
                f"/api/templates-extraidos/{tpl['id']}/exportar",
                json={"framework": fw},
            )
            assert r_exp.status_code == 200
            datos = r_exp.json()
            assert datos["framework"] == fw
            assert len(datos["estructura_carpetas"]) >= 4
            assert len(datos["instrucciones"]) >= 2
            assert len(datos["archivos"]) >= 4

        assert cliente.post(
            f"/api/templates-extraidos/{tpl['id']}/exportar",
            json={"framework": "angular"},
        ).status_code == 400

def test_catalogo_vivo_sincronizar_guardar_y_validar(tmp_path: Path, monkeypatch) -> None:
    """Valida sincronizacion, guardado de pieza y deteccion de cambios/borrados en disco."""
    db_temporal = tmp_path / "test_catalogo_vivo.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    proyecto = tmp_path / "mi_app"
    carpeta_comp = proyecto / "src" / "components"
    carpeta_pant = proyecto / "src" / "pages"
    carpeta_ignored = proyecto / "node_modules" / "pkg"
    carpeta_comp.mkdir(parents=True)
    carpeta_pant.mkdir(parents=True)
    carpeta_ignored.mkdir(parents=True)

    archivo_objeto = carpeta_comp / "BotonPrimario.tsx"
    archivo_pantalla = carpeta_pant / "Inicio.tsx"
    archivo_ignorado = carpeta_ignored / "Ignorado.tsx"

    archivo_objeto.write_text("export function BotonPrimario() { return <button>Ok</button>; }\n", encoding="utf-8")
    archivo_pantalla.write_text("export function Inicio() { return <main>Inicio</main>; }\n", encoding="utf-8")
    archivo_ignorado.write_text("export const Ignorado = () => null;\n", encoding="utf-8")

    with ClienteEnProceso(enrutador) as cliente:
        resp_sync = cliente.post(
            "/api/frontend/catalogo/sincronizar",
            json={"ruta_app": str(proyecto)},
        )
        assert resp_sync.status_code == 200
        datos_sync = resp_sync.json()
        assert datos_sync["ok"] is True
        assert datos_sync["resumen"]["total"] == 2
        assert datos_sync["resumen"]["objetos"] == 1
        assert datos_sync["resumen"]["pantallas"] == 1

        piezas_por_nombre = {p["nombre"]: p for p in datos_sync["piezas"]}
        assert piezas_por_nombre["BotonPrimario"]["tipo"] == "objeto"
        assert piezas_por_nombre["Inicio"]["tipo"] == "pantalla"

        resp_lista = cliente.get(
            "/api/frontend/catalogo",
            params={"ruta_app": str(proyecto)},
        )
        assert resp_lista.status_code == 200
        assert resp_lista.json()["resumen"]["total"] == 2

        resp_pieza = cliente.post(
            "/api/frontend/catalogo/pieza",
            json={
                "id": piezas_por_nombre["BotonPrimario"]["id"],
                "html_snapshot": "<button class='btn'>Ok</button>",
                "variantes": [{"nombre": "primario"}],
                "dialogos": [{"titulo": "Confirmar"}],
            },
        )
        assert resp_pieza.status_code == 200
        pieza_guardada = resp_pieza.json()["pieza"]
        assert pieza_guardada["estado"] == "sincronizado"
        assert pieza_guardada["html_snapshot"] == "<button class='btn'>Ok</button>"
        assert pieza_guardada["variantes"] == [{"nombre": "primario"}]
        assert pieza_guardada["dialogos"] == [{"titulo": "Confirmar"}]

        # Modificar 1 archivo en disco y borrar el otro
        archivo_objeto.write_text(
            "export function BotonPrimario() { return <button>Modificado</button>; }\n",
            encoding="utf-8",
        )
        archivo_pantalla.unlink()

        resp_validar = cliente.post(
            "/api/frontend/catalogo/validar",
            json={"ruta_app": str(proyecto)},
        )
        assert resp_validar.status_code == 200
        datos_val = resp_validar.json()
        assert datos_val["ok"] is False
        assert datos_val["resumen"]["modificados"] == 1
        assert datos_val["resumen"]["origen_inexistente"] == 1

        estados_por_nombre = {p["nombre"]: p["estado"] for p in datos_val["piezas"]}
        assert estados_por_nombre["BotonPrimario"] == "modificado_en_codigo"
        assert estados_por_nombre["Inicio"] == "origen_inexistente"
        assert any(a["estado"] == "modificado_en_codigo" for a in datos_val["avisos"])
        assert any(e["estado"] == "origen_inexistente" for e in datos_val["errores"])


def test_contexto_app_referentes_y_diseno_optimo(tmp_path: Path, monkeypatch) -> None:
    """Valida contexto_app en referentes CRUD/migracion y la interpolacion /api/frontend/diseno-optimo."""
    db_temporal = tmp_path / "test_diseno_optimo.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "DATOS", tmp_path / "Datos")
    base_datos.inicializar_bd(db_temporal)

    repo_ref = tmp_path / "ref_saas"
    repo_ref.mkdir()
    (repo_ref / "estilos.css").write_text(
        ":root { --bg: #0A0F1E; --fg: #F8FAFC; --pri: #3B82F6; --acc: #EC4899; }\n"
        "body { font-family: 'Plus Jakarta Sans', sans-serif; display: grid; }\n"
        "code { font-family: 'JetBrains Mono', monospace; }\n",
        encoding="utf-8",
    )

    with ClienteEnProceso(enrutador) as cliente:
        r_bad = cliente.post(
            "/api/referentes",
            json={"nombre": "Mal", "origen": str(repo_ref), "tipo": "local", "contexto_app": "invalido"},
        )
        assert r_bad.status_code == 400

        r_ok = cliente.post(
            "/api/referentes",
            json={
                "nombre": "Ref SaaS",
                "origen": str(repo_ref),
                "tipo": "local",
                "contexto_app": "saas_dashboard",
            },
        )
        assert r_ok.status_code == 201
        ref_id = r_ok.json()["referente"]["id"]
        assert r_ok.json()["referente"]["contexto_app"] == "saas_dashboard"

        r_an = cliente.post(f"/api/referentes/{ref_id}/analizar")
        assert r_an.status_code == 200

        r_opt = cliente.post("/api/frontend/diseno-optimo", json={"contexto_app": "saas_dashboard"})
        assert r_opt.status_code == 200
        opt = r_opt.json()
        assert opt["contexto_app"] == "saas_dashboard"
        assert opt["referentes_usados"] == 1
        assert opt["fallback_general"] is False
        assert opt["paleta_optima"]["contraste_oscuro_wcag"] >= 4.5
        assert opt["paleta_optima"]["contraste_claro_wcag"] >= 4.5
        assert opt["layout_dominante"]["tipo"] == "grid"
        assert opt["layout_dominante"]["densidad"] == "alta"

        r_fallback = cliente.post("/api/frontend/diseno-optimo", json={"contexto_app": "fintech"})
        assert r_fallback.status_code == 200
        assert r_fallback.json()["fallback_general"] is True

        r_patch = cliente.patch(f"/api/referentes/{ref_id}", json={"contexto_app": "fintech"})
        assert r_patch.status_code == 200
        assert r_patch.json()["referente"]["contexto_app"] == "fintech"

        r_del = cliente.delete(f"/api/referentes/{ref_id}")
        assert r_del.status_code == 200
        assert r_del.json()["eliminado_id"] == ref_id
        assert cliente.delete(f"/api/referentes/{ref_id}").status_code == 404


def test_referente_auto_extraer_local_y_resiliencia_error(tmp_path: Path, monkeypatch) -> None:
    """POST /api/referentes con auto_extraer=True extrae en 1 paso y tolera fallos de red/Cloudflare."""
    from Modulos.Referentes import ingestor

    carpeta = tmp_path / "ref_auto"
    carpeta.mkdir()
    (carpeta / "index.html").write_text(
        "<!doctype html><html><body><header><h1>Auto</h1></header><main><button>Accion</button></main></body></html>",
        encoding="utf-8",
    )
    (carpeta / "styles.css").write_text(
        ":root { --bg: #0D043A; --pri: #206FE3; } body { font-family: 'Inter', sans-serif; display: grid; }",
        encoding="utf-8",
    )
    (carpeta / "app.js").write_text("console.log('auto');", encoding="utf-8")

    with ClienteEnProceso(enrutador) as cliente:
        r_ok = cliente.post(
            "/api/referentes",
            json={"nombre": "Ref Auto Local", "origen": str(carpeta), "tipo": "local", "auto_extraer": True},
        )
        assert r_ok.status_code == 201
        cuerpo = r_ok.json()
        assert cuerpo["referente"]["estado"] == "analizado"
        assert cuerpo["template_extraido"] is not None
        assert cuerpo["template_extraido"]["nombre"] == "Ref Auto Local"
        assert "Auto" in cuerpo["template_extraido"]["html"]
        assert cuerpo["aviso_extraccion"] is None

        templates = cliente.get("/api/templates-extraidos").json()["templates"]
        assert any(t["id"] == cuerpo["template_extraido"]["id"] for t in templates)

        def fallo_cloudflare(*_args, **_kwargs):
            raise RuntimeError("Sitio protegido por Cloudflare")

        monkeypatch.setattr(ingestor, "analizar_referente", fallo_cloudflare)
        monkeypatch.setattr(ingestor, "extraer_y_guardar_template", fallo_cloudflare)

        r_resiliente = cliente.post(
            "/api/referentes",
            json={"nombre": "Ref Bloqueado", "origen": "https://ejemplo-protegido.com", "tipo": "url"},
        )
        assert r_resiliente.status_code == 201
        cuerpo_err = r_resiliente.json()
        assert cuerpo_err["referente"]["nombre"] == "Ref Bloqueado"
        assert cuerpo_err["template_extraido"] is None
        assert cuerpo_err["aviso_extraccion"] is not None
        assert "Cloudflare" in cuerpo_err["aviso_extraccion"]


def test_analizar_aplicacion_frontend_django_react(tmp_path: Path) -> None:
    """POST /api/frontend/analizar-aplicacion diagnostica un mini proyecto Django/React."""
    app_dir = tmp_path / "mini_django_react"
    front_src = app_dir / "frontend" / "src"
    front_src.mkdir(parents=True)
    (app_dir / "manage.py").write_text("print('django')", encoding="utf-8")
    (app_dir / "requirements.txt").write_text("django>=5.0\n", encoding="utf-8")
    (app_dir / "frontend" / "package.json").write_text(
        '{"name": "mini-ui", "dependencies": {"react": "^19.0.0", "vite": "^6.0.0"}}',
        encoding="utf-8",
    )
    (front_src / "styles.css").write_text(
        ".clase-sin-uso { color: #ff0000; }\n.activa { display: flex; }\n",
        encoding="utf-8",
    )
    (front_src / "App.tsx").write_text(
        "export function App() { return <div className='activa'><button>Enviar</button><input /></div>; }\n",
        encoding="utf-8",
    )

    with ClienteEnProceso(enrutador) as cliente:
        resp = cliente.post(
            "/api/frontend/analizar-aplicacion",
            json={"ruta_app": str(app_dir)},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["ok"] is True
        assert data["nombre_app"] == "mini_django_react"
        assert data["tipo_proyecto"] == "fullstack_local"
        assert data["contexto_app"] == "saas_dashboard"
        assert isinstance(data["que_debes_hacer"], list) and len(data["que_debes_hacer"]) >= 1
        assert all({"prioridad", "titulo", "detalle"} <= set(a.keys()) for a in data["que_debes_hacer"])
        comp = data["componentes_recomendados"]
        assert comp["total_crudas"] >= 2
        assert comp["etiquetas_crudas"]["button"] >= 1
        assert comp["etiquetas_crudas"]["input"] >= 1
        assert isinstance(comp["sugerencias"], list) and len(comp["sugerencias"]) >= 1
        assert data["diseno_recomendado"]["paleta_optima"]["contraste_oscuro_wcag"] >= 4.5
        assert "mini_django_react" in data["texto_para_ia"]


