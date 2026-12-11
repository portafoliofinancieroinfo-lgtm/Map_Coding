"""Auditoria tecnica de UI externa: CSS muerto, JSX duplicado, paridad, usos y proporciones."""

from datetime import datetime, timezone
import difflib
import fnmatch
from pathlib import Path
import re
import time
from typing import Any, Callable
from urllib.parse import urlparse

from Backend import rutas

_IGNORAR_DIRS = {
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".git",
    "dist",
    "build",
    "galeria",
    ".pytest_cache",
    ".next",
    ".turbo",
    "fixtures",
    "__fixtures__",
    "Datos_local",
}
_EXT_FUENTES_UI = {".tsx", ".jsx", ".vue", ".svelte", ".html", ".ts", ".js"}
_EXT_JSX = {".tsx", ".jsx"}
_ETIQUETAS_GLOBALES = ("button", "input", "select", "textarea", "dialog", "table", "a", "body", "h1", "h2", "h3")
_ETIQUETAS_CRUDAS = ("button", "input", "dialog", "select", "textarea")
_VIEWPORTS = ((375, 812), (1280, 720))
_EXPORTS_CONVENCION_FRAMEWORK = {
    "loader",
    "action",
    "meta",
    "links",
    "headers",
    "ErrorBoundary",
    "HydrateFallback",
    "metadata",
    "generateMetadata",
}
_RE_MINIFICADO_O_HASH = re.compile(
    r"(?:\.min\.(?:css|js|mjs)$|-[0-9a-f]{6,}\.(?:css|js|mjs)$|-(?=[^.]*[0-9])[A-Za-z0-9_-]{6,}\.(?:css|js|mjs)$|-(?=[^.]*[A-Z])(?=[^.]*[a-z])[A-Za-z0-9_-]{8,}\.(?:css|js|mjs)$)",
    re.IGNORECASE,
)


def cargar_reglas_gitignore(raiz: Path) -> list[str]:
    """Lee patrones basicos de exclusión desde .gitignore si existe en la raiz."""
    gitignore = raiz / ".gitignore"
    if not gitignore.is_file():
        return []
    reglas: list[str] = []
    try:
        lineas = gitignore.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    for linea in lineas:
        limpia = linea.strip()
        if not limpia or limpia.startswith("#") or limpia.startswith("!"):
            continue
        limpia = limpia.lstrip("/").rstrip("/")
        if limpia:
            reglas.append(limpia)
    return reglas


def es_artefacto_o_ignorado(rel_posix: str, nombre: str, reglas_gitignore: list[str]) -> bool:
    """Indica si un archivo es minificado/hash compilado o coincide con .gitignore."""
    if _RE_MINIFICADO_O_HASH.search(nombre):
        return True
    partes = rel_posix.split("/")
    for patron in reglas_gitignore:
        if "/" in patron:
            if rel_posix == patron or rel_posix.startswith(f"{patron}/") or fnmatch.fnmatch(rel_posix, patron):
                return True
        else:
            if patron in partes or fnmatch.fnmatch(nombre, patron) or fnmatch.fnmatch(rel_posix, patron):
                return True
    return False


def validar_url_local(url_app: str | None) -> str | None:
    """Valida que url_app, si se envia, apunte solo a http://127.0.0.1 o http://localhost."""
    limpia = (url_app or "").strip()
    if not limpia:
        return None
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in limpia):
        raise ValueError("url_app no puede contener espacios ni caracteres de control.")
    parsed = urlparse(limpia)
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("url_app no permite credenciales embebidas.")
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost"}:
        raise ValueError("url_app solo permite http://127.0.0.1 o http://localhost.")
    try:
        puerto = parsed.port
    except ValueError as exc:
        raise ValueError("url_app tiene un puerto invalido.") from exc
    if puerto is not None and not (1 <= puerto <= 65535):
        raise ValueError("url_app tiene un puerto fuera de rango.")
    return limpia


