"""Motor determinista del Sello de Originalidad para proyectos frontend/UI."""

from __future__ import annotations

import os
from pathlib import Path
import re
from typing import Any

from Backend.colores import calcular_contraste_wcag
from Modulos.Auditoria import auditor_ui_externa
from Modulos.Auditoria.examen_pisa import _RE_ERROR_UI
from Modulos.Auditoria.frases_genericas import FRASES_GENERICAS

_CARPETAS_IGNORADAS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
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
_EXT_CSS = {".css", ".scss"}
_EXT_JSX = {".tsx", ".jsx", ".html", ".htm", ".vue", ".svelte"}
_EXT_TEXTO = _EXT_JSX | {".ts", ".js"}

REGLAS_SELLO: tuple[dict[str, Any], ...] = (
    {
        "id": "P01",
        "nivel": "piso",
        "peso": 8,
        "modo": "estatico",
        "descripcion": "Colores literales fuera de :root, bloques de tema o archivos de tokens.",
        "como_detectar": "Buscar #hex, rgb(...) o hsl(...) en CSS/TSX fuera de :root/tema/tokens.",
        "como_arreglar": "Mover los colores literales a variables CSS en :root o tokens.css y referenciar var(--...).",
    },
    {
        "id": "P02",
        "nivel": "piso",
        "peso": 8,
        "modo": "estatico",
        "descripcion": "Uso de transition: all o animacion de propiedades de layout (width/height/top/left).",
        "como_detectar": "Detectar 'transition: all' o animar width/height/top/left en CSS.",
        "como_arreglar": "Transicionar solo transform y opacity con duraciones explicitas.",
    },
    {
        "id": "P03",
        "nivel": "piso",
        "peso": 8,
        "modo": "estatico",
        "descripcion": "Supresion de outline sin :focus-visible o CSS interactivo sin :focus-visible.",
        "como_detectar": "Detectar outline: none/0 sin :focus-visible o ausencia total de :focus-visible.",
        "como_arreglar": "Definir estilos claros de :focus-visible para navegacion por teclado.",
    },
    {
        "id": "P04",
        "nivel": "piso",
        "peso": 8,
        "modo": "estatico",
        "descripcion": "Animaciones o transiciones sin soporte para prefers-reduced-motion.",
        "como_detectar": "Detectar @keyframes, animation o transition sin @media (prefers-reduced-motion: reduce).",
        "como_arreglar": "Agregar @media (prefers-reduced-motion: reduce) desactivando o reduciendo animaciones.",
    },
    {
        "id": "P05",
        "nivel": "piso",
        "peso": 8,
        "modo": "estatico",
        "descripcion": "Uso de 100vw o CSS global (html/body) sin overflow-x: clip/hidden.",
        "como_detectar": "Detectar 100vw en CSS o reglas html/body sin overflow-x: clip o hidden.",
        "como_arreglar": "Usar 100% en lugar de 100vw y agregar overflow-x: clip en html/body.",
    },
    {
        "id": "P06",
        "nivel": "piso",
        "peso": 8,
        "modo": "estatico",
        "descripcion": "Pares de tokens fondo/texto con contraste WCAG inferior a 4.5:1.",
        "como_detectar": "Emparejar variables --fondo/--bg con --texto/--text/--fg y evaluar WCAG AA.",
        "como_arreglar": "Ajustar los colores de fondo o texto hasta lograr ratio >= 4.5.",
    },
    {
        "id": "P07",
        "nivel": "piso",
        "peso": 8,
        "modo": "estatico",
        "descripcion": "Emoji Unicode usado como icono en JSX/HTML.",
        "como_detectar": "Detectar caracteres emoji Unicode dentro de JSX o HTML.",
        "como_arreglar": "Reemplazar emojis por iconos SVG vectoriales consistentes.",
    },
    {
        "id": "P08",
        "nivel": "piso",
        "peso": 8,
        "modo": "estatico",
        "descripcion": "Degradado morado-azul generico por defecto.",
        "como_detectar": "Detectar linear-gradient en tonos 230-290deg o pares indigo/morado + azul.",
        "como_arreglar": "Usar una paleta propia acorde al dominio en lugar del degradado generico.",
    },
    {
        "id": "P09",
        "nivel": "piso",
        "peso": 8,
        "modo": "ia",
        "descripcion": "Revision semantica IA de jerarquia visual y coherencia de marca.",
        "como_detectar": "Evaluacion cualitativa asistida por IA sobre capturas o DOM.",
        "como_arreglar": "Alinear composicion, tono visual e identidad con el dominio del producto.",
    },
    {
        "id": "R01",
        "nivel": "reflejo",
        "peso": 4,
        "modo": "estatico",
        "descripcion": "Eyebrow en mayusculas con letter-spacing justo antes de h1/h2.",
        "como_detectar": "Elemento previo a h1/h2 con eyebrow/uppercase + letter-spacing.",
        "como_arreglar": "Integrar el contexto directamente en el titular o subtitulo sin eyebrow formulaico.",
    },
    {
        "id": "R02",
        "nivel": "reflejo",
        "peso": 4,
        "modo": "estatico",
        "descripcion": "Abuso de text-transform: uppercase + letter-spacing en etiquetas/nav/tablas.",
        "como_detectar": "Tres o mas bloques CSS combinando uppercase y letter-spacing.",
        "como_arreglar": "Reservar uppercase + tracking para casos excepcionales y usar sentence case.",
    },
    {
        "id": "R03",
        "nivel": "reflejo",
        "peso": 4,
        "modo": "estatico",
        "descripcion": "Titular h1/h2 con span/em/i hijo resaltado con color, gradiente o cursiva.",
        "como_detectar": "Detectar <h1>/<h2> con <span>/<em>/<i> hijo estilizado.",
        "como_arreglar": "Mantener el titular uniforme o expresar jerarquia con composicion y peso.",
    },
    {
        "id": "R04",
        "nivel": "reflejo",
        "peso": 4,
        "modo": "estatico",
        "descripcion": "Tarjeta anidada dentro de otra tarjeta.",
        "como_detectar": "Contenedores .card/.tarjeta o borde+sombra anidados en JSX/HTML.",
        "como_arreglar": "Aplanar la jerarquia usando separadores o espaciado en vez de cajas anidadas.",
    },
    {
        "id": "R05",
        "nivel": "reflejo",
        "peso": 4,
        "modo": "estatico",
        "descripcion": "Rejilla generica de 3 tarjetas identicas con icono, titulo y texto.",
        "como_detectar": "Tres hermanos consecutivos con estructura icono + titulo + parrafo.",
        "como_arreglar": "Variar la densidad o presentar la informacion segun su importancia real.",
    },
    {
        "id": "R06",
        "nivel": "reflejo",
        "peso": 4,
        "modo": "estatico",
        "descripcion": "Frases de relleno genericas de marketing.",
        "como_detectar": "Coincidencia con el catalogo de frases genericas ES/EN.",
        "como_arreglar": "Reemplazar por copy especifico, verificable y propio del producto.",
    },
    {
        "id": "R07",
        "nivel": "reflejo",
        "peso": 4,
        "modo": "estatico",
        "descripcion": "Paleta indigo/violet por defecto o tipografia generica sin fuente propia.",
        "como_detectar": "Uso de indigo/violet Tailwind o solo Inter/Roboto/system-ui sin fuente propia.",
        "como_arreglar": "Definir una tipografia distintiva y una paleta intencional.",
    },
    {
        "id": "R08",
        "nivel": "reflejo",
        "peso": 4,
        "modo": "estatico",
        "descripcion": "Formulario simulado con onSubmit/preventDefault sin llamada de red real.",
        "como_detectar": "Detectar onSubmit/preventDefault con mensaje de exito sin fetch/axios.",
        "como_arreglar": "Conectar el formulario a un endpoint real o manejar el envio asincrono.",
    },
    {
        "id": "R09",
        "nivel": "reflejo",
        "peso": 4,
        "modo": "render",
        "descripcion": "Hero o seccion principal que desborda la altura de 1280x800.",
        "como_detectar": "Medicion Playwright en viewport 1280x800 de la primera seccion.",
        "como_arreglar": "Compactar el hero para que el CTA y mensaje principal quepan en 800px.",
    },
    {
        "id": "R10",
        "nivel": "reflejo",
        "peso": 4,
        "modo": "render",
        "descripcion": "Exceso de texto (> 80 palabras) visible en la primera pantalla.",
        "como_detectar": "Conteo de palabras visibles dentro del viewport inicial en Playwright.",
        "como_arreglar": "Sintetizar el texto inicial por debajo de 80 palabras.",
    },
    {
        "id": "R11",
        "nivel": "reflejo",
        "peso": 4,
        "modo": "estatico",
        "descripcion": "Monotonia de border-radius y box-shadow unicos en todo el CSS.",
        "como_detectar": "Habiendo >= 3 usos, <= 1 valor distinto de border-radius y <= 1 de box-shadow.",
        "como_arreglar": "Definir una escala diferenciada de radios y elevaciones.",
    },
    {
        "id": "A01",
        "nivel": "acabado",
        "peso": 1,
        "modo": "estatico",
        "descripcion": "Escala tipografica pobre (< 3 tamanos font-size distintos en CSS).",
        "como_detectar": "Contar valores distintos de font-size en CSS cuando existen estilos.",
        "como_arreglar": "Establecer al menos 3 niveles tipograficos claros (cuerpo, subtitulo, titulo).",
    },
    {
        "id": "A02",
        "nivel": "acabado",
        "peso": 1,
        "modo": "estatico",
        "descripcion": "Ausencia de estados de error, carga o vacio en componentes JSX/TSX.",
        "como_detectar": "Verificar presencia de manejo de errores (_RE_ERROR_UI) y estados carga/vacio.",
        "como_arreglar": "Agregar estados explicitos de carga, vacio y error con role='alert'.",
    },
    {
        "id": "A03",
        "nivel": "acabado",
        "peso": 1,
        "modo": "estatico",
        "descripcion": "Imagenes sin atributo alt o presencia de placeholder / lorem ipsum.",
        "como_detectar": "Detectar <img> sin alt= o textos placeholder/lorem ipsum.",
        "como_arreglar": "Agregar alt descriptivo en imagenes y contenido real en lugar de placeholders.",
    },
    {
        "id": "A04",
        "nivel": "acabado",
        "peso": 1,
        "modo": "estatico",
        "descripcion": "Espaciados en px fuera de la escala multiplo de 4.",
        "como_detectar": "Valores px en padding/margin/gap no divisibles por 4.",
        "como_arreglar": "Normalizar padding, margin y gap a multiplos de 4px (4, 8, 12, 16, 24, 32).",
    },
)

