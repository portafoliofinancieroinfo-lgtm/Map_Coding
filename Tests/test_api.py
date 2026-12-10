"""Pruebas de endpoints base de Api/servidor.py usando ClienteEnProceso sobre Enrutador."""

import json
from pathlib import Path
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

from Api.enrutador import Enrutador, Peticion
from Api.servidor import enrutador
from Backend import base_datos, rutas
from Modulos.Mcp import servidor_mcp


class _RespuestaEnProceso:
    """Adaptador de Respuesta con interfaz compatible con TestClient."""

    def __init__(self, status_code: int, cuerpo: Any, headers: dict[str, str]) -> None:
        self.status_code = status_code
        self._cuerpo = cuerpo
        self.headers = headers
        if isinstance(cuerpo, bytes):
            self.content = cuerpo
            self.text = cuerpo.decode("utf-8", errors="replace")
        elif isinstance(cuerpo, str):
            self.text = cuerpo
            self.content = cuerpo.encode("utf-8")
        elif cuerpo is None:
            self.content = b""
            self.text = ""
        else:
            self.text = json.dumps(cuerpo, ensure_ascii=False)
            self.content = self.text.encode("utf-8")

    def json(self) -> Any:
        """Devuelve el cuerpo decodificado como JSON."""
        if isinstance(self._cuerpo, (bytes, str)):
            return json.loads(self.text)
        return self._cuerpo


class ClienteEnProceso:
    """Cliente HTTP en memoria que despacha peticiones directamente al Enrutador."""

    def __init__(self, router: Enrutador) -> None:
        self._enrutador = router

    def __enter__(self) -> "ClienteEnProceso":
        base_datos.inicializar_bd()
        return self

    def __exit__(self, _exc_type, _exc, _tb) -> None:
        return None

    def request(
        self,
        metodo: str,
        ruta: str,
        *,
        params: dict[str, Any] | None = None,
        json: Any = None,
        headers: dict[str, str] | None = None,
    ) -> _RespuestaEnProceso:
        """Construye una Peticion y la despacha en el enrutador."""
        partes = urllib.parse.urlsplit(ruta)
        query = urllib.parse.parse_qs(partes.query, keep_blank_values=True)
        if params:
            for clave, valor in params.items():
                if isinstance(valor, (list, tuple)):
                    query[str(clave)] = [str(item) for item in valor]
                elif valor is not None:
                    query[str(clave)] = [str(valor)]

        cabeceras = dict(headers or {})
        cuerpo_bytes = b""
        if json is not None:
            cuerpo_bytes = globals()["json"].dumps(json, ensure_ascii=False).encode("utf-8")
            if not any(k.lower() == "content-type" for k in cabeceras):
                cabeceras["Content-Type"] = "application/json"

        peticion = Peticion(
            metodo=metodo,
            ruta=partes.path,
            query=query,
            cabeceras=cabeceras,
            cuerpo_bytes=cuerpo_bytes,
        )
        respuesta = self._enrutador.despachar(peticion)
        cabeceras_resp = {k.lower(): v for k, v in respuesta.cabeceras.items()}
        cabeceras_resp.setdefault("content-type", respuesta.tipo_contenido)
        return _RespuestaEnProceso(respuesta.estado, respuesta.cuerpo, cabeceras_resp)

    def get(self, ruta: str, **kwargs: Any) -> _RespuestaEnProceso:
        """Envia una peticion GET."""
        return self.request("GET", ruta, **kwargs)

    def post(self, ruta: str, **kwargs: Any) -> _RespuestaEnProceso:
        """Envia una peticion POST."""
        return self.request("POST", ruta, **kwargs)

    def put(self, ruta: str, **kwargs: Any) -> _RespuestaEnProceso:
        """Envia una peticion PUT."""
        return self.request("PUT", ruta, **kwargs)

    def patch(self, ruta: str, **kwargs: Any) -> _RespuestaEnProceso:
        """Envia una peticion PATCH."""
        return self.request("PATCH", ruta, **kwargs)

    def delete(self, ruta: str, **kwargs: Any) -> _RespuestaEnProceso:
        """Envia una peticion DELETE."""
        return self.request("DELETE", ruta, **kwargs)

