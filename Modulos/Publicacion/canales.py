"""Publicacion multi-canal (Meta FB/IG/WhatsApp, YouTube, TikTok y n8n) con subida de archivos."""

import json
import os
from pathlib import Path
import time
from typing import Any, BinaryIO
import urllib.error
import urllib.request
import uuid

from Backend import rutas

CANALES_SOPORTADOS = (
    "facebook",
    "instagram",
    "whatsapp",
    "youtube",
    "tiktok",
    "n8n",
)

_METODOS_CANAL = {
    "facebook": "Meta Graph API v21.0",
    "instagram": "Meta Graph API v21.0",
    "whatsapp": "WhatsApp Cloud API v21.0",
    "youtube": "YouTube Data API v3",
    "tiktok": "TikTok Content Posting API v2",
    "n8n": "Webhook HTTP POST",
}

_VARIABLES_POR_CANAL = {
    "facebook": ("META_ACCESS_TOKEN", "META_PAGE_ID"),
    "instagram": ("META_ACCESS_TOKEN", "META_IG_USER_ID"),
    "whatsapp": ("META_ACCESS_TOKEN", "WA_PHONE_NUMBER_ID"),
    "youtube": ("YOUTUBE_ACCESS_TOKEN",),
    "tiktok": ("TIKTOK_ACCESS_TOKEN",),
    "n8n": ("N8N_WEBHOOK_URL",),
}

_GRAPH = "https://graph.facebook.com/v21.0"
CRLF = chr(13) + chr(10)
_IMAGENES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
_VIDEOS = {".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm"}
_MAX_BYTES = 256 * 1024 * 1024
_TROZO_TIKTOK = 32 * 1024 * 1024  # TikTok: trozos de 5 a 64 MB (el ultimo puede llegar a 128 MB)
_ESPERA_INSTAGRAM = (3.0, 20)  # (segundos entre consultas, intentos) del procesado del Reel
_CANALES_CON_ARCHIVO_OBLIGATORIO = ("instagram", "youtube", "tiktok")


class _ErrorPublicacion(Exception):
    """Fallo HTTP o de red durante un paso de la publicacion."""

    def __init__(self, estado: str, detalle: str, codigo: int | None = None) -> None:
        super().__init__(detalle)
        self.estado = estado
        self.detalle = detalle
        self.codigo = codigo


def _parsear_env_local(ruta_env: Path) -> dict[str, str]:
    """Lee un archivo .env simple (clave=valor) sin dependencias externas."""
    valores: dict[str, str] = {}
    if not ruta_env.is_file():
        return valores
    try:
        contenido = ruta_env.read_text(encoding="utf-8")
    except OSError:
        return valores

    for linea in contenido.splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith("#") or "=" not in limpia:
            continue
        clave, valor = limpia.split("=", 1)
        clave = clave.strip()
        valor = valor.strip().strip('"').strip("'")
        if clave:
            valores[clave] = valor
    return valores


def _leer_entorno() -> dict[str, str]:
    """Combina .env en rutas.RAIZ con os.environ (prioridad a os.environ)."""
    entorno = _parsear_env_local(rutas.RAIZ / ".env")
    for clave, valor in os.environ.items():
        entorno[clave] = valor
    return entorno


def _canal_configurado(canal: str, entorno: dict[str, str]) -> bool:
    """Indica si el canal cuenta con todas sus variables requeridas no vacias."""
    requeridas = _VARIABLES_POR_CANAL.get(canal, ())
    return all(bool(entorno.get(var, "").strip()) for var in requeridas)


def estado_canales() -> dict[str, dict[str, Any]]:
    """Devuelve el estado de configuracion de cada canal sin exponer secretos."""
    entorno = _leer_entorno()
    return {
        canal: {
            "configurado": _canal_configurado(canal, entorno),
            "metodo": _METODOS_CANAL[canal],
        }
        for canal in CANALES_SOPORTADOS
    }


# --- Archivo adjunto -------------------------------------------------------------------------