_REGLAS_POR_ID = {r["id"]: r for r in REGLAS_SELLO}
_RE_COMENTARIO_CSS = re.compile(r"/\*[\s\S]*?\*/")
_RE_BLOQUE_CODIGO = re.compile(r"<(code|pre|kbd|samp)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_RE_COLOR_LITERAL = re.compile(
    r"(?:#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b|\b(?:rgba?|hsla?)\s*\()",
    re.IGNORECASE,
)
_RE_EMOJI = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
_RE_DEGRADADO_MORADO_AZUL = re.compile(
    r"linear-gradient\s*\([^)]*(?:(?:#6366f1|#8b5cf6|#a855f7|#7c3aed|#4f46e5)[^)]*(?:#3b82f6|#2563eb|#60a5fa)|(?:2[3-8][0-9]|290)deg)",
    re.IGNORECASE,
)
_RE_FRASES_GENERICAS = [re.compile(p, re.IGNORECASE) for p in FRASES_GENERICAS]
_RE_CARGA_VACIO = re.compile(r"(?:cargando|loading|isLoading|vacio|empty|sinResultados|noData)", re.IGNORECASE)
_RE_LOREM_PLACEHOLDER = re.compile(
    r"(?:lorem\s+ipsum|via\.placeholder\.com|placeholder\.com|placehold\.co)",
    re.IGNORECASE,
)
_VIEWPORTS_RENDER = ((375, 812), (768, 1024), (1280, 800), (1920, 1080))