def _listar_archivos(raiz: Path, extensiones: set[str]) -> list[Path]:
    if not raiz.is_dir():
        return []
    reglas_gitignore = cargar_reglas_gitignore(raiz)
    salida: list[Path] = []
    for ruta in raiz.rglob("*"):
        if set(ruta.parts) & _IGNORAR_DIRS:
            continue
        if ruta.is_file() and ruta.suffix.lower() in extensiones:
            rel = _rel(ruta, raiz)
            if es_artefacto_o_ignorado(rel, ruta.name, reglas_gitignore):
                continue
            salida.append(ruta)
    return sorted(salida)


def _rel(ruta: Path, raiz: Path) -> str:
    try:
        return str(ruta.relative_to(raiz)).replace("\\", "/")
    except ValueError:
        return str(ruta).replace("\\", "/")


def _leer_texto(ruta: Path) -> str:
    try:
        return ruta.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _extraer_selectores_css(contenido: str) -> tuple[set[str], set[str], list[str]]:
    """Extrae clases, IDs y etiquetas globales definidas en reglas CSS (ignorando comentarios y valores)."""
    sin_comentarios = re.sub(r"/\*[\s\S]*?\*/", " ", contenido)
    clases: set[str] = set()
    ids: set[str] = set()
    etiquetas_globales: set[str] = set()

    for match in re.finditer(r"([^{};@]+)\{[^{}]*\}", sin_comentarios):
        selector = match.group(1)
        clases.update(re.findall(r"\.([A-Za-z_-][A-Za-z0-9_-]*)", selector))
        ids.update(re.findall(r"#([A-Za-z_-][A-Za-z0-9_-]*)", selector))
        for parte in selector.split(","):
            limpia = parte.strip().lower()
            for tag in _ETIQUETAS_GLOBALES:
                if re.fullmatch(rf"{tag}(?:::?[a-z-]+(?:\([^)]*\))?)*", limpia):
                    etiquetas_globales.add(tag)
    return clases, ids, sorted(etiquetas_globales)


def _analizar_css_muerto(raiz: Path, archivos_css: list[Path], archivos_fuente: list[Path]) -> dict[str, Any]:
    texto_fuentes = "\n".join(_leer_texto(p) for p in archivos_fuente)
    prefijos_dinamicos = set(re.findall(r"([A-Za-z0-9_-]+-)\$\{", texto_fuentes))
    clases_muertas: list[dict[str, str]] = []
    ids_muertos: list[dict[str, str]] = []
    clases_vistas: set[tuple[str, str]] = set()
    ids_vistos: set[tuple[str, str]] = set()
    total_definidos = 0

    for css in archivos_css:
        rel_css = _rel(css, raiz)
        clases, ids, _ = _extraer_selectores_css(_leer_texto(css))
        total_definidos += len(clases) + len(ids)
        for cls in sorted(clases):
            if (cls, rel_css) in clases_vistas:
                continue
            clases_vistas.add((cls, rel_css))
            usada_por_prefijo = any(cls.startswith(prefijo) for prefijo in prefijos_dinamicos)
            if not usada_por_prefijo and not re.search(rf"(?<![A-Za-z0-9_-]){re.escape(cls)}(?![A-Za-z0-9_-])", texto_fuentes):
                clases_muertas.append({"nombre": cls, "archivo": rel_css})
        for ident in sorted(ids):
            if (ident, rel_css) in ids_vistos:
                continue
            ids_vistos.add((ident, rel_css))
            usado_por_prefijo = any(ident.startswith(prefijo) for prefijo in prefijos_dinamicos)
            if not usado_por_prefijo and not re.search(rf"(?<![A-Za-z0-9_-]){re.escape(ident)}(?![A-Za-z0-9_-])", texto_fuentes):
                ids_muertos.append({"nombre": ident, "archivo": rel_css})

    return {
        "archivos_css": len(archivos_css),
        "total_definidos": total_definidos,
        "clases_muertas": clases_muertas[:100],
        "ids_muertos": ids_muertos[:100],
        "total_muertos": len(clases_muertas) + len(ids_muertos),
    }


