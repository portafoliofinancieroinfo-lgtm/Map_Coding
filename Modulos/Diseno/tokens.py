"""Definicion de tokens visuales M13, Zero, Questrade y formatos 101 GenAI."""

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
    "4:5": {"ancho": 1080, "alto": 1350},
    "9:16": {"ancho": 1080, "alto": 1920},
    "16:9": {"ancho": 1920, "alto": 1080},
    "landing": {"ancho": 1440, "alto": 900},
}


def obtener_tokens_estudio() -> dict[str, dict]:
    """Devuelve el diccionario unificado de tokens del estudio."""
    return {
        "paleta_m13": PALETA_M13,
        "tipografia_zero": TIPOGRAFIA_ZERO,
        "contraste_questrade": CONTRASTE_QUESTRADE,
        "formatos_101_genai": FORMATOS_101_GENAI,
    }
