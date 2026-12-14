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
_PATRON_SECCION = re.compile(r"<(section|header|main|footer|article|nav)\b", re.IGNORECASE)
_PATRON_DISENO = re.compile(r"\b(grid|bento|flex|hero)\b", re.IGNORECASE)
_EXTENSIONES_ESCANEO = {".css", ".html", ".htm", ".tsx", ".jsx"}
_CARPETAS_IGNORADAS = {"node_modules", ".git", "dist", "build", ".next", "__pycache__"}

_REGLAS_JERARQUIA_UX: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("navegacion", re.compile(r"<nav\b|role=[\"']navigation[\"']|\b(navbar|topbar|sidebar|nav-bar|menu-principal)\b", re.IGNORECASE)),
    ("hero", re.compile(r"\b(hero|hero-section|banner-principal|jumbotron)\b", re.IGNORECASE)),
    ("cards", re.compile(r"\b(cards?|tarjetas?|bento-item|kpi-card)\b", re.IGNORECASE)),
    ("tabs", re.compile(r"role=[\"']tab(?:list)?[\"']|aria-selected|\b(tabs?|tablist|pestanas?|tab-btn)\b", re.IGNORECASE)),
    ("formularios", re.compile(r"<form\b|<input\b|<textarea\b|<select\b|\b(form-group|formulario)\b", re.IGNORECASE)),
    ("modales", re.compile(r"<dialog\b|role=[\"']dialog[\"']|\b(modal|drawer|popover)\b", re.IGNORECASE)),
    ("tabla", re.compile(r"<table\b|\b(data-table|tabla|grid-datos)\b", re.IGNORECASE)),
    ("cta", re.compile(r"\b(cta|call-to-action|boton-primario|btn-primary)\b", re.IGNORECASE)),
    ("footer", re.compile(r"<footer\b|\bfooter\b", re.IGNORECASE)),
)

_REGLAS_ESTADOS_UX: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("hover", re.compile(r":hover\b|\bhover:", re.IGNORECASE)),
    ("focus", re.compile(r":focus\b|\bfocus:", re.IGNORECASE)),
    ("focus-visible", re.compile(r":focus-visible\b|\bfocus-visible:", re.IGNORECASE)),
    ("active", re.compile(r":active\b|\bactive:", re.IGNORECASE)),
    ("disabled", re.compile(r":disabled\b|\bdisabled:|\bdisabled(?:\s*=|\s*>|\s*\})", re.IGNORECASE)),
    ("transiciones", re.compile(r"\btransition(?:-[a-z]+)?\s*:|\btransition(?:-[a-z]+)?\b", re.IGNORECASE)),
    ("animaciones", re.compile(r"@keyframes\b|\banimation(?:-[a-z]+)?\s*:|\banimate-[a-z]+", re.IGNORECASE)),
)

_PATRON_CONTROLES_UX = re.compile(
    r"<(?:button|input|select|textarea)\b|<a\s+[^>]*href=|role=[\"']button[\"']",
    re.IGNORECASE,
)
_PATRON_COMPACTO_UX = re.compile(
    r"(?:gap|padding)\s*:\s*[2-8]px|\b(?:p|px|py|gap)-[12]\b|\b(?:compacto|compact|dense)\b",
    re.IGNORECASE,
)
_PATRON_AMPLIO_UX = re.compile(
    r"(?:gap|padding)\s*:\s*(?:2[4-9]|[3-9]\d)px|\b(?:p|px|py|gap)-(?:6|8|10|12)\b|\beditorial\b",
    re.IGNORECASE,
)
_PATRON_STICKY_UX = re.compile(r"position\s*:\s*sticky|\bsticky\b", re.IGNORECASE)
_PATRON_BUSQUEDA_UX = re.compile(
    r"type=[\"']search[\"']|\b(filtrar|filtro|filter|buscador|search-input)\b",
    re.IGNORECASE,
)


