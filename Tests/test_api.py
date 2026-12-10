"""Pruebas de endpoints base de Api/servidor.py usando FastAPI TestClient."""

import json
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

from fastapi.testclient import TestClient

from Api.servidor import app
from Backend import base_datos, rutas
from Modulos.Mcp import servidor_mcp
from Modulos.Multimedia import procesador
from Modulos.Redaccion import cliente_ollama
from Modulos.Render import exportador


def test_endpoints_base(tmp_path: Path, monkeypatch) -> None:
    """Valida /api/salud, /api/plantillas, /api/referentes y /api/flujos/tareas."""
    db_temporal = tmp_path / "test_map_studio.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    with TestClient(app) as cliente:
        resp_salud = cliente.get("/api/salud")
        assert resp_salud.status_code == 200
        assert resp_salud.json()["estado"] == "ok"

        resp_plantillas = cliente.get("/api/plantillas")
        assert resp_plantillas.status_code == 200
        codigos = {p["codigo"] for p in resp_plantillas.json()["plantillas"]}
        assert {"fusion_m13", "editorial_questrade", "bento_zero", "kit_redes_101"} <= codigos

        resp_ref_post = cliente.post(
            "/api/referentes",
            json={"nombre": "Tokens M13", "origen": str(rutas.PLANTILLAS), "tipo": "local"},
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

        resp_tarea_post = cliente.post(
            "/api/flujos/tareas",
            json={"titulo": "Guion lanzamiento M13", "estado": "idea"},
        )
        assert resp_tarea_post.status_code == 201
        tarea_id = resp_tarea_post.json()["tarea"]["id"]

        resp_tarea_patch = cliente.patch(
            f"/api/flujos/tareas/{tarea_id}",
            json={"estado": "guion_ia", "notificar_n8n": False},
        )
        assert resp_tarea_patch.status_code == 200
        assert resp_tarea_patch.json()["tarea"]["estado"] == "guion_ia"

        resp_tareas_get = cliente.get("/api/flujos/tareas")
        assert resp_tareas_get.status_code == 200
        assert len(resp_tareas_get.json()["tareas"]) == 1


def test_render_compilar_y_exportar(tmp_path: Path, monkeypatch) -> None:
    """Valida compilar_html_pieza, POST /api/render/exportar y GET /api/render/exportaciones."""
    db_temporal = tmp_path / "test_render.db"
    exportaciones_tmp = tmp_path / "Exportaciones"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "EXPORTACIONES", exportaciones_tmp)
    base_datos.inicializar_bd(db_temporal)

    html_compilado = exportador.compilar_html_pieza(
        {
            "plantilla_codigo": "fusion_m13",
            "formato": "4:5",
            "titular": "IA <script>alert(1)</script> Aplicada",
            "subtitulo": "Sistema visual modular",
            "cta": "Explorar ahora",
            "etiqueta": "M13 // ZERO",
            "variante": "B",
            "tema": "claro",
        },
        ":root { --m13-azul-primario: #206FE3; }",
    )
    assert "<script>alert(1)</script>" not in html_compilado
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_compilado
    assert "--m13-azul-primario: #206FE3;" in html_compilado
    assert 'data-formato="4:5"' in html_compilado
    assert 'data-tema="claro"' in html_compilado
    assert 'data-variante="B"' in html_compilado

    with TestClient(app) as cliente:
        resp_png = cliente.post(
            "/api/render/exportar",
            json={
                "plantilla_codigo": "fusion_m13",
                "formato": "4:5",
                "titular": "Map Studio Render",
                "subtitulo": "Prueba real Playwright",
                "cta": "Ver pieza",
                "etiqueta": "FASE 1",
                "variante": "A",
                "tema": "oscuro",
                "tipo_imagen": "png",
                "nombre_archivo": "pieza_prueba",
            },
        )
        assert resp_png.status_code == 200
        datos_png = resp_png.json()
        assert datos_png["renderizado"] is True
        assert datos_png["estado"] == "completado"
        assert datos_png["formato"] == "4:5"
        assert datos_png["dimensiones"] == {"ancho": 1080, "alto": 1350}
        assert datos_png["archivo"] == "pieza_prueba.png"
        assert (exportaciones_tmp / "pieza_prueba.png").is_file()

        resp_webp = cliente.post(
            "/api/render/exportar",
            json={
                "plantilla_codigo": "bento_zero",
                "formato": "16:9",
                "titular": "Exportacion WebP",
                "tipo_imagen": "webp",
                "nombre_archivo": "pieza_webp",
            },
        )
        assert resp_webp.status_code == 200
        assert resp_webp.json()["archivo"] == "pieza_webp.webp"
        assert (exportaciones_tmp / "pieza_webp.webp").is_file()

        resp_lista = cliente.get("/api/render/exportaciones")
        assert resp_lista.status_code == 200
        nombres = [item["nombre"] for item in resp_lista.json()["exportaciones"]]
        assert "pieza_prueba.png" in nombres
        assert "pieza_webp.webp" in nombres

        resp_descarga = cliente.get(datos_png["url_descarga"])
        assert resp_descarga.status_code == 200
        assert resp_descarga.headers["content-type"] == "image/png"
        assert resp_descarga.content[:8] == b"\x89PNG\r\n\x1a\n"

        resp_traversal = cliente.get("/api/render/exportaciones/..%2F..%2FBackend%2Frutas.py")
        assert resp_traversal.status_code in (400, 404)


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


def test_redaccion_ollama_y_validacion_marca(tmp_path: Path, monkeypatch) -> None:
    """Valida /api/redaccion/estado, /api/redaccion/validar-marca y /api/redaccion/generar-copy."""
    db_temporal = tmp_path / "test_redaccion.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    def _mock_urlopen_ok(req, timeout=2.0):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        if url.endswith("/api/tags"):
            return _RespuestaHttpMock({"models": [{"name": "qwen2.5:7b"}, {"name": "llama3:8b"}]})
        if url.endswith("/api/generate"):
            return _RespuestaHttpMock(
                {
                    "model": "qwen2.5:7b",
                    "done": True,
                    "response": json.dumps(
                        {
                            "titular": "Automatiza tu estudio creativo",
                            "subtitulo": "Flujo local sin friccion",
                            "cta": "Probar ahora",
                            "etiqueta": "MAP STUDIO",
                            "hashtags": ["#diseno", "#ia", "#local"],
                        }
                    ),
                }
            )
        raise AssertionError(f"URL inesperada en mock: {url}")

    monkeypatch.setattr(urllib.request, "urlopen", _mock_urlopen_ok)

    with TestClient(app) as cliente:
        resp_estado = cliente.get("/api/redaccion/estado")
        assert resp_estado.status_code == 200
        estado_json = resp_estado.json()
        assert estado_json["disponible"] is True
        assert "qwen2.5:7b" in estado_json["modelos_instalados"]

        resp_copy = cliente.post(
            "/api/redaccion/generar-copy",
            json={"tema": "Lanzamiento Fase 2", "formato": "4:5", "tono": "directo"},
        )
        assert resp_copy.status_code == 200
        copy_json = resp_copy.json()
        assert copy_json["titular"] == "Automatiza tu estudio creativo"
        assert copy_json["hashtags"] == ["#diseno", "#ia", "#local"]

        resp_val_ok = cliente.post(
            "/api/redaccion/validar-marca",
            json={
                "titular": copy_json["titular"],
                "subtitulo": copy_json["subtitulo"],
                "cta": copy_json["cta"],
                "hashtags": copy_json["hashtags"],
                "max_hashtags": 5,
            },
        )
        assert resp_val_ok.status_code == 200
        assert resp_val_ok.json() == {"valido": True, "alertas": []}

        resp_val_err = cliente.post(
            "/api/redaccion/validar-marca",
            json={
                "titular": "A" * 95 + " \U0001f680",
                "subtitulo": "",
                "cta": "Ver mas",
                "hashtags": ["#1", "#2", "#3", "#4", "#5", "#6"],
                "max_hashtags": 5,
            },
        )
        assert resp_val_err.status_code == 200
        datos_err = resp_val_err.json()
        assert datos_err["valido"] is False
        assert len(datos_err["alertas"]) >= 4

    def _mock_urlopen_offline(req, timeout=2.0):
        raise urllib.error.URLError("Connection refused")

    monkeypatch.setattr(urllib.request, "urlopen", _mock_urlopen_offline)

    with TestClient(app) as cliente:
        resp_estado_off = cliente.get("/api/redaccion/estado")
        assert resp_estado_off.status_code == 200
        assert resp_estado_off.json()["disponible"] is False

        resp_copy_off = cliente.post(
            "/api/redaccion/generar-copy",
            json={"tema": "Prueba offline"},
        )
        assert resp_copy_off.status_code == 503


def test_referente_mini_repo_y_generar_plantilla(tmp_path: Path, monkeypatch) -> None:
    """Escanea un mini repo HTML/CSS/TSX en tmp_path, guarda tendencias y genera plantilla."""
    db_temporal = tmp_path / "test_referentes.db"
    plantillas_tmp = tmp_path / "Plantillas"
    repo_tmp = tmp_path / "mini_repo"
    repo_tmp.mkdir(parents=True, exist_ok=True)
    (repo_tmp / "estilos.css").write_text(
        ":root { --color-fondo: #112233; --acento-vivo: #FF5500; }\n"
        ".hero-bento { display: grid; font-family: 'Space Grotesk', sans-serif; color: #FAFAFA; }\n",
        encoding="utf-8",
    )
    (repo_tmp / "index.html").write_text(
        "<section class='hero flex'><h1>Hola</h1></section>",
        encoding="utf-8",
    )

    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "PLANTILLAS", plantillas_tmp)
    base_datos.inicializar_bd(db_temporal)

    def _mock_urlopen_offline(req, timeout=2.0):
        raise urllib.error.URLError("Connection refused")

    monkeypatch.setattr(urllib.request, "urlopen", _mock_urlopen_offline)

    with TestClient(app) as cliente:
        resp_reg = cliente.post(
            "/api/referentes",
            json={"nombre": "Mini Repo Bento", "origen": str(repo_tmp), "tipo": "local"},
        )
        assert resp_reg.status_code == 201
        ref_id = resp_reg.json()["referente"]["id"]

        resp_scan = cliente.post(f"/api/referentes/{ref_id}/analizar")
        assert resp_scan.status_code == 200
        resumen = resp_scan.json()["resumen"]
        assert "#112233" in resumen["colores"]
        assert "#FF5500" in resumen["colores"]
        assert "--color-fondo" in resumen["variables_css"]
        assert any("Space Grotesk" in f for f in resumen["fuentes"])
        assert {"bento", "flex", "grid", "hero"} <= set(resumen["patrones"])

        with base_datos.obtener_conexion(db_temporal) as conn:
            filas = conn.execute(
                "SELECT * FROM tendencias_extraidas WHERE referente_id = ?",
                (ref_id,),
            ).fetchall()
            assert len(filas) == 1

        resp_tpl = cliente.post(f"/api/referentes/{ref_id}/generar-plantilla")
        assert resp_tpl.status_code == 200
        datos_tpl = resp_tpl.json()
        assert datos_tpl["referente_id"] == ref_id
        assert datos_tpl["origen_ia"] is False
        archivo_tpl = Path(datos_tpl["plantilla"]["ruta"])
        assert archivo_tpl.is_file()
        assert archivo_tpl.parent == plantillas_tmp.resolve()