def _resolver_archivo(canal: str, ruta_archivo: str | None) -> dict[str, Any] | None:
    """Valida el adjunto y lo describe; solo acepta archivos de Exportaciones (o una URL https en FB/IG).

    Restringir la carpeta evita que la API suba a una red social cualquier archivo del disco.
    """
    ruta_texto = (ruta_archivo or "").strip()
    if not ruta_texto:
        return None
    if canal == "n8n":
        return {"tipo": "ruta", "nombre": ruta_texto}

    if ruta_texto.lower().startswith(("http://", "https://")):
        if canal not in ("facebook", "instagram"):
            raise ValueError(f"El canal {canal} requiere un archivo local en Exportaciones, no una URL.")
        if not ruta_texto.lower().startswith("https://"):
            raise ValueError("La URL publica del archivo debe ser https.")
        sufijo = Path(ruta_texto.split("?")[0]).suffix.lower()
        tipo = "video" if sufijo in _VIDEOS else "imagen"
        return {"tipo": tipo, "url": ruta_texto, "nombre": ruta_texto.rsplit("/", 1)[-1][:80]}

    ruta = Path(ruta_texto).resolve()
    carpeta = rutas.EXPORTACIONES.resolve()
    if carpeta not in ruta.parents:
        raise ValueError("El archivo debe estar dentro de la carpeta de exportaciones de Map_Studio.")
    if not ruta.is_file():
        raise ValueError(f"No existe el archivo a publicar: {ruta.name}")
    sufijo = ruta.suffix.lower()
    if sufijo in _IMAGENES:
        tipo, mime = "imagen", _IMAGENES[sufijo]
    elif sufijo in _VIDEOS:
        tipo, mime = "video", _VIDEOS[sufijo]
    else:
        raise ValueError("Formato no soportado: usa png, jpg o webp (imagen) o mp4, mov o webm (video).")
    tamano = ruta.stat().st_size
    if tamano > _MAX_BYTES:
        raise ValueError(f"El archivo supera el maximo de {_MAX_BYTES // (1024 * 1024)} MB.")
    return {"tipo": tipo, "mime": mime, "ruta": ruta, "nombre": ruta.name, "bytes": tamano}


def _validar_compatibilidad(canal: str, adjunto: dict[str, Any] | None) -> None:
    """Rechaza combinaciones que la API del canal no admite."""
    if adjunto is None or adjunto["tipo"] == "ruta":
        return
    tipo = adjunto["tipo"]
    if canal in ("youtube", "tiktok") and tipo != "video":
        raise ValueError(f"{canal} solo publica video (mp4, mov o webm).")
    if canal == "instagram":
        if tipo == "imagen" and "url" not in adjunto:
            raise ValueError(
                "Instagram no admite subir imagenes locales: pasa una URL https publica o publica un video (Reel)."
            )
        if adjunto.get("mime") == "image/webp":
            raise ValueError("Instagram no admite webp: usa png o jpg.")


def _info_publica(adjunto: dict[str, Any] | None) -> dict[str, Any] | None:
    """Descripcion del adjunto para el payload previsto (sin rutas completas)."""
    if adjunto is None:
        return None
    return {clave: adjunto[clave] for clave in ("tipo", "nombre", "bytes") if clave in adjunto}


# --- HTTP ------------------------------------------------------------------------------------