def _construir_interaccion_ux(
    *,
    jerarquia: list[str],
    estados: list[str],
    controles: int,
    compacto_hits: int,
    amplio_hits: int,
    tiene_sticky: bool,
    tiene_busqueda: bool,
    tiene_bento: bool = False,
) -> dict[str, Any]:
    """Ensambla el diccionario canonico de interaccion_ux."""
    if controles >= 12 or compacto_hits > amplio_hits + 1:
        nivel_densidad = "compacta"
    elif amplio_hits > compacto_hits and controles <= 8:
        nivel_densidad = "amplia"
    else:
        nivel_densidad = "equilibrada"

    if "cards" in jerarquia or tiene_bento:
        ritmo_visual = "modular_tarjetas"
    elif controles >= 10 or "tabla" in jerarquia or "formularios" in jerarquia:
        ritmo_visual = "operativo_denso"
    elif "hero" in jerarquia and nivel_densidad == "amplia":
        ritmo_visual = "editorial_fluido"
    else:
        ritmo_visual = "estandar"

    patrones: list[str] = []
    if tiene_sticky:
        patrones.append("navegacion_sticky")
    if tiene_busqueda:
        patrones.append("busqueda_y_filtros")
    if "tabs" in jerarquia:
        patrones.append("pestanas_y_vistas")
    if "formularios" in jerarquia:
        patrones.append("formularios_inline")
    if "modales" in jerarquia:
        patrones.append("modales_y_drawers")
    if any(e in estados for e in ("hover", "focus", "focus-visible", "transiciones", "animaciones")):
        patrones.append("feedback_microinteraccion")
    if "cta" in jerarquia or controles >= 2:
        patrones.append("acciones_rapidas_cta")

    return {
        "jerarquia_secciones": jerarquia,
        "estados_detectados": estados,
        "densidad_ritmo": {
            "nivel": nivel_densidad,
            "ritmo_visual": ritmo_visual,
            "controles_interactivos": controles,
        },
        "patrones_interaccion": patrones,
    }


def extraer_interaccion_ux(texto: str) -> dict[str, Any]:
    """Extrae jerarquia UX, estados interactivos, densidad/ritmo y patrones desde HTML/CSS/JSX."""
    contenido = texto or ""
    jerarquia = [nombre for nombre, patron in _REGLAS_JERARQUIA_UX if patron.search(contenido)]
    estados = [nombre for nombre, patron in _REGLAS_ESTADOS_UX if patron.search(contenido)]
    controles = len(_PATRON_CONTROLES_UX.findall(contenido))
    compacto_hits = len(_PATRON_COMPACTO_UX.findall(contenido))
    amplio_hits = len(_PATRON_AMPLIO_UX.findall(contenido))
    tiene_sticky = bool(_PATRON_STICKY_UX.search(contenido))
    tiene_busqueda = bool(_PATRON_BUSQUEDA_UX.search(contenido))
    tiene_bento = bool(re.search(r"\bbento\b", contenido, re.IGNORECASE))
    return _construir_interaccion_ux(
        jerarquia=jerarquia,
        estados=estados,
        controles=controles,
        compacto_hits=compacto_hits,
        amplio_hits=amplio_hits,
        tiene_sticky=tiene_sticky,
        tiene_busqueda=tiene_busqueda,
        tiene_bento=tiene_bento,
    )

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
    if raiz.is_file():
        yield raiz
        return
    for carpeta, subcarpetas, archivos in os.walk(raiz):
        subcarpetas[:] = sorted(d for d in subcarpetas if d not in _CARPETAS_IGNORADAS)
        for nombre in sorted(archivos):
            yield Path(carpeta) / nombre


def escanear_directorio_local(ruta_repo: str | Path, max_archivos: int = 40) -> dict[str, Any]:
    """Escanea archivos CSS, HTML, TSX y JSX locales para extraer tokens, patrones e interaccion UX."""
    raiz = Path(ruta_repo)
    if not raiz.exists():
        raise FileNotFoundError(f"No existe la ruta de referente: {raiz}")

    colores: list[str] = []
    variables_css: list[str] = []
    fuentes: list[str] = []
    secciones: list[str] = []
    patrones: list[str] = []
    fragmentos_ux: list[str] = []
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
        fragmentos_ux.append(texto)

    interaccion_ux = extraer_interaccion_ux("\n".join(fragmentos_ux))

    return {
        "ruta": str(raiz),
        "archivos_analizados": archivos_analizados,
        "colores": sorted(set(c.upper() for c in colores))[:30],
        "variables_css": sorted(set(variables_css))[:40],
        "fuentes": sorted(set(f for f in fuentes if f))[:15],
        "patrones": sorted(set(patrones)),
        "secciones": sorted(set(secciones)),
        "interaccion_ux": interaccion_ux,
    }



