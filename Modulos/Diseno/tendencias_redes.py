"""Busqueda de tendencias de diseno/marketing (RSS/Atom) y referencias de redes por URL."""

from datetime import datetime
from email.utils import parsedate_to_datetime
import json
from pathlib import Path
import re
from typing import Any
import urllib.error
import urllib.request
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

from Backend import base_datos

FUENTES_TENDENCIAS: tuple[tuple[str, str, str], ...] = (
    ("Smashing Magazine", "diseno", "https://www.smashingmagazine.com/feed/"),
    ("CSS-Tricks", "diseno", "https://css-tricks.com/feed/"),
    ("Codrops", "diseno", "https://tympanus.net/codrops/feed/"),
    ("HubSpot Marketing", "marketing", "https://blog.hubspot.com/marketing/rss.xml"),
    ("Search Engine Journal", "marketing", "https://www.searchenginejournal.com/feed/"),
    ("Social Media Examiner", "marketing", "https://www.socialmediaexaminer.com/feed/"),
)

_CATEGORIAS_VALIDAS = {"todas", "diseno", "marketing"}
_RE_HTML = re.compile(r"<[^>]+>")


def _limpiar_texto(texto: str, limite: int = 220) -> str:
    limpio = re.sub(r"\s+", " ", _RE_HTML.sub(" ", texto or "")).strip()
    if len(limpio) > limite:
        return limpio[: limite - 1].rstrip() + "…"
    return limpio


def _parsear_fecha(texto: str) -> str:
    limpio = (texto or "").strip()
    if not limpio:
        return ""
    try:
        return parsedate_to_datetime(limpio).strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        pass
    try:
        normalizada = limpio.replace("Z", "+00:00")
        return datetime.fromisoformat(normalizada).strftime("%Y-%m-%d")
    except ValueError:
        return limpio[:10]


def _texto_hijo(nodo: ET.Element, *nombres: str) -> str:
    for hijo in nodo:
        etiqueta = hijo.tag.split("}")[-1].lower()
        if etiqueta in nombres and (hijo.text or "").strip():
            return (hijo.text or "").strip()
    return ""


def _parsear_feed_xml(xml_bytes: bytes, fuente: str, categoria: str) -> list[dict[str, Any]]:
    raiz = ET.fromstring(xml_bytes)
    items: list[dict[str, Any]] = []
    for elem in raiz.iter():
        tag = elem.tag.split("}")[-1].lower()
        if tag == "item":
            titulo = _texto_hijo(elem, "title")
            enlace = _texto_hijo(elem, "link")
            fecha_raw = _texto_hijo(elem, "pubdate", "date", "published", "updated")
            resumen = _texto_hijo(elem, "description", "summary", "encoded")
            if titulo and enlace:
                items.append({
                    "titulo": _limpiar_texto(titulo, 160),
                    "url": enlace,
                    "fuente": fuente,
                    "categoria": categoria,
                    "fecha": _parsear_fecha(fecha_raw),
                    "resumen": _limpiar_texto(resumen, 220),
                })
        elif tag == "entry":
            titulo = _texto_hijo(elem, "title")
            enlace = ""
            for hijo in elem:
                if hijo.tag.split("}")[-1].lower() == "link":
                    href = (hijo.attrib.get("href") or "").strip()
                    if href:
                        enlace = href
                        break
            if not enlace:
                enlace = _texto_hijo(elem, "link")
            fecha_raw = _texto_hijo(elem, "published", "updated")
            resumen = _texto_hijo(elem, "summary", "content")
            if titulo and enlace:
                items.append({
                    "titulo": _limpiar_texto(titulo, 160),
                    "url": enlace,
                    "fuente": fuente,
                    "categoria": categoria,
                    "fecha": _parsear_fecha(fecha_raw),
                    "resumen": _limpiar_texto(resumen, 220),
                })
    return items


def buscar_tendencias(
    consulta: str = "",
    categoria: str = "todas",
    limite: int = 12,
) -> dict[str, Any]:
    """Busca tendencias reales en feeds RSS/Atom de diseno y marketing con fuente y fecha."""
    cat = (categoria or "todas").strip().lower()
    if cat not in _CATEGORIAS_VALIDAS:
        raise ValueError(f"Categoria no valida: {categoria}. Usa: todas, diseno o marketing.")
    tope = max(1, min(int(limite), 40))
    q = (consulta or "").strip().lower()

    fuentes_objetivo = [f for f in FUENTES_TENDENCIAS if cat == "todas" or f[1] == cat]
    resultados: list[dict[str, Any]] = []
    fuentes_consultadas: list[str] = []
    errores_fuentes: list[str] = []

    for nombre_fuente, cat_fuente, url_feed in fuentes_objetivo:
        req = urllib.request.Request(url_feed, headers={"User-Agent": "Map_Studio/0.1"})
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                crudo = resp.read(512 * 1024)
            entradas = _parsear_feed_xml(crudo, nombre_fuente, cat_fuente)
            fuentes_consultadas.append(nombre_fuente)
            for item in entradas:
                if q and q not in item["titulo"].lower() and q not in item["resumen"].lower():
                    continue
                resultados.append(item)
        except (OSError, urllib.error.URLError, ET.ParseError, ValueError) as exc:
            errores_fuentes.append(f"{nombre_fuente}: {exc}")

    resultados.sort(key=lambda r: r.get("fecha") or "", reverse=True)
    return {
        "consulta": consulta.strip(),
        "categoria": cat,
        "resultados": resultados[:tope],
        "fuentes_consultadas": fuentes_consultadas,
        "errores_fuentes": errores_fuentes,
    }