def _analizar_duplicados_jsx(raiz: Path, archivos_jsx: list[Path]) -> dict[str, Any]:
    componentes_por_nombre: dict[str, list[str]] = {}
    etiquetas_por_archivo: dict[str, list[str]] = {}

    for archivo in archivos_jsx:
        rel_ruta = _rel(archivo, raiz)
        texto = _leer_texto(archivo)
        for match in re.finditer(
            r"\bexport\s+(?:default\s+)?(?:(?:async\s+)?function|const)\s+([A-Za-z_][A-Za-z0-9_]*)\b([^\n;]*)",
            texto,
        ):
            nombre, resto = match.group(1), match.group(2)
            if nombre in _EXPORTS_CONVENCION_FRAMEWORK:
                continue
            if nombre == "Route" and re.search(r"\bcreate(?:File|Root)Route\b", resto):
                continue
            if not nombre[0].isupper():
                continue
            componentes_por_nombre.setdefault(nombre, []).append(rel_ruta)
        tags = re.findall(r"<([A-Za-z][A-Za-z0-9_.]*)\b", texto)
        if len(tags) >= 6:
            etiquetas_por_archivo[rel_ruta] = tags

    nombres_repetidos = [
        {"nombre": nombre, "archivos": sorted(set(rutas_comp))}
        for nombre, rutas_comp in sorted(componentes_por_nombre.items())
        if len(set(rutas_comp)) > 1
    ]

    similitud_estructural: list[dict[str, Any]] = []
    rutas_jsx = sorted(etiquetas_por_archivo)
    for i, ruta_a in enumerate(rutas_jsx):
        tags_a = etiquetas_por_archivo[ruta_a]
        for ruta_b in rutas_jsx[i + 1 :]:
            tags_b = etiquetas_por_archivo[ruta_b]
            ratio = difflib.SequenceMatcher(None, tags_a, tags_b).ratio()
            if ratio >= 0.80:
                similitud_estructural.append({
                    "archivo_a": ruta_a,
                    "archivo_b": ruta_b,
                    "similitud": round(ratio, 2),
                })

    return {
        "nombres_repetidos": nombres_repetidos,
        "similitud_estructural": similitud_estructural[:50],
        "total_duplicados": len(nombres_repetidos) + len(similitud_estructural),
    }


def _analizar_paridad_estilos(
    raiz: Path,
    archivos_css: list[Path],
    archivos_fuente: list[Path],
    archivos_jsx: list[Path],
) -> dict[str, Any]:
    fuentes: set[str] = set()
    reglas_globales: dict[str, list[str]] = {}

    for css in archivos_css:
        texto = _leer_texto(css)
        _, _, globales = _extraer_selectores_css(texto)
        if globales:
            reglas_globales[_rel(css, raiz)] = globales
        for fam in re.findall(r"font-family\s*:\s*([^;}{]+)", texto, re.IGNORECASE):
            limpia = fam.strip().splitlines()[0].strip()
            if limpia:
                fuentes.add(limpia[:80])

    for fuente in archivos_fuente:
        if fuente.suffix.lower() == ".html":
            texto = _leer_texto(fuente)
            for link in re.findall(r"https://fonts\.googleapis\.com/[^\"'\s>]+", texto):
                fuentes.add(link[:100])

    asimetrias: list[str] = []
    carpetas_base = [
        p for p in archivos_jsx
        if any(seg in {"Base", "shared", "Shared", "ui"} for seg in Path(_rel(p, raiz)).parts[:-1])
        or p.name == "componentes.tsx"
    ]
    if carpetas_base and len(archivos_jsx) > len(carpetas_base):
        apps_con_base: set[str] = set()
        apps_totales: set[str] = set()
        for jsx in archivos_jsx:
            rel_parts = Path(_rel(jsx, raiz)).parts
            grupo = rel_parts[0] if len(rel_parts) > 1 else "raiz"
            apps_totales.add(grupo)
            texto = _leer_texto(jsx)
            if re.search(r"from\s+[\"'][^\"']*(?:Base|shared|componentes)[^\"']*[\"']", texto):
                apps_con_base.add(grupo)
        sin_base = sorted(apps_totales - apps_con_base - {"Base", "shared", "Shared"})
        if apps_con_base and sin_base:
            asimetrias.append(
                f"Uso asimetrico de componentes compartidos; sin importar: {', '.join(sin_base[:6])}"
            )

    return {
        "fuentes_detectadas": sorted(fuentes)[:20],
        "reglas_globales_etiquetas": reglas_globales,
        "asimetrias": asimetrias,
        "ok": len(asimetrias) == 0,
    }


