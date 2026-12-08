"""Publicacion multi-canal (Meta FB/IG/WhatsApp, YouTube, TikTok y n8n)."""

import json
import os
from pathlib import Path
from typing import Any
import urllib.error
import urllib.request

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


def _construir_solicitud(
    canal: str,
    titulo: str,
    copy: str,
    ruta_archivo: str | None,
    destino: str | None,
    entorno: dict[str, str],
) -> tuple[str, dict[str, Any], dict[str, str]]:
    """Construye URL destino, payload_previsto (sin secretos) y cabeceras."""
    texto_unido = f"{titulo}\n\n{copy}".strip() if titulo else copy
    cabeceras = {"Content-Type": "application/json"}

    if canal == "whatsapp":
        phone_id = entorno.get("WA_PHONE_NUMBER_ID", "").strip()
        destinatario = (destino or entorno.get("WA_DESTINO_DEFAULT", "")).strip()
        url = f"https://graph.facebook.com/v21.0/{phone_id}/messages"
        payload: dict[str, Any] = {
            "messaging_product": "whatsapp",
            "to": destinatario,
            "type": "text",
            "text": {"body": texto_unido},
        }
        token = entorno.get("META_ACCESS_TOKEN", "").strip()
        if token:
            cabeceras["Authorization"] = f"Bearer {token}"
        return url, payload, cabeceras

    if canal == "facebook":
        page_id = entorno.get("META_PAGE_ID", "").strip()
        url = f"https://graph.facebook.com/v21.0/{page_id}/feed"
        payload = {"message": texto_unido}
        if ruta_archivo:
            payload["ruta_archivo"] = ruta_archivo
        token = entorno.get("META_ACCESS_TOKEN", "").strip()
        if token:
            cabeceras["Authorization"] = f"Bearer {token}"
        return url, payload, cabeceras

    if canal == "instagram":
        ig_user_id = entorno.get("META_IG_USER_ID", "").strip()
        url = f"https://graph.facebook.com/v21.0/{ig_user_id}/media"
        payload = {
            "caption": texto_unido,
            "media_type": "IMAGE" if ruta_archivo else "TEXT",
        }
        if ruta_archivo:
            payload["ruta_archivo"] = ruta_archivo
        token = entorno.get("META_ACCESS_TOKEN", "").strip()
        if token:
            cabeceras["Authorization"] = f"Bearer {token}"
        return url, payload, cabeceras

    if canal == "youtube":
        url = "https://www.googleapis.com/youtube/v3/videos?part=snippet,status"
        payload = {
            "snippet": {"title": titulo, "description": copy},
            "status": {"privacyStatus": "private"},
        }
        if ruta_archivo:
            payload["ruta_archivo"] = ruta_archivo
        token = entorno.get("YOUTUBE_ACCESS_TOKEN", "").strip()
        if token:
            cabeceras["Authorization"] = f"Bearer {token}"
        return url, payload, cabeceras

    if canal == "tiktok":
        url = "https://open.tiktokapis.com/v2/post/publish/video/init/"
        payload = {
            "post_info": {
                "title": (titulo or copy)[:150],
                "privacy_level": "SELF_ONLY",
            },
            "source_info": {"source": "FILE_UPLOAD"},
        }
        if ruta_archivo:
            payload["ruta_archivo"] = ruta_archivo
        token = entorno.get("TIKTOK_ACCESS_TOKEN", "").strip()
        if token:
            cabeceras["Authorization"] = f"Bearer {token}"
        return url, payload, cabeceras

    url = entorno.get("N8N_WEBHOOK_URL", "").strip()
    payload = {
        "canal": "n8n",
        "titulo": titulo,
        "copy": copy,
        "ruta_archivo": ruta_archivo,
        "destino": destino,
    }
    return url, payload, cabeceras


def publicar_en_canal(
    canal: str,
    titulo: str,
    copy: str,
    ruta_archivo: str | None = None,
    destino: str | None = None,
    simular: bool = False,
) -> dict[str, Any]:
    """Publica o simula una publicacion en el canal indicado."""
    if canal not in CANALES_SOPORTADOS:
        raise ValueError(
            f"Canal invalido '{canal}'. Soportados: {', '.join(CANALES_SOPORTADOS)}"
        )

    entorno = _leer_entorno()
    configurado = _canal_configurado(canal, entorno)
    url, payload_previsto, cabeceras = _construir_solicitud(
        canal=canal,
        titulo=titulo,
        copy=copy,
        ruta_archivo=ruta_archivo,
        destino=destino,
        entorno=entorno,
    )

    if simular or not configurado:
        return {
            "enviado": False,
            "estado": "simulado" if simular else "sin_credenciales",
            "canal": canal,
            "payload_previsto": payload_previsto,
        }

    cuerpo = json.dumps(payload_previsto, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=cuerpo, headers=cabeceras, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=20.0) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                datos_resp: Any = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                datos_resp = {"raw": raw}
            return {
                "enviado": True,
                "estado": "enviado",
                "canal": canal,
                "codigo_http": resp.status,
                "respuesta": datos_resp,
                "payload_previsto": payload_previsto,
            }
    except urllib.error.HTTPError as exc:
        detalle = exc.read().decode("utf-8", errors="replace")
        return {
            "enviado": False,
            "estado": "error_http",
            "canal": canal,
            "codigo_http": exc.code,
            "detalle": detalle[:500],
            "payload_previsto": payload_previsto,
        }
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return {
            "enviado": False,
            "estado": "error_red",
            "canal": canal,
            "detalle": str(exc),
            "payload_previsto": payload_previsto,
        }