def test_flujos_eliminar_repurposing_e_iterar_pieza(tmp_path: Path, monkeypatch) -> None:
    """Valida DELETE /api/flujos/tareas/{id}, POST /api/flujos/repurposing y POST /api/redaccion/iterar-pieza."""
    db_temporal = tmp_path / "test_fase3.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    prompts_recibidos: list[str] = []

    def _mock_urlopen_iteracion(req, timeout=60.0):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        assert url.endswith("/api/generate")
        carga = json.loads(req.data.decode("utf-8"))
        prompts_recibidos.append(carga["prompt"])
        if len(prompts_recibidos) == 1:
            respuesta_copy = {
                "titular": "Lanzamiento con emoji \U0001f680",
                "subtitulo": "Primer intento invalido",
                "cta": "Probar",
                "etiqueta": "FASE 3",
                "hashtags": ["#uno", "#dos"],
            }
        else:
            respuesta_copy = {
                "titular": "Lanzamiento limpio sin emojis",
                "subtitulo": "Segundo intento valido",
                "cta": "Probar ahora",
                "etiqueta": "FASE 3",
                "hashtags": ["#diseno", "#ia"],
            }
        return _RespuestaHttpMock(
            {
                "model": "qwen2.5:7b",
                "done": True,
                "response": json.dumps(respuesta_copy),
            }
        )

    monkeypatch.setattr(urllib.request, "urlopen", _mock_urlopen_iteracion)

    with TestClient(app) as cliente:
        resp_crear = cliente.post(
            "/api/flujos/tareas",
            json={"titulo": "Tarea temporal", "estado": "idea"},
        )
        assert resp_crear.status_code == 201
        tarea_id = resp_crear.json()["tarea"]["id"]

        resp_del = cliente.delete(f"/api/flujos/tareas/{tarea_id}")
        assert resp_del.status_code == 200
        assert resp_del.json() == {"eliminada": True, "id": tarea_id}

        resp_del_404 = cliente.delete(f"/api/flujos/tareas/{tarea_id}")
        assert resp_del_404.status_code == 404

        resp_rep = cliente.post(
            "/api/flujos/repurposing",
            json={"tema": "Campana Fase 3"},
        )
        assert resp_rep.status_code == 201
        tareas_creadas = resp_rep.json()["tareas_creadas"]
        assert len(tareas_creadas) == 3
        titulos = [t["titulo"] for t in tareas_creadas]
        assert any("4:5 Instagram" in t for t in titulos)
        assert any("9:16 TikTok/Reels" in t for t in titulos)
        assert any("16:9 YouTube" in t for t in titulos)

        resp_lista = cliente.get("/api/flujos/tareas")
        assert resp_lista.status_code == 200
        assert len(resp_lista.json()["tareas"]) == 3

        resp_iter = cliente.post(
            "/api/redaccion/iterar-pieza",
            json={
                "tema": "Campana Fase 3",
                "formato": "4:5",
                "tono": "directo",
                "max_intentos": 3,
            },
        )
        assert resp_iter.status_code == 200
        datos_iter = resp_iter.json()
        assert datos_iter["intentos"] == 2
        assert datos_iter["validacion"] == {"valido": True, "alertas": []}
        assert datos_iter["pieza"]["titular"] == "Lanzamiento limpio sin emojis"
        assert len(prompts_recibidos) == 2
        assert "emojis" in prompts_recibidos[1].lower()

    def _mock_urlopen_offline(req, timeout=60.0):
        raise urllib.error.URLError("Connection refused")

    monkeypatch.setattr(urllib.request, "urlopen", _mock_urlopen_offline)

    with TestClient(app) as cliente:
        resp_iter_off = cliente.post(
            "/api/redaccion/iterar-pieza",
            json={"tema": "Prueba offline", "formato": "4:5", "tono": "directo"},
        )
        assert resp_iter_off.status_code == 503


def test_fase4_multimedia_estado_ass_y_procesar(tmp_path: Path, monkeypatch) -> None:
    """Valida /api/multimedia/estado, generar_subtitulos_ass y /api/multimedia/procesar."""
    db_temporal = tmp_path / "test_fase4.db"
    exportaciones_tmp = tmp_path / "Exportaciones"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "EXPORTACIONES", exportaciones_tmp)
    base_datos.inicializar_bd(db_temporal)

    ruta_ass = tmp_path / "subtitulos" / "prueba.ass"
    resultado_ass = procesador.generar_subtitulos_ass(
        segmentos=[
            {"inicio": 0.0, "fin": 1.5, "texto": "Hola Map Studio"},
            {"inicio": 1.5, "fin": 3.25, "texto": "Subtitulo M13", "acento": True},
        ],
        ruta_ass=ruta_ass,
    )
    assert resultado_ass == ruta_ass
    assert ruta_ass.is_file()
    contenido_ass = ruta_ass.read_text(encoding="utf-8")
    assert "[Script Info]" in contenido_ass
    assert "Style: M13_Base" in contenido_ass
    assert "Style: M13_Acento" in contenido_ass
    assert "&H00FFFFFF" in contenido_ass
    assert "&H00EDF9AF" in contenido_ass
    assert "Dialogue: 0,0:00:00.00,0:00:01.50,M13_Base,,0,0,0,,Hola Map Studio" in contenido_ass
    assert "Dialogue: 0,0:00:01.50,0:00:03.25,M13_Acento,,0,0,0,,Subtitulo M13" in contenido_ass

    video_dummy = tmp_path / "clip_origen.mp4"
    video_dummy.write_bytes(b"fake-mp4")
    monkeypatch.setattr(procesador, "verificar_ffmpeg", lambda: False)

    with TestClient(app) as cliente:
        resp_estado = cliente.get("/api/multimedia/estado")
        assert resp_estado.status_code == 200
        datos_estado = resp_estado.json()
        assert "ffmpeg_disponible" in datos_estado
        assert "faster_whisper_disponible" in datos_estado
        assert "motor_gpu_activo" in datos_estado

        resp_proc = cliente.post(
            "/api/multimedia/procesar",
            json={"ruta_video": str(video_dummy), "quemar_subtitulos": True},
        )
        assert resp_proc.status_code == 200
        datos_proc = resp_proc.json()
        assert datos_proc["ok"] is False
        assert datos_proc["estado"] == "ffmpeg_no_instalado"
        assert "1080:1920" in datos_proc["comando_texto"]
        assert ".ass" in datos_proc["comando_texto"]

        resp_no_existe = cliente.post(
            "/api/multimedia/procesar",
            json={"ruta_video": str(tmp_path / "no_existe.mp4"), "quemar_subtitulos": False},
        )
        assert resp_no_existe.status_code == 404


