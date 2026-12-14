"""Gestion de propuestas HTML saneadas asociadas al mundo de un proyecto."""

from __future__ import annotations

import sqlite3
from typing import Any

from Backend import base_datos
from Backend.propuestas import normalizar_estado_propuesta, normalizar_propuesta_visual
from Modulos.Mundo.saneado import (
    contiene_secreto,
    limpiar_texto_invisible,
    normalizar_proyecto_ruta,
    sanear_html_o_markdown,
)


def _fila_a_dict(fila: sqlite3.Row) -> dict[str, Any]:
    return normalizar_propuesta_visual(
        propuesta_id=fila["id"],
        titulo=fila["titulo"],
        resumen=fila["resumen"],
        html=fila["html_saneado"],
        estado=fila["estado"],
        extras={
            "proyecto_ruta": fila["proyecto_ruta"],
            "html_saneado": fila["html_saneado"],
            "creado_en": fila["creado_en"],
            "actualizado_en": fila["actualizado_en"],
        },
    )


def guardar_propuesta(
    proyecto_ruta: str,
    titulo: str,
    html: str,
    resumen: str = "",
    estado: str = "borrador",
) -> dict[str, Any]:
    """Guarda una propuesta HTML saneada con bloqueo de recursos remotos."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    titulo_limpio = sanear_html_o_markdown(titulo, max_bytes=512).strip()
    if not titulo_limpio:
        raise ValueError("El titulo de la propuesta no puede estar vacio.")
    if contiene_secreto(titulo) or contiene_secreto(html) or contiene_secreto(resumen):
        raise ValueError("La propuesta contiene posibles secretos o credenciales y fue rechazada.")

    resumen_limpio = sanear_html_o_markdown(resumen, max_bytes=32768)
    html_limpio = sanear_html_o_markdown(html, max_bytes=204800, bloquear_remotos=True)
    estado_limpio = normalizar_estado_propuesta(limpiar_texto_invisible(estado))

    with base_datos.obtener_conexion() as conn:
        cur = conn.execute(
            """
            INSERT INTO mundo_propuestas (
                proyecto_ruta, titulo, resumen, html_saneado, estado
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (ruta, titulo_limpio, resumen_limpio, html_limpio, estado_limpio),
        )
        fila = conn.execute(
            "SELECT * FROM mundo_propuestas WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
    assert fila is not None
    return _fila_a_dict(fila)


def listar_propuestas(proyecto_ruta: str, limite: int = 50) -> list[dict[str, Any]]:
    """Lista propuestas de un proyecto ordenadas por actualizacion descendente."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    tope = max(1, min(int(limite), 500))

    with base_datos.obtener_conexion() as conn:
        filas = conn.execute(
            """
            SELECT id, proyecto_ruta, titulo, resumen, html_saneado, estado, creado_en, actualizado_en FROM mundo_propuestas
            WHERE proyecto_ruta = ?
            ORDER BY actualizado_en DESC, id DESC
            LIMIT ?
            """,
            (ruta, tope),
        ).fetchall()
    return [_fila_a_dict(f) for f in filas]


def eliminar_propuesta(proyecto_ruta: str, propuesta_id: int) -> bool:
    """Elimina una propuesta por id dentro del proyecto indicado."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    with base_datos.obtener_conexion() as conn:
        cur = conn.execute(
            "DELETE FROM mundo_propuestas WHERE proyecto_ruta = ? AND id = ?",
            (ruta, int(propuesta_id)),
        )
    return cur.rowcount > 0