def _analizar_usos_componentes(raiz: Path, archivos_jsx: list[Path]) -> dict[str, Any]:
    crudas = {tag: 0 for tag in _ETIQUETAS_CRUDAS}
    compartidos_detectados: list[str] = []
    usos_compartidos = 0

    for jsx in archivos_jsx:
        rel_ruta = _rel(jsx, raiz)
        es_base = (
            rel_ruta.endswith("Base/componentes.tsx")
            or "/Base/" in f"/{rel_ruta}"
            or "/shared/" in f"/{rel_ruta.lower()}"
        )
        texto = _leer_texto(jsx)
        if es_base:
            compartidos_detectados.append(rel_ruta)
            continue
        for tag in _ETIQUETAS_CRUDAS:
            crudas[tag] += len(re.findall(rf"<{tag}\b", texto))
        usos_compartidos += len(
            re.findall(r"from\s+[\"'][^\"']*(?:Base|shared|componentes)[^\"']*[\"']", texto)
        )

    return {
        "etiquetas_crudas": crudas,
        "total_crudas": sum(crudas.values()),
        "componentes_compartidos_detectados": sorted(compartidos_detectados),
        "usos_compartidos": usos_compartidos,
    }


def _analizar_proporciones(url_app: str | None, incluir_proporciones: bool) -> dict[str, Any]:
    if not incluir_proporciones or not url_app:
        return {
            "ejecutado": False,
            "disponible": True,
            "motivo": "No solicitado o sin url_app local.",
            "viewports": [],
            "tiempos_carga": None,
        }

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {
            "ejecutado": False,
            "disponible": False,
            "motivo": "Playwright no esta instalado en el entorno.",
            "viewports": [],
            "tiempos_carga": None,
        }

    viewports_res: list[dict[str, Any]] = []
    tiempos_carga: dict[str, Any] | None = None
    try:
        with sync_playwright() as pw:
            navegador = pw.chromium.launch(headless=True)
            try:
                pagina = navegador.new_page()
                for idx, (ancho, alto) in enumerate(_VIEWPORTS):
                    pagina.set_viewport_size({"width": ancho, "height": alto})
                    espera = "load" if idx == 0 else "domcontentloaded"
                    pagina.goto(url_app, wait_until=espera, timeout=10000)
                    medicion = pagina.evaluate(
                        """() => {
                            const sw = document.documentElement.scrollWidth;
                            const iw = window.innerWidth;
                            const recortados = [];
                            for (const el of document.querySelectorAll('section, main, header, nav, div, button')) {
                                const r = el.getBoundingClientRect();
                                if (r.width > 0 && r.right > iw + 2) {
                                    recortados.push(el.tagName.toLowerCase() + (el.id ? '#' + el.id : ''));
                                    if (recortados.length >= 10) break;
                                }
                            }
                            return { scrollWidth: sw, innerWidth: iw, recortados };
                        }"""
                    )
                    if idx == 0:
                        tiempos_carga = pagina.evaluate(
                            """() => {
                                const nav = performance.getEntriesByType('navigation')[0];
                                const paints = performance.getEntriesByType('paint');
                                const fcp = paints.find((p) => p.name === 'first-contentful-paint');
                                const recursos = performance.getEntriesByType('resource');
                                const bytes = recursos.reduce((acc, r) => acc + (r.transferSize || 0), 0)
                                    + (nav ? (nav.transferSize || 0) : 0);
                                return {
                                    dom_content_loaded_ms: nav ? Math.round(Math.max(0, nav.domContentLoadedEventEnd - nav.startTime)) : 0,
                                    load_ms: nav ? Math.round(Math.max(0, nav.loadEventEnd - nav.startTime)) : 0,
                                    fcp_ms: fcp ? Math.round(fcp.startTime) : null,
                                    ttfb_ms: nav ? Math.round(Math.max(0, nav.responseStart - nav.requestStart)) : 0,
                                    total_recursos: recursos.length,
                                    tamano_transferido_kb: Math.round((bytes / 1024) * 10) / 10,
                                };
                            }"""
                        )
                    desborde = medicion["scrollWidth"] > medicion["innerWidth"]
                    viewports_res.append({
                        "viewport": f"{ancho}x{alto}",
                        "desborde_horizontal": desborde,
                        "scroll_width": medicion["scrollWidth"],
                        "inner_width": medicion["innerWidth"],
                        "zonas_recortadas": medicion["recortados"],
                    })
            finally:
                navegador.close()
    except Exception as exc:  # noqa: BLE001 - entorno sin navegador o servidor apagado no debe romper
        return {
            "ejecutado": False,
            "disponible": True,
            "motivo": f"No se pudo auditar {url_app}: {exc}",
            "viewports": [],
            "tiempos_carga": None,
        }

    return {
        "ejecutado": True,
        "disponible": True,
        "motivo": "Auditoria responsive completada.",
        "viewports": viewports_res,
        "tiempos_carga": tiempos_carga,
    }