def test_fase5_mcp_exportar_web_y_auto_iterar(tmp_path: Path, monkeypatch) -> None:
    """Valida /api/mcp/herramientas, MCP stdio, /api/diseno/exportar-web y /api/estudio/auto-iterar."""
    db_temporal = tmp_path / "test_fase5.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    def _mock_urlopen_auto(req, timeout=60.0):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        assert url.endswith("/api/generate")
        return _RespuestaHttpMock(
            {
                "model": "qwen2.5:7b",
                "done": True,
                "response": json.dumps(
                    {
                        "diagnostico": "Las plantillas actuales pueden reforzar el contraste M13.",
                        "recomendaciones": ["Usar titulares de maximo 6 palabras."],
                        "variantes_ab": [
                            {
                                "plantilla_codigo": "fusion_m13",
                                "variante_a": "Disena sin friccion",
                                "variante_b": "Produce piezas en minutos",
                                "hipotesis": "Mayor claridad en variante B.",
                            }
                        ],
                    }
                ),
            }
        )

    monkeypatch.setattr(urllib.request, "urlopen", _mock_urlopen_auto)

    with TestClient(app) as cliente:
        resp_mcp = cliente.get("/api/mcp/herramientas")
        assert resp_mcp.status_code == 200
        nombres_mcp = {h["nombre"] for h in resp_mcp.json()["herramientas"]}
        assert {
            "listar_plantillas",
            "exportar_pieza",
            "generar_copy_marca",
            "analizar_referente",
            "planificar_repurposing",
            "estado_multimedia",
        } <= nombres_mcp

        rpc_init = servidor_mcp.manejar_mensaje_mcp({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        assert rpc_init["result"]["serverInfo"]["name"] == "map_studio_mcp"

        rpc_list = servidor_mcp.manejar_mensaje_mcp({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert len(rpc_list["result"]["tools"]) == 16

        rpc_call = servidor_mcp.manejar_mensaje_mcp(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "listar_plantillas", "arguments": {}},
            }
        )
        assert rpc_call["result"]["isError"] is False
        carga_call = json.loads(rpc_call["result"]["content"][0]["text"])
        assert carga_call["ok"] is True
        assert len(carga_call["plantillas"]) >= 4

        carpeta_web = tmp_path / "web_destino"
        carpeta_web.mkdir(parents=True, exist_ok=True)
        resp_web = cliente.post(
            "/api/diseno/exportar-web",
            json={"ruta_destino": str(carpeta_web)},
        )
        assert resp_web.status_code == 200
        datos_web = resp_web.json()
        assert datos_web["ok"] is True
        carpeta_tokens = carpeta_web / "Map_Studio_Tokens"
        assert (carpeta_tokens / "tokens_m13.css").is_file()
        assert (carpeta_tokens / "tokens_estudio.json").is_file()
        tokens_json = json.loads((carpeta_tokens / "tokens_estudio.json").read_text(encoding="utf-8"))
        assert tokens_json["paleta_m13"]["fondo_abismo"] == "#0D043A"

        resp_web_404 = cliente.post(
            "/api/diseno/exportar-web",
            json={"ruta_destino": str(tmp_path / "inexistente")},
        )
        assert resp_web_404.status_code == 404

        resp_auto = cliente.post("/api/estudio/auto-iterar")
        assert resp_auto.status_code == 200
        datos_auto = resp_auto.json()
        assert datos_auto["ok"] is True
        assert datos_auto["origen_ia"] is True
        assert len(datos_auto["variantes_ab"]) == 1

    def _mock_urlopen_offline(req, timeout=60.0):
        raise urllib.error.URLError("Connection refused")

    monkeypatch.setattr(urllib.request, "urlopen", _mock_urlopen_offline)

    fallback = cliente_ollama.ciclo_auto_mejora_estudio(
        plantillas=[{"codigo": "fusion_m13", "nombre": "Fusion M13"}],
        referentes=[],
    )
    assert fallback["ok"] is False
    assert fallback["estado"] == "ollama_offline"
    assert len(fallback["variantes_ab"]) >= 1

    with TestClient(app) as cliente:
        resp_auto_off = cliente.post("/api/estudio/auto-iterar")
        assert resp_auto_off.status_code == 503


def test_publicacion_multicanal(tmp_path: Path, monkeypatch) -> None:
    """Valida GET /api/publicacion/estado (sin filtrar secretos) y POST /api/publicacion/enviar."""
    db_temporal = tmp_path / "test_publicacion.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "RAIZ", tmp_path)
    base_datos.inicializar_bd(db_temporal)

    secreto_meta = "TOKEN_SECRETO_META_NO_FILTRAR"
    secreto_yt = "TOKEN_SECRETO_YT_NO_FILTRAR"
    monkeypatch.setenv("META_ACCESS_TOKEN", secreto_meta)
    monkeypatch.setenv("WA_PHONE_NUMBER_ID", "1234567890")
    monkeypatch.setenv("YOUTUBE_ACCESS_TOKEN", secreto_yt)
    monkeypatch.delenv("META_PAGE_ID", raising=False)
    monkeypatch.delenv("META_IG_USER_ID", raising=False)
    monkeypatch.delenv("TIKTOK_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("N8N_WEBHOOK_URL", raising=False)

    with TestClient(app) as cliente:
        resp_estado = cliente.get("/api/publicacion/estado")
        assert resp_estado.status_code == 200
        estado = resp_estado.json()
        assert set(estado.keys()) == {
            "facebook",
            "instagram",
            "whatsapp",
            "youtube",
            "tiktok",
            "n8n",
        }
        assert estado["whatsapp"]["configurado"] is True
        assert estado["youtube"]["configurado"] is True
        assert estado["instagram"]["configurado"] is False
        assert estado["n8n"]["configurado"] is False
        texto_estado = json.dumps(estado)
        assert secreto_meta not in texto_estado
        assert secreto_yt not in texto_estado

        resp_wa = cliente.post(
            "/api/publicacion/enviar",
            json={
                "canal": "whatsapp",
                "titulo": "Lanzamiento",
                "copy": "Pieza lista para difusion",
                "destino": "+573001112233",
                "simular": True,
            },
        )
        assert resp_wa.status_code == 200
        datos_wa = resp_wa.json()
        assert datos_wa["enviado"] is False
        assert datos_wa["estado"] == "simulado"
        assert datos_wa["canal"] == "whatsapp"
        assert datos_wa["payload_previsto"]["to"] == "+573001112233"
        assert secreto_meta not in json.dumps(datos_wa)

        resp_ig = cliente.post(
            "/api/publicacion/enviar",
            json={
                "canal": "instagram",
                "titulo": "Post IG",
                "copy": "Copy IG sin credenciales",
                "simular": False,
            },
        )
        assert resp_ig.status_code == 200
        datos_ig = resp_ig.json()
        assert datos_ig["enviado"] is False
        assert datos_ig["estado"] == "sin_credenciales"
        assert datos_ig["canal"] == "instagram"

        resp_n8n = cliente.post(
            "/api/publicacion/enviar",
            json={
                "canal": "n8n",
                "titulo": "Flujo n8n",
                "copy": "Payload para webhook",
                "simular": True,
            },
        )
        assert resp_n8n.status_code == 200
        datos_n8n = resp_n8n.json()
        assert datos_n8n["enviado"] is False
        assert datos_n8n["estado"] == "simulado"
        assert datos_n8n["canal"] == "n8n"

        resp_invalido = cliente.post(
            "/api/publicacion/enviar",
            json={
                "canal": "canal_inexistente",
                "titulo": "Error",
                "copy": "Debe fallar con 400",
            },
        )
        assert resp_invalido.status_code == 400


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


def test_decodificar_audio_a_float32_16k(tmp_path: Path) -> None:
    import shutil
    import subprocess

    import pytest

    if shutil.which("ffmpeg") is None:
        pytest.skip("FFmpeg no disponible")
    pytest.importorskip("numpy")
    tono = tmp_path / "tono.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1", str(tono)],
        check=True,
    )
    audio = procesador._decodificar_audio(tono)
    assert str(audio.dtype) == "float32"
    assert abs(len(audio) - 16000) < 200  # 1 s a 16 kHz mono


def test_render_colores_personalizados(tmp_path: Path, monkeypatch) -> None:
    html_pieza = exportador.compilar_html_pieza(
        {
            "titular": "Hola",
            "cta": "Ir",
            "etiqueta": "X",
            "variante": "A",
            "colores": {"fondo": "#112233", "texto": "#ffeedd", "primario": "#FFD400", "acento": "#00FF88"},
        },
        "",
    )
    for esperado in ("#112233", "#FFEEDD", "#FFD400", "#00FF88"):
        assert esperado in html_pieza
    # Primario claro -> texto oscuro del boton para mantener legibilidad.
    assert "color: #0D043A;" in html_pieza

    # Un valor que no sea #RRGGBB nunca llega al CSS.
    inyectado = exportador.compilar_html_pieza(
        {"titular": "x", "colores": {"fondo": "red;}</style><script>1</script>"}}, ""
    )
    assert "<script>1" not in inyectado

    monkeypatch.setattr(rutas, "DB_PATH", tmp_path / "c.db")
    with TestClient(app) as cliente:
        malo = cliente.post(
            "/api/render/exportar", json={"titular": "x", "colores": {"fondo": "rojo"}}
        )
        assert malo.status_code == 422
        desconocido = cliente.post(
            "/api/render/exportar", json={"titular": "x", "colores": {"borde": "#FFFFFF"}}
        )
        assert desconocido.status_code == 422


def test_motores_ia_listar_iniciar_y_validar(tmp_path: Path, monkeypatch) -> None:
    from Modulos.Ia import motores

    monkeypatch.setattr(rutas, "DATOS", tmp_path)
    (tmp_path / motores.ARCHIVO_MOTORES).write_text(
        json.dumps(
            [
                {"id": "lmstudio", "nombre": "LM Studio", "comando": ["lms", "server", "start"],
                 "url_salud": "http://127.0.0.1:1234/v1/models"},
                # Rechazado: la URL de salud no es local.
                {"id": "malo", "nombre": "Malo", "comando": ["x"], "url_salud": "http://ejemplo.com/"},
            ]
        ),
        encoding="utf-8",
    )
    assert [m["id"] for m in motores.cargar_motores()] == ["ollama", "lmstudio"]

    lanzados: list[list[str]] = []
    monkeypatch.setattr(motores.subprocess, "Popen", lambda cmd, **kw: lanzados.append(cmd))
    respuestas = iter([False, False, True])  # no activo al comprobar, no activo al arrancar, activo al sondear
    monkeypatch.setattr(motores, "_activo", lambda url: next(respuestas, True))
    monkeypatch.setattr(motores, "_resolver_ejecutable", lambda e: "C:/ia/" + e + ".exe")
    resultado = motores.iniciar_motor("lmstudio", espera_s=5)
    assert resultado["resultado"] == "iniciado"
    assert lanzados == [["C:/ia/lms.exe", "server", "start"]]

    monkeypatch.setattr(motores, "_activo", lambda url: True)
    assert motores.iniciar_motor("ollama")["resultado"] == "ya_activo"
    assert len(lanzados) == 1  # no se vuelve a lanzar

    monkeypatch.setattr(rutas, "DB_PATH", tmp_path / "m.db")
    with TestClient(app) as cliente:
        assert cliente.get("/api/ia/motores").status_code == 200
        assert cliente.post("/api/ia/motores/inexistente/iniciar").status_code == 404
        monkeypatch.setattr(motores, "_activo", lambda url: False)
        monkeypatch.setattr(motores, "_resolver_ejecutable", lambda e: None)
        sin_instalar = cliente.post("/api/ia/motores/ollama/iniciar")
        assert sin_instalar.status_code == 409
        assert "no esta instalado" in sin_instalar.json()["detail"]


def test_errores_globales_y_playwright_ausente(monkeypatch) -> None:
    """ValueError->400, LookupError->404, RuntimeError->503 sin try/except por endpoint."""
    def sin_playwright(*_args, **_kwargs):
        raise RuntimeError("Playwright no esta instalado")

    monkeypatch.setattr(exportador, "exportar_pieza_html", sin_playwright)
    with TestClient(app) as cliente:
        resp = cliente.post("/api/render/exportar", json={"titular": "Hola"})
        assert resp.status_code == 503
        assert "Playwright" in resp.json()["detail"]
        assert cliente.post("/api/render/exportar", json={"titular": "x", "formato": "zzz"}).status_code in (400, 503)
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


def test_multimedia_acepta_modelo_whisper_e_idioma(tmp_path: Path, monkeypatch) -> None:
    """El endpoint reenvia modelo e idioma y rechaza modelos desconocidos."""
    recibido: dict = {}

    def falso(**kwargs):
        recibido.update(kwargs)
        return {"ok": True, "estado": "completado"}

    monkeypatch.setattr(procesador, "procesar_clip_vertical", falso)
    with TestClient(app) as cliente:
        ok = cliente.post("/api/multimedia/procesar", json={"ruta_video": "x.mp4", "modelo_whisper": "tiny", "idioma": "es"})
        assert ok.status_code == 200
        assert recibido["modelo_whisper"] == "tiny" and recibido["idioma"] == "es"
        assert cliente.post("/api/multimedia/procesar", json={"ruta_video": "x.mp4", "modelo_whisper": "enorme"}).status_code == 422


def test_plantilla_rechaza_path_traversal() -> None:
    """Un codigo con separadores o '..' no puede leer archivos fuera de Plantillas."""
    from Modulos.Diseno import gestor_plantillas

    for codigo in (r"..\..\x", "../x", r"C:\Windows\win", "a/b", ""):
        assert gestor_plantillas.cargar_plantilla(codigo) is None
    with TestClient(app) as cliente:
        assert cliente.get("/api/plantillas/..%5C..%5Cx").status_code == 404


def test_host_no_local_rechazado_y_webhook_sin_esquema() -> None:
    """TrustedHost corta el DNS rebinding; un webhook sin http(s) no se dispara."""
    from Modulos.Flujos import kanban

    with TestClient(app) as cliente:
        assert cliente.get("/api/salud", headers={"host": "evil.example"}).status_code == 400
    assert kanban.disparar_hook_n8n("file:///etc/passwd", {}) is False
    assert kanban.disparar_hook_n8n("localhost:5678/x", {}) is False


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


def test_publicacion_sube_archivos_por_canal(tmp_path: Path, monkeypatch) -> None:
    png = b"\x89PNG-contenido"
    mp4 = b"video-bytes-0123456789"

    r, ll = _publicar_con_red_falsa(monkeypatch, tmp_path, "facebook", "pieza.png", png, {})
    assert r["enviado"] is True
    assert ll[0]["url"].endswith("/PAG/photos") and ll[0]["cab"]["Content-Type"].startswith("multipart/form-data")
    assert png in ll[0]["cuerpo"] and b"tok" not in ll[0]["cuerpo"]

    r, ll = _publicar_con_red_falsa(monkeypatch, tmp_path, "whatsapp", "pieza.png", png, {"/WA/media": ({"id": "M1"}, {})})
    assert [c["url"].rsplit("/", 1)[-1] for c in ll] == ["media", "messages"]
    mensaje = json.loads(ll[1]["cuerpo"])
    assert mensaje["type"] == "image" and mensaje["image"]["id"] == "M1" and mensaje["to"] == "+573001112233"

    r, ll = _publicar_con_red_falsa(
        monkeypatch, tmp_path, "youtube", "clip.mp4", mp4, {"uploadType=resumable": ({}, {"location": "https://up.example/sesion"})}
    )
    assert ll[0]["cab"]["X-Upload-Content-Length"] == str(len(mp4))
    assert ll[1]["url"] == "https://up.example/sesion" and ll[1]["metodo"] == "PUT" and ll[1]["cuerpo"] == mp4

    r, ll = _publicar_con_red_falsa(
        monkeypatch, tmp_path, "tiktok", "clip.mp4", mp4, {"init": ({"data": {"upload_url": "https://tt.example/u", "publish_id": "P1"}}, {})}
    )
    assert json.loads(ll[0]["cuerpo"])["source_info"]["total_chunk_count"] == 1
    assert ll[1]["cab"]["Content-Range"] == f"bytes 0-{len(mp4) - 1}/{len(mp4)}" and ll[1]["cuerpo"] == mp4
    assert r["respuesta"]["publish_id"] == "P1"

    r, ll = _publicar_con_red_falsa(
        monkeypatch, tmp_path, "instagram", "reel.mp4", mp4,
        {"/IG/media_publish": ({"id": "POST1"}, {}), "status_code": ({"status_code": "FINISHED"}, {}), "/IG/media": ({"id": "C1"}, {})},
    )
    urls = [c["url"] for c in ll]
    assert any("rupload.facebook.com/ig-api-upload/v21.0/C1" in u for u in urls)
    assert urls[-1].endswith("/IG/media_publish") and r["respuesta"]["id"] == "POST1"
    assert next(c for c in ll if "rupload" in c["url"])["cuerpo"] == mp4


def test_publicacion_rechaza_archivos_peligrosos_o_incompatibles(tmp_path: Path, monkeypatch) -> None:
    from Modulos.Publicacion import canales

    monkeypatch.setattr(rutas, "EXPORTACIONES", tmp_path / "Exportaciones")
    (tmp_path / "Exportaciones").mkdir()
    secreto = tmp_path / "secreto.png"
    secreto.write_bytes(b"x")
    with TestClient(app) as cliente:
        for ruta in (str(secreto), str(tmp_path / "Exportaciones" / ".." / "secreto.png")):
            resp = cliente.post("/api/publicacion/enviar", json={"canal": "facebook", "titulo": "t", "copy": "c", "ruta_archivo": ruta, "simular": True})
            assert resp.status_code == 400 and "exportaciones" in resp.json()["detail"]
    (tmp_path / "Exportaciones" / "a.png").write_bytes(b"x")
    for canal, ruta in (("youtube", "a.png"), ("instagram", "a.png"), ("tiktok", "http://x.example/v.mp4")):
        destino = ruta if ruta.startswith("http") else str(tmp_path / "Exportaciones" / ruta)
        try:
            canales.publicar_en_canal(canal, "t", "c", ruta_archivo=destino, simular=True)
            raise AssertionError(f"{canal} debio rechazar {ruta}")
        except ValueError:
            pass


def test_cola_gpu_timeout_y_slug_de_cache_unico() -> None:
    """El lock de GPU no espera para siempre y dos repos homonimos no comparten cache."""
    import threading

    from Backend.cola_gpu import ColaGpu
    from Modulos.Referentes import ingestor

    cola = ColaGpu()
    dentro, salir = threading.Event(), threading.Event()

    def ocupar() -> None:
        with cola.turno_gpu("faster_whisper"):
            dentro.set()
            salir.wait(5)

    hilo = threading.Thread(target=ocupar)
    hilo.start()
    dentro.wait(5)
    try:
        with cola.turno_gpu("ollama", espera_maxima=0.1):
            raise AssertionError("debio agotar la espera")
    except RuntimeError as exc:
        assert "faster_whisper" in str(exc)
    finally:
        salir.set()
        hilo.join()
    assert cola.motor_activo is None
    assert ingestor._slug_repositorio("https://github.com/a/app") != ingestor._slug_repositorio("https://github.com/b/app")


def test_ollama_distingue_modelo_ausente_de_servidor_apagado(monkeypatch) -> None:
    """HTTP 404 y JSON roto suben con su detalle; solo una conexion fallida cuenta como offline."""
    import io

    def http_404(*_a, **_k):
        raise urllib.error.HTTPError("http://x", 404, "model not found", {}, io.BytesIO(b""))

    monkeypatch.setattr(urllib.request, "urlopen", http_404)
    try:
        cliente_ollama.ciclo_auto_mejora_estudio(plantillas=[], referentes=[])
        raise AssertionError("debio propagar el 404")
    except cliente_ollama.OllamaNoDisponible:
        raise AssertionError("un 404 no es 'offline'")
    except RuntimeError as exc:
        assert "404" in str(exc)

    def apagado(*_a, **_k):
        raise urllib.error.URLError("conexion rechazada")

    monkeypatch.setattr(urllib.request, "urlopen", apagado)
    assert cliente_ollama.ciclo_auto_mejora_estudio(plantillas=[], referentes=[])["estado"] == "ollama_offline"


def test_encuadre_rostro_trayectoria_y_expresion() -> None:
    """La trayectoria suaviza, respeta los limites y la expresion de FFmpeg interpola entre puntos."""
    from Modulos.Multimedia import encuadre

    tiempos = [i * 0.5 for i in range(20)]
    centros = [0.2 + 0.6 * i / 19 for i in range(20)]
    centros[5] = None  # un hueco sin rostro se interpola
    puntos = encuadre.trayectoria(tiempos, centros, 1920, 1080, 10.0)
    margen = round(1920 * (1920 / 1080)) - 1080
    assert puntos[0][0] == 0.0 and puntos[-1][0] == 10.0
    assert all(0 <= x <= margen for _t, x in puntos) and puntos[-1][1] > puntos[0][1]
    expr = encuadre.expresion_x(puntos)
    assert expr.startswith("if(lt(t,") and "(t-" in expr

    assert encuadre.trayectoria(tiempos, [None] * 20, 1920, 1080, 10.0) is None  # sin rostro -> centrado
    assert encuadre.trayectoria([0.0, 1.0], [0.5, 0.5], 1080, 1920, 1.0) is None  # sin margen horizontal
    fija = encuadre.trayectoria(tiempos, [0.5] * 20, 1920, 1080, 10.0)
    assert len(fija) == 1 and encuadre.expresion_x(fija) == f"{fija[0][1]:g}"  # cara quieta -> encuadre fijo


def test_encuadre_rostro_mueve_el_recorte_en_ffmpeg(tmp_path: Path, monkeypatch) -> None:
    """Con una trayectoria de izquierda a derecha, el primer y el ultimo fotograma del 9:16 difieren."""
    import subprocess

    from Modulos.Multimedia import encuadre

    origen = tmp_path / "horizontal.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=10:duration=4",
         "-pix_fmt", "yuv420p", str(origen)],
        check=True,
    )
    tiempos = [i * 0.5 for i in range(8)]
    monkeypatch.setattr(encuadre, "detectar_centros", lambda *_a: (tiempos, [0.2 + 0.6 * i / 7 for i in range(8)]))
    filtro, nota = encuadre.filtro_rostro(origen)
    assert filtro and "x='" in filtro and "8 de 8" in nota

    monkeypatch.setattr(rutas, "EXPORTACIONES", tmp_path / "exp")
    resultado = procesador.procesar_clip_vertical(str(origen), quemar_subtitulos=False, encuadre="rostro")
    assert resultado["ok"] and resultado["encuadre"] == "rostro"

    def fotograma(segundo: float) -> bytes:
        return subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-ss", str(segundo), "-i", resultado["ruta_salida"], "-frames:v", "1",
             "-vf", "scale=108:192,format=gray", "-f", "rawvideo", "-"],
            capture_output=True, check=True,
        ).stdout

    assert len(fotograma(0.1)) == 108 * 192 and fotograma(0.1) != fotograma(3.5)

    centrado = procesador.procesar_clip_vertical(str(origen), quemar_subtitulos=False, encuadre="centro")
    assert centrado["encuadre"] == "centro"

    monkeypatch.undo()  # detector real: el patron de prueba no tiene caras, asi que cae al recorte centrado
    monkeypatch.setattr(rutas, "EXPORTACIONES", tmp_path / "exp")
    sin_cara = procesador.procesar_clip_vertical(str(origen), quemar_subtitulos=False, encuadre="rostro")
    assert sin_cara["ok"] and sin_cara["encuadre"] == "centro" and "centrado" in sin_cara["nota_encuadre"]
    try:
        procesador.procesar_clip_vertical(str(origen), encuadre="bento")
        raise AssertionError("debio rechazar la estrategia")
    except ValueError:
        pass


