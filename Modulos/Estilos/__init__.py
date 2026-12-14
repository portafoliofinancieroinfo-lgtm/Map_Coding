"""Modulo de validacion WCAG, gestion de propuestas de estilo y exportacion de tokens."""

from Modulos.Estilos.gestor import (
    aplicar_propuesta,
    exportar_propuesta,
    generar_css_propuesta,
    generar_tailwind_propuesta,
    guardar_propuesta,
    listar_propuestas,
    validar_propuesta_estilo,
)

__all__ = [
    "aplicar_propuesta",
    "exportar_propuesta",
    "generar_css_propuesta",
    "generar_tailwind_propuesta",
    "guardar_propuesta",
    "listar_propuestas",
    "validar_propuesta_estilo",
]