def _iterar_archivos_proyecto(raiz: Path) -> list[tuple[Path, str]]:
    reglas_gitignore = auditor_ui_externa.cargar_reglas_gitignore(raiz)
    archivos: list[tuple[Path, str]] = []
    for carpeta, subcarpetas, nombres in os.walk(raiz):
        sub_filtradas: list[str] = []
        for d in sorted(subcarpetas):
            if d in _CARPETAS_IGNORADAS:
                continue
            try:
                rel_dir = (Path(carpeta) / d).relative_to(raiz).as_posix()
            except ValueError:
                continue
            if auditor_ui_externa.es_artefacto_o_ignorado(rel_dir, d, reglas_gitignore):
                continue
            sub_filtradas.append(d)
        subcarpetas[:] = sub_filtradas
        for nombre in sorted(nombres):
            ruta = Path(carpeta) / nombre
            try:
                rel = ruta.relative_to(raiz).as_posix()
            except ValueError:
                continue
            if auditor_ui_externa.es_artefacto_o_ignorado(rel, nombre, reglas_gitignore):
                continue
            archivos.append((ruta, rel))
    return archivos


def _leer_texto(ruta: Path) -> str:
    try:
        return ruta.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _es_archivo_tokens(rel: str) -> bool:
    nombre = Path(rel).name.lower()
    return any(clave in nombre for clave in ("tokens", "tema", "theme", "paleta", "colores"))


def _limpiar_bloques_tema_css(css: str) -> str:
    """Elimina comentarios y bloques :root / tema para analizar solo estilos de componentes."""
    sin_com = _RE_COMENTARIO_CSS.sub(" ", css)
    return re.sub(
        r"(?::root(?:\[[^\]]*\]|:not\([^)]*\))*|@theme|\[data-theme[^\]]*\]|\.dark|\.theme-[A-Za-z0-9_-]+)\s*\{[^{}]*\}",
        " ",
        sin_com,
    )


def _extraer_variables_css(css_completo: str) -> dict[str, str]:
    vars_encontradas: dict[str, str] = {}
    for m in re.finditer(r"(--[a-zA-Z0-9_-]+)\s*:\s*([^;}{]+);", css_completo):
        nombre = m.group(1).strip().lower()
        valor = m.group(2).strip()
        if re.fullmatch(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})", valor):
            vars_encontradas[nombre] = valor
    return vars_encontradas


def _hallazgo(regla_id: str, ocurrencias: int, evidencia: list[str]) -> dict[str, Any]:
    regla = _REGLAS_POR_ID[regla_id]
    return {
        "id": regla_id,
        "regla_id": regla_id,
        "titulo": regla["descripcion"],
        "nivel": regla["nivel"],
        "peso": regla["peso"],
        "modo": regla["modo"],
        "ocurrencias": ocurrencias,
        "penalizacion": min(ocurrencias, 3) * regla["peso"],
        "descripcion": regla["descripcion"],
        "como_arreglar": regla["como_arreglar"],
        "evidencia": evidencia[:8],
    }


def _detectar_p01(archivos_css: list[tuple[str, str]], archivos_jsx: list[tuple[str, str]]) -> list[str]:
    evidencia: list[str] = []
    for rel, texto in archivos_css:
        if _es_archivo_tokens(rel):
            continue
        limpio = _limpiar_bloques_tema_css(texto)
        for m in re.finditer(r":\s*([^;}{]+);", limpio):
            valor = m.group(1)
            if "color-mix(" in valor and "var(--" in valor:
                continue  # mezcla de un token con blanco/negro: el color base ya viene del token
            if _RE_COLOR_LITERAL.search(valor):
                evidencia.append(f"{rel}: {valor.strip()[:50]}")
    for rel, texto in archivos_jsx:
        if _es_archivo_tokens(rel):
            continue
        contenido_scan = (
            _limpiar_bloques_tema_css(texto)
            if rel.lower().endswith((".html", ".htm"))
            else texto
        )
        # un codigo de color escrito como documentacion (<code>#683A9D</code>) no es un color en uso
        contenido_scan = _RE_BLOQUE_CODIGO.sub(lambda m: "\n" * m.group(0).count("\n"), contenido_scan)
        for idx, linea in enumerate(contenido_scan.splitlines(), start=1):
            if _RE_COLOR_LITERAL.search(linea):
                evidencia.append(f"{rel}:{idx}")
    return evidencia


