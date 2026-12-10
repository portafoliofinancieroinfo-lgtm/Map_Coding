"""Utilidades de color compartidas entre modulos (los modulos no se importan entre si)."""

import re
from typing import Any

_PATRON_HEX6 = re.compile(r"#[0-9a-fA-F]{6}")
_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
CLAVES_COLOR_PIEZA = ("fondo", "texto", "primario", "acento")


def normalizar_hex(valor: object) -> str | None:
    """Devuelve '#RRGGBB' en mayusculas o None; es la unica via para meter colores en CSS."""
    if isinstance(valor, str) and _PATRON_HEX6.fullmatch(valor):
        return valor.upper()
    return None


def _hex_a_rgb(color: str) -> tuple[int, int, int]:
    coincidencia = _HEX_RE.match((color or "").strip())
    if not coincidencia:
        raise ValueError(f"Color hexadecimal invalido: '{color}'.")
    hex_str = coincidencia.group(1)
    if len(hex_str) == 3:
        hex_str = "".join(c * 2 for c in hex_str)
    return int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16)


def luminancia(rgb: tuple[int, int, int]) -> float:
    """Luminancia relativa WCAG (0 negro, 1 blanco) de un color RGB 0-255."""
    r, g, b = ((c / 255) for c in rgb)
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def calcular_contraste_wcag(color_a: str, color_b: str) -> dict[str, Any]:
    """Calcula la relacion de contraste WCAG 2.1 entre dos colores hexadecimales."""
    l1 = luminancia(_hex_a_rgb(color_a))
    l2 = luminancia(_hex_a_rgb(color_b))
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


def texto_legible_sobre(fondo_hex: str) -> str:
    """Elige texto oscuro o blanco segun la luminancia del fondo."""
    rgb = tuple(int(fondo_hex[i : i + 2], 16) for i in (1, 3, 5))
    return "#0D043A" if luminancia(rgb) > 0.4 else "#FFFFFF"