_PLATAFORMAS_DOMINIO: tuple[tuple[str, str], ...] = (
    ("youtube.com", "youtube"),
    ("youtu.be", "youtube"),
    ("instagram.com", "instagram"),
    ("tiktok.com", "tiktok"),
    ("facebook.com", "facebook"),
    ("fb.com", "facebook"),
    ("x.com", "x"),
    ("twitter.com", "x"),
    ("linkedin.com", "linkedin"),
    ("pinterest.com", "pinterest"),
    ("behance.net", "behance"),
    ("dribbble.com", "dribbble"),
)


def detectar_plataforma_url(url: str) -> str:
    """Valida una URL http(s) y detecta la plataforma de red social."""
    limpia = (url or "").strip()
    if not limpia or any(c.isspace() for c in limpia):
        raise ValueError("Debes indicar una URL http(s) valida sin espacios.")
    partes = urlparse(limpia)
    host = (partes.hostname or "").lower()
    if partes.scheme not in ("http", "https") or not host or "." not in host:
        raise ValueError("La URL debe empezar por http:// o https:// e incluir un dominio valido.")
    for sufijo, plataforma in _PLATAFORMAS_DOMINIO:
        if host == sufijo or host.endswith("." + sufijo):
            return plataforma
    return "otra"


def _deducir_nombre_url(url: str) -> str:
    partes = urlparse(url)
    segmentos = [s for s in (partes.path or "").split("/") if s]
    if segmentos:
        return segmentos[-1][:60]
    return (partes.hostname or url).replace("www.", "")[:60]


def _serializar_referencia_red(fila: Any) -> dict[str, Any]:
    item = dict(fila)
    try:
        etiquetas = json.loads(item.pop("etiquetas_json", "[]") or "[]")
    except json.JSONDecodeError:
        etiquetas = []
    item["etiquetas"] = [str(e) for e in etiquetas if str(e).strip()] if isinstance(etiquetas, list) else []
    return item


def crear_referencia_red(
    url: str,
    nombre: str = "",
    etiquetas: list[str] | None = None,
    notas: str = "",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Registra una pagina o canal de red social como referencia por URL."""
    url_limpia = (url or "").strip()
    plataforma = detectar_plataforma_url(url_limpia)
    nombre_final = (nombre or "").strip() or _deducir_nombre_url(url_limpia)
    etiquetas_limpias = [str(e).strip() for e in (etiquetas or []) if str(e).strip()][:10]

    with base_datos.obtener_conexion(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO referencias_redes (nombre, url, plataforma, etiquetas_json, notas)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                nombre_final,
                url_limpia,
                plataforma,
                json.dumps(etiquetas_limpias, ensure_ascii=False),
                (notas or "").strip(),
            ),
        )
        fila = conn.execute("SELECT * FROM referencias_redes WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _serializar_referencia_red(fila) if fila else {}


def listar_referencias_redes(
    plataforma: str | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Lista las referencias de redes sociales guardadas, con filtro opcional por plataforma."""
    plat = (plataforma or "").strip().lower()
    with base_datos.obtener_conexion(db_path) as conn:
        if plat:
            filas = conn.execute(
                "SELECT * FROM referencias_redes WHERE plataforma = ? ORDER BY id DESC",
                (plat,),
            ).fetchall()
        else:
            filas = conn.execute("SELECT * FROM referencias_redes ORDER BY id DESC").fetchall()
    return [_serializar_referencia_red(f) for f in filas]


def eliminar_referencia_red(referencia_id: int, db_path: Path | None = None) -> dict[str, Any]:
    """Elimina una referencia de red social por id."""
    with base_datos.obtener_conexion(db_path) as conn:
        cur = conn.execute("DELETE FROM referencias_redes WHERE id = ?", (referencia_id,))
    if cur.rowcount == 0:
        raise LookupError(f"Referencia de red {referencia_id} no encontrada.")
    return {"eliminada": True, "id": referencia_id}