def _detectar_p02(archivos_css: list[tuple[str, str]]) -> list[str]:
    evidencia: list[str] = []
    for rel, texto in archivos_css:
        limpio = _RE_COMENTARIO_CSS.sub(" ", texto)
        for idx, linea in enumerate(limpio.splitlines(), start=1):
            if re.search(r"\btransition\s*:[^;]*\ball\b", linea, re.IGNORECASE):
                evidencia.append(f"{rel}:{idx} transition:all")
            if re.search(r"\b(?:transition|transition-property)\s*:[^;]*\b(?:width|height|top|left)\b", linea, re.IGNORECASE):
                evidencia.append(f"{rel}:{idx} layout-transition")
        for m in re.finditer(r"@keyframes\s+[^{]+\{([\s\S]*?)\}\s*\}", limpio):
            if re.search(r"\b(?:width|height|top|left)\s*:", m.group(1), re.IGNORECASE):
                evidencia.append(f"{rel} @keyframes layout")
    return evidencia


def _detectar_p03(archivos_css: list[tuple[str, str]]) -> list[str]:
    if not archivos_css:
        return []
    css_total = "\n".join(_RE_COMENTARIO_CSS.sub(" ", t) for _, t in archivos_css)
    tiene_focus_visible = ":focus-visible" in css_total
    evidencia: list[str] = []
    for rel, texto in archivos_css:
        limpio = _RE_COMENTARIO_CSS.sub(" ", texto)
        if re.search(r"\boutline\s*:\s*(?:none|0)\b", limpio, re.IGNORECASE) and ":focus-visible" not in limpio:
            evidencia.append(f"{rel}: outline:none sin :focus-visible")
    if not evidencia and not tiene_focus_visible:
        if re.search(r"\b(?:button|a|input|select|textarea|:hover|:focus)\b", css_total, re.IGNORECASE):
            evidencia.append("CSS interactivo sin :focus-visible")
    return evidencia


def _detectar_p04(archivos_css: list[tuple[str, str]]) -> list[str]:
    if not archivos_css:
        return []
    css_total = "\n".join(_RE_COMENTARIO_CSS.sub(" ", t) for _, t in archivos_css)
    tiene_anim = bool(re.search(r"@keyframes|\banimation\s*:|\btransition\s*:", css_total, re.IGNORECASE))
    if tiene_anim and "prefers-reduced-motion" not in css_total:
        return ["Animaciones/transiciones sin @media (prefers-reduced-motion: reduce)"]
    return []


def _detectar_p05(archivos_css: list[tuple[str, str]]) -> list[str]:
    if not archivos_css:
        return []
    css_total = "\n".join(_RE_COMENTARIO_CSS.sub(" ", t) for _, t in archivos_css)
    evidencia: list[str] = []
    for rel, texto in archivos_css:
        if re.search(r"\b100vw\b", texto):
            evidencia.append(f"{rel}: uso de 100vw")
    tiene_global = bool(re.search(r"(?:^|[,\s}])(?:html|body)\s*\{", css_total, re.MULTILINE))
    tiene_overflow_x = bool(re.search(r"\boverflow-x\s*:\s*(?:clip|hidden)\b", css_total, re.IGNORECASE))
    if tiene_global and not tiene_overflow_x:
        evidencia.append("Regla global html/body sin overflow-x: clip/hidden")
    return evidencia


def _detectar_p06(archivos_css: list[tuple[str, str]]) -> list[str]:
    vars_css: dict[str, str] = {}
    for _, texto in archivos_css:
        vars_css.update(_extraer_variables_css(_RE_COMENTARIO_CSS.sub(" ", texto)))
    fondos = {k: v for k, v in vars_css.items() if k.startswith(("--fondo", "--bg"))}
    textos = {k: v for k, v in vars_css.items() if k.startswith(("--texto", "--text", "--fg"))}
    evidencia: list[str] = []
    for fk, fv in fondos.items():
        sufijo_f = re.sub(r"^--(?:fondo|bg)-?", "", fk)
        for tk, tv in textos.items():
            sufijo_t = re.sub(r"^--(?:texto|text|fg)-?", "", tk)
            if sufijo_f and sufijo_t and sufijo_f != sufijo_t:
                continue
            res = calcular_contraste_wcag(fv, tv)
            if not res["aa_normal"]:
                evidencia.append(f"{fk}({fv}) vs {tk}({tv}) = {res['ratio']}")
    return evidencia


def _detectar_p07(archivos_jsx: list[tuple[str, str]]) -> list[str]:
    evidencia: list[str] = []
    for rel, texto in archivos_jsx:
        for idx, linea in enumerate(texto.splitlines(), start=1):
            if _RE_EMOJI.search(linea):
                evidencia.append(f"{rel}:{idx}")
    return evidencia


def _detectar_p08(archivos_css: list[tuple[str, str]], archivos_jsx: list[tuple[str, str]]) -> list[str]:
    evidencia: list[str] = []
    for rel, texto in archivos_css + archivos_jsx:
        if _RE_DEGRADADO_MORADO_AZUL.search(texto):
            evidencia.append(f"{rel}: degradado morado-azul")
        if re.search(r"from-(?:indigo|violet|purple)-\d+.*to-(?:blue|indigo|violet|purple)-\d+", texto):
            evidencia.append(f"{rel}: gradiente tailwind morado-azul")
    return evidencia


