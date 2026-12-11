"""Gestion de decisiones de arquitectura o diseno asociadas al mundo de un proyecto."""

from __future__ import annotations

import sqlite3
from typing import Any

from Backend import base_datos
from Modulos.Mundo.saneado import (
    limpiar_texto_invisible,
    normalizar_proyecto_ruta,
    sanear_html_o_markdown,
)


def _fila_a_dict(fila: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": fila["id"],
        "proyecto_ruta": fila["proyecto_ruta"],
        "titulo": fila["titulo"],
        "contexto": fila["contexto"],
        "decision": fila["decision"],
        "alternativas": fila["alternativas"],
        "consecuencias": fila["consecuencias"],
        "estado": fila["estado"],
        "creado_en": fila["creado_en"],
        "actualizado_en": fila["actualizado_en"],
    }


def registrar_decision(
    proyecto_ruta: str,
    titulo: str,
    decision: str,
    contexto: str = "",
    alternativas: str = "",
    consecuencias: str = "",
    estado: str = "aceptada",
) -> dict[str, Any]:
    """Registra una decision tecnica o de producto para el proyecto indicado."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    titulo_limpio = limpiar_texto_invisible(titulo).strip()
    decision_limpia = sanear_html_o_markdown(decision, max_bytes=65536).strip()
    if not titulo_limpio or not decision_limpia:
        raise ValueError("El titulo y la decision son obligatorios.")

    contexto_limpio = sanear_html_o_markdown(contexto, max_bytes=65536)
    alternativas_limpias = sanear_html_o_markdown(alternativas, max_bytes=65536)
    consecuencias_limpias = sanear_html_o_markdown(consecuencias, max_bytes=65536)
    estado_limpio = limpiar_texto_invisible(estado).strip().lower() or "aceptada"

    with base_datos.obtener_conexion() as conn:
        cur = conn.execute(
            """
            INSERT INTO mundo_decisiones (
                proyecto_ruta, titulo, contexto, decision, alternativas, consecuencias, estado
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ruta,
                titulo_limpio,
                contexto_limpio,
                decision_limpia,
                alternativas_limpias,
                consecuencias_limpias,
                estado_limpio,
            ),
        )
        fila = conn.execute(
            "SELECT * FROM mundo_decisiones WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
    assert fila is not None
    return _fila_a_dict(fila)


def listar_decisiones(
    proyecto_ruta: str,
    filtro: str = "",
    limite: int = 50,
) -> list[dict[str, Any]]:
    """Lista decisiones de un proyecto, con filtro opcional por titulo, contexto o decision."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    tope = max(1, min(int(limite), 500))
    termino = limpiar_texto_invisible(filtro).strip()

    with base_datos.obtener_conexion() as conn:
        if termino:
            patron = f"%{termino}%"
            filas = conn.execute(
                """
                SELECT id, proyecto_ruta, titulo, contexto, decision, alternativas, consecuencias, estado, creado_en, actualizado_en FROM mundo_decisiones
                WHERE proyecto_ruta = ?
                  AND (titulo LIKE ? OR contexto LIKE ? OR decision LIKE ?)
                ORDER BY actualizado_en DESC, id DESC
                LIMIT ?
                """,
                (ruta, patron, patron, patron, tope),
            ).fetchall()
        else:
            filas = conn.execute(
                """
                SELECT id, proyecto_ruta, titulo, contexto, decision, alternativas, consecuencias, estado, creado_en, actualizado_en FROM mundo_decisiones
                WHERE proyecto_ruta = ?
                ORDER BY actualizado_en DESC, id DESC
                LIMIT ?
                """,
                (ruta, tope),
            ).fetchall()
    return [_fila_a_dict(f) for f in filas]


def eliminar_decision(proyecto_ruta: str, decision_id: int) -> bool:
    """Elimina una decision por id dentro del proyecto indicado."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    with base_datos.obtener_conexion() as conn:
        cur = conn.execute(
            "DELETE FROM mundo_decisiones WHERE proyecto_ruta = ? AND id = ?",
            (ruta, int(decision_id)),
        )
    return cur.rowcount > 0
