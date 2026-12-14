"""Definicion de tokens visuales M13, Zero, Questrade, contraste WCAG y exportacion CSS/Tailwind."""

from collections import Counter
import colorsys
from html import escape
import json
import re
from typing import Any

from Backend import colores as backend_colores
from Backend.colores import _hex_a_rgb, calcular_contraste_wcag
from Backend.propuestas import normalizar_propuesta_visual
from Backend import rutas
from Backend.formatos import DIMENSIONES_FORMATO
from Modulos.Referentes.ingestor import CONTEXTOS_APP, normalizar_contexto_app

PALETA_M13: dict[str, str] = {
    "fondo_abismo": "#0D043A",
    "azul_profundo": "#032787",
    "azul_primario": "#206FE3",
    "acento_suave": "#7090E8",
    "superficie_tenue": "#B8C3E8",
    "acento_magenta": "#F9AFED",
    "blanco_editorial": "#FFFFFF",
}

TIPOGRAFIA_ZERO: dict[str, str] = {
    "titulos": "Space Grotesk, Inter, system-ui, sans-serif",
    "cuerpo": "Inter, system-ui, sans-serif",
    "mono": "JetBrains Mono, Consolas, monospace",
}

CONTRASTE_QUESTRADE: dict[str, str] = {
    "texto_sobre_oscuro": "#FFFFFF",
    "texto_secundario_oscuro": "#B8C3E8",
    "texto_sobre_claro": "#0D043A",
    "borde_tarjeta": "rgba(184, 195, 232, 0.28)",
}

FORMATOS_101_GENAI: dict[str, dict[str, int]] = {
    nombre: {"ancho": ancho, "alto": alto} for nombre, (ancho, alto) in DIMENSIONES_FORMATO.items()
}

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def _archivo_tokens_personalizados():
    return rutas.DATOS / "tokens_personalizados.json"


def obtener_tokens_estudio() -> dict[str, Any]:
    """Devuelve el diccionario unificado de tokens del estudio."""
    return {
        "paleta_m13": dict(PALETA_M13),
        "tipografia_zero": dict(TIPOGRAFIA_ZERO),
        "contraste_questrade": dict(CONTRASTE_QUESTRADE),
        "formatos_101_genai": FORMATOS_101_GENAI,
        "radios": {"tarjeta_px": 14, "boton_px": 10},
    }