def test_ia_se_arranca_solo_en_funciones_que_la_necesitan(monkeypatch) -> None:
    """Estado y validacion de marca no arrancan Ollama; copy, iterar y auto-iterar si."""
    from Api import servidor
    from Modulos.Ia import motores

    llamadas: list[int] = []
    monkeypatch.setattr(servidor, "_asegurar_ia", lambda: llamadas.append(1))
    monkeypatch.setattr(cliente_ollama, "verificar_salud_ollama", lambda *a, **k: {"disponible": False})
    monkeypatch.setattr(cliente_ollama, "generar_copy_pieza", lambda **k: {"ok": True})
    monkeypatch.setattr(cliente_ollama, "iterar_copy_con_reglas", lambda **k: {"ok": True})
    monkeypatch.setattr(cliente_ollama, "ciclo_auto_mejora_estudio", lambda **k: {"estado": "completado"})
    with TestClient(app) as cliente:
        cliente.get("/api/redaccion/estado")
        cliente.post("/api/redaccion/validar-marca", json={"titular": "Hola", "subtitulo": "", "cta": ""})
        assert llamadas == []
        cliente.post("/api/redaccion/generar-copy", json={"tema": "x"})
        cliente.post("/api/redaccion/iterar-pieza", json={"tema": "x"})
        cliente.post("/api/estudio/auto-iterar", json={})
        assert len(llamadas) == 3

    monkeypatch.undo()  # la funcion real: arranca el motor y tolera que Ollama no este instalado
    pedidos: list[str] = []

    def sin_ollama(motor_id: str, *_a, **_k):
        pedidos.append(motor_id)
        raise FileNotFoundError("Ollama no esta instalado")

    monkeypatch.setattr(motores, "iniciar_motor", sin_ollama)
    servidor._asegurar_ia()
    assert pedidos == ["ollama"]


def test_codigo_proveedores_arquetipos_y_mcp(monkeypatch) -> None:
    """Valida /api/codigo/proveedores y /api/codigo/arquetipos sin red real."""
    from Modulos.Codigo import proveedores_ia

    monkeypatch.setattr(proveedores_ia, "_detectar_ollama", lambda: {"disponible": False, "modo": "no_configurado", "detalle": "x"})
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(proveedores_ia.shutil, "which", lambda _c: None)
    with TestClient(app) as cliente:
        datos = cliente.get("/api/codigo/proveedores").json()
        assert datos["proveedores"]["gemini"]["modo"] == "api"
        assert datos["proveedores"]["claude"]["modo"] == "no_configurado"
        assert "map_studio" in datos["snippets_mcp"]["gemini_cli"]["mcpServers"]
        assert datos["snippets_mcp"]["claude_desktop"]["mcpServers"]["map_studio"]["args"] == ["-m", "Api.mcp_stdio"]
        codigos = {a["codigo"] for a in cliente.get("/api/codigo/arquetipos").json()["arquetipos"]}
        assert codigos == {"fullstack-modular", "api-fastapi-modular", "landing-react-ts"}


def test_codigo_generar_y_consultar(monkeypatch, tmp_path) -> None:
    """Genera una app en tmp_path con fallback determinista y consulta IA con errores limpios."""
    from Modulos.Codigo import proveedores_ia

    def _ia_caida(proveedor, prompt, modelo=None, sistema=None):
        return {"ok": False, "proveedor": proveedor, "modelo": "", "respuesta": "", "error": "offline"}

    monkeypatch.setattr(proveedores_ia, "consultar_proveedor_ia", _ia_caida)
    with TestClient(app) as cliente:
        resp = cliente.post(
            "/api/codigo/generar",
            json={"nombre": "MiApp", "ruta_destino": str(tmp_path), "arquetipo": "fullstack-modular", "descripcion": "demo"},
        )
        assert resp.status_code == 200
        datos = resp.json()
        assert datos["ok"] and datos["proveedor_usado"] == "plantilla"
        assert "Api/servidor.py" in datos["archivos_creados"] and "Ui/package.json" in datos["archivos_creados"]
        assert (tmp_path / "MiApp" / "README.md").is_file()

        repetido = cliente.post(
            "/api/codigo/generar",
            json={"nombre": "MiApp", "ruta_destino": str(tmp_path), "arquetipo": "fullstack-modular"},
        )
        assert repetido.status_code == 400
        invalido = cliente.post(
            "/api/codigo/generar",
            json={"nombre": "../mal", "ruta_destino": str(tmp_path), "arquetipo": "fullstack-modular"},
        )
        assert invalido.status_code == 400

        landing = cliente.post(
            "/api/codigo/generar",
            json={"nombre": "Land", "ruta_destino": str(tmp_path), "arquetipo": "landing-react-ts"},
        ).json()
        assert "Api/servidor.py" not in landing["archivos_creados"] and "Ui/src/App.tsx" in landing["archivos_creados"]

        consulta = cliente.post("/api/codigo/consultar", json={"proveedor": "ollama", "prompt": "hola"}).json()
        assert consulta["ok"] is False and consulta["error"] == "offline"
        desconocido = cliente.post("/api/codigo/consultar", json={"proveedor": "zzz", "prompt": "hola"})
        assert desconocido.status_code == 200 and "error" in desconocido.json()


def test_auditoria_ejecutar_y_mcp(monkeypatch) -> None:
    """Valida /api/auditoria/ejecutar con subprocess mockeado y las herramientas MCP nuevas."""
    from Modulos.Auditoria import auditor

    monkeypatch.delenv("MAP_STUDIO_AUDITORIA_ANIDADA", raising=False)
    llamadas: list[object] = []

    def _falso_correr(comando, cwd, timeout, shell=False):
        llamadas.append(comando)
        return True, "10 passed in 1s"

    monkeypatch.setattr(auditor, "_correr", _falso_correr)
    with TestClient(app) as cliente:
        datos = cliente.post(
            "/api/auditoria/ejecutar", json={"incluir_ui": True, "analizar_con_ia": False}
        ).json()
        nombres = [c["nombre"] for c in datos["checks"]]
        assert nombres == ["pytest", "fronteras_arquitectura", "salud_datos", "cohesion_y_poda", "ui_build"]
        assert len(llamadas) == 2 and 0 <= datos["puntaje"] <= 100 and datos["timestamp"]
        assert all({"nombre", "ok", "detalle", "duracion_ms"} <= set(c) for c in datos["checks"])
        assert datos["checks"][1]["ok"], datos["checks"][1]["detalle"]

        sin_ui = cliente.post("/api/auditoria/ejecutar", json={"incluir_ui": False}).json()
        assert "ui_build" not in [c["nombre"] for c in sin_ui["checks"]]

        mcp = servidor_mcp.ejecutar_herramienta_mcp("obtener_config_mcp_clientes", {})
        assert mcp["ok"] and "gemini_cli" in mcp
        mcp_aud = servidor_mcp.ejecutar_herramienta_mcp("auditar_estudio", {"incluir_ui": False})
        assert "puntaje" in mcp_aud


def test_codigo_modo_automatico_y_swarm(tmp_path: Path, monkeypatch) -> None:
    """Valida auto-analizar, swarm/plan y swarm/ejecutar con IA mockeada."""
    from Modulos.Codigo import proveedores_ia

    db_temporal = tmp_path / "test_studio.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    app_demo = tmp_path / "demo"
    (app_demo / "utils").mkdir(parents=True)
    (app_demo / "main.py").write_text("from fastapi import FastAPI\n", encoding="utf-8")
    llamadas: list[str] = []

    def _falso(proveedor, prompt, modelo=None, sistema=None):
        llamadas.append(proveedor)
        return {"ok": True, "proveedor": proveedor, "modelo": "x", "respuesta": "plan listo"}

    monkeypatch.setattr(proveedores_ia, "consultar_proveedor_ia", _falso)
    monkeypatch.setattr(proveedores_ia, "detectar_proveedores", lambda: {
        "ollama": {"disponible": True}, "gemini": {"disponible": False}, "claude": {"disponible": True}})

    with TestClient(app) as cliente:
        r = cliente.post("/api/codigo/auto-analizar", json={"ruta_app": str(app_demo), "usar_ia": False})
        assert r.status_code == 200
        d = r.json()
        assert d["ok"] and "FastAPI" in d["stack"] and d["nombre_app"] == "demo"
        assert any("Tests" in f for f in d["faltantes"]) and any("utils" in f for f in d["faltantes"])
        assert d["mejoras"] and d["alcance"] and d["resumen_ia"] == ""

        r = cliente.post("/api/codigo/auto-analizar", json={"ruta_app": str(app_demo), "proveedor": "claude"})
        assert r.json()["resumen_ia"] == "plan listo"

        assert cliente.post("/api/codigo/auto-analizar", json={"ruta_app": str(tmp_path / "nada")}).status_code == 404

        r = cliente.post("/api/codigo/swarm/plan", json={"objetivo": "Agregar login", "alcance": d["alcance"]})
        assert r.status_code == 200
        plan = r.json()["plan"]
        assert 2 <= len(plan) <= 4
        por_rol = {t["rol"]: t["proveedor"] for t in plan}
        assert por_rol["backend"] == "claude" and por_rol["frontend"] == "ollama" if "frontend" in por_rol else True

        r = cliente.post("/api/codigo/swarm/ejecutar", json={"objetivo": "Agregar login", "plan": plan})
        res = r.json()
        assert r.status_code == 200 and res["ok"] and res["completados"] == res["total_workers"] == len(plan)
        assert all(x["estado"] == "ok" for x in res["resultados"]) and len(llamadas) >= len(plan)

        r = cliente.post("/api/codigo/swarm/ejecutar", json={"objetivo": "X", "ejecutar_ia": False})
        assert all(x["estado"] == "simulado" for x in r.json()["resultados"])

        assert cliente.post("/api/codigo/swarm/plan", json={"objetivo": ""}).status_code == 422


