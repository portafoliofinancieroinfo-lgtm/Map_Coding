"""Escaneo visual de repositorios y sitios web, extraccion de tokens y paletas."""

from __future__ import annotations

import colorsys
import os
from pathlib import Path
import re
from typing import Any

from Backend import rutas
from Backend.colores import luminancia
from Modulos.Referentes.red_ssrf import (
    _es_url_web,
    _instalar_bloqueador_ssrf_playwright,
)

_PATRON_HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
_PATRON_VAR_CSS = re.compile(r"--[a-zA-Z0-9_-]+")
_PATRON_FUENTE = re.compile(r"font-family\s*:\s*([^;}{\n]+)", re.IGNORECASE)
_PATRON_SECCION = re.compile(r"<(section|header|main|footer|article)\b", re.IGNORECASE)
_PATRON_DISENO = re.compile(r"\b(grid|bento|flex|hero)\b", re.IGNORECASE)
_EXTENSIONES_ESCANEO = {".css", ".html", ".htm", ".tsx", ".jsx"}
_CARPETAS_IGNORADAS = {"node_modules", ".git", "dist", "build", ".next", "__pycache__"}

def _normalizar_etiquetas(etiquetas: list[str] | None) -> list[str]:
    if not etiquetas:
        return []
    limpias: list[str] = []
    vistas: set[str] = set()
    for item in etiquetas:
        txt = str(item or "").strip()
        clave = txt.lower()
        if txt and clave not in vistas:
            vistas.add(clave)
            limpias.append(txt[:40])
    return limpias[:12]



def _recorrer_sin_ignoradas(raiz: Path):
    """Itera archivos en orden estable sin entrar en carpetas ignoradas (node_modules, .git...)."""
    for carpeta, subcarpetas, archivos in os.walk(raiz):
        subcarpetas[:] = sorted(d for d in subcarpetas if d not in _CARPETAS_IGNORADAS)
        for nombre in sorted(archivos):
            yield Path(carpeta) / nombre


def escanear_directorio_local(ruta_repo: str | Path, max_archivos: int = 40) -> dict[str, Any]:
    """Escanea archivos CSS, HTML, TSX y JSX locales para extraer tokens y patrones."""
    raiz = Path(ruta_repo)
    if not raiz.exists():
        raise FileNotFoundError(f"No existe la ruta de referente: {raiz}")

    colores: list[str] = []
    variables_css: list[str] = []
    fuentes: list[str] = []
    secciones: list[str] = []
    patrones: list[str] = []
    archivos_analizados = 0

    for archivo in _recorrer_sin_ignoradas(raiz):
        if archivos_analizados >= max_archivos:
            break
        if archivo.suffix.lower() not in _EXTENSIONES_ESCANEO:
            continue
        try:
            texto = archivo.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        archivos_analizados += 1
        colores.extend(_PATRON_HEX.findall(texto))
        variables_css.extend(_PATRON_VAR_CSS.findall(texto))
        fuentes.extend(m.strip().strip("\"'") for m in _PATRON_FUENTE.findall(texto))
        secciones.extend(m.lower() for m in _PATRON_SECCION.findall(texto))
        patrones.extend(m.lower() for m in _PATRON_DISENO.findall(texto))

    return {
        "ruta": str(raiz),
        "archivos_analizados": archivos_analizados,
        "colores": sorted(set(c.upper() for c in colores))[:30],
        "variables_css": sorted(set(variables_css))[:40],
        "fuentes": sorted(set(f for f in fuentes if f))[:15],
        "patrones": sorted(set(patrones)),
        "secciones": sorted(set(secciones)),
    }



_TITULOS_BLOQUEO = ("attention required", "just a moment", "access denied", "are you a robot")
_PATRON_RGB = re.compile(r"rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)(?:[,/\s]+([\d.]+%?))?\s*\)")

_JS_CAPTURA_WEB = """() => {
  const sumar = (m, k) => { if (k) m[k] = (m[k] || 0) + 1; };
  const col = {}, fue = {}, sec = {}, pat = {};
  const etiquetas = ['header', 'nav', 'section', 'footer', 'main', 'article'];
  for (const e of [...document.querySelectorAll('body, body *')].slice(0, 1500)) {
    const s = getComputedStyle(e);
    if (s.display === 'none') continue;
    sumar(col, s.color);
    sumar(col, s.backgroundColor);
    if (parseFloat(s.borderTopWidth) > 0) sumar(col, s.borderTopColor);
    sumar(fue, (s.fontFamily.split(',')[0] || '').trim().replace(/["']/g, ''));
    if (s.display.includes('grid')) sumar(pat, 'grid');
    if (s.display.includes('flex')) sumar(pat, 'flex');
    const t = e.tagName.toLowerCase();
    if (etiquetas.includes(t)) sumar(sec, t);
    const clase = typeof e.className === 'string' ? e.className.toLowerCase() : '';
    for (const p of ['hero', 'bento']) if (clase.includes(p)) sumar(pat, p);
  }
  return { col, fue, sec, pat, titulo: document.title };
}"""


def _rgb_a_hex(valor: str) -> str | None:
    """Convierte 'rgb(...)' o 'rgba(...)' a '#RRGGBB'; None si es transparente o invalido."""
    m = _PATRON_RGB.fullmatch(valor.strip())
    if not m:
        return None
    alfa = m.group(4)
    if alfa is not None:
        a = float(alfa[:-1]) / 100 if alfa.endswith("%") else float(alfa)
        if a == 0:
            return None
    r, g, b = (min(255, int(m.group(i))) for i in (1, 2, 3))
    return f"#{r:02X}{g:02X}{b:02X}"


