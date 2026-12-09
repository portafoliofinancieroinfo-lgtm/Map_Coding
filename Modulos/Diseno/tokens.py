"""Definicion de tokens visuales M13, Zero, Questrade, contraste WCAG y exportacion CSS/Tailwind."""

import json
import re
from typing import Any

from Backend import rutas
from Backend.formatos import DIMENSIONES_FORMATO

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