def _detectar_r01(archivos_css: list[tuple[str, str]], archivos_jsx: list[tuple[str, str]]) -> list[str]:
    clases_eyebrow: set[str] = set()
    css_total = "\n".join(_RE_COMENTARIO_CSS.sub(" ", t) for _, t in archivos_css)
    for m in re.finditer(r"\.([A-Za-z0-9_-]+)\s*\{([^{}]*)\}", css_total):
        cuerpo = m.group(2)
        if re.search(r"text-transform\s*:\s*uppercase", cuerpo, re.I) and re.search(r"letter-spacing\s*:", cuerpo, re.I):
            clases_eyebrow.add(m.group(1))
    evidencia: list[str] = []
    patron_prev = re.compile(r"<([a-zA-Z0-9]+)\b([^>]*)>[^<]{1,80}</\1>\s*<h[12]\b", re.DOTALL)
    for rel, texto in archivos_jsx:
        for m in patron_prev.finditer(texto):
            attrs = m.group(2)
            es_eyebrow_inline = bool(re.search(r"uppercase", attrs, re.I) and re.search(r"tracking-|letter-spacing", attrs, re.I))
            es_eyebrow_clase = any(re.search(rf"\b{re.escape(c)}\b", attrs) for c in clases_eyebrow)
            if es_eyebrow_inline or es_eyebrow_clase or re.search(r"\beyebrow\b", attrs, re.I):
                evidencia.append(f"{rel}: eyebrow antes de h1/h2")
    return evidencia


def _detectar_r02(archivos_css: list[tuple[str, str]]) -> list[str]:
    ocurrencias = 0
    for _, texto in archivos_css:
        limpio = _RE_COMENTARIO_CSS.sub(" ", texto)
        for m in re.finditer(r"\{([^{}]*)\}", limpio):
            bloque = m.group(1)
            if re.search(r"text-transform\s*:\s*uppercase", bloque, re.I) and re.search(r"letter-spacing\s*:", bloque, re.I):
                ocurrencias += 1
    return [f"{ocurrencias} bloques CSS con uppercase + letter-spacing"] if ocurrencias >= 3 else []


def _detectar_r03(archivos_jsx: list[tuple[str, str]]) -> list[str]:
    evidencia: list[str] = []
    patron_h = re.compile(r"<h[12]\b[^>]*>([\s\S]*?)</h[12]>", re.IGNORECASE)
    patron_hijo = re.compile(r"<(?:span|em|i)\b([^>]*)>", re.IGNORECASE)
    for rel, texto in archivos_jsx:
        for mh in patron_h.finditer(texto):
            interno = mh.group(1)
            for m_hijo in patron_hijo.finditer(interno):
                tag_full = m_hijo.group(0).lower()
                attrs = m_hijo.group(1)
                if tag_full.startswith(("<em", "<i")) or re.search(
                    r"(?:class(?:Name)?|style)\s*=.*(?:gradient|accent|highlight|italic|color|text-)",
                    attrs,
                    re.IGNORECASE,
                ):
                    evidencia.append(f"{rel}: titular con hijo resaltado")
    return evidencia


def _detectar_r04(archivos_jsx: list[tuple[str, str]]) -> list[str]:
    evidencia: list[str] = []
    patron_card = re.compile(r"<(div|article|section)\b([^>]*(?:card|tarjeta|shadow)[^>]*)>", re.IGNORECASE)
    # partes internas de una tarjeta (cabecera, cuerpo...) no son otra tarjeta
    sub_elemento = re.compile(r"-(?:cabecera|titulo|cuerpo|pie|header|body|footer|contenido|acciones|meta|etiqueta|icono|lista|item)\b", re.I)

    def es_tarjeta(atributos: str) -> bool:
        tokens = re.split(r"[\s\"'{}`=]+", atributos)
        return any(re.search(r"card|tarjeta|shadow", tk, re.I) and not sub_elemento.search(tk) for tk in tokens)

    for rel, texto in archivos_jsx:
        for m in patron_card.finditer(texto):
            if not es_tarjeta(m.group(2)):
                continue
            inicio = m.end()
            sub = texto[inicio : inicio + 600]
            cierre = sub.find(f"</{m.group(1)}>")
            bloque = sub[:cierre] if cierre != -1 else sub
            if any(es_tarjeta(h.group(2)) for h in patron_card.finditer(bloque)):
                evidencia.append(f"{rel}: tarjeta anidada")
                break
    return evidencia


def _detectar_r05(archivos_jsx: list[tuple[str, str]]) -> list[str]:
    evidencia: list[str] = []
    patron_item = re.compile(
        r"<(div|article|li)\b[^>]*>(?:(?!</\1>).)*?(?:<svg\b|class(?:Name)?\s*=\s*[\"'][^\"']*icon|[\U0001F300-\U0001FAFF])(?:(?!</\1>).)*?<h[2-4]\b(?:(?!</\1>).)*?<p\b[\s\S]*?</\1>",
        re.IGNORECASE | re.DOTALL,
    )
    for rel, texto in archivos_jsx:
        if len(patron_item.findall(texto)) >= 3:
            evidencia.append(f"{rel}: rejilla de 3+ tarjetas icono+titulo+texto")
    return evidencia


