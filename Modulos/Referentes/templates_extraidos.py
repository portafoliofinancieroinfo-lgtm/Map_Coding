"""Extraccion y persistencia de templates estructurales desde carpetas o URLs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import Any
from urllib.parse import urlparse

from Backend import base_datos, rutas
from Modulos.Referentes.analisis_visual import (
    _JS_CAPTURA_WEB,
    _PATRON_VAR_CSS,
    _normalizar_etiquetas,
    _recorrer_sin_ignoradas,
    _rgb_a_hex,
    _top_por_frecuencia,
    asignar_paleta,
    elegir_fuentes,
    escanear_directorio_local,
)
from Modulos.Referentes.red_ssrf import (
    _es_url_web,
    _instalar_bloqueador_ssrf_playwright,
)

_PATRON_IMG_SRC = re.compile(r"<img\b[^>]*\bsrc=[\"']([^\"']+)[\"']", re.IGNORECASE)
_PATRON_LINK_HREF = re.compile(r"<link\b[^>]*\bhref=[\"']([^\"']+)[\"']", re.IGNORECASE)
_PATRON_SCRIPT_SRC = re.compile(r"<script\b[^>]*\bsrc=[\"']([^\"']+)[\"']", re.IGNORECASE)
_PATRON_TAG_COMP = re.compile(r"<(header|nav|main|section|article|aside|footer|form)\b([^>]*)>", re.IGNORECASE)


def _extraer_estructura_componentes(html: str) -> list[dict[str, Any]]:
    """Identifica secciones y componentes estructurales dentro de HTML."""
    componentes: list[dict[str, Any]] = []
    conteo: dict[str, int] = {}
    for tag_raw, attrs in _PATRON_TAG_COMP.findall(html or ""):
        tag = tag_raw.lower()
        conteo[tag] = conteo.get(tag, 0) + 1
        clase_m = re.search(r'\bclass=["\']([^"\']+)["\']', attrs, re.IGNORECASE)
        id_m = re.search(r'\bid=["\']([^"\']+)["\']', attrs, re.IGNORECASE)
        if len(componentes) < 25:
            componentes.append({
                "etiqueta": tag,
                "id": id_m.group(1) if id_m else "",
                "clases": clase_m.group(1).split()[:4] if clase_m else [],
            })
    if not componentes and conteo:
        return [{"etiqueta": k, "id": "", "clases": [], "cantidad": v} for k, v in conteo.items()]
    return componentes


def _extraer_assets_html(html: str) -> list[dict[str, str]]:
    """Extrae referencias a imagenes, hojas de estilo, scripts y SVG inline."""
    assets: list[dict[str, str]] = []
    vistos: set[tuple[str, str]] = set()
    for tipo, patron in (
        ("imagen", _PATRON_IMG_SRC),
        ("hoja_estilo", _PATRON_LINK_HREF),
        ("script", _PATRON_SCRIPT_SRC),
    ):
        for ref in patron.findall(html or ""):
            clave = (tipo, ref.strip())
            if ref.strip() and clave not in vistos:
                vistos.add(clave)
                assets.append({"tipo": tipo, "ruta": ref.strip()})
    svg_count = len(re.findall(r"<svg\b", html or "", re.IGNORECASE))
    if svg_count:
        assets.append({"tipo": "svg_inline", "ruta": f"{svg_count} icono(s)/ilustracion(es) SVG"})
    return assets[:60]


def extraer_template_local(ruta_carpeta: str | Path) -> dict[str, Any]:
    """Extrae HTML, CSS, JS, assets, tokens y estructura de componentes de una carpeta local."""
    raiz = Path(ruta_carpeta)
    if not raiz.is_dir():
        raise FileNotFoundError(f"No existe la carpeta del template: {raiz}")

    html_partes: list[str] = []
    css_partes: list[str] = []
    js_partes: list[str] = []
    archivos_assets: list[dict[str, str]] = []
    ext_assets = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".woff2", ".woff"}

    for archivo in _recorrer_sin_ignoradas(raiz):
        ext = archivo.suffix.lower()
        rel = str(archivo.relative_to(raiz)).replace("\\", "/")
        if ext in (".html", ".htm") and len(html_partes) < 5:
            html_partes.append(archivo.read_text(encoding="utf-8", errors="ignore")[:60000])
        elif ext == ".css" and len(css_partes) < 10:
            css_partes.append(f"/* {rel} */\n" + archivo.read_text(encoding="utf-8", errors="ignore")[:30000])
        elif ext in (".js", ".mjs") and len(js_partes) < 10:
            js_partes.append(f"// {rel}\n" + archivo.read_text(encoding="utf-8", errors="ignore")[:30000])
        elif ext in ext_assets and len(archivos_assets) < 40:
            archivos_assets.append({"tipo": "archivo_asset", "ruta": rel})

    html_total = "\n".join(html_partes)[:120000]
    css_total = "\n\n".join(css_partes)[:80000]
    js_total = "\n\n".join(js_partes)[:80000]
    escan = escanear_directorio_local(raiz)
    assets = _extraer_assets_html(html_total) + archivos_assets
    tokens = {
        "colores": escan.get("colores", []),
        "variables_css": escan.get("variables_css", []),
        "fuentes": escan.get("fuentes", []),
        "patrones": escan.get("patrones", []),
        "paleta_sugerida": asignar_paleta(escan.get("colores", [])),
        "tipografia_sugerida": elegir_fuentes(escan.get("fuentes", [])),
    }
    return {
        "html": html_total,
        "css": css_total,
        "js": js_total,
        "assets": assets[:60],
        "tokens": tokens,
        "componentes": _extraer_estructura_componentes(html_total),
        "captura_archivo": "",
    }


def extraer_template_web(url: str, timeout_ms: int = 20000) -> dict[str, Any]:
    """Extrae HTML, CSS, JS, assets, tokens, componentes y captura PNG desde una URL publica."""
    if not _es_url_web(url):
        raise ValueError("URL no permitida: usa una URL http(s) publica (sin localhost ni IPs privadas).")
    from playwright.sync_api import sync_playwright  # type: ignore

    slug = hashlib.sha1(url.encode("utf-8")).hexdigest()[:10]
    captura_nombre = f"tpl_{slug}.png"
    rutas.CAPTURAS_REFERENTES.mkdir(parents=True, exist_ok=True)

    js_extraccion = """() => {
      const estilosInline = [...document.querySelectorAll('style')].map(s => s.textContent || '').join('\\n');
      const scriptsInline = [...document.querySelectorAll('script:not([src])')].map(s => s.textContent || '').join('\\n// ---\\n');
      return {
        titulo: document.title || '',
        html: document.body ? document.body.innerHTML.slice(0, 120000) : '',
        css: estilosInline.slice(0, 80000),
        js: scriptsInline.slice(0, 60000)
      };
    }"""

    with sync_playwright() as p:
        navegador = p.chromium.launch(headless=True)
        try:
            pagina = navegador.new_page(viewport={"width": 1440, "height": 900})
            _instalar_bloqueador_ssrf_playwright(pagina)
            pagina.goto(url, wait_until="load", timeout=timeout_ms)
            vis = pagina.evaluate(_JS_CAPTURA_WEB)
            extra = pagina.evaluate(js_extraccion)
            pagina.screenshot(path=str(rutas.CAPTURAS_REFERENTES / captura_nombre), full_page=False)
        finally:
            navegador.close()

    colores_freq: dict[str, int] = {}
    for valor, veces in vis["col"].items():
        hexa = _rgb_a_hex(valor)
        if hexa:
            colores_freq[hexa] = colores_freq.get(hexa, 0) + veces
    colores_top = _top_por_frecuencia(colores_freq, 12)
    fuentes_top = _top_por_frecuencia(vis["fue"], 8)
    html_limpio = str(extra.get("html") or "")
    return {
        "titulo": str(extra.get("titulo") or ""),
        "html": html_limpio,
        "css": str(extra.get("css") or ""),
        "js": str(extra.get("js") or ""),
        "assets": _extraer_assets_html(html_limpio),
        "tokens": {
            "colores": colores_top,
            "variables_css": _PATRON_VAR_CSS.findall(str(extra.get("css") or ""))[:40],
            "fuentes": fuentes_top,
            "patrones": sorted(vis["pat"]),
            "paleta_sugerida": asignar_paleta(colores_top),
            "tipografia_sugerida": elegir_fuentes(fuentes_top),
        },
        "componentes": _extraer_estructura_componentes(html_limpio),
        "captura_archivo": captura_nombre,
    }


def _serializar_template(fila: Any) -> dict[str, Any]:
    item = dict(fila)
    for col, destino, defecto in (
        ("etiquetas_json", "etiquetas", []),
        ("assets_json", "assets", []),
        ("tokens_json", "tokens", {}),
        ("componentes_json", "componentes", []),
    ):
        try:
            valor = json.loads(item.pop(col, "") or json.dumps(defecto))
        except json.JSONDecodeError:
            valor = defecto
        item[destino] = valor
    captura = str(item.get("captura_archivo") or "").strip()
    item["captura_url"] = f"/api/referentes/capturas/{captura}" if captura else ""
    return item


def crear_template_extraido(
    nombre: str,
    fuente_url: str = "",
    licencia: str = "Por verificar",
    etiquetas: list[str] | None = None,
    html: str = "",
    css: str = "",
    js: str = "",
    assets: list[dict[str, str]] | None = None,
    tokens: dict[str, Any] | None = None,
    componentes: list[dict[str, Any]] | None = None,
    captura_archivo: str = "",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Guarda un template extraido completo en SQLite."""
    etiquetas_limpias = _normalizar_etiquetas(etiquetas)
    with base_datos.obtener_conexion(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO templates_extraidos
            (nombre, fuente_url, licencia, etiquetas_json, html, css, js, assets_json, tokens_json, componentes_json, captura_archivo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                nombre.strip() or "Template sin titulo",
                fuente_url.strip(),
                (licencia or "Por verificar").strip(),
                json.dumps(etiquetas_limpias, ensure_ascii=False),
                html,
                css,
                js,
                json.dumps(assets or [], ensure_ascii=False),
                json.dumps(tokens or {}, ensure_ascii=False),
                json.dumps(componentes or [], ensure_ascii=False),
                captura_archivo,
            ),
        )
        fila = conn.execute("SELECT * FROM templates_extraidos WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _serializar_template(fila) if fila else {}


def listar_templates_extraidos(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Lista todos los templates extraidos ordenados por id descendente."""
    with base_datos.obtener_conexion(db_path) as conn:
        filas = conn.execute("SELECT id, nombre, fuente_url, licencia, etiquetas_json, html, css, js, assets_json, tokens_json, componentes_json, captura_archivo, creado_en FROM templates_extraidos ORDER BY id DESC").fetchall()
    return [_serializar_template(f) for f in filas]


def obtener_template_extraido(template_id: int, db_path: Path | None = None) -> dict[str, Any]:
    """Obtiene un template extraido por id o lanza LookupError."""
    with base_datos.obtener_conexion(db_path) as conn:
        fila = conn.execute("SELECT * FROM templates_extraidos WHERE id = ?", (template_id,)).fetchone()
    if not fila:
        raise LookupError(f"Template extraido {template_id} no encontrado.")
    return _serializar_template(fila)


def eliminar_template_extraido(template_id: int, db_path: Path | None = None) -> dict[str, Any]:
    """Elimina un template extraido por id."""
    with base_datos.obtener_conexion(db_path) as conn:
        cur = conn.execute("DELETE FROM templates_extraidos WHERE id = ?", (template_id,))
    if cur.rowcount == 0:
        raise LookupError(f"Template extraido {template_id} no encontrado.")
    return {"eliminado": True, "id": template_id}


def extraer_y_guardar_template(
    origen: str,
    nombre: str = "",
    licencia: str = "Por verificar",
    etiquetas: list[str] | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Extrae un template completo desde carpeta local o URL publica y lo guarda en SQLite."""
    limpio = (origen or "").strip()
    if not limpio:
        raise ValueError("Debes indicar una URL o carpeta local de origen.")
    ruta_local = Path(limpio)
    if ruta_local.exists() and ruta_local.is_dir():
        extra = extraer_template_local(ruta_local)
        nombre_final = nombre.strip() or ruta_local.name
    elif _es_url_web(limpio):
        extra = extraer_template_web(limpio)
        nombre_final = nombre.strip() or extra.get("titulo") or (urlparse(limpio).hostname or "Template web")
    else:
        raise ValueError("Origen no valido: indica una URL http(s) publica o una carpeta local existente.")

    return crear_template_extraido(
        nombre=nombre_final,
        fuente_url=limpio,
        licencia=licencia,
        etiquetas=etiquetas,
        html=extra["html"],
        css=extra["css"],
        js=extra["js"],
        assets=extra["assets"],
        tokens=extra["tokens"],
        componentes=extra["componentes"],
        captura_archivo=extra.get("captura_archivo", ""),
        db_path=db_path,
    )


