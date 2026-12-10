"""Definicion de tokens visuales M13, Zero, Questrade, contraste WCAG y exportacion CSS/Tailwind."""

from collections import Counter
import colorsys
from html import escape
import json
import re
from typing import Any

from Backend import colores as backend_colores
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


def _hex_a_rgb(color: str) -> tuple[int, int, int]:
    coincidencia = _HEX_RE.match((color or "").strip())
    if not coincidencia:
        raise ValueError(f"Color hexadecimal invalido: '{color}'.")
    hex_str = coincidencia.group(1)
    if len(hex_str) == 3:
        hex_str = "".join(c * 2 for c in hex_str)
    return int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16)


def _luminancia_relativa(rgb: tuple[int, int, int]) -> float:
    def _canal(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * _canal(r) + 0.7152 * _canal(g) + 0.0722 * _canal(b)


def calcular_contraste_wcag(color_a: str, color_b: str) -> dict[str, Any]:
    """Calcula la relacion de contraste WCAG 2.1 entre dos colores hexadecimales."""
    l1 = _luminancia_relativa(_hex_a_rgb(color_a))
    l2 = _luminancia_relativa(_hex_a_rgb(color_b))
    claro, oscuro = (l1, l2) if l1 >= l2 else (l2, l1)
    ratio = round((claro + 0.05) / (oscuro + 0.05), 2)
    return {
        "color_a": color_a,
        "color_b": color_b,
        "ratio": ratio,
        "aa_normal": ratio >= 4.5,
        "aa_grande": ratio >= 3.0,
        "aaa_normal": ratio >= 7.0,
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


def _construir_html_preview_seguro(
    nombre_app: str,
    titulo_propuesta: str,
    paleta: dict[str, str],
    tipografia: dict[str, str],
    pantallas: list[dict[str, Any]],
) -> str:
    """Genera HTML autocontenido seguro (sin <script> ni atributos on*=) para previsualizacion."""
    app_seguro = escape(nombre_app or "MiApp")
    titulo_seguro = escape(titulo_propuesta)
    fondo = escape(paleta["fondo"])
    superficie = escape(paleta["superficie"])
    texto = escape(paleta["texto"])
    primario = escape(paleta["primario"])
    acento = escape(paleta["acento"])
    fuente_display = escape(tipografia["display"])
    fuente_cuerpo = escape(tipografia["cuerpo"])

    tarjetas = []
    for p in pantallas[:3]:
        nombre_p = escape(str(p.get("nombre") or "Vista"))
        botones = "".join(
            f"<span class='btn'>{escape(str(b))}</span>" for b in (p.get("botones") or [])[:3]
        )
        comps = ", ".join(escape(str(c)) for c in (p.get("componentes") or [])[:4])
        tarjetas.append(
            f"<article class='card'><h3>{nombre_p}</h3><p class='muted'>{comps}</p><div class='actions'>{botones}</div></article>"
        )

    return (
        "<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'/>"
        f"<title>{app_seguro} - {titulo_seguro}</title>"
        "<style>"
        f"body{{margin:0;padding:24px;background:{fondo};color:{texto};font-family:{fuente_cuerpo};}}"
        f"h1,h2,h3{{font-family:{fuente_display};margin:0 0 8px 0;}}"
        f".bar{{display:flex;justify-content:space-between;align-items:center;padding:12px 16px;background:{superficie};border-radius:12px;border:1px solid rgba(148,163,184,0.25);margin-bottom:18px;}}"
        f".badge{{background:{acento};color:{fondo};padding:4px 10px;border-radius:999px;font-size:12px;font-weight:700;}}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;}"
        f".card{{background:{superficie};padding:16px;border-radius:12px;border:1px solid rgba(148,163,184,0.22);}}"
        ".muted{opacity:.78;font-size:13px;margin:0 0 12px 0;}"
        ".actions{display:flex;gap:8px;flex-wrap:wrap;}"
        f".btn{{background:{primario};color:#FFFFFF;padding:6px 10px;border-radius:8px;font-size:12px;font-weight:600;}}"
        "</style></head><body>"
        f"<header class='bar'><strong>{app_seguro}</strong><span class='badge'>{titulo_seguro}</span></header>"
        f"<main class='grid'>{''.join(tarjetas)}</main>"
        "</body></html>"
    )


def proponer_frontends_interactivos(
    contexto_app: str,
    referentes: list[dict[str, Any]],
    nombre_app: str = "MiApp",
) -> dict[str, Any]:
    """Genera 3 propuestas de frontend basadas en referentes reales y tokens WCAG."""
    ctx = normalizar_contexto_app(contexto_app)
    nombre_limpio = (nombre_app or "").strip()[:60] or "MiApp"
    optimo = interpolar_diseno_optimo(ctx, referentes)
    pal = optimo["paleta_optima"]
    tipo = optimo["tipografia_dominante"]

    pantallas_por_contexto: dict[str, list[dict[str, Any]]] = {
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
    pantallas_base = pantallas_por_contexto.get(ctx, pantallas_por_contexto["saas_dashboard"])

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
    for esp in especs:
        html_preview = _construir_html_preview_seguro(
            nombre_app=nombre_limpio,
            titulo_propuesta=esp["nombre"],
            paleta=esp["paleta"],
            tipografia=tipo,
            pantallas=pantallas_base,
        )
        propuestas.append({
            **esp,
            "tipografia": dict(tipo),
            "pantallas": pantallas_base,
            "html_preview": html_preview,
        })

    return {
        "contexto_app": ctx,
        "nombre_app": nombre_limpio,
        "referentes_usados": optimo["referentes_usados"],
        "propuestas": propuestas,
    }