def _top_por_frecuencia(conteo: dict[str, int], limite: int) -> list[str]:
    return [k for k, _ in sorted(conteo.items(), key=lambda kv: -kv[1])[:limite]]


def capturar_sitio_web(
    url: str,
    timeout_ms: int = 20000,
    guardar_captura_id: int | None = None,
) -> dict[str, Any]:
    """Abre la URL con Playwright, toma captura opcional y extrae colores, fuentes y patrones."""
    es_data_html = url.strip().lower().startswith("data:text/html,")
    if not es_data_html and not _es_url_web(url):
        raise ValueError("URL no permitida: usa una URL http(s) publica (sin localhost ni IPs privadas).")
    from playwright.sync_api import sync_playwright  # type: ignore

    captura_nombre = ""
    with sync_playwright() as p:
        navegador = p.chromium.launch(headless=True)
        try:
            pagina = navegador.new_page(viewport={"width": 1440, "height": 900})
            _instalar_bloqueador_ssrf_playwright(
                pagina,
                url_data_permitida=url if es_data_html else None,
            )
            pagina.goto(url, wait_until="load", timeout=timeout_ms)
            datos = pagina.evaluate(_JS_CAPTURA_WEB)
            if guardar_captura_id is not None:
                rutas.CAPTURAS_REFERENTES.mkdir(parents=True, exist_ok=True)
                captura_nombre = f"ref_{guardar_captura_id}.png"
                pagina.screenshot(path=str(rutas.CAPTURAS_REFERENTES / captura_nombre), full_page=False)
        finally:
            navegador.close()

    titulo = str(datos.get("titulo", ""))
    if any(m in titulo.lower() for m in _TITULOS_BLOQUEO):
        raise RuntimeError(f"El sitio bloquea navegadores automatizados ({titulo.strip()!r}); usa un repositorio o carpeta local.")

    colores: dict[str, int] = {}
    for valor, veces in datos["col"].items():
        hexa = _rgb_a_hex(valor)
        if hexa:
            colores[hexa] = colores.get(hexa, 0) + veces
    return {
        "url": url,
        "titulo": datos.get("titulo", ""),
        "archivos_analizados": 1,
        # Ordenados por frecuencia de uso en la pagina, no alfabeticamente.
        "colores": _top_por_frecuencia(colores, 12),
        "variables_css": [],
        "fuentes": _top_por_frecuencia(datos["fue"], 8),
        "patrones": sorted(datos["pat"]),
        "secciones": sorted(datos["sec"]),
        "captura_archivo": captura_nombre,
    }


_PALETA_DEFECTO = {"fondo": "#0D043A", "primario": "#206FE3", "acento": "#F9AFED", "texto": "#FFFFFF"}
_FUENTES_GENERICAS = {"serif", "sans-serif", "monospace", "system-ui", "cursive", "fantasy", "ui-sans-serif"}


def _parsear_hex(valor: str) -> tuple[int, int, int] | None:
    h = valor.strip().lstrip("#")
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h[:3])
    elif len(h) in (6, 8):
        h = h[:6]
    else:
        return None
    try:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except ValueError:
        return None


def _contraste(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _saturacion(rgb: tuple[int, int, int]) -> float:
    return colorsys.rgb_to_hsv(*(c / 255 for c in rgb))[1]


def _a_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def asignar_paleta(colores: list[str]) -> dict[str, str]:
    """Asigna fondo, texto, primario y acento segun luminancia y saturacion, no por orden de aparicion."""
    unicos: list[tuple[int, int, int]] = []
    for valor in colores:
        rgb = _parsear_hex(valor)
        if rgb and rgb not in unicos:
            unicos.append(rgb)
    if not unicos:
        return dict(_PALETA_DEFECTO)

    fondo = min(unicos, key=luminancia)
    texto = max(unicos, key=luminancia)
    if _contraste(fondo, texto) < 4.5:
        texto = (255, 255, 255) if luminancia(fondo) < 0.4 else (13, 4, 58)
    if _contraste(fondo, texto) < 4.5:
        fondo = _parsear_hex(_PALETA_DEFECTO["fondo"]) or fondo

    vivos = sorted(
        (c for c in unicos if c not in (fondo, texto) and _saturacion(c) >= 0.15 and _contraste(fondo, c) >= 3),
        key=lambda c: -_saturacion(c),
    )
    primario = vivos[0] if vivos else _parsear_hex(_PALETA_DEFECTO["primario"])
    distinto = [c for c in vivos[1:] if sum(abs(x - y) for x, y in zip(c, primario)) > 120]
    acento = distinto[0] if distinto else _parsear_hex(_PALETA_DEFECTO["acento"])
    return {"fondo": _a_hex(fondo), "primario": _a_hex(primario), "acento": _a_hex(acento), "texto": _a_hex(texto)}


def elegir_fuentes(fuentes: list[str]) -> dict[str, str]:
    """Elige tipografia principal y secundaria descartando variables CSS y familias genericas."""
    reales = [f for f in fuentes if f and not f.startswith("var(") and f.lower() not in _FUENTES_GENERICAS]
    return {
        "principal": reales[0] if reales else "Inter, sans-serif",
        "secundaria": reales[1] if len(reales) > 1 else "Space Grotesk, sans-serif",
    }


