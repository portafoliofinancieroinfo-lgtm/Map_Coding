"""Utilidades de color compartidas entre modulos (los modulos no se importan entre si)."""

import re

_PATRON_HEX6 = re.compile(r"#[0-9a-fA-F]{6}")
CLAVES_COLOR_PIEZA = ("fondo", "texto", "primario", "acento")


def normalizar_hex(valor: object) -> str | None:
    """Devuelve '#RRGGBB' en mayusculas o None; es la unica via para meter colores en CSS."""
    if isinstance(valor, str) and _PATRON_HEX6.fullmatch(valor):
        return valor.upper()
    return None


def luminancia(rgb: tuple[int, int, int]) -> float:
    """Luminancia relativa WCAG (0 negro, 1 blanco) de un color RGB 0-255."""
    r, g, b = ((c / 255) for c in rgb)
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def texto_legible_sobre(fondo_hex: str) -> str:
    """Elige texto oscuro o blanco segun la luminancia del fondo."""
    rgb = tuple(int(fondo_hex[i : i + 2], 16) for i in (1, 3, 5))
    return "#0D043A" if luminancia(rgb) > 0.4 else "#FFFFFF"