def test_asistente_auditar_y_analizar(tmp_path: Path, monkeypatch) -> None:
    """POST /api/codigo/asistente enruta /auditar y 'analiza esta app' y valida el contrato."""
    from Modulos.Auditoria import auditor

    monkeypatch.delenv("MAP_STUDIO_AUDITORIA_ANIDADA", raising=False)
    monkeypatch.setattr(auditor, "_correr", lambda comando, cwd, timeout, shell=False: (True, "10 passed in 1s"))
    app_demo = tmp_path / "demo"
    app_demo.mkdir()
    (app_demo / "main.py").write_text("from fastapi import FastAPI\n", encoding="utf-8")

    with TestClient(app) as cliente:
        r = cliente.post("/api/codigo/asistente", json={"mensaje": "/auditar"})
        assert r.status_code == 200
        d = r.json()
        assert d["ok"] and d["accion"] == "auditar" and d["respuesta"] and "checks" in d["datos"]
        assert isinstance(d["sugerencias"], list)

        r = cliente.post("/api/codigo/asistente", json={"mensaje": f"analiza esta app {app_demo}"})
        d = r.json()
        assert d["ok"] and d["accion"] == "auto_analizar" and d["datos"]["nombre_app"] == "demo"

        r = cliente.post("/api/codigo/asistente", json={"mensaje": "/auto", "ruta_app": str(app_demo)})
        assert r.json()["datos"]["nombre_app"] == "demo"


def test_asistente_auto_mejora(monkeypatch) -> None:
    """POST /api/codigo/asistente con /auto_mejora analiza la app propia y devuelve plan swarm."""
    from Modulos.Auditoria import auditor

    monkeypatch.delenv("MAP_STUDIO_AUDITORIA_ANIDADA", raising=False)
    monkeypatch.setattr(auditor, "_correr", lambda comando, cwd, timeout, shell=False: (True, "10 passed in 1s"))
    with TestClient(app) as cliente:
        r = cliente.post("/api/codigo/asistente", json={"mensaje": "/auto_mejora", "modo": "plan"})
        assert r.status_code == 200
        d = r.json()
        assert d["ok"] and d["accion"] == "auto_mejora"
        assert d["datos"]["es_propia"] is True
        assert d["datos"]["analisis"]
        assert "plan" in d["datos"]["swarm"]


def test_asistente_consulta_generar_vacio(tmp_path: Path, monkeypatch) -> None:
    """Consulta libre, fallo de IA limpio, generar sin datos y mensaje vacio."""
    from Modulos.Codigo import proveedores_ia

    estado = {"ok": True}

    def _falso(proveedor, prompt, modelo=None, sistema=None):
        if estado["ok"]:
            return {"ok": True, "proveedor": proveedor, "modelo": "x", "respuesta": "hola"}
        return {"ok": False, "proveedor": proveedor, "modelo": "x", "respuesta": "", "error": "sin red"}

    monkeypatch.setattr(proveedores_ia, "consultar_proveedor_ia", _falso)
    with TestClient(app) as cliente:
        d = cliente.post("/api/codigo/asistente", json={"mensaje": "como uso pytest?", "proveedor": "claude"}).json()
        assert d["ok"] and d["accion"] == "consulta" and d["respuesta"] == "hola"

        estado["ok"] = False
        d = cliente.post("/api/codigo/asistente", json={"mensaje": "como uso pytest?", "proveedor": "claude"}).json()
        assert d["ok"] is False and d["respuesta"].startswith("No se pudo") and d["datos"] is None

        d = cliente.post("/api/codigo/asistente", json={"mensaje": "crea una app nueva"}).json()
        assert d["accion"] == "generar" and d["ok"] is False and d["sugerencias"]

        assert cliente.post("/api/codigo/asistente", json={"mensaje": "  "}).status_code == 400


def test_motores_ia_detener(monkeypatch) -> None:
    from Modulos.Ia import motores

    llamadas: list[list[str]] = []
    estados = iter([True, True, False])  # activo al comprobar, activo tras estado_motor?, apagado al sondear
    monkeypatch.setattr(motores, "_activo", lambda url: next(estados, False))
    monkeypatch.setattr(motores.subprocess, "run", lambda cmd, **kw: llamadas.append(cmd))
    assert motores.detener_motor("ollama", espera_s=2)["resultado"] == "detenido"
    previas = len(llamadas)
    assert previas >= 1 and all("ollama" in cmd[-1] for cmd in llamadas)

    monkeypatch.setattr(motores, "_activo", lambda url: False)
    assert motores.detener_motor("ollama")["resultado"] == "ya_apagado"
    assert len(llamadas) == previas

    with TestClient(app) as cliente:
        assert cliente.post("/api/ia/motores/inexistente/detener").status_code == 404
        assert cliente.post("/api/ia/motores/ollama/detener").json()["resultado"] == "ya_apagado"


def test_asistente_modo_plan(tmp_path: Path, monkeypatch) -> None:
    """modo='plan' devuelve el plan de subtareas por modelo sin ejecutar IA."""
    with TestClient(app) as cliente:
        for payload in ({"mensaje": "migrar auth", "modo": "plan"}, {"mensaje": "/plan migrar auth"}):
            d = cliente.post("/api/codigo/asistente", json=payload).json()
            assert d["ok"] is True and d["accion"] == "plan"
            assert d["respuesta"].startswith("Plan Mode listo:")
            assert d["sugerencias"] == ["/swarm", "/auditar"]
            assert all("modelo_sugerido" in t for t in d["datos"]["plan"])


def test_chat_conversaciones_multiturno_y_adjuntos(tmp_path: Path, monkeypatch) -> None:
    """Valida CRUD /api/chat/conversaciones y persistencia multi-turno/adjuntos en /api/codigo/asistente."""
    from Api import servidor as servidor_modulo

    db_temporal = tmp_path / "test_chat.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    prompts_recibidos: list[str] = []

    def _mock_consultar(proveedor, prompt, modelo=None, sistema=None):
        prompts_recibidos.append(prompt)
        return {"ok": True, "proveedor": proveedor, "modelo": "mock", "respuesta": "Respuesta OK"}

    monkeypatch.setattr(servidor_modulo, "_consultar_ia", _mock_consultar)

    with TestClient(app) as cliente:
        res_crea = cliente.post(
            "/api/chat/conversaciones",
            json={"titulo": "Chat Arquitectura", "proveedor": "ollama", "sistema_prompt": "Modo estricto"},
        )
        assert res_crea.status_code == 201
        conv_id = res_crea.json()["conversacion"]["id"]

        res_turno1 = cliente.post(
            "/api/codigo/asistente",
            json={
                "mensaje": "Hola, revisa este modulo",
                "conversacion_id": conv_id,
                "adjunto_nombre": "ejemplo.py",
                "adjunto_contenido": "def suma(a, b): return a + b",
            },
        )
        assert res_turno1.status_code == 200
        assert res_turno1.json()["conversacion_id"] == conv_id
        assert "ejemplo.py" in prompts_recibidos[0]
        assert "def suma" in prompts_recibidos[0]

        res_turno2 = cliente.post(
            "/api/codigo/asistente",
            json={"mensaje": "Y como lo pruebo?", "conversacion_id": conv_id},
        )
        assert res_turno2.status_code == 200
        assert "Hola, revisa este modulo" in prompts_recibidos[1]
        assert "Respuesta OK" in prompts_recibidos[1]

        res_get = cliente.get(f"/api/chat/conversaciones/{conv_id}")
        assert res_get.status_code == 200
        assert len(res_get.json()["conversacion"]["mensajes"]) == 4

        res_patch = cliente.patch(
            f"/api/chat/conversaciones/{conv_id}",
            json={"titulo": "Chat Renombrado"},
        )
        assert res_patch.status_code == 200
        assert res_patch.json()["conversacion"]["titulo"] == "Chat Renombrado"

        res_lista = cliente.get("/api/chat/conversaciones")
        assert res_lista.status_code == 200
        assert any(c["id"] == conv_id for c in res_lista.json()["conversaciones"])

        res_del = cliente.delete(f"/api/chat/conversaciones/{conv_id}")
        assert res_del.status_code == 200 and res_del.json()["eliminada"] is True
        assert cliente.get(f"/api/chat/conversaciones/{conv_id}").status_code == 404


def test_frontend_tokens_wcag_y_exportacion(tmp_path: Path, monkeypatch) -> None:
    """Valida GET/PUT /api/frontend/tokens, calculo WCAG y exportacion CSS/Tailwind."""
    monkeypatch.setattr(rutas, "DATOS", tmp_path)

    with TestClient(app) as cliente:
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


def test_diseno_marcas_piezas_activos_y_calendario(tmp_path: Path, monkeypatch) -> None:
    """Valida Brand Kits, piezas guardadas, galeria de activos y fecha_programada en flujos."""
    db_temporal = tmp_path / "test_diseno_mkt.db"
    exp_dir = tmp_path / "Exportaciones"
    exp_dir.mkdir(parents=True, exist_ok=True)
    (exp_dir / "banner.png").write_bytes(b"PNG")
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "EXPORTACIONES", exp_dir)
    base_datos.inicializar_bd(db_temporal)

    with TestClient(app) as cliente:
        res_m = cliente.post("/api/diseno/marcas", json={"nombre": "MarcaTest", "paleta": {"primario": "#206FE3"}})
        assert res_m.status_code == 201
        marca_id = res_m.json()["marca"]["id"]

        res_p = cliente.post(
            "/api/diseno/piezas",
            json={
                "titulo": "Carrusel 1",
                "formato": "4:5",
                "marca_id": marca_id,
                "contenido": {"titular": "Hola", "slides": [{"titular": "Slide 2"}]},
            },
        )
        assert res_p.status_code == 201
        pieza_id = res_p.json()["pieza"]["id"]
        assert len(cliente.get("/api/diseno/piezas").json()["piezas"]) == 1

        res_act = cliente.get("/api/diseno/activos")
        assert res_act.status_code == 200
        assert res_act.json()["activos"][0]["nombre"] == "banner.png"

        res_t = cliente.post(
            "/api/flujos/tareas",
            json={"titulo": "Post lunes", "fecha_programada": "2026-12-14"},
        )
        assert res_t.status_code == 201
        assert res_t.json()["tarea"]["fecha_programada"] == "2026-12-14"

        assert cliente.delete(f"/api/diseno/piezas/{pieza_id}").status_code == 200
        assert cliente.delete(f"/api/diseno/marcas/{marca_id}").status_code == 200


def test_backend_explorador_auditoria_externa_bd_y_entorno(tmp_path: Path, monkeypatch) -> None:
    """Valida auditoria externa, explorador seguro (bloqueo de .env y ../) e inspeccion de BD/entorno."""
    (tmp_path / "app.py").write_text("print('hola')", encoding="utf-8")
    (tmp_path / ".env").write_text("SECRETO=no_debe_verse", encoding="utf-8")
    db_temporal = tmp_path / "test_entorno.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    with TestClient(app) as cliente:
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
        assert any(t["nombre"] == "marcas" for t in res_bd.json()["tablas"])

        res_ent = cliente.get("/api/backend/entorno")
        assert res_ent.status_code == 200
        assert "python" in res_ent.json() and "herramientas" in res_ent.json()
        assert "SECRETO=no_debe_verse" not in str(res_ent.json())