_TITULOS_BLOQUEO = ("attention required", "just a moment", "access denied", "are you a robot")
_PATRON_RGB = re.compile(r"rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)(?:[,/\s]+([\d.]+%?))?\s*\)")

_JS_CAPTURA_WEB = """() => {
  const sumar = (m, k) => { if (k) m[k] = (m[k] || 0) + 1; };
  const col = {}, fue = {}, sec = {}, pat = {};
  const jer = new Set(), est = new Set();
  let controles = 0, compacto = 0, amplio = 0, sticky = false, busqueda = false;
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
    const rol = (e.getAttribute('role') || '').toLowerCase();
    for (const p of ['hero', 'bento']) if (clase.includes(p)) sumar(pat, p);
    if (t === 'nav' || rol === 'navigation' || clase.includes('nav')) jer.add('navegacion');
    if (clase.includes('hero')) jer.add('hero');
    if (clase.includes('card') || clase.includes('tarjeta') || clase.includes('bento')) jer.add('cards');
    if (rol === 'tab' || rol === 'tablist' || e.hasAttribute('aria-selected') || clase.includes('tab')) jer.add('tabs');
    if (t === 'form' || t === 'input' || t === 'textarea' || t === 'select') jer.add('formularios');
    if (t === 'dialog' || rol === 'dialog' || clase.includes('modal') || clase.includes('drawer')) jer.add('modales');
    if (t === 'table' || clase.includes('table') || clase.includes('tabla')) jer.add('tabla');
    if (clase.includes('cta') || clase.includes('primary') || clase.includes('primario')) jer.add('cta');
    if (t === 'footer') jer.add('footer');
    if (t === 'button' || t === 'input' || t === 'select' || t === 'textarea' || (t === 'a' && e.hasAttribute('href')) || rol === 'button') controles += 1;
    if (e.hasAttribute('disabled')) est.add('disabled');
    if (s.transitionDuration && s.transitionDuration !== '0s') est.add('transiciones');
    if (s.animationName && s.animationName !== 'none') est.add('animaciones');
    if (s.position === 'sticky') sticky = true;
    if ((t === 'input' && (e.getAttribute('type') || '').toLowerCase() === 'search') || clase.includes('search') || clase.includes('filtr') || clase.includes('busc')) busqueda = true;
    const pad = parseFloat(s.paddingTop) || 0;
    if (pad > 0 && pad <= 8) compacto += 1;
    if (pad >= 24) amplio += 1;
  }
  for (const sheet of [...document.styleSheets]) {
    let rules = [];
    try { rules = [...sheet.cssRules]; } catch { continue; }
    for (const r of rules.slice(0, 400)) {
      const txt = (r.cssText || '').toLowerCase();
      if (txt.includes(':hover')) est.add('hover');
      if (txt.includes(':focus-visible')) est.add('focus-visible');
      if (txt.includes(':focus')) est.add('focus');
      if (txt.includes(':active')) est.add('active');
      if (txt.includes(':disabled')) est.add('disabled');
      if (txt.includes('@keyframes')) est.add('animaciones');
    }
  }
  return {
    col, fue, sec, pat, titulo: document.title,
    ux: { jerarquia: [...jer], estados: [...est], controles, compacto, amplio, sticky, busqueda }
  };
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
    ux_crudo = datos.get("ux") or {}
    orden_jerarquia = [nombre for nombre, _ in _REGLAS_JERARQUIA_UX]
    orden_estados = [nombre for nombre, _ in _REGLAS_ESTADOS_UX]
    jer_set = set(ux_crudo.get("jerarquia") or [])
    est_set = set(ux_crudo.get("estados") or [])
    interaccion_ux = _construir_interaccion_ux(
        jerarquia=[j for j in orden_jerarquia if j in jer_set],
        estados=[e for e in orden_estados if e in est_set],
        controles=int(ux_crudo.get("controles") or 0),
        compacto_hits=int(ux_crudo.get("compacto") or 0),
        amplio_hits=int(ux_crudo.get("amplio") or 0),
        tiene_sticky=bool(ux_crudo.get("sticky")),
        tiene_busqueda=bool(ux_crudo.get("busqueda")),
        tiene_bento="bento" in (datos.get("pat") or {}),
    )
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
        "interaccion_ux": interaccion_ux,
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