def _detectar_r06(archivos_texto: list[tuple[str, str]]) -> list[str]:
    evidencia: list[str] = []
    for rel, texto in archivos_texto:
        for patron in _RE_FRASES_GENERICAS:
            if patron.search(texto):
                evidencia.append(f"{rel}: '{patron.pattern}'")
    return evidencia


def _detectar_r07(archivos_css: list[tuple[str, str]], archivos_jsx: list[tuple[str, str]]) -> list[str]:
    evidencia: list[str] = []
    for rel, texto in archivos_jsx:
        if re.search(r"\b(?:bg|text|from|to|border)-(?:indigo|violet)-\d{2,3}\b", texto):
            evidencia.append(f"{rel}: paleta Tailwind indigo/violet")
    css_total = "\n".join(_RE_COMENTARIO_CSS.sub(" ", t) for _, t in archivos_css)
    fuentes = re.findall(r"font-family\s*:\s*([^;}{]+);", css_total, re.IGNORECASE)
    if fuentes:
        genericas = {"inter", "roboto", "system-ui", "-apple-system", "sans-serif", "arial", "helvetica", "segoe ui"}
        propias = False
        for decl in fuentes:
            for fam in decl.split(","):
                limpia = fam.strip().strip("\"'").lower()
                if limpia and not limpia.startswith("var(") and limpia not in genericas:
                    propias = True
                    break
        if "@font-face" in css_total or any("var(--" in f for f in fuentes):
            propias = True
        if not propias:
            evidencia.append("Solo tipografia generica (Inter/Roboto/system-ui) sin fuente propia")
    return evidencia


def _detectar_r08(archivos_jsx: list[tuple[str, str]]) -> list[str]:
    evidencia: list[str] = []
    for rel, texto in archivos_jsx:
        tiene_form = bool(re.search(r"<form\b", texto, re.I) and re.search(r"onSubmit|preventDefault", texto))
        tiene_exito = bool(re.search(r"(?:gracias|enviado|thank you|submitted|setEnviado|setSent)", texto, re.I))
        tiene_red = bool(
            re.search(r"\b(?:fetch|axios|XMLHttpRequest|useMutation)\b", texto)
            or re.search(r"\bawait\s+[a-zA-Z_$][a-zA-Z0-9_$.]*\(", texto)
        )
        if tiene_form and tiene_exito and not tiene_red:
            evidencia.append(f"{rel}: formulario simulado sin llamada de red")
    return evidencia


def _detectar_r11(archivos_css: list[tuple[str, str]]) -> list[str]:
    css_total = "\n".join(_RE_COMENTARIO_CSS.sub(" ", t) for _, t in archivos_css)
    radios = [r.strip() for r in re.findall(r"border-radius\s*:\s*([^;}{]+);", css_total, re.I)]
    sombras = [s.strip() for s in re.findall(r"box-shadow\s*:\s*([^;}{]+);", css_total, re.I) if s.strip().lower() != "none"]
    if len(radios) + len(sombras) >= 3 and len(set(radios)) <= 1 and len(set(sombras)) <= 1:
        return [f"Un solo border-radius y box-shadow en {len(radios) + len(sombras)} usos"]
    return []


def _detectar_a01(archivos_css: list[tuple[str, str]]) -> list[str]:
    if not archivos_css:
        return []
    css_total = "\n".join(_RE_COMENTARIO_CSS.sub(" ", t) for _, t in archivos_css)
    if not re.search(r"\{[^{}]*\}", css_total):
        return []
    tamanos = {t.strip() for t in re.findall(r"font-size\s*:\s*([^;}{]+);", css_total, re.I)}
    if len(tamanos) < 3:
        return [f"Solo {len(tamanos)} tamanos font-size distintos en CSS"]
    return []


def _detectar_a02(archivos_jsx: list[tuple[str, str]]) -> list[str]:
    if not archivos_jsx:
        return []
    texto_total = "\n".join(t for _, t in archivos_jsx)
    evidencia: list[str] = []
    if not _RE_ERROR_UI.search(texto_total):
        evidencia.append("Falta manejo de estado de error (_RE_ERROR_UI)")
    if not _RE_CARGA_VACIO.search(texto_total):
        evidencia.append("Falta estado explicito de carga o vacio")
    return evidencia


def _detectar_a03(archivos_jsx: list[tuple[str, str]]) -> list[str]:
    evidencia: list[str] = []
    for rel, texto in archivos_jsx:
        for m in re.finditer(r"<img\b([^>]*)>", texto, re.IGNORECASE):
            if not re.search(r"\balt\s*=", m.group(1), re.IGNORECASE):
                evidencia.append(f"{rel}: <img> sin alt")
        if _RE_LOREM_PLACEHOLDER.search(texto):
            evidencia.append(f"{rel}: placeholder o lorem ipsum")
    return evidencia


def _detectar_a04(archivos_css: list[tuple[str, str]]) -> list[str]:
    evidencia: list[str] = []
    for rel, texto in archivos_css:
        limpio = _RE_COMENTARIO_CSS.sub(" ", texto)
        for m in re.finditer(r"\b(?:padding|margin|gap)(?:-(?:top|right|bottom|left))?\s*:\s*([^;}{]+);", limpio, re.I):
            for px_m in re.finditer(r"\b(\d+)px\b", m.group(1)):
                val = int(px_m.group(1))
                if val > 0 and val % 4 != 0:
                    evidencia.append(f"{rel}: {val}px fuera de escala x4")
    return evidencia