def test_mcp_validacion_esquema_y_auditoria(tmp_path: Path, monkeypatch) -> None:
    """Valida JSON Schema estricto, tools para Ollama (<=6) y auditoria SQLite de herramientas."""
    from Modulos.Mcp import servidor_mcp

    db_temporal = tmp_path / "test_mcp_aud.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    herrs = servidor_mcp.herramientas_para_ollama()
    assert 1 <= len(herrs) <= 9
    assert servidor_mcp.es_herramienta_escritura("exportar_pieza") is True
    assert servidor_mcp.es_herramienta_escritura("listar_plantillas") is False

    res_extra = servidor_mcp.ejecutar_herramienta_mcp("listar_plantillas", {"campo_no_permitido": 1})
    assert res_extra["ok"] is False and "no permitidos" in res_extra["error"].lower()

    res_enum = servidor_mcp.ejecutar_herramienta_mcp(
        "exportar_pieza",
        {"titular": "Hola", "formato": "1:1_invalido"},
    )
    assert res_enum["ok"] is False and "formato" in res_enum["error"].lower()

    res_ok = servidor_mcp.ejecutar_herramienta_mcp("listar_plantillas", {})
    assert res_ok["ok"] is True

    with TestClient(app) as cliente:
        res_aud = cliente.get("/api/mcp/auditoria")
        assert res_aud.status_code == 200
        registros = res_aud.json()["auditoria"]
        assert len(registros) >= 3
        assert any(r["herramienta"] == "listar_plantillas" and r["ok"] is True for r in registros)


def test_agente_stream_tool_calling_y_confirmacion(tmp_path: Path, monkeypatch) -> None:
    """Valida bucle de agente con tool calling por SSE, confirmacion interactiva y persistencia."""
    from Api import servidor as servidor_modulo
    from Modulos.Codigo import agente_stream

    db_temporal = tmp_path / "test_stream.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    paso = {"n": 0}

    async def _mock_stream(modelo, mensajes, herramientas=None, **_kwargs):
        paso["n"] += 1
        if paso["n"] == 1:
            yield {
                "message": {
                    "content": "",
                    "tool_calls": [{"function": {"name": "listar_plantillas", "arguments": {}}}],
                }
            }
        elif paso["n"] == 2:
            yield {
                "message": {
                    "content": "",
                    "tool_calls": [
                        {"function": {"name": "planificar_repurposing", "arguments": {"tema": "Lanzamiento SSE"}}}
                    ],
                }
            }
        else:
            yield {"message": {"content": "Listo, plantillas consultadas y campana planificada."}}

    monkeypatch.setattr(agente_stream, "chat_stream_ollama", _mock_stream)
    monkeypatch.setattr(servidor_modulo, "_asegurar_ia", lambda: None)

    with TestClient(app) as cliente:
        assert cliente.post("/api/chat/confirmar/inexistente", json={"aprobar": True}).status_code == 404

        with cliente.stream(
            "POST",
            "/api/chat/stream",
            json={"mensaje": "Lista plantillas y planifica Lanzamiento SSE", "auto_aprobar": True},
        ) as resp:
            assert resp.status_code == 200
            eventos = []
            for linea in resp.iter_lines():
                if linea.startswith("data: "):
                    eventos.append(json.loads(linea[6:]))

        tipos = [e["tipo"] for e in eventos]
        assert "inicio" in tipos and "estado" in tipos and "fin" in tipos
        estados = [e for e in eventos if e["tipo"] == "estado"]
        assert any(str(e.get("detalle") or "").strip() for e in estados)
        herrs = [e for e in eventos if e["tipo"] == "herramienta"]
        assert len(herrs) == 2
        assert herrs[0]["nombre"] == "listar_plantillas" and herrs[0]["resultado"]["ok"] is True
        assert herrs[1]["nombre"] == "planificar_repurposing" and herrs[1]["resultado"]["ok"] is True
        assert any(e["tipo"] == "texto" and "Listo" in e["dato"] for e in eventos)

        conv_id = next(e["conversacion_id"] for e in eventos if e["tipo"] == "inicio")
        conv = cliente.get(f"/api/chat/conversaciones/{conv_id}").json()["conversacion"]
        assert len(conv["mensajes"]) == 2
        aud = cliente.get("/api/mcp/auditoria").json()["auditoria"]
        assert any(a["herramienta"] == "planificar_repurposing" and a["escritura"] is True for a in aud)


def test_selector_modelo_automatico_y_manual() -> None:
    """Valida seleccion automatica por tarea y respeto de seleccion manual."""
    from Modulos.Codigo import proveedores_ia

    instalados = ["gemma3:4b", "qwen2.5:7b"]
    sel_codigo = proveedores_ia.seleccionar_modelo_ollama(
        "Corrige el bug en este endpoint python",
        modelo_solicitado="auto",
        modo="auto",
        modelos_instalados=instalados,
    )
    assert sel_codigo["automatico"] is True
    assert sel_codigo["modelo"] == "qwen2.5:7b"
    assert "qwen2.5:7b" in sel_codigo["motivo"]

    sel_diseno = proveedores_ia.seleccionar_modelo_ollama(
        "Mejora la paleta visual y el css de la landing",
        modelo_solicitado="auto",
        modo="auto",
        modelos_instalados=instalados,
    )
    assert sel_diseno["automatico"] is True
    assert sel_diseno["modelo"] == "gemma3:4b"

    sel_manual = proveedores_ia.seleccionar_modelo_ollama(
        "Corrige este bug",
        modelo_solicitado="gemma3:4b",
        modo="agente",
        modelos_instalados=instalados,
    )
    assert sel_manual["automatico"] is False
    assert sel_manual["modelo"] == "gemma3:4b"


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

    with TestClient(app) as cliente:
        r_ok = cliente.post("/api/sistema/validar-carpeta", json={"ruta": str(carpeta_ok)})
        assert r_ok.status_code == 200
        assert r_ok.json()["valida"] is True

        r_no = cliente.post("/api/sistema/validar-carpeta", json={"ruta": str(carpeta_no)})
        assert r_no.status_code == 200
        assert r_no.json()["valida"] is False

        r_stream_bad = cliente.post(
            "/api/chat/stream",
            json={"mensaje": "Hola", "ruta_app": str(carpeta_no)},
        )
        assert r_stream_bad.status_code == 400

        motores = cliente.get("/api/mcp/motores").json()["motores"]
        assert any(m["id"] == "codigo" and m["activo"] is True for m in motores)

        off = cliente.patch("/api/mcp/motores/codigo", json={"activo": False})
        assert off.status_code == 200
        assert off.json()["motor"]["activo"] is False
        assert off.json()["motor"]["estado"] == "desactivado"

        nombres_ollama = [h["function"]["name"] for h in servidor_mcp.herramientas_para_ollama()]
        assert "editar_archivo_proyecto" not in nombres_ollama
        res_bloq = servidor_mcp.ejecutar_herramienta_mcp("leer_archivo_proyecto", {"ruta_relativa": "a.py"})
        assert res_bloq["ok"] is False

        on = cliente.patch("/api/mcp/motores/codigo", json={"activo": True})
        assert on.status_code == 200
        assert on.json()["motor"]["activo"] is True
        nombres_ollama_on = [h["function"]["name"] for h in servidor_mcp.herramientas_para_ollama()]
        assert "editar_archivo_proyecto" in nombres_ollama_on


def test_agente_edicion_con_diff_y_confirmacion(tmp_path: Path, monkeypatch) -> None:
    """Reproduce y verifica lectura + diff + confirmacion interactiva de edicion de archivo."""
    import threading
    from Api import servidor as servidor_modulo
    from Modulos.Codigo import agente_stream, proveedores_ia

    db_temporal = tmp_path / "test_edicion.db"
    datos_tmp = tmp_path / "Datos"
    datos_tmp.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "DATOS", datos_tmp)
    base_datos.inicializar_bd(db_temporal)

    proyecto = tmp_path / "MiApp"
    proyecto.mkdir()
    archivo = proyecto / "app.py"
    archivo.write_text("def suma(a, b):\n    return a - b\n", encoding="utf-8")

    monkeypatch.setattr(proveedores_ia, "listar_modelos_ollama", lambda: [{"nombre": "qwen2.5:7b", "tamano_bytes": 1}])
    monkeypatch.setattr(servidor_modulo, "_asegurar_ia", lambda: None)

    paso = {"n": 0}

    async def _mock_stream(modelo, mensajes, herramientas=None, **_kwargs):
        paso["n"] += 1
        if paso["n"] == 1:
            yield {
                "message": {
                    "content": "",
                    "tool_calls": [{"function": {"name": "leer_archivo_proyecto", "arguments": {"ruta_relativa": "app.py"}}}],
                }
            }
        elif paso["n"] == 2:
            yield {
                "message": {
                    "content": "",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "editar_archivo_proyecto",
                                "arguments": {
                                    "ruta_relativa": "app.py",
                                    "buscar": "return a - b",
                                    "reemplazar": "return a + b",
                                },
                            }
                        }
                    ],
                }
            }
        else:
            yield {"message": {"content": "Correccion aplicada."}}

    monkeypatch.setattr(agente_stream, "chat_stream_ollama", _mock_stream)

    with TestClient(app) as cliente:
        eventos = []
        with cliente.stream(
            "POST",
            "/api/chat/stream",
            json={"mensaje": "Corrige la funcion suma en app.py", "ruta_app": str(proyecto)},
        ) as resp:
            assert resp.status_code == 200
            for linea in resp.iter_lines():
                if linea.startswith("data: "):
                    ev = json.loads(linea[6:])
                    eventos.append(ev)
                    if ev.get("tipo") == "pedir_confirmacion":
                        assert "-    return a - b" in ev.get("diff", "")
                        assert "+    return a + b" in ev.get("diff", "")
                        # El archivo aun no debe haberse modificado antes de aprobar
                        assert "return a - b" in archivo.read_text(encoding="utf-8")
                        threading.Thread(
                            target=lambda cid=ev["id"]: cliente.post(f"/api/chat/confirmar/{cid}", json={"aprobar": True}),
                            daemon=True,
                        ).start()

        inicio = next(e for e in eventos if e["tipo"] == "inicio")
        assert inicio["modelo_elegido"] == "qwen2.5:7b"
        assert inicio["automatico"] is True
        assert "return a + b" in archivo.read_text(encoding="utf-8")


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

    with TestClient(app) as cliente:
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


def test_tendencias_diseno_y_referencias_redes(tmp_path: Path, monkeypatch) -> None:
    """Valida busqueda de tendencias (RSS + fallo de red sin inventar) y CRUD de referencias de redes."""
    db_temporal = tmp_path / "test_tendencias_redes.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    rss_demo = (
        b"<?xml version='1.0' encoding='UTF-8'?>"
        b"<rss version='2.0'><channel><title>Feed</title>"
        b"<item><title>Bento Grids en 2026</title><link>https://ejemplo.com/bento</link>"
        b"<pubDate>Tue, 08 Dec 2026 10:00:00 GMT</pubDate>"
        b"<description><![CDATA[<p>Diseno modular para landings.</p>]]></description></item>"
        b"<item><title>SEO local</title><link>https://ejemplo.com/seo</link>"
        b"<pubDate>Mon, 07 Dec 2026 10:00:00 GMT</pubDate>"
        b"<description>Guia de marketing.</description></item>"
        b"</channel></rss>"
    )

    class _RespXml:
        def __init__(self, contenido: bytes) -> None:
            self._contenido = contenido

        def read(self, _n: int | None = None) -> bytes:
            return self._contenido if _n is None else self._contenido[:_n]

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

    monkeypatch.setattr(urllib.request, "urlopen", lambda _req, timeout=5: _RespXml(rss_demo))

    with TestClient(app) as cliente:
        r_tend = cliente.get("/api/diseno/tendencias", params={"q": "bento", "categoria": "diseno"})
        assert r_tend.status_code == 200
        datos = r_tend.json()
        assert len(datos["resultados"]) >= 1
        assert datos["resultados"][0]["fecha"] == "2026-12-08"
        assert datos["resultados"][0]["fuente"]
        assert all("bento" in r["titulo"].lower() for r in datos["resultados"])

        def _urlopen_error(_req, timeout=5):
            raise urllib.error.URLError("sin red")

        monkeypatch.setattr(urllib.request, "urlopen", _urlopen_error)
        r_off = cliente.get("/api/diseno/tendencias", params={"categoria": "marketing"})
        assert r_off.status_code == 200
        assert r_off.json()["resultados"] == []
        assert len(r_off.json()["errores_fuentes"]) >= 1

        r_yt = cliente.post(
            "/api/diseno/referencias-redes",
            json={"url": "https://www.youtube.com/@MapStudioDemo", "etiquetas": ["tutorial", "diseno"]},
        )
        assert r_yt.status_code == 201
        ref_yt = r_yt.json()["referencia"]
        assert ref_yt["plataforma"] == "youtube"
        assert ref_yt["nombre"] == "@MapStudioDemo"

        r_ig = cliente.post(
            "/api/diseno/referencias-redes",
            json={"url": "https://www.instagram.com/marca_demo/", "nombre": "Marca Demo"},
        )
        assert r_ig.status_code == 201
        assert r_ig.json()["referencia"]["plataforma"] == "instagram"

        assert cliente.post(
            "/api/diseno/referencias-redes",
            json={"url": "no-es-url"},
        ).status_code == 400

        lista_yt = cliente.get("/api/diseno/referencias-redes", params={"plataforma": "youtube"}).json()["referencias"]
        assert len(lista_yt) == 1
        assert lista_yt[0]["id"] == ref_yt["id"]

        r_del = cliente.delete(f"/api/diseno/referencias-redes/{ref_yt['id']}")
        assert r_del.status_code == 200
        assert r_del.json()["eliminada"] is True