def test_endpoints_base(tmp_path: Path, monkeypatch) -> None:
    """Valida /api/salud, /api/referentes, /api/documentacion/archivos y /api/codigo/*."""
    db_temporal = tmp_path / "test_map_coding.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    with ClienteEnProceso(enrutador) as cliente:
        resp_salud = cliente.get("/api/salud")
        assert resp_salud.status_code == 200
        assert resp_salud.json()["estado"] == "ok"
        assert resp_salud.json()["servicio"] == "Map_Coding"

        resp_doc = cliente.get("/api/documentacion/archivos")
        assert resp_doc.status_code == 200
        assert any(a["nombre"] == "1_PROGRAMA.md" for a in resp_doc.json()["archivos"])

        carpeta_tokens = tmp_path / "referente_tokens"
        carpeta_tokens.mkdir()
        (carpeta_tokens / "tokens.css").write_text(
            ":root { --fondo: #0D043A; --acento: #206FE3; }", encoding="utf-8"
        )
        resp_ref_post = cliente.post(
            "/api/referentes",
            json={"nombre": "Tokens M13", "origen": str(carpeta_tokens), "tipo": "local"},
        )
        assert resp_ref_post.status_code == 201
        ref_id = resp_ref_post.json()["referente"]["id"]

        resp_ref_scan = cliente.post(f"/api/referentes/{ref_id}/analizar")
        assert resp_ref_scan.status_code == 200
        assert resp_ref_scan.json()["estado"] == "analizado"
        assert "#0D043A" in resp_ref_scan.json()["resumen"]["colores"]

        resp_ref_get = cliente.get("/api/referentes")
        assert resp_ref_get.status_code == 200
        assert len(resp_ref_get.json()["referentes"]) == 1

        resp_arq = cliente.get("/api/codigo/arquetipos")
        assert resp_arq.status_code == 200
        assert len(resp_arq.json()["arquetipos"]) >= 3

        resp_gen = cliente.post(
            "/api/codigo/generar",
            json={
                "nombre": "DemoCoding",
                "ruta_destino": str(tmp_path),
                "arquetipo": "api-fastapi-modular",
                "descripcion": "API demo",
            },
        )
        assert resp_gen.status_code == 200
        assert resp_gen.json()["ok"] is True

        resp_auto = cliente.post("/api/codigo/auto-analizar", json={"ruta_app": str(tmp_path / "DemoCoding")})
        assert resp_auto.status_code == 200
        assert resp_auto.json()["ok"] is True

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

def test_auditoria_ejecutar_y_mcp(monkeypatch) -> None:
    """Valida /api/auditoria/ejecutar con subprocess mockeado y las herramientas MCP nuevas."""
    from Modulos.Auditoria import auditor

    monkeypatch.delenv("MAP_STUDIO_AUDITORIA_ANIDADA", raising=False)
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

def test_codigo_mapa_proyecto(tmp_path: Path, monkeypatch) -> None:
    """Valida POST /api/codigo/mapa: indexacion Front/Back/SQL, conexiones, filtro, cache y MCP."""
    from Modulos.Mcp import servidor_mcp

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