def cargar_tokens_personalizados() -> dict[str, Any]:
    """Carga tokens personalizados desde Datos/tokens_personalizados.json mezclados con los base."""
    base = obtener_tokens_estudio()
    archivo = _archivo_tokens_personalizados()
    if not archivo.exists():
        return base
    try:
        guardados = json.loads(archivo.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return base
    if not isinstance(guardados, dict):
        return base

    for clave in ("paleta_m13", "tipografia_zero", "contraste_questrade", "radios"):
        if isinstance(guardados.get(clave), dict):
            base[clave] = {**base[clave], **guardados[clave]}
    return base


def guardar_tokens_personalizados(tokens_dict: dict[str, Any]) -> dict[str, Any]:
    """Valida y persiste tokens personalizados en Datos/tokens_personalizados.json."""
    actual = cargar_tokens_personalizados()
    for clave in ("paleta_m13", "tipografia_zero", "contraste_questrade", "radios"):
        if isinstance(tokens_dict.get(clave), dict):
            actual[clave] = {**actual[clave], **tokens_dict[clave]}
    rutas.asegurar_directorios()
    _archivo_tokens_personalizados().write_text(
        json.dumps(actual, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return actual


def exportar_tokens_codigo(tokens_dict: dict[str, Any] | None, formato: str) -> dict[str, Any]:
    """Genera codigo CSS Variables o Tailwind config a partir de los tokens."""
    datos = tokens_dict or cargar_tokens_personalizados()
    paleta = datos.get("paleta_m13", PALETA_M13)
    tipos = datos.get("tipografia_zero", TIPOGRAFIA_ZERO)
    radios = datos.get("radios", {"tarjeta_px": 14, "boton_px": 10})
    fmt = (formato or "css").strip().lower()

    if fmt == "css":
        lineas = [":root {"]
        for k, v in paleta.items():
            lineas.append(f"  --color-{k.replace('_', '-')}: {v};")
        for k, v in tipos.items():
            lineas.append(f"  --fuente-{k.replace('_', '-')}: {v};")
        for k, v in radios.items():
            lineas.append(f"  --radio-{k.replace('_', '-')}: {v}px;")
        lineas.append("}")
        return {"formato": "css", "codigo": "\n".join(lineas)}

    if fmt == "tailwind":
        config = {
            "theme": {
                "extend": {
                    "colors": {k.replace("_", "-"): v for k, v in paleta.items()},
                    "fontFamily": {k: [x.strip() for x in str(v).split(",")] for k, v in tipos.items()},
                    "borderRadius": {k.replace("_px", ""): f"{v}px" for k, v in radios.items()},
                }
            }
        }
        return {
            "formato": "tailwind",
            "codigo": "module.exports = " + json.dumps(config, indent=2, ensure_ascii=False) + ";\n",
        }

    raise ValueError("Formato de exportacion no soportado. Usa 'css' o 'tailwind'.")


_FUENTES_GENERICAS_TOKENS = {
    "serif",
    "sans-serif",
    "monospace",
    "system-ui",
    "cursive",
    "fantasy",
    "ui-sans-serif",
    "ui-serif",
    "ui-monospace",
    "inherit",
}
_FUENTES_MONO_CONOCIDAS = ("jetbrains mono", "fira code", "ibm plex mono", "consolas", "source code pro", "roboto mono")
_DENSIDAD_POR_CONTEXTO = {
    "saas_dashboard": "alta",
    "herramienta_dev": "alta",
    "fintech": "alta",
    "ecommerce": "media",
    "general": "media",
    "landing_editorial": "editorial",
}


def _normalizar_hex6(valor: str) -> str | None:
    limpio = (valor or "").strip()
    if not limpio.startswith("#"):
        limpio = f"#{limpio}"
    if len(limpio) == 4 and _HEX_RE.match(limpio):
        limpio = "#" + "".join(c * 2 for c in limpio[1:])
    elif len(limpio) == 9 and re.fullmatch(r"#[0-9a-fA-F]{8}", limpio):
        limpio = limpio[:7]
    return backend_colores.normalizar_hex(limpio)


def _saturacion_hex(hex6: str) -> float:
    r, g, b = _hex_a_rgb(hex6)
    return colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)[1]


def _luminancia_hex(hex6: str) -> float:
    return backend_colores.luminancia(_hex_a_rgb(hex6))


def _elegir_texto_wcag(fondo_hex: str, candidatos: list[str], preferido_claro: bool) -> str:
    """Elige un color de texto con contraste WCAG >= 4.5 sobre fondo_hex."""
    ordenados = sorted(
        candidatos,
        key=lambda c: _luminancia_hex(c),
        reverse=preferido_claro,
    )
    for cand in ordenados:
        if calcular_contraste_wcag(fondo_hex, cand)["aa_normal"]:
            return cand
    return backend_colores.texto_legible_sobre(fondo_hex)


def interpolar_diseno_optimo(
    contexto_app: str,
    referentes: list[dict[str, Any]],
    tokens_actuales: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Interpola paleta WCAG, tipografia y layout optimos segun referentes del contexto."""
    ctx = normalizar_contexto_app(contexto_app)
    con_resumen = [r for r in referentes if isinstance(r.get("resumen"), dict) and r["resumen"]]
    filtrados = [
        r for r in con_resumen if normalizar_contexto_app(r.get("contexto_app")) == ctx
    ]
    fallback_general = False
    if filtrados:
        seleccionados = filtrados
    else:
        seleccionados = con_resumen
        fallback_general = True

    conteo_colores: Counter[str] = Counter()
    conteo_fuentes: Counter[str] = Counter()
    conteo_mono: Counter[str] = Counter()
    conteo_patrones: Counter[str] = Counter()

    for ref in seleccionados:
        resumen = ref.get("resumen") or {}
        for col in resumen.get("colores") or []:
            hx = _normalizar_hex6(str(col))
            if hx:
                conteo_colores[hx] += 1
        for fuente in resumen.get("fuentes") or []:
            limpia = str(fuente or "").split(",")[0].strip().strip("\"'")
            if not limpia or limpia.startswith("var(") or limpia.lower() in _FUENTES_GENERICAS_TOKENS:
                continue
            if any(m in limpia.lower() for m in _FUENTES_MONO_CONOCIDAS) or "mono" in limpia.lower():
                conteo_mono[limpia] += 1
            else:
                conteo_fuentes[limpia] += 1
        for patron in resumen.get("patrones") or []:
            p = str(patron or "").strip().lower()
            if p:
                conteo_patrones[p] += 1

    candidatos_hex = [hx for hx, _ in conteo_colores.most_common()]
    oscuros = [hx for hx in candidatos_hex if _luminancia_hex(hx) < 0.16]
    claros = [hx for hx in candidatos_hex if _luminancia_hex(hx) > 0.72]
    medios = [hx for hx in candidatos_hex if 0.16 <= _luminancia_hex(hx) <= 0.72]

    fondo_oscuro = min(oscuros, key=_luminancia_hex) if oscuros else PALETA_M13["fondo_abismo"]
    fondo_claro = max(claros, key=_luminancia_hex) if claros else "#F8FAFC"
    superficie = (
        next((hx for hx in oscuros if hx != fondo_oscuro), None)
        or (medios[0] if medios else "#141B3A")
    )
    texto_sobre_oscuro = _elegir_texto_wcag(fondo_oscuro, claros + ["#FFFFFF"], preferido_claro=True)
    texto_sobre_claro = _elegir_texto_wcag(fondo_claro, oscuros + ["#0D043A"], preferido_claro=False)

    vivos = sorted(
        (
            hx
            for hx in candidatos_hex
            if hx not in (fondo_oscuro, fondo_claro, texto_sobre_oscuro, texto_sobre_claro)
            and _saturacion_hex(hx) >= 0.2
            and calcular_contraste_wcag(fondo_oscuro, hx)["aa_grande"]
        ),
        key=lambda hx: (-conteo_colores[hx], -_saturacion_hex(hx)),
    )
    primario = vivos[0] if vivos else PALETA_M13["azul_primario"]
    acento = next((hx for hx in vivos[1:] if hx != primario), PALETA_M13["acento_magenta"])

    fuentes_top = [f for f, _ in conteo_fuentes.most_common(4)]
    display = f"{fuentes_top[0]}, Inter, system-ui, sans-serif" if fuentes_top else TIPOGRAFIA_ZERO["titulos"]
    cuerpo = (
        f"{fuentes_top[1]}, system-ui, sans-serif"
        if len(fuentes_top) > 1
        else (f"{fuentes_top[0]}, system-ui, sans-serif" if fuentes_top else TIPOGRAFIA_ZERO["cuerpo"])
    )
    mono_top = [f for f, _ in conteo_mono.most_common(1)]
    mono = f"{mono_top[0]}, Consolas, monospace" if mono_top else TIPOGRAFIA_ZERO["mono"]

    patrones_frecuentes = [p for p, _ in conteo_patrones.most_common(4)]
    layout_tipo = next((p for p in patrones_frecuentes if p in ("bento", "grid", "flex")), "grid")
    densidad = _DENSIDAD_POR_CONTEXTO.get(ctx, "media")

    actuales = tokens_actuales or cargar_tokens_personalizados()
    paleta_actual = actuales.get("paleta_m13", PALETA_M13)
    tipos_actuales = actuales.get("tipografia_zero", TIPOGRAFIA_ZERO)
    contraste_actual = actuales.get("contraste_questrade", CONTRASTE_QUESTRADE)

    brechas: list[dict[str, str]] = []
    fondo_actual = str(paleta_actual.get("fondo_abismo") or PALETA_M13["fondo_abismo"])
    texto_actual = str(contraste_actual.get("texto_sobre_oscuro") or CONTRASTE_QUESTRADE["texto_sobre_oscuro"])
    if fondo_actual.upper() != fondo_oscuro.upper():
        brechas.append({
            "campo": "paleta_m13.fondo_abismo",
            "actual": fondo_actual,
            "recomendado": fondo_oscuro,
            "motivo": f"Alineado al fondo dominante observado en referentes de contexto '{ctx}'.",
        })
    primario_actual = str(paleta_actual.get("azul_primario") or PALETA_M13["azul_primario"])
    if primario_actual.upper() != primario.upper():
        brechas.append({
            "campo": "paleta_m13.azul_primario",
            "actual": primario_actual,
            "recomendado": primario,
            "motivo": "Color primario dominante con contraste AA >= 3.0 para acciones.",
        })
    try:
        ratio_actual = calcular_contraste_wcag(fondo_actual, texto_actual)["ratio"]
    except ValueError:
        ratio_actual = 0.0
    if ratio_actual < 4.5:
        brechas.append({
            "campo": "contraste_questrade.texto_sobre_oscuro",
            "actual": texto_actual,
            "recomendado": texto_sobre_oscuro,
            "motivo": f"El contraste actual ({ratio_actual}) es menor a WCAG AA 4.5.",
        })
    titulos_actual = str(tipos_actuales.get("titulos") or TIPOGRAFIA_ZERO["titulos"])
    if titulos_actual.split(",")[0].strip().lower() != display.split(",")[0].strip().lower():
        brechas.append({
            "campo": "tipografia_zero.titulos",
            "actual": titulos_actual,
            "recomendado": display,
            "motivo": f"Tipografia display dominante en referentes '{ctx}'.",
        })

    return {
        "contexto_app": ctx,
        "contextos_disponibles": list(CONTEXTOS_APP),
        "referentes_usados": len(seleccionados),
        "fallback_general": fallback_general,
        "paleta_optima": {
            "fondo_oscuro": fondo_oscuro,
            "fondo_claro": fondo_claro,
            "superficie": superficie,
            "texto_sobre_oscuro": texto_sobre_oscuro,
            "texto_sobre_claro": texto_sobre_claro,
            "primario": primario,
            "acento": acento,
            "contraste_oscuro_wcag": calcular_contraste_wcag(fondo_oscuro, texto_sobre_oscuro)["ratio"],
            "contraste_claro_wcag": calcular_contraste_wcag(fondo_claro, texto_sobre_claro)["ratio"],
        },
        "tipografia_dominante": {
            "display": display,
            "cuerpo": cuerpo,
            "mono": mono,
        },
        "layout_dominante": {
            "tipo": layout_tipo,
            "densidad": densidad,
            "patrones_frecuentes": patrones_frecuentes,
        },
        "brechas": brechas,
    }


def _sintetizar_ux_referentes(referentes: list[dict[str, Any]]) -> dict[str, Any]:
    """Consolida jerarquia UX, estados, densidad y patrones de interaccion de referentes."""
    conteo_jerarquia: Counter[str] = Counter()
    conteo_estados: Counter[str] = Counter()
    conteo_patrones: Counter[str] = Counter()
    conteo_densidad: Counter[str] = Counter()
    conteo_ritmo: Counter[str] = Counter()
    referentes_con_ux = 0

    for ref in referentes:
        resumen = ref.get("resumen") if isinstance(ref, dict) else None
        if not isinstance(resumen, dict):
            continue
        ux = resumen.get("interaccion_ux")
        if not isinstance(ux, dict) or not ux:
            continue
        referentes_con_ux += 1
        for sec in ux.get("jerarquia_secciones") or []:
            s = str(sec).strip().lower()
            if s:
                conteo_jerarquia[s] += 1
        for est in ux.get("estados_detectados") or []:
            e = str(est).strip().lower()
            if e:
                conteo_estados[e] += 1
        for pat in ux.get("patrones_interaccion") or []:
            p = str(pat).strip().lower()
            if p:
                conteo_patrones[p] += 1
        dr = ux.get("densidad_ritmo")
        if isinstance(dr, dict):
            nivel = str(dr.get("nivel") or "").strip().lower()
            ritmo = str(dr.get("ritmo_visual") or "").strip().lower()
            if nivel:
                conteo_densidad[nivel] += 1
            if ritmo:
                conteo_ritmo[ritmo] += 1

    jerarquia = [k for k, _ in conteo_jerarquia.most_common(8)] or [
        "navegacion",
        "hero",
        "cards",
        "cta",
    ]
    estados = [k for k, _ in conteo_estados.most_common(7)] or [
        "hover",
        "focus-visible",
        "transiciones",
    ]
    patrones = [k for k, _ in conteo_patrones.most_common(7)] or [
        "feedback_microinteraccion",
        "acciones_rapidas_cta",
    ]
    densidad = conteo_densidad.most_common(1)[0][0] if conteo_densidad else "equilibrada"
    ritmo = conteo_ritmo.most_common(1)[0][0] if conteo_ritmo else "modular_tarjetas"

    return {
        "referentes_con_ux": referentes_con_ux,
        "jerarquia_secciones": jerarquia,
        "estados_detectados": estados,
        "densidad_dominante": densidad,
        "ritmo_visual": ritmo,
        "patrones_interaccion": patrones,
    }


def _construir_capa_tokens_css(
    paleta: dict[str, str],
    tipografia: dict[str, str],
    densidad: str,
) -> str:
    """Capa 1: tokens CSS con variables de color, tipografia, ritmo y transicion."""
    espacio_base = "10px" if densidad == "compacta" else ("20px" if densidad == "amplia" else "14px")
    radio_tarjeta = "10px" if densidad == "compacta" else "14px"
    return "\n".join([
        ":root {",
        f"  --color-fondo: {paleta['fondo']};",
        f"  --color-superficie: {paleta['superficie']};",
        f"  --color-texto: {paleta['texto']};",
        f"  --color-primario: {paleta['primario']};",
        f"  --color-acento: {paleta['acento']};",
        f"  --fuente-display: {tipografia['display']};",
        f"  --fuente-cuerpo: {tipografia['cuerpo']};",
        f"  --fuente-mono: {tipografia.get('mono', TIPOGRAFIA_ZERO['mono'])};",
        f"  --espacio-base: {espacio_base};",
        f"  --radio-tarjeta: {radio_tarjeta};",
        "  --radio-boton: 10px;",
        "  --borde-sutil: 1px solid rgba(148, 163, 184, 0.24);",
        "  --transicion-base: 160ms ease;",
        "}",
    ])


def _construir_capa_componentes_base(ux_sintesis: dict[str, Any]) -> dict[str, Any]:
    """Capa 2: catalogo de componentes base y sus reglas CSS interactivas."""
    estados_base = list(dict.fromkeys(["hover", "focus-visible", *ux_sintesis.get("estados_detectados", [])]))[:6]
    patrones = set(ux_sintesis.get("patrones_interaccion") or [])
    jerarquia = set(ux_sintesis.get("jerarquia_secciones") or [])

    css_componentes = "\n".join([
        "*, *::before, *::after { box-sizing: border-box; }",
        "body { margin: 0; padding: calc(var(--espacio-base) * 1.5); background: var(--color-fondo); color: var(--color-texto); font-family: var(--fuente-cuerpo); line-height: 1.5; }",
        "h1, h2, h3 { font-family: var(--fuente-display); margin: 0 0 8px 0; }",
        ".topbar { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 12px 16px; background: var(--color-superficie); border-radius: var(--radio-tarjeta); border: var(--borde-sutil); margin-bottom: var(--espacio-base); position: sticky; top: 0; }",
        ".hero { padding: calc(var(--espacio-base) * 1.4); border-radius: var(--radio-tarjeta); border: var(--borde-sutil); background: linear-gradient(135deg, var(--color-superficie), var(--color-fondo)); margin-bottom: var(--espacio-base); }",
        ".tabs { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: var(--espacio-base); }",
        ".tab { padding: 6px 12px; border-radius: 999px; border: var(--borde-sutil); background: transparent; color: var(--color-texto); font-size: 12px; font-weight: 600; transition: background var(--transicion-base), border-color var(--transicion-base); }",
        ".tab.activa, .tab:hover { border-color: var(--color-primario); background: rgba(32, 111, 227, 0.18); }",
        ".badge { background: var(--color-acento); color: var(--color-fondo); padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }",
        ".grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: var(--espacio-base); }",
        ".card { background: var(--color-superficie); padding: calc(var(--espacio-base) * 1.15); border-radius: var(--radio-tarjeta); border: var(--borde-sutil); transition: transform var(--transicion-base), border-color var(--transicion-base); }",
        ".card:hover { transform: translateY(-2px); border-color: var(--color-primario); }",
        ".muted { opacity: 0.78; font-size: 13px; margin: 0 0 12px 0; }",
        ".actions { display: flex; gap: 8px; flex-wrap: wrap; }",
        ".btn { display: inline-flex; align-items: center; background: var(--color-primario); color: #FFFFFF; padding: 7px 12px; border-radius: var(--radio-boton); border: 0; font-size: 12px; font-weight: 600; transition: filter var(--transicion-base), transform var(--transicion-base); }",
        ".btn:hover { filter: brightness(1.08); transform: translateY(-1px); }",
        ".btn:focus-visible, .tab:focus-visible { outline: 2px solid var(--color-acento); outline-offset: 2px; }",
        ".filtro { width: 100%; max-width: 280px; padding: 8px 12px; border-radius: var(--radio-boton); border: var(--borde-sutil); background: var(--color-fondo); color: var(--color-texto); font-size: 12.5px; }",
    ])

    piezas: list[dict[str, Any]] = [
        {
            "nombre": "BarraNavegacion",
            "rol": "navegacion_sticky" if "navegacion_sticky" in patrones else "navegacion",
            "estados": ["default", "sticky"],
            "clases": [".topbar", ".badge"],
        },
        {
            "nombre": "TarjetaModular",
            "rol": "cards",
            "estados": [e for e in estados_base if e in ("hover", "transiciones")] or ["hover"],
            "clases": [".grid", ".card", ".muted"],
        },
        {
            "nombre": "BotonAccion",
            "rol": "cta",
            "estados": [e for e in estados_base if e in ("hover", "focus-visible", "active", "disabled")] or ["hover", "focus-visible"],
            "clases": [".actions", ".btn"],
        },
    ]
    if "tabs" in jerarquia or "pestanas_y_vistas" in patrones:
        piezas.append({
            "nombre": "BarraPestanas",
            "rol": "tabs",
            "estados": ["activa", "hover", "focus-visible"],
            "clases": [".tabs", ".tab"],
        })
    if "busqueda_y_filtros" in patrones or "formularios" in jerarquia:
        piezas.append({
            "nombre": "CampoFiltro",
            "rol": "formularios",
            "estados": ["focus", "focus-visible"],
            "clases": [".filtro"],
        })

    return {
        "css": css_componentes,
        "piezas": piezas,
    }


def _construir_html_preview_seguro(
    nombre_app: str,
    titulo_propuesta: str,
    paleta: dict[str, str],
    tipografia: dict[str, str],
    pantallas: list[dict[str, Any]],
    tokens_css: str | None = None,
    componentes_css: str | None = None,
    ux_sintesis: dict[str, Any] | None = None,
) -> str:
    """Capa 3: genera HTML autocontenido seguro (sin <script> ni atributos on*=) para previsualizacion."""
    app_seguro = escape(nombre_app or "MiApp")
    titulo_seguro = escape(titulo_propuesta)
    ux = ux_sintesis or _sintetizar_ux_referentes([])
    css_tokens = tokens_css or _construir_capa_tokens_css(paleta, tipografia, ux.get("densidad_dominante", "equilibrada"))
    css_comp = componentes_css or _construir_capa_componentes_base(ux)["css"]

    tarjetas = []
    tabs_html = []
    for idx, p in enumerate(pantallas[:3]):
        nombre_p = escape(str(p.get("nombre") or "Vista"))
        tabs_html.append(f"<span class='tab{' activa' if idx == 0 else ''}' role='tab'>{nombre_p}</span>")
        botones = "".join(
            f"<span class='btn'>{escape(str(b))}</span>" for b in (p.get("botones") or [])[:3]
        )
        comps = ", ".join(escape(str(c)) for c in (p.get("componentes") or [])[:4])
        tarjetas.append(
            f"<article class='card'><h3>{nombre_p}</h3><p class='muted'>{comps}</p><div class='actions'>{botones}</div></article>"
        )

    patrones = set(ux.get("patrones_interaccion") or [])
    bloque_filtro = (
        "<input class='filtro' type='search' placeholder='Filtrar vistas o acciones...' aria-label='Filtrar'/>"
        if ("busqueda_y_filtros" in patrones or "formularios_inline" in patrones)
        else ""
    )
    resumen_ux = escape(
        f"Ritmo: {ux.get('ritmo_visual', 'modular_tarjetas')} | Densidad: {ux.get('densidad_dominante', 'equilibrada')}"
    )

    return (
        "<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'/>"
        f"<title>{app_seguro} - {titulo_seguro}</title>"
        f"<style>{css_tokens}\n{css_comp}</style></head><body>"
        f"<header class='topbar'><strong>{app_seguro}</strong>{bloque_filtro}<span class='badge'>{titulo_seguro}</span></header>"
        f"<section class='hero'><h1>{titulo_seguro}</h1><p class='muted'>{resumen_ux}</p></section>"
        f"<nav class='tabs' role='tablist' aria-label='Vistas principales'>{''.join(tabs_html)}</nav>"
        f"<main class='grid'>{''.join(tarjetas)}</main>"
        "</body></html>"
    )


def _resumir_mejoras_visuales(
    contexto_app: str,
    tema: str,
    paleta: dict[str, str],
    ux_sintesis: dict[str, Any],
    optimo: dict[str, Any],
) -> list[str]:
    """Genera resumen accionable de mejoras visuales y UX basadas en referentes."""
    contraste = calcular_contraste_wcag(paleta["fondo"], paleta["texto"])["ratio"]
    mejoras = [
        f"Contraste WCAG verificado ({contraste}:1) en tema '{tema}' para contexto '{contexto_app}'.",
        f"Jerarquia modular ordenada ({', '.join(ux_sintesis['jerarquia_secciones'][:5])}) con ritmo '{ux_sintesis['ritmo_visual']}'.",
        f"Estados interactivos cubiertos ({', '.join(ux_sintesis['estados_detectados'][:5])}) con transiciones consistentes.",
    ]
    if ux_sintesis.get("patrones_interaccion"):
        mejoras.append(
            "Patrones UX adoptados desde referentes: "
            + ", ".join(ux_sintesis["patrones_interaccion"][:4])
            + "."
        )
    if optimo.get("brechas"):
        mejoras.append(f"Cierra {len(optimo['brechas'])} brecha(s) de paleta/tipografia frente a los referentes activos.")
    return mejoras


_PANTALLAS_POR_CONTEXTO: dict[str, list[dict[str, Any]]] = {
    "herramienta_dev": [
        {"nombre": "Workspace y Explorador", "botones": ["Analizar", "Exportar"], "componentes": ["ArbolArchivo", "PanelCodigo", "BadgeEstado"]},
        {"nombre": "Auditoria y Seguridad", "botones": ["Ejecutar PISA", "Copiar Plan"], "componentes": ["Scorecard", "TablaHallazgos", "AlertaSeguridad"]},
        {"nombre": "Tokens y Preview", "botones": ["Aplicar Tema", "Guardar"], "componentes": ["SelectorPaleta", "PreviewMarco"]},
    ],
    "fintech": [
        {"nombre": "Resumen Ejecutivo", "botones": ["Transferir", "Exportar CSV"], "componentes": ["KpiCard", "GraficoFlujo", "TablaMovimientos"]},
        {"nombre": "Cuentas y Reglas", "botones": ["Nueva Regla", "Auditar"], "componentes": ["ListaCuentas", "ModalConfirmacion"]},
    ],
    "ecommerce": [
        {"nombre": "Catalogo y Colecciones", "botones": ["Agregar", "Filtrar"], "componentes": ["GridProducto", "BarraFiltros", "BadgeStock"]},
        {"nombre": "Checkout Seguro", "botones": ["Pagar", "Aplicar Cupon"], "componentes": ["ResumenCarrito", "FormularioPago"]},
    ],
    "saas_dashboard": [
        {"nombre": "Panel Operativo", "botones": ["Crear", "Compartir"], "componentes": ["BentoKpi", "TablaActividad", "Buscador"]},
        {"nombre": "Configuracion y Equipo", "botones": ["Invitar", "Guardar"], "componentes": ["ListaMiembros", "TarjetaPermisos"]},
    ],
}


def proponer_rediseno_por_capas(
    contexto_app: str,
    referentes: list[dict[str, Any]],
    nombre_app: str = "MiApp",
    tema: str = "oscuro",
) -> dict[str, Any]:
    """Genera una propuesta de rediseno estructurada en 3 capas + resumen de mejoras visuales."""
    ctx = normalizar_contexto_app(contexto_app)
    nombre_limpio = (nombre_app or "").strip()[:60] or "MiApp"
    tema_limpio = (tema or "oscuro").strip().lower()
    if tema_limpio not in ("oscuro", "claro", "hibrido"):
        tema_limpio = "oscuro"

    optimo = interpolar_diseno_optimo(ctx, referentes)
    ux_sintesis = _sintetizar_ux_referentes(referentes)
    pal = optimo["paleta_optima"]
    tipo = optimo["tipografia_dominante"]
    pantallas_base = _PANTALLAS_POR_CONTEXTO.get(ctx, _PANTALLAS_POR_CONTEXTO["saas_dashboard"])

    paletas_por_tema = {
        "oscuro": {
            "fondo": pal["fondo_oscuro"],
            "superficie": pal["superficie"],
            "texto": pal["texto_sobre_oscuro"],
            "primario": pal["primario"],
            "acento": pal["acento"],
        },
        "claro": {
            "fondo": pal["fondo_claro"],
            "superficie": "#FFFFFF",
            "texto": pal["texto_sobre_claro"],
            "primario": pal["primario"],
            "acento": pal["acento"],
        },
        "hibrido": {
            "fondo": "#0F172A",
            "superficie": "#1E293B",
            "texto": "#F8FAFC",
            "primario": pal["primario"],
            "acento": "#38BDF8",
        },
    }
    titulos_por_tema = {
        "oscuro": "Rediseno Modular Dark Pro",
        "claro": "Rediseno Modular Editorial Claro",
        "hibrido": "Rediseno Modular Bento Hibrido",
    }

    paleta_tema = paletas_por_tema[tema_limpio]
    titulo = titulos_por_tema[tema_limpio]
    tokens_css = _construir_capa_tokens_css(paleta_tema, tipo, ux_sintesis["densidad_dominante"])
    componentes_base = _construir_capa_componentes_base(ux_sintesis)
    pantalla_html = _construir_html_preview_seguro(
        nombre_app=nombre_limpio,
        titulo_propuesta=titulo,
        paleta=paleta_tema,
        tipografia=tipo,
        pantallas=pantallas_base,
        tokens_css=tokens_css,
        componentes_css=componentes_base["css"],
        ux_sintesis=ux_sintesis,
    )
    mejoras = _resumir_mejoras_visuales(ctx, tema_limpio, paleta_tema, ux_sintesis, optimo)
    capas = {
        "tokens_css": tokens_css,
        "componentes_base": componentes_base,
        "pantalla_html": pantalla_html,
    }
    return normalizar_propuesta_visual(
        propuesta_id=f"rediseno_{tema_limpio}_{ctx}",
        titulo=titulo,
        resumen=f"Propuesta modular en 3 capas para '{ctx}' basada en {optimo['referentes_usados']} referentes.",
        html=pantalla_html,
        estado="borrador",
        tema=tema_limpio,
        paleta=paleta_tema,
        tipografia=tipo,
        pantallas=pantallas_base,
        capas=capas,
        mejoras_visuales=mejoras,
        extras={"referentes_ux": ux_sintesis},
    )


def proponer_frontends_interactivos(
    contexto_app: str,
    referentes: list[dict[str, Any]],
    nombre_app: str = "MiApp",
) -> dict[str, Any]:
    """Genera 3 propuestas de frontend modulares en 3 capas basadas en referentes reales y tokens WCAG."""
    ctx = normalizar_contexto_app(contexto_app)
    nombre_limpio = (nombre_app or "").strip()[:60] or "MiApp"
    optimo = interpolar_diseno_optimo(ctx, referentes)
    ux_sintesis = _sintetizar_ux_referentes(referentes)
    pal = optimo["paleta_optima"]
    tipo = optimo["tipografia_dominante"]
    pantallas_base = _PANTALLAS_POR_CONTEXTO.get(ctx, _PANTALLAS_POR_CONTEXTO["saas_dashboard"])

    especs = [
        {
            "id": "propuesta_dark_pro",
            "nombre": "Dark Pro Operativo",
            "tema": "oscuro",
            "descripcion": f"Interfaz oscura de alta densidad optimizada para '{ctx}' con contraste WCAG {pal['contraste_oscuro_wcag']}:1.",
            "paleta": {
                "fondo": pal["fondo_oscuro"],
                "superficie": pal["superficie"],
                "texto": pal["texto_sobre_oscuro"],
                "primario": pal["primario"],
                "acento": pal["acento"],
            },
        },
        {
            "id": "propuesta_editorial_claro",
            "nombre": "Editorial Claro WCAG",
            "tema": "claro",
            "descripcion": f"Diseno luminoso de lectura comoda para '{ctx}' con contraste {pal['contraste_claro_wcag']}:1.",
            "paleta": {
                "fondo": pal["fondo_claro"],
                "superficie": "#FFFFFF",
                "texto": pal["texto_sobre_claro"],
                "primario": pal["primario"],
                "acento": pal["acento"],
            },
        },
        {
            "id": "propuesta_bento_modular",
            "nombre": "Bento Modular Hibrido",
            "tema": "hibrido",
            "descripcion": f"Arquitectura modular tipo bento basada en {optimo['referentes_usados']} referentes del contexto '{ctx}'.",
            "paleta": {
                "fondo": "#0F172A",
                "superficie": "#1E293B",
                "texto": "#F8FAFC",
                "primario": pal["primario"],
                "acento": "#38BDF8",
            },
        },
    ]

    propuestas: list[dict[str, Any]] = []
    componentes_base = _construir_capa_componentes_base(ux_sintesis)
    for esp in especs:
        tokens_css = _construir_capa_tokens_css(esp["paleta"], tipo, ux_sintesis["densidad_dominante"])
        html_preview = _construir_html_preview_seguro(
            nombre_app=nombre_limpio,
            titulo_propuesta=esp["nombre"],
            paleta=esp["paleta"],
            tipografia=tipo,
            pantallas=pantallas_base,
            tokens_css=tokens_css,
            componentes_css=componentes_base["css"],
            ux_sintesis=ux_sintesis,
        )
        mejoras = _resumir_mejoras_visuales(ctx, esp["tema"], esp["paleta"], ux_sintesis, optimo)
        capas = {
            "tokens_css": tokens_css,
            "componentes_base": componentes_base,
            "pantalla_html": html_preview,
        }
        propuestas.append(
            normalizar_propuesta_visual(
                propuesta_id=esp["id"],
                titulo=esp["nombre"],
                resumen=esp["descripcion"],
                html=html_preview,
                estado="borrador",
                tema=esp["tema"],
                paleta=esp["paleta"],
                tipografia=tipo,
                pantallas=pantallas_base,
                capas=capas,
                mejoras_visuales=mejoras,
            )
        )

    resumen_mejoras = list(
        dict.fromkeys(
            mejora
            for prop in propuestas
            for mejora in prop.get("mejoras_visuales", [])
        )
    )

    return {
        "contexto_app": ctx,
        "nombre_app": nombre_limpio,
        "referentes_usados": optimo["referentes_usados"],
        "referentes_ux": ux_sintesis,
        "resumen_mejoras_visuales": resumen_mejoras,
        "propuestas": propuestas,
    }