def _medir_ui(nombre: str, funcion: Callable[[], tuple[bool, str]]) -> dict[str, Any]:
    inicio = time.perf_counter()
    try:
        ok, detalle = funcion()
    except Exception as exc:  # noqa: BLE001
        ok, detalle = False, f"Error inesperado: {exc}"
    return {
        "nombre": nombre,
        "ok": bool(ok),
        "detalle": detalle,
        "duracion_ms": int((time.perf_counter() - inicio) * 1000),
    }


def _construir_checks(
    css_muerto: dict[str, Any],
    duplicados: dict[str, Any],
    paridad: dict[str, Any],
    usos: dict[str, Any],
    proporciones: dict[str, Any],
    incluir_proporciones: bool,
) -> list[dict[str, Any]]:
    def _chk_css() -> tuple[bool, str]:
        if css_muerto["archivos_css"] == 0:
            return True, "Sin archivos CSS para analizar."
        total = css_muerto["total_muertos"]
        if total == 0:
            return True, f"Sin CSS muerto ({css_muerto['total_definidos']} selectores verificados)."
        muestra = [c["nombre"] for c in css_muerto["clases_muertas"][:5]] + [
            f"#{i['nombre']}" for i in css_muerto["ids_muertos"][:3]
        ]
        return False, f"{total} selectores CSS sin uso: {', '.join(muestra)}."

    def _chk_duplicados() -> tuple[bool, str]:
        total = duplicados["total_duplicados"]
        if total == 0:
            return True, "Sin componentes JSX duplicados."
        partes: list[str] = []
        if duplicados["nombres_repetidos"]:
            partes.append(
                "nombres repetidos: "
                + ", ".join(d["nombre"] for d in duplicados["nombres_repetidos"][:5])
            )
        if duplicados["similitud_estructural"]:
            partes.append(f"{len(duplicados['similitud_estructural'])} pares con similitud JSX >= 80%")
        return False, "; ".join(partes)

    def _chk_paridad() -> tuple[bool, str]:
        if not paridad["ok"]:
            return False, "; ".join(paridad["asimetrias"])
        return True, (
            f"Paridad OK ({len(paridad['fuentes_detectadas'])} fuentes, "
            f"{len(paridad['reglas_globales_etiquetas'])} CSS con reglas globales)."
        )

    def _chk_usos() -> tuple[bool, str]:
        crudas = usos["etiquetas_crudas"]
        resumen = ", ".join(f"{k}:{v}" for k, v in crudas.items() if v > 0) or "ninguna"
        return True, (
            f"Etiquetas HTML crudas ({resumen}); "
            f"imports compartidos: {usos['usos_compartidos']}."
        )

    checks = [
        _medir_ui("ui_css_muerto", _chk_css),
        _medir_ui("ui_duplicados_jsx", _chk_duplicados),
        _medir_ui("ui_paridad_estilos", _chk_paridad),
        _medir_ui("ui_usos_componentes", _chk_usos),
    ]

    if incluir_proporciones:
        def _chk_proporciones() -> tuple[bool, str]:
            if not proporciones["ejecutado"]:
                return True, f"Informativo: {proporciones['motivo']}"
            fallos = [
                vp["viewport"]
                for vp in proporciones["viewports"]
                if vp["desborde_horizontal"] or vp["zonas_recortadas"]
            ]
            if fallos:
                return False, f"Desborde o recorte detectado en viewports: {', '.join(fallos)}."
            return True, f"Proporciones OK en {len(proporciones['viewports'])} viewports."

        def _chk_tiempos_carga() -> tuple[bool, str]:
            tiempos = proporciones.get("tiempos_carga")
            if not proporciones.get("ejecutado") or not tiempos:
                return True, f"Informativo: {proporciones['motivo']}"
            dcl = tiempos["dom_content_loaded_ms"]
            load = tiempos["load_ms"]
            fcp = tiempos.get("fcp_ms")
            ttfb = tiempos["ttfb_ms"]
            recursos = tiempos["total_recursos"]
            tamano_kb = tiempos["tamano_transferido_kb"]
            partes = [f"DCL={dcl}ms", f"Load={load}ms", f"TTFB={ttfb}ms"]
            if fcp is not None:
                partes.append(f"FCP={fcp}ms")
            partes.append(f"{recursos} recursos ({tamano_kb} KB)")
            resumen = ", ".join(partes)
            if dcl > 3000 or (fcp is not None and fcp > 2500):
                return False, f"Carga lenta ({resumen}; umbrales DCL<=3000ms, FCP<=2500ms)."
            return True, f"Tiempos de carga OK ({resumen})."

        checks.append(_medir_ui("ui_proporciones_responsive", _chk_proporciones))
        checks.append(_medir_ui("ui_tiempos_carga", _chk_tiempos_carga))

    return checks