def test_referentes_arquitectura_y_comparador(tmp_path: Path, monkeypatch) -> None:
    """Valida catalogo base, comparador con recomendacion y CRUD de referentes de arquitectura."""
    db_temporal = tmp_path / "test_arq_refs.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    with TestClient(app) as cliente:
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


def test_correcciones_auditoria_ia_local(tmp_path: Path) -> None:
    """Valida invariantes de seguridad y bordes corregidos tras la auditoria iterativa."""
    import pytest
    from Modulos.Codigo import explorador
    from Modulos.Referentes import ingestor

    (tmp_path / "demo.py").write_text("print('hola')\n", encoding="utf-8")
    res_vacio = explorador.generar_diff_archivo(str(tmp_path), "demo.py", buscar="", reemplazar="x")
    assert res_vacio["ok"] is False
    assert "vacio" in res_vacio["error"].lower()

    with pytest.raises(ValueError):
        ingestor.extraer_template_web("http://127.0.0.1:8765/")


def test_refinar_prompt_y_verificacion_cruzada(tmp_path: Path, monkeypatch) -> None:
    """Valida /api/chat/refinar (riesgo + plan seco) y /api/chat/verificar (cruzado en nube)."""
    from Modulos.Codigo import proveedores_ia

    db_temporal = tmp_path / "test_refinar.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    monkeypatch.setattr(
        proveedores_ia,
        "detectar_proveedores",
        lambda: {
            "ollama": {"disponible": True, "modo": "local", "detalle": "ok"},
            "gemini": {"disponible": True, "modo": "api", "detalle": "ok"},
            "claude": {"disponible": False, "modo": "no_configurado", "detalle": "no"},
        },
    )

    def _mock_ia(prov, prompt, modelo=None, sistema=None):
        if "refinador" in (sistema or "").lower():
            return {
                "ok": True,
                "proveedor": prov,
                "modelo": "gemini-2.0-flash",
                "respuesta": json.dumps(
                    {
                        "prompt_refinado": "Auditar autenticacion y endpoints criticos en Api/servidor.py.",
                        "preguntas": ["Incluye pruebas de regresion?"],
                        "plan_seco": ["1. Revisar endpoints", "2. Proponer diff"],
                        "redundancias_detectadas": ["Se repitio el objetivo dos veces."],
                    }
                ),
            }
        return {
            "ok": True,
            "proveedor": prov,
            "modelo": "gemini-2.0-flash",
            "respuesta": "[APROBADO] La respuesta cubre el borde sin inventar APIs.",
        }

    from Api import servidor as servidor_modulo

    monkeypatch.setattr(servidor_modulo, "_consultar_ia", _mock_ia)

    with TestClient(app) as cliente:
        r_ref = cliente.post(
            "/api/chat/refinar",
            json={"prompt": "Revisa la seguridad y autenticacion de Api/servidor.py"},
        )
        assert r_ref.status_code == 200
        d = r_ref.json()
        assert d["origen_ia"] is True
        assert d["enrutamiento"]["nivel_riesgo"] == "alto"
        assert d["enrutamiento"]["proveedor_recomendado"] == "gemini"
        assert len(d["plan_seco"]) == 2
        assert len(d["preguntas"]) == 1

        r_ver = cliente.post(
            "/api/chat/verificar",
            json={
                "prompt": "Revisa el endpoint",
                "respuesta": "El endpoint valida rutas correctamente.",
                "proveedor_origen": "ollama",
            },
        )
        assert r_ver.status_code == 200
        v = r_ver.json()
        assert v["ok"] is True
        assert v["verificador"] == "gemini"
        assert v["veredicto"] == "aprobado"


def test_motor_visual_ia_y_gemma_ojo(tmp_path: Path, monkeypatch) -> None:
    """Valida estado, generacion de foto/video en nube (Gemini) y analisis con Gemma 3 local."""
    import base64
    from Api import servidor as servidor_modulo
    from Modulos.Multimedia import generador_visual

    db_temporal = tmp_path / "test_visual.db"
    export_tmp = tmp_path / "Exportaciones"
    export_tmp.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "EXPORTACIONES", export_tmp)
    base_datos.inicializar_bd(db_temporal)

    monkeypatch.setattr(servidor_modulo, "_asegurar_ia", lambda: None)
    monkeypatch.setattr(generador_visual, "_comfyui_activo", lambda: False)
    monkeypatch.setattr(generador_visual, "_gemma_disponible", lambda: True)

    # Sin GEMINI_API_KEY debe devolver 503 claro
    monkeypatch.setattr(generador_visual, "_leer_gemini_api_key", lambda: "")
    with TestClient(app) as cliente:
        assert cliente.post("/api/multimedia/visual/imagen", json={"prompt": "Foto demo"}).status_code == 503
        assert cliente.post("/api/multimedia/visual/video", json={"prompt": "Video demo"}).status_code == 503

    # Con GEMINI_API_KEY y mocks de Imagen/Veo/Gemma
    monkeypatch.setattr(generador_visual, "_leer_gemini_api_key", lambda: "clave-test")
    png_b64 = base64.b64encode(b"\x89PNG\r\n\x1a\nDEMO").decode("ascii")

    def _mock_post(url: str, cuerpo: dict, cabeceras: dict, timeout: int = 90):
        if "imagen-3.0" in url:
            return {"predictions": [{"bytesBase64Encoded": png_b64}]}
        if "veo-2.0" in url:
            return {"name": "operations/veo-123"}
        if "/api/generate" in url:
            assert cuerpo["model"] == "gemma3:4b"
            assert len(cuerpo["images"]) == 1
            return {"response": "Composicion clara y buen contraste."}
        raise AssertionError(f"URL inesperada: {url}")

    monkeypatch.setattr(generador_visual, "_post_json", _mock_post)

    with TestClient(app) as cliente:
        est = cliente.get("/api/multimedia/visual/estado").json()
        assert est["gemini_nube"]["disponible"] is True
        assert est["gemma_vision_local"]["disponible"] is True

        r_img = cliente.post(
            "/api/multimedia/visual/imagen",
            json={"prompt": "Producto minimalista", "aspecto": "1:1"},
        )
        assert r_img.status_code == 200
        img_datos = r_img.json()
        assert img_datos["motor"] == "gemini_imagen"
        assert (export_tmp / img_datos["archivo"]).is_file()

        r_vid = cliente.post(
            "/api/multimedia/visual/video",
            json={"prompt": "Clip vertical producto", "aspecto": "9:16", "duracion_segundos": 5},
        )
        assert r_vid.status_code == 200
        assert r_vid.json()["operacion"] == "operations/veo-123"

        r_gemma = cliente.post(
            "/api/multimedia/visual/analizar-imagen",
            json={"nombre_archivo": img_datos["archivo"], "origen": "exportaciones"},
        )
        assert r_gemma.status_code == 200
        assert r_gemma.json()["modelo"] == "gemma3:4b"
        assert "contraste" in r_gemma.json()["analisis"].lower()

        assert cliente.post(
            "/api/multimedia/visual/analizar-imagen",
            json={"nombre_archivo": "../secreto.png", "origen": "exportaciones"},
        ).status_code == 400


def test_auditoria_incluye_cohesion_y_poda(tmp_path: Path, monkeypatch) -> None:
    """Verifica que la auto-auditoria evalua cohesion_y_poda (limite de vistas y huerfanos) y pasa."""
    from Modulos.Auditoria import auditor

    db_temporal = tmp_path / "test_cohesion.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    res = auditor.ejecutar_auto_auditoria(incluir_ui=False, analizar_con_ia=False)
    nombres = {c["nombre"]: c for c in res["checks"]}
    assert "cohesion_y_poda" in nombres
    assert nombres["cohesion_y_poda"]["ok"] is True, nombres["cohesion_y_poda"]["detalle"]


def test_vaciar_historial_chat(tmp_path: Path, monkeypatch) -> None:
    """Valida DELETE /api/chat/conversaciones para vaciar el historial."""
    db_temporal = tmp_path / "test_vaciar_hist.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    with TestClient(app) as cliente:
        cliente.post("/api/chat/conversaciones", json={"titulo": "Conv 1"})
        cliente.post("/api/chat/conversaciones", json={"titulo": "Conv 2"})
        assert len(cliente.get("/api/chat/conversaciones").json()["conversaciones"]) == 2

        r_del = cliente.delete("/api/chat/conversaciones")
        assert r_del.status_code == 200
        assert r_del.json()["eliminadas"] == 2
        assert cliente.get("/api/chat/conversaciones").json()["conversaciones"] == []


def test_asistente_acepta_modo_agente_en_slash(tmp_path: Path, monkeypatch) -> None:
    """Verifica que /api/codigo/asistente no devuelva 422 cuando recibe modo='agente'."""
    db_temporal = tmp_path / "test_slash_agente.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    with TestClient(app) as cliente:
        r = cliente.post(
            "/api/codigo/asistente",
            json={"mensaje": "/proveedores", "modo": "agente"},
        )
        assert r.status_code == 200
        assert r.json()["ok"] is True


def test_swarm_solo_local_y_fallback(monkeypatch) -> None:
    """Valida solo_local=True (ollama), nube Gemini <-> Claude, fallback cruzado y auto-seleccion."""
    from Modulos.Codigo import orquestador_swarm, proveedores_ia

    plan_local = orquestador_swarm.planificar_swarm("Mejorar CI", solo_local=True)
    assert plan_local["solo_local"] is True
    assert len(plan_local["plan"]) >= 2
    assert all(t["proveedor"] == "ollama" for t in plan_local["plan"])

    plan_nube = orquestador_swarm.planificar_swarm("Mejorar CI", solo_local=False)
    assert plan_nube["solo_local"] is False
    assert all(t["proveedor"] in ("gemini", "claude") for t in plan_nube["plan"])

    monkeypatch.setattr(
        proveedores_ia,
        "detectar_proveedores",
        lambda: {
            "ollama": {"disponible": True, "modo": "local"},
            "gemini": {"disponible": True, "modo": "cli"},
            "claude": {"disponible": True, "modo": "cli"},
        },
    )
    plan_nube_roles = {t["rol"]: t for t in orquestador_swarm.planificar_swarm("Mejorar CI", solo_local=False)["plan"]}
    assert plan_nube_roles["exploracion"]["modelo_sugerido"] == "gemini-4-carbon-medium"
    assert plan_nube_roles["frontend"]["modelo_sugerido"] == "gemini-4-neon-medium"
    assert plan_nube_roles["backend"]["modelo_sugerido"] == "sonnet"

    sel_cod = proveedores_ia.seleccionar_proveedor_automatico("Corrige bug en api python", solo_local=False)
    assert sel_cod["proveedor"] == "claude" and sel_cod["modelo"] == "sonnet"
    sel_arq = proveedores_ia.seleccionar_proveedor_automatico("Auditar seguridad y auth del backend", solo_local=False)
    assert sel_arq["proveedor"] == "claude" and sel_arq["modelo"] == "opus"
    sel_ui = proveedores_ia.seleccionar_proveedor_automatico("Mejora el diseno visual de la landing", solo_local=False)
    assert sel_ui["proveedor"] == "gemini" and sel_ui["modelo"] == "gemini-4-neon-medium"
    sel_red = proveedores_ia.seleccionar_proveedor_automatico("Resume este texto corto", solo_local=False)
    assert sel_red["proveedor"] == "gemini" and sel_red["modelo"] == "gemini-4-carbon-medium"
    assert "IA Local" in sel_red["motivo"]

    monkeypatch.setattr(proveedores_ia, "listar_modelos_ollama", lambda: [{"nombre": "qwen2.5:7b", "tamano_bytes": 1}])
    sel_comp = proveedores_ia.seleccionar_proveedor_automatico(
        "Resume esto", solo_local=False, usar_local_complemento=True
    )
    assert sel_comp["proveedor"] == "ollama"
    sel_comp_cod = proveedores_ia.seleccionar_proveedor_automatico(
        "Corrige bug en api python", solo_local=False, usar_local_complemento=True
    )
    assert sel_comp_cod["proveedor"] == "claude"

    plan_comp = {
        t["rol"]: t
        for t in orquestador_swarm.planificar_swarm(
            "Mejorar CI", solo_local=False, usar_local_complemento=True
        )["plan"]
    }
    assert plan_comp["exploracion"]["proveedor"] == "ollama"
    assert plan_comp["backend"]["proveedor"] == "claude"
    assert plan_comp["frontend"]["proveedor"] == "gemini"

    def fake_consultar(proveedor: str, prompt: str, modelo: str | None = None, sistema: str | None = None):
        if proveedor == "claude":
            return {"ok": False, "proveedor": proveedor, "modelo": "x", "respuesta": "", "error": "CLI fallo"}
        return {"ok": True, "proveedor": proveedor, "modelo": "gemini-2.0-flash", "respuesta": "Plan nube ok"}

    monkeypatch.setattr(proveedores_ia, "consultar_proveedor_ia", fake_consultar)
    plan_mixto = [
        {"id": "t1", "titulo": "Backend", "rol": "backend", "proveedor": "claude"},
        {"id": "t2", "titulo": "Frontend", "rol": "frontend", "proveedor": "gemini"},
    ]
    ejec = orquestador_swarm.ejecutar_swarm("Mejorar CI", plan=plan_mixto, ejecutar_ia=True, solo_local=False)
    assert ejec["ok"] is True
    assert ejec["completados"] == 2
    assert ejec["resultados"][0]["proveedor"] == "gemini"
    assert ejec["resultados"][0]["fallback_de"] == "claude"
    assert "Fallback desde claude" in ejec["resultados"][0]["aviso_fallback"]
    assert ejec["resultados"][1]["proveedor"] == "gemini"

    with TestClient(app) as cliente:
        r_plan = cliente.post(
            "/api/codigo/swarm/plan",
            json={"objetivo": "Mejorar CI", "solo_local": True},
        )
        assert r_plan.status_code == 200
        datos = r_plan.json()
        assert datos["solo_local"] is True
        assert all(t["proveedor"] == "ollama" for t in datos["plan"])