MOTIVO_MIN_PISO = 20  # caracteres: una regla de piso solo se exonera con una razon real, no con "ok"
_RE_REGLA_SELLO = re.compile(r"\b([PRA]\d{2})\b")


def extraer_reglas_sello_texto(texto: str) -> list[str]:
    """Extrae codigos de regla validos (P01..P09, R01..R11, A01..A04) evitando falsos positivos como 'Papel A4'."""
    encontradas: list[str] = []
    vistas: set[str] = set()
    for codigo in _RE_REGLA_SELLO.findall((texto or "").upper()):
        if codigo in _REGLAS_POR_ID and codigo not in vistas:
            vistas.add(codigo)
            encontradas.append(codigo)
    return encontradas


def extraer_exoneraciones_desde_decisiones(items: list[dict[str, Any]]) -> dict[str, str]:
    """Construye mapa {regla_id: motivo} validando contra el catalogo real de reglas del Sello."""
    exoneradas: dict[str, str] = {}
    for item in items:
        titulo = str(item.get("titulo") or "")
        motivo = str(item.get("decision") or titulo).strip()
        for regla_id in extraer_reglas_sello_texto(titulo):
            exoneradas.setdefault(regla_id, motivo)
    return exoneradas


def validar_motivo_exoneracion_reglas(titulo: str, motivo: str) -> None:
    """Exige motivo >= MOTIVO_MIN_PISO si el titulo referencia alguna regla de nivel piso."""
    reglas = extraer_reglas_sello_texto(titulo)
    piso_ids = [rid for rid in reglas if _REGLAS_POR_ID[rid]["nivel"] == "piso"]
    if piso_ids and len((motivo or "").strip()) < MOTIVO_MIN_PISO:
        raise ValueError(
            f"Exonerar regla(s) de piso ({', '.join(piso_ids)}) exige motivo de al menos {MOTIVO_MIN_PISO} caracteres."
        )


def _exonera(h: dict[str, Any], ex_map: dict[str, str]) -> bool:
    """Reflejo y acabado se exoneran con cualquier motivo; el piso exige un motivo explicito."""
    motivo = (ex_map.get(h["id"]) or "").strip()
    if h["id"] not in ex_map:
        return False
    if h["nivel"] == "piso":
        return len(motivo) >= MOTIVO_MIN_PISO
    return True


def _calcular_puntaje(hallazgos: list[dict[str, Any]], exoneradas: dict[str, str] | None) -> tuple[int, list[dict[str, Any]], list[dict[str, Any]]]:
    ex_map = exoneradas or {}
    activos: list[dict[str, Any]] = []
    exonerados_lista: list[dict[str, Any]] = []
    penalizacion_total = 0
    for h in hallazgos:
        if _exonera(h, ex_map):
            exonerados_lista.append({**h, "motivo_exoneracion": ex_map[h["id"]]})
        else:
            activos.append(h)
            penalizacion_total += h["penalizacion"]
    return max(0, 100 - penalizacion_total), activos, exonerados_lista


def evaluar_sello(ruta_proyecto: str | Path, exoneradas: dict[str, str] | None = None) -> dict[str, Any]:
    """Evalua estaticamente un proyecto contra las reglas del Sello de Originalidad."""
    raiz = Path(ruta_proyecto).resolve()
    if not raiz.is_dir():
        raise ValueError(f"Ruta de proyecto invalida: {ruta_proyecto}")

    archivos = _iterar_archivos_proyecto(raiz)
    archivos_css = [(rel, _leer_texto(p)) for p, rel in archivos if p.suffix.lower() in _EXT_CSS]
    archivos_jsx = [(rel, _leer_texto(p)) for p, rel in archivos if p.suffix.lower() in _EXT_JSX]
    archivos_texto = [(rel, _leer_texto(p)) for p, rel in archivos if p.suffix.lower() in _EXT_TEXTO]

    detectores: dict[str, list[str]] = {
        "P01": _detectar_p01(archivos_css, archivos_jsx),
        "P02": _detectar_p02(archivos_css),
        "P03": _detectar_p03(archivos_css),
        "P04": _detectar_p04(archivos_css),
        "P05": _detectar_p05(archivos_css),
        "P06": _detectar_p06(archivos_css),
        "P07": _detectar_p07(archivos_jsx),
        "P08": _detectar_p08(archivos_css, archivos_jsx),
        "R01": _detectar_r01(archivos_css, archivos_jsx),
        "R02": _detectar_r02(archivos_css),
        "R03": _detectar_r03(archivos_jsx),
        "R04": _detectar_r04(archivos_jsx),
        "R05": _detectar_r05(archivos_jsx),
        "R06": _detectar_r06(archivos_texto),
        "R07": _detectar_r07(archivos_css, archivos_jsx),
        "R08": _detectar_r08(archivos_jsx),
        "R11": _detectar_r11(archivos_css),
        "A01": _detectar_a01(archivos_css),
        "A02": _detectar_a02(archivos_jsx),
        "A03": _detectar_a03(archivos_jsx),
        "A04": _detectar_a04(archivos_css),
    }

    hallazgos = [_hallazgo(rid, len(ev), ev) for rid, ev in detectores.items() if ev]
    puntaje, activos, exonerados = _calcular_puntaje(hallazgos, exoneradas)

    resumen_niveles = {
        "piso": sum(1 for h in activos if h["nivel"] == "piso"),
        "reflejo": sum(1 for h in activos if h["nivel"] == "reflejo"),
        "acabado": sum(1 for h in activos if h["nivel"] == "acabado"),
    }
    if resumen_niveles["piso"] > 0:
        nivel_global = "piso"
    elif resumen_niveles["reflejo"] > 0:
        nivel_global = "reflejo"
    elif resumen_niveles["acabado"] > 0:
        nivel_global = "acabado"
    else:
        nivel_global = "aprobado"

    return {
        "ok": puntaje >= 75 and not any(h["nivel"] == "piso" for h in activos),
        "nivel": nivel_global,
        "ruta_proyecto": str(raiz),
        "puntaje": puntaje,
        "hallazgos": activos,
        "exonerados": exonerados,
        "pendientes_ia": [_REGLAS_POR_ID["P09"]],
        "pendientes_render": [_REGLAS_POR_ID["R09"], _REGLAS_POR_ID["R10"]],
        "resumen_niveles": resumen_niveles,
    }


