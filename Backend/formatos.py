"""Formatos de pieza (ancho, alto) en px: unica fuente para Diseno, Render y la API."""

DIMENSIONES_FORMATO: dict[str, tuple[int, int]] = {
    "4:5": (1080, 1350),
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
    "landing": (1440, 900),
}

# Formatos de redes sociales (sin landing), los que llevan las plantillas generadas.
FORMATOS_REDES: list[str] = ["4:5", "9:16", "16:9"]