def test_auto_mejora_tres_partes_con_referentes(tmp_path: Path, monkeypatch) -> None:
    """Verifica Auto_Mejora en 3 partes (Documentacion, Backend, Frontend) cruzado con referentes."""
    db_temporal = tmp_path / "test_tres_partes.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    with TestClient(app) as cliente:
        r_ref = cliente.post(
            "/api/referentes",
            json={"nombre": "Godly", "origen": "https://godly.website", "tipo": "url", "etiquetas": ["ui", "saas"]},
        )
        assert r_ref.status_code == 201

        resp = cliente.post(
            "/api/codigo/asistente",
            json={"mensaje": "/auto_mejora", "modo": "plan", "proveedor": "auto"},
        )
        assert resp.status_code == 200
        cuerpo = resp.json()
        assert cuerpo["ok"] is True
        tp = cuerpo["datos"]["tres_partes"]
        assert tp["tipo_proyecto"] == "fullstack_local"
        assert "documentacion" in tp and "backend" in tp and "frontend" in tp
        assert tp["backend"]["arquitectura_recomendada"]["nombre"]
        assert any(r["nombre"] == "Godly" for r in tp["frontend"]["referentes_sugeridos"])


def test_catalogo_chat_skills_y_documentacion() -> None:
    """Valida GET /api/chat/catalogo, GET /api/documentacion/archivos y enrutamiento por modulo."""
    from Modulos.Codigo import skills_catalogo

    assert skills_catalogo.enrutar_modulo_chat("Revisa la documentacion y contratos")["modulo"] == "documentacion"
    assert skills_catalogo.enrutar_modulo_chat("Mejora los botones de React en el front")["modulo"] == "front"
    assert skills_catalogo.enrutar_modulo_chat("Corrige bug en endpoint FastAPI y SQLite")["modulo"] == "back"
    assert skills_catalogo.enrutar_modulo_chat("Crea campana de marketing y video")["modulo"] == "marketing"

    with TestClient(app) as cliente:
        r_cat = cliente.get("/api/chat/catalogo")
        assert r_cat.status_code == 200
        cat = r_cat.json()
        assert len(cat["funciones"]) >= 10
        assert isinstance(cat["skills"], list)

        r_docs = cliente.get("/api/documentacion/archivos")
        assert r_docs.status_code == 200
        archivos = r_docs.json()["archivos"]
        assert any(a["nombre"] == "1_PROGRAMA.md" for a in archivos)


def _proyecto_demo(tmp_path: Path) -> Path:
    (tmp_path / "Api").mkdir()
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    (tmp_path / "Api" / "mod.py").write_text("VALOR = 1\n", encoding="utf-8")
    return tmp_path


def test_aplicar_archivos_parche_y_rollback(tmp_path: Path, monkeypatch) -> None:
    """_aplicar_archivos aplica PARCHE unico, bloquea zonas protegidas y ejecutar_swarm revierte si falla la verificacion."""
    from Modulos.Codigo import orquestador_swarm as osw

    base = _proyecto_demo(tmp_path)
    texto = (
        "<<<PARCHE: Api/mod.py>>>\n<<<BUSCAR>>>\nVALOR = 1\n<<<REEMPLAZAR>>>\nVALOR = 2\n<<<FIN_PARCHE>>>\n"
        "<<<ARCHIVO: Api/nuevo.py>>>\nX = 1\n<<<FIN_ARCHIVO>>>\n"
        "<<<ARCHIVO: Datos/malo.txt>>>\nno\n<<<FIN_ARCHIVO>>>\n"
        "<<<ARCHIVO: ../fuera.py>>>\nno\n<<<FIN_ARCHIVO>>>\n"
    )
    originales: dict = {}
    escritos = osw._aplicar_archivos(str(base), texto, originales)
    assert sorted(escritos) == ["Api/mod.py", "Api/nuevo.py"]
    assert (base / "Api" / "mod.py").read_text(encoding="utf-8") == "VALOR = 2\n"
    assert originales == {"Api/mod.py": "VALOR = 1\n", "Api/nuevo.py": None}
    assert not (base / "Datos").exists() and not (tmp_path.parent / "fuera.py").exists()

    # rollback por verificacion fallida dentro de ejecutar_swarm
    (base / "Api" / "mod.py").write_text("VALOR = 1\n", encoding="utf-8")
    (base / "Api" / "nuevo.py").unlink()
    monkeypatch.setattr(osw.proveedores_ia, "detectar_proveedores", lambda: {})
    monkeypatch.setattr(osw.proveedores_ia, "consultar_proveedor_ia", lambda p, pr, m=None, *a: {"ok": True, "respuesta": texto})
    monkeypatch.setattr(osw, "_verificar_cambios", lambda b, e, o=None: {"ok": False, "revertido": False, "errores": ["ruff: boom"]})
    plan = [{"id": "t1", "titulo": "t", "rol": "backend", "proveedor": "claude", "archivos_objetivo": ["Api/"]}]
    res = osw.ejecutar_swarm("mejora", str(base), plan=plan, aplicar_archivos=True)
    assert res["verificacion"] == {"ok": False, "revertido": True, "errores": ["ruff: boom"]}
    assert res["archivos_escritos"] == []
    assert (base / "Api" / "mod.py").read_text(encoding="utf-8") == "VALOR = 1\n"
    assert not (base / "Api" / "nuevo.py").exists()


def test_asistente_auto_mejora_swarm_aplica_en_raiz_vacia(tmp_path: Path, monkeypatch) -> None:
    """/auto_mejora modo swarm + aplicar_archivos con ruta vacia usa rutas.RAIZ (mockeada) y aplica el parche."""
    from Modulos.Auditoria import auditor
    from Modulos.Codigo import orquestador_swarm as osw

    base = _proyecto_demo(tmp_path)
    monkeypatch.setattr(rutas, "RAIZ", base)
    monkeypatch.setattr(auditor, "_correr", lambda comando, cwd, timeout, shell=False: (True, "ok"))
    monkeypatch.setattr(osw, "_verificar_cambios", lambda b, e, o=None: {"ok": True, "revertido": False, "errores": []})
    parche = "<<<PARCHE: Api/mod.py>>>\n<<<BUSCAR>>>\nVALOR = 1\n<<<REEMPLAZAR>>>\nVALOR = 3\n<<<FIN_PARCHE>>>"
    monkeypatch.setattr(osw.proveedores_ia, "consultar_proveedor_ia", lambda p, pr, m=None, *a: {"ok": True, "respuesta": parche})
    with TestClient(app) as cliente:
        r = cliente.post(
            "/api/codigo/asistente",
            json={"mensaje": "/auto_mejora", "modo": "swarm", "aplicar_archivos": True},
        )
    assert r.status_code == 200, r.text
    swarm = r.json()["datos"]["swarm"]
    assert "Api/mod.py" in swarm["archivos_escritos"]
    assert swarm["verificacion"]["ok"] is True
    assert (base / "Api" / "mod.py").read_text(encoding="utf-8") == "VALOR = 3\n"


def test_swarm_aislamiento_git_worktree_exito_y_fallo(tmp_path: Path, monkeypatch) -> None:
    """ejecutar_swarm aisla ediciones en git worktree cuando la base es repo git: mergea si pasa y limpia si falla."""
    import subprocess
    from Modulos.Codigo import orquestador_swarm as osw

    base = _proyecto_demo(tmp_path)
    for cmd in (
        ["git", "init"],
        ["git", "config", "user.name", "Test"],
        ["git", "config", "user.email", "test@local"],
        ["git", "add", "-A"],
        ["git", "commit", "-m", "init"],
    ):
        subprocess.run(cmd, cwd=base, check=True, capture_output=True, text=True)

    monkeypatch.setattr(osw.proveedores_ia, "detectar_proveedores", lambda: {})
    plan = [{"id": "t1", "titulo": "t", "rol": "backend", "proveedor": "claude", "archivos_objetivo": ["Api/"]}]

    # 1) Exito: aplica en worktree, verifica, hace commit + merge y limpia worktree/rama
    parche_ok = "<<<PARCHE: Api/mod.py>>>\n<<<BUSCAR>>>\nVALOR = 1\n<<<REEMPLAZAR>>>\nVALOR = 2\n<<<FIN_PARCHE>>>"
    monkeypatch.setattr(osw.proveedores_ia, "consultar_proveedor_ia", lambda p, pr, m=None, *a: {"ok": True, "respuesta": parche_ok})
    monkeypatch.setattr(osw, "_verificar_cambios", lambda b, e, o=None: {"ok": True, "revertido": False, "errores": []})
    res_ok = osw.ejecutar_swarm("mejora git", str(base), plan=plan, aplicar_archivos=True)
    assert res_ok["verificacion"]["aislado_git"] is True
    assert res_ok["verificacion"]["ok"] is True
    assert res_ok["verificacion"]["mergeado"] is True
    assert (base / "Api" / "mod.py").read_text(encoding="utf-8") == "VALOR = 2\n"

    # 2) Fallo: verifica en worktree falla, limpia worktree y rama, base intacta
    parche_mal = "<<<PARCHE: Api/mod.py>>>\n<<<BUSCAR>>>\nVALOR = 2\n<<<REEMPLAZAR>>>\nVALOR = 99\n<<<FIN_PARCHE>>>"
    monkeypatch.setattr(osw.proveedores_ia, "consultar_proveedor_ia", lambda p, pr, m=None, *a: {"ok": True, "respuesta": parche_mal})
    monkeypatch.setattr(osw, "_verificar_cambios", lambda b, e, o=None: {"ok": False, "revertido": False, "errores": ["ruff: err"]})
    res_fail = osw.ejecutar_swarm("mejora git fallo", str(base), plan=plan, aplicar_archivos=True)
    assert res_fail["verificacion"]["aislado_git"] is True
    assert res_fail["verificacion"]["ok"] is False
    assert res_fail["verificacion"]["revertido"] is True
    assert res_fail["archivos_escritos"] == []
    assert (base / "Api" / "mod.py").read_text(encoding="utf-8") == "VALOR = 2\n"
    ramas = subprocess.run(["git", "branch", "--list", "automejora-*"], cwd=base, capture_output=True, text=True).stdout.strip()
    assert ramas == ""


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

    with TestClient(app) as cliente:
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
        resp_auto = cliente.post("/api/codigo/auto-analizar", json={"ruta_app": str(proyecto), "usar_ia": False})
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

    with TestClient(app) as cliente:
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

    with TestClient(app) as cliente:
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

    with TestClient(app) as cliente:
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