def test_inspector_vivo_sesion_proxy_y_cambios(tmp_path: Path, monkeypatch) -> None:
    """Valida seguridad URL local, proxy HTML con inyeccion JS y generacion CAMBIOS MAPA."""
    db_temporal = tmp_path / "test_inspector_vivo.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    cabeceras_recibidas: list[dict[str, str]] = []

    class _RespuestaFalsa:
        def __init__(self, status: int, content_type: str, body: bytes) -> None:
            self.status = status
            self.headers = {"Content-Type": content_type}
            self._body = body

        def read(self) -> bytes:
            return self._body

        def __enter__(self):
            return self

        def __exit__(self, _exc_type, _exc, _tb):
            return False

    class _OpenerFalso:
        def open(self, req: urllib.request.Request, timeout: int = 15):
            assert timeout > 0
            cabeceras_recibidas.append(dict(req.header_items()))
            if req.full_url.endswith("/src/main.tsx"):
                return _RespuestaFalsa(
                    200,
                    "application/javascript; charset=utf-8",
                    b"console.log('app local');",
                )
            html = (
                "<!doctype html><html><head><title>App Local</title></head>"
                '<body><div id="root">Hola</div>'
                '<script type="module" src="/src/main.tsx"></script></body></html>'
            ).encode("utf-8")
            return _RespuestaFalsa(200, "text/html; charset=utf-8", html)

    monkeypatch.setattr(urllib.request, "build_opener", lambda *_args: _OpenerFalso())

    with ClienteEnProceso(enrutador) as cliente:
        # 1) Rechazo de URLs no locales con HTTP 400
        for url_invalida in (
            "https://evil.com",
            "http://192.168.1.1:3000",
            "ftp://localhost:3000",
            "http://user:pass@localhost:3000",
        ):
            resp_bad = cliente.post("/api/inspector-vivo/sesion", json={"url_app": url_invalida})
            assert resp_bad.status_code == 400

            resp_proxy_bad = cliente.get(
                "/api/inspector-vivo/proxy/",
                params={"target": url_invalida},
            )
            assert resp_proxy_bad.status_code == 400

        # 2) Inicio de sesion valido
        resp_sesion = cliente.post(
            "/api/inspector-vivo/sesion",
            json={"url_app": "http://localhost:5173/"},
        )
        assert resp_sesion.status_code == 200
        datos_sesion = resp_sesion.json()
        assert datos_sesion["ok"] is True
        assert datos_sesion["url_app"] == "http://localhost:5173"
        assert datos_sesion["puerto"] == 5173
        assert datos_sesion["url_proxy"] == "/api/inspector-vivo/proxy/5173/"

        # 3) Proxy HTML por puerto inyecta script inspector, base y reescribe /src/main.tsx
        resp_html = cliente.get(
            datos_sesion["url_proxy"],
            headers={"Authorization": "Bearer secreto", "Cookie": "session=abc"},
        )
        assert resp_html.status_code == 200
        assert "text/html" in resp_html.headers["content-type"]
        cuerpo_html = resp_html.text
        assert "mapstudio:modo" in cuerpo_html
        assert "mapstudio:elemento" in cuerpo_html
        assert "mapstudio:preview" in cuerpo_html
        assert "__reactFiber$" in cuerpo_html
        assert '<base href="/api/inspector-vivo/proxy/5173/">' in cuerpo_html
        assert 'src="/api/inspector-vivo/proxy/5173/src/main.tsx"' in cuerpo_html

        # Verificar que no se reenviaron cabeceras sensibles
        assert cabeceras_recibidas
        claves_enviadas = {k.lower() for k in cabeceras_recibidas[-1]}
        assert "authorization" not in claves_enviadas
        assert "cookie" not in claves_enviadas

        # 4) Proxy de asset JS relativo al puerto y proxy via ?target=
        resp_js = cliente.get("/api/inspector-vivo/proxy/5173/src/main.tsx")
        assert resp_js.status_code == 200
        assert "console.log('app local');" in resp_js.text

        resp_target = cliente.get(
            "/api/inspector-vivo/proxy/",
            params={"target": "http://127.0.0.1:5173"},
        )
        assert resp_target.status_code == 200
        assert "mapstudio:elemento" in resp_target.text

        # 5) Generacion de bloque CAMBIOS MAPA
        resp_cambios = cliente.post(
            "/api/inspector-vivo/cambios",
            json={
                "url_app": "http://localhost:5173",
                "marcadores": [
                    {
                        "numero": 1,
                        "selector": "#hero-cta",
                        "texto": "Empezar",
                        "origen": {
                            "componente": "BotonHero",
                            "archivo": "src/Componentes/Hero.tsx",
                            "linea": 42,
                        },
                        "estilos_antes": {"color": "rgb(255, 255, 255)", "fontSize": "14px"},
                        "estilos_despues": {"color": "#0ea5e9", "fontSize": "16px"},
                        "nota": "Aumentar contraste y tamano de fuente",
                    }
                ],
            },
        )
        assert resp_cambios.status_code == 200
        datos_cambios = resp_cambios.json()
        assert datos_cambios["ok"] is True
        assert datos_cambios["total"] == 1
        bloque = datos_cambios["cambios_mapa"]
        assert "CAMBIOS MAPA" in bloque
        assert "URL: http://localhost:5173" in bloque
        assert "#1" in bloque
        assert "#hero-cta" in bloque
        assert "BotonHero (src/Componentes/Hero.tsx:42)" in bloque
        assert "PIDE: Aumentar contraste y tamano de fuente" in bloque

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




