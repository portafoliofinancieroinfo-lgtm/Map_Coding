"""Contrato unificado de propuestas visuales compartido entre Referentes y Mundo."""

from __future__ import annotations

from typing import Any

ESTADOS_PROPUESTA: tuple[str, ...] = ("borrador", "activa", "aprobada", "descartada")


def normalizar_estado_propuesta(estado: str | None) -> str:
    """Normaliza el estado de una propuesta visual a valores canonicos."""
    limpio = (estado or "").strip().lower()
    return limpio if limpio in ESTADOS_PROPUESTA else "borrador"


def normalizar_propuesta_visual(
    *,
    propuesta_id: str | int,
    titulo: str,
    resumen: str = "",
    html: str = "",
    estado: str = "borrador",
    tema: str = "",
    paleta: dict[str, Any] | None = None,
    tipografia: dict[str, Any] | None = None,
    pantallas: list[dict[str, Any]] | None = None,
    capas: dict[str, Any] | None = None,
    mejoras_visuales: list[str] | None = None,
    extras: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Construye una propuesta visual con esquema comun para Front (tokens) y Mundo."""
    titulo_limpio = str(titulo or "").strip()
    resumen_limpio = str(resumen or "").strip()
    html_limpio = str(html or "")
    estado_limpio = normalizar_estado_propuesta(estado)

    contrato: dict[str, Any] = {
        "id": propuesta_id,
        "titulo": titulo_limpio,
        "nombre": titulo_limpio,
        "resumen": resumen_limpio,
        "descripcion": resumen_limpio,
        "html": html_limpio,
        "html_preview": html_limpio,
        "estado": estado_limpio,
    }
    if tema:
        contrato["tema"] = str(tema)
    if paleta is not None:
        contrato["paleta"] = dict(paleta)
    if tipografia is not None:
        contrato["tipografia"] = dict(tipografia)
    if pantallas is not None:
        contrato["pantallas"] = list(pantallas)
    if capas is not None:
        contrato["capas"] = dict(capas)
    if mejoras_visuales is not None:
        contrato["mejoras_visuales"] = [str(m) for m in mejoras_visuales if str(m).strip()]
    if extras:
        contrato.update(extras)
    return contrato