def evaluar_sello_render(url_app: str, exoneradas: dict[str, str] | None = None) -> dict[str, Any]:
    """Evalua reglas render (R09, R10 y desbordes) usando Playwright en 375, 768, 1280 y 1920px."""
    url_limpia = auditor_ui_externa.validar_url_local(url_app)
    if not url_limpia:
        raise ValueError("url_app es obligatoria para evaluar_sello_render.")

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {
            "ejecutado": False,
            "motivo": "Playwright no esta instalado.",
            "puntaje": 100,
            "hallazgos": [],
            "viewports": [],
        }

    hallazgos: list[dict[str, Any]] = []
    viewports: list[dict[str, Any]] = []
    with sync_playwright() as pw:
        navegador = pw.chromium.launch(headless=True)
        try:
            pagina = navegador.new_page()
            for ancho, alto in _VIEWPORTS_RENDER:
                pagina.set_viewport_size({"width": ancho, "height": alto})
                pagina.goto(url_limpia, wait_until="domcontentloaded", timeout=10000)
                med = pagina.evaluate(
                    """() => {
                        const desborde = document.documentElement.scrollWidth > window.innerWidth;
                        const hero = document.querySelector('header, section, main > div:first-child');
                        const heroAlto = hero ? hero.getBoundingClientRect().height : 0;
                        const texto = (document.body.innerText || '').trim().split(/\\s+/).filter(Boolean).length;
                        return { desborde, heroAlto, texto };
                    }"""
                )
                viewports.append({"viewport": f"{ancho}x{alto}", **med})
                if ancho == 1280 and med["heroAlto"] > 800:
                    hallazgos.append(_hallazgo("R09", 1, [f"Hero mide {int(med['heroAlto'])}px > 800px en 1280x800"]))
                if ancho == 1280 and med["texto"] > 80:
                    hallazgos.append(_hallazgo("R10", 1, [f"{med['texto']} palabras visibles (> 80)"]))
                if med["desborde"]:
                    hallazgos.append(_hallazgo("P05", 1, [f"Desborde horizontal en {ancho}x{alto}"]))
        finally:
            navegador.close()

    puntaje, activos, exonerados = _calcular_puntaje(hallazgos, exoneradas)
    return {
        "ejecutado": True,
        "url_app": url_limpia,
        "puntaje": puntaje,
        "hallazgos": activos,
        "exonerados": exonerados,
        "viewports": viewports,
    }


def comparar_referentes_sello(ruta_proyecto: str | Path, referentes: list[dict[str, Any]]) -> dict[str, Any]:
    """Calcula afinidad informativa (0-100) del proyecto frente a los tokens de referentes."""
    raiz = Path(ruta_proyecto).resolve()
    archivos = _iterar_archivos_proyecto(raiz)
    css_total = "\n".join(_leer_texto(p) for p, _ in archivos if p.suffix.lower() in _EXT_CSS)
    colores_proj = {c.upper() for c in re.findall(r"#[0-9a-fA-F]{6}\b", css_total)}
    radios_proj = set(re.findall(r"border-radius\s*:\s*([^;}{]+);", css_total, re.I))
    fuentes_proj = " ".join(re.findall(r"font-family\s*:\s*([^;}{]+);", css_total, re.I)).lower()

    comparaciones: list[dict[str, Any]] = []
    for ref in referentes:
        tokens = ref.get("tokens") or {}
        paleta_ref = {str(v).upper() for v in (tokens.get("colores") or tokens.get("paleta") or []) if isinstance(v, str)}
        if isinstance(tokens.get("paleta_m13"), dict):
            paleta_ref.update(str(v).upper() for v in tokens["paleta_m13"].values())
        score = 50
        if paleta_ref and colores_proj:
            coincidencias = len(colores_proj & paleta_ref)
            score = min(100, 30 + int((coincidencias / max(1, len(paleta_ref))) * 50))
        if radios_proj and tokens.get("radios"):
            score = min(100, score + 10)
        tipografia_ref = str(tokens.get("tipografia") or "").lower()
        if tipografia_ref and any(p.strip() in fuentes_proj for p in tipografia_ref.split(",") if p.strip()):
            score = min(100, score + 10)
        comparaciones.append({
            "referente": ref.get("nombre") or ref.get("id") or "referente",
            "afinidad": score,
        })

    afinidad_max = max((c["afinidad"] for c in comparaciones), default=0)
    return {
        "afinidad_global": afinidad_max,
        "comparaciones": comparaciones,
        "informativo": True,
    }