def ejecutar_auditoria_ui(
    ruta_app: str | None = None,
    url_app: str | None = None,
    incluir_proporciones: bool = False,
) -> dict[str, Any]:
    """Ejecuta la auditoria tecnica completa de UI sobre un proyecto y devuelve hallazgos y checks."""
    ruta_limpia = (ruta_app or "").strip()
    if ruta_limpia:
        destino = Path(ruta_limpia).resolve()
        if not destino.is_dir():
            raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {ruta_limpia}")
    else:
        destino = rutas.RAIZ.resolve()

    url_limpia = validar_url_local(url_app)
    archivos_css = _listar_archivos(destino, {".css"})
    archivos_fuente = _listar_archivos(destino, _EXT_FUENTES_UI)
    archivos_jsx = [p for p in archivos_fuente if p.suffix.lower() in _EXT_JSX]

    css_muerto = _analizar_css_muerto(destino, archivos_css, archivos_fuente)
    duplicados = _analizar_duplicados_jsx(destino, archivos_jsx)
    paridad = _analizar_paridad_estilos(destino, archivos_css, archivos_fuente, archivos_jsx)
    usos = _analizar_usos_componentes(destino, archivos_jsx)
    proporciones = _analizar_proporciones(url_limpia, incluir_proporciones)
    checks = _construir_checks(css_muerto, duplicados, paridad, usos, proporciones, incluir_proporciones)

    return {
        "ok": all(c["ok"] for c in checks),
        "ruta_app": str(destino),
        "url_app": url_limpia or "",
        "checks": checks,
        "css_muerto": css_muerto,
        "duplicados_jsx": duplicados,
        "paridad_estilos": paridad,
        "usos_componentes": usos,
        "proporciones_responsive": proporciones,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def auditar_ui_proyecto(
    ruta_destino: Path,
    url_app: str | None = None,
    incluir_proporciones: bool = False,
) -> list[dict[str, Any]]:
    """Devuelve la lista de checks de UI externa con el formato estandar de auditor.py."""
    resultado = ejecutar_auditoria_ui(
        ruta_app=str(ruta_destino),
        url_app=url_app,
        incluir_proporciones=incluir_proporciones,
    )
    return resultado["checks"]