def _solicitar(
    url: str,
    cuerpo: bytes | BinaryIO | None = None,
    cabeceras: dict[str, str] | None = None,
    metodo: str = "POST",
    timeout: float = 30.0,
) -> tuple[Any, dict[str, str]]:
    """Una llamada HTTP; devuelve (JSON o {'raw': texto}, cabeceras) o lanza _ErrorPublicacion."""
    req = urllib.request.Request(url, data=cuerpo, headers=cabeceras or {}, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            crudo = resp.read().decode("utf-8", errors="replace")
            try:
                datos: Any = json.loads(crudo) if crudo else {}
            except json.JSONDecodeError:
                datos = {"raw": crudo[:500]}
            return datos, {clave.lower(): valor for clave, valor in resp.headers.items()}
    except urllib.error.HTTPError as exc:
        detalle = exc.read().decode("utf-8", errors="replace")
        raise _ErrorPublicacion("error_http", detalle[:500], exc.code) from exc
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise _ErrorPublicacion("error_red", str(exc)) from exc


def _json(url: str, payload: dict[str, Any], cabeceras: dict[str, str], metodo: str = "POST") -> Any:
    cuerpo = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    datos, _ = _solicitar(url, cuerpo, {**cabeceras, "Content-Type": "application/json"}, metodo)
    return datos


def _multipart(campos: dict[str, str], campo_archivo: str, adjunto: dict[str, Any]) -> tuple[bytes, str]:
    """Cuerpo multipart/form-data en memoria (los archivos estan limitados a _MAX_BYTES)."""
    limite = uuid.uuid4().hex
    nombre = str(adjunto["nombre"]).replace('"', "_")
    partes: list[bytes] = []
    for clave, valor in campos.items():
        partes.append(
            f'--{limite}{CRLF}Content-Disposition: form-data; name="{clave}"{CRLF}{CRLF}{valor}{CRLF}'.encode("utf-8")
        )
    partes.append(
        (
            f'--{limite}{CRLF}Content-Disposition: form-data; name="{campo_archivo}"; filename="{nombre}"{CRLF}'
            f"Content-Type: {adjunto['mime']}{CRLF}{CRLF}"
        ).encode("utf-8")
    )
    partes.append(adjunto["ruta"].read_bytes())
    partes.append(f"{CRLF}--{limite}--{CRLF}".encode("utf-8"))
    return b"".join(partes), f"multipart/form-data; boundary={limite}"


def _subir_multipart(url: str, campos: dict[str, str], campo_archivo: str, adjunto: dict[str, Any], aut: dict[str, str]) -> Any:
    cuerpo, tipo = _multipart(campos, campo_archivo, adjunto)
    datos, _ = _solicitar(url, cuerpo, {**aut, "Content-Type": tipo}, timeout=600.0)
    return datos


# --- Canales ---------------------------------------------------------------------------------


def _texto(titulo: str, copy: str) -> str:
    return f"{titulo}\n\n{copy}".strip() if titulo else copy


def _publicar_facebook(entorno, titulo, copy, adjunto, destino) -> dict[str, Any]:
    pagina = entorno["META_PAGE_ID"].strip()
    aut = {"Authorization": f"Bearer {entorno['META_ACCESS_TOKEN'].strip()}"}
    texto = _texto(titulo, copy)
    base = f"{_GRAPH}/{pagina}"
    if adjunto is None:
        return _json(f"{base}/feed", {"message": texto}, aut)
    if "url" in adjunto:
        if adjunto["tipo"] == "video":
            return _json(f"{base}/videos", {"file_url": adjunto["url"], "description": texto}, aut)
        return _json(f"{base}/photos", {"url": adjunto["url"], "caption": texto}, aut)
    if adjunto["tipo"] == "video":
        return _subir_multipart(f"{base}/videos", {"description": texto, "title": titulo}, "source", adjunto, aut)
    return _subir_multipart(f"{base}/photos", {"caption": texto}, "source", adjunto, aut)


def _esperar_reel(contenedor: str, aut: dict[str, str]) -> None:
    """Consulta el procesado del Reel hasta FINISHED (Instagram no deja publicar antes)."""
    segundos, intentos = _ESPERA_INSTAGRAM
    for _ in range(intentos):
        datos, _cab = _solicitar(f"{_GRAPH}/{contenedor}?fields=status_code", cabeceras=aut, metodo="GET")
        estado = str(datos.get("status_code", ""))
        if estado == "FINISHED":
            return
        if estado in ("ERROR", "EXPIRED"):
            raise _ErrorPublicacion("error_http", f"Instagram no pudo procesar el video ({estado}).")
        time.sleep(segundos)
    raise _ErrorPublicacion("error_red", "Instagram tardo demasiado en procesar el video; reintenta mas tarde.")


def _publicar_instagram(entorno, titulo, copy, adjunto, destino) -> dict[str, Any]:
    usuario = entorno["META_IG_USER_ID"].strip()
    token = entorno["META_ACCESS_TOKEN"].strip()
    aut = {"Authorization": f"Bearer {token}"}
    texto = _texto(titulo, copy)
    base = f"{_GRAPH}/{usuario}"
    if adjunto["tipo"] == "imagen":
        contenedor = _json(f"{base}/media", {"image_url": adjunto["url"], "caption": texto}, aut)["id"]
    elif "url" in adjunto:
        contenedor = _json(f"{base}/media", {"media_type": "REELS", "video_url": adjunto["url"], "caption": texto}, aut)["id"]
    else:
        contenedor = _json(
            f"{base}/media", {"media_type": "REELS", "upload_type": "resumable", "caption": texto}, aut
        )["id"]
        with adjunto["ruta"].open("rb") as archivo:
            _solicitar(
                f"https://rupload.facebook.com/ig-api-upload/v21.0/{contenedor}",
                archivo,
                {
                    "Authorization": f"OAuth {token}",
                    "offset": "0",
                    "file_size": str(adjunto["bytes"]),
                    "Content-Length": str(adjunto["bytes"]),
                },
                timeout=600.0,
            )
    if adjunto["tipo"] == "video":
        _esperar_reel(contenedor, aut)
    return _json(f"{base}/media_publish", {"creation_id": contenedor}, aut)


def _publicar_whatsapp(entorno, titulo, copy, adjunto, destino) -> dict[str, Any]:
    telefono = entorno["WA_PHONE_NUMBER_ID"].strip()
    aut = {"Authorization": f"Bearer {entorno['META_ACCESS_TOKEN'].strip()}"}
    para = (destino or entorno.get("WA_DESTINO_DEFAULT", "")).strip()
    if not para:
        raise ValueError("WhatsApp requiere un destinatario (campo destino o WA_DESTINO_DEFAULT).")
    texto = _texto(titulo, copy)
    mensaje: dict[str, Any] = {"messaging_product": "whatsapp", "to": para}
    if adjunto is None:
        mensaje.update({"type": "text", "text": {"body": texto}})
    else:
        subido = _subir_multipart(
            f"{_GRAPH}/{telefono}/media",
            {"messaging_product": "whatsapp", "type": adjunto["mime"]},
            "file",
            adjunto,
            aut,
        )
        tipo = "image" if adjunto["tipo"] == "imagen" else "video"
        mensaje.update({"type": tipo, tipo: {"id": subido["id"], "caption": texto}})
    return _json(f"{_GRAPH}/{telefono}/messages", mensaje, aut)


def _publicar_youtube(entorno, titulo, copy, adjunto, destino) -> dict[str, Any]:
    aut = {"Authorization": f"Bearer {entorno['YOUTUBE_ACCESS_TOKEN'].strip()}"}
    metadatos = {"snippet": {"title": titulo, "description": copy}, "status": {"privacyStatus": "private"}}
    _, cabeceras = _solicitar(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        json.dumps(metadatos, ensure_ascii=False).encode("utf-8"),
        {
            **aut,
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(adjunto["bytes"]),
            "X-Upload-Content-Type": adjunto["mime"],
        },
    )
    sesion = cabeceras.get("location")
    if not sesion:
        raise _ErrorPublicacion("error_http", "YouTube no devolvio la URL de subida.")
    with adjunto["ruta"].open("rb") as archivo:
        datos, _ = _solicitar(
            sesion,
            archivo,
            {"Content-Type": adjunto["mime"], "Content-Length": str(adjunto["bytes"])},
            metodo="PUT",
            timeout=1800.0,
        )
    return datos


def _publicar_tiktok(entorno, titulo, copy, adjunto, destino) -> dict[str, Any]:
    aut = {"Authorization": f"Bearer {entorno['TIKTOK_ACCESS_TOKEN'].strip()}"}
    total = adjunto["bytes"]
    trozo = total if total <= 64 * 1024 * 1024 else _TROZO_TIKTOK
    cantidad = max(total // trozo, 1)  # el ultimo trozo absorbe el resto
    inicio = _json(
        "https://open.tiktokapis.com/v2/post/publish/video/init/",
        {
            "post_info": {"title": (titulo or copy)[:150], "privacy_level": "SELF_ONLY"},
            "source_info": {
                "source": "FILE_UPLOAD",
                "video_size": total,
                "chunk_size": trozo,
                "total_chunk_count": cantidad,
            },
        },
        aut,
    )
    datos = inicio.get("data") or {}
    url_subida = datos.get("upload_url")
    if not url_subida:
        raise _ErrorPublicacion("error_http", f"TikTok no devolvio upload_url: {json.dumps(inicio)[:300]}")
    with adjunto["ruta"].open("rb") as archivo:
        for indice in range(cantidad):
            ultimo = indice == cantidad - 1
            bloque = archivo.read(total - indice * trozo if ultimo else trozo)
            desde = indice * trozo
            _solicitar(
                url_subida,
                bloque,
                {
                    "Content-Type": adjunto["mime"],
                    "Content-Length": str(len(bloque)),
                    "Content-Range": f"bytes {desde}-{desde + len(bloque) - 1}/{total}",
                },
                metodo="PUT",
                timeout=600.0,
            )
    return {"publish_id": datos.get("publish_id"), "estado_tiktok": "subido"}


def _publicar_n8n(entorno, titulo, copy, adjunto, destino) -> dict[str, Any]:
    payload = {
        "canal": "n8n",
        "titulo": titulo,
        "copy": copy,
        "ruta_archivo": adjunto["nombre"] if adjunto else None,
        "destino": destino,
    }
    return _json(entorno["N8N_WEBHOOK_URL"].strip(), payload, {})


_PUBLICADORES = {
    "facebook": _publicar_facebook,
    "instagram": _publicar_instagram,
    "whatsapp": _publicar_whatsapp,
    "youtube": _publicar_youtube,
    "tiktok": _publicar_tiktok,
    "n8n": _publicar_n8n,
}

_PASOS = {
    "facebook": "POST /{page}/feed (texto) o /photos o /videos (multipart con el archivo)",
    "instagram": "POST /{ig}/media (contenedor; Reel: subida resumable a rupload) y POST /{ig}/media_publish",
    "whatsapp": "POST /{phone}/media (si hay archivo) y POST /{phone}/messages",
    "youtube": "POST subida resumable (metadatos) y PUT del archivo a la URL de sesion",
    "tiktok": "POST /post/publish/video/init/ y PUT del archivo por trozos a upload_url",
    "n8n": "POST al webhook configurado",
}


def _payload_previsto(canal, titulo, copy, adjunto, destino, entorno) -> dict[str, Any]:
    """Resumen de lo que se enviaria (sin secretos ni rutas completas)."""
    texto = _texto(titulo, copy)
    info = _info_publica(adjunto)
    if canal == "whatsapp":
        para = (destino or entorno.get("WA_DESTINO_DEFAULT", "")).strip()
        tipo = "text" if adjunto is None else ("image" if adjunto["tipo"] == "imagen" else "video")
        payload: dict[str, Any] = {"messaging_product": "whatsapp", "to": para, "type": tipo}
        if adjunto is None:
            payload["text"] = {"body": texto}
        else:
            payload["caption"] = texto
    elif canal == "facebook":
        payload = {"message": texto}
    elif canal == "instagram":
        payload = {"caption": texto, "media_type": "IMAGE" if adjunto and adjunto["tipo"] == "imagen" else "REELS"}
    elif canal == "youtube":
        payload = {"snippet": {"title": titulo, "description": copy}, "status": {"privacyStatus": "private"}}
    elif canal == "tiktok":
        payload = {"post_info": {"title": (titulo or copy)[:150], "privacy_level": "SELF_ONLY"}}
    else:
        payload = {"canal": "n8n", "titulo": titulo, "copy": copy, "ruta_archivo": info and info["nombre"], "destino": destino}
    if canal != "n8n":
        payload["archivo"] = info
        payload["pasos"] = _PASOS[canal]
    return payload


def publicar_en_canal(
    canal: str,
    titulo: str,
    copy: str,
    ruta_archivo: str | None = None,
    destino: str | None = None,
    simular: bool = False,
) -> dict[str, Any]:
    """Publica o simula una publicacion en el canal indicado, subiendo el archivo si lo hay."""
    if canal not in CANALES_SOPORTADOS:
        raise ValueError(
            f"Canal invalido '{canal}'. Soportados: {', '.join(CANALES_SOPORTADOS)}"
        )

    entorno = _leer_entorno()
    adjunto = _resolver_archivo(canal, ruta_archivo)
    _validar_compatibilidad(canal, adjunto)
    previsto = _payload_previsto(canal, titulo, copy, adjunto, destino, entorno)

    if simular or not _canal_configurado(canal, entorno):
        return {
            "enviado": False,
            "estado": "simulado" if simular else "sin_credenciales",
            "canal": canal,
            "payload_previsto": previsto,
        }

    if adjunto is None and canal in _CANALES_CON_ARCHIVO_OBLIGATORIO:
        raise ValueError(f"{canal} requiere un archivo (imagen o video) para publicar.")

    try:
        respuesta = _PUBLICADORES[canal](entorno, titulo, copy, adjunto, destino)
    except _ErrorPublicacion as exc:
        resultado = {
            "enviado": False,
            "estado": exc.estado,
            "canal": canal,
            "detalle": exc.detalle,
            "payload_previsto": previsto,
        }
        if exc.codigo is not None:
            resultado["codigo_http"] = exc.codigo
        return resultado
    return {
        "enviado": True,
        "estado": "enviado",
        "canal": canal,
        "respuesta": respuesta,
        "payload_previsto": previsto,
    }
