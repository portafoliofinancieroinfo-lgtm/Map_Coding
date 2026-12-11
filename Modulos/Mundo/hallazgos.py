"""Gestion de hallazgos tecnicos asociados al mundo de un proyecto."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from Backend import base_datos
from Modulos.Mundo.saneado import (
    limpiar_texto_invisible,
    normalizar_etiquetas,
    normalizar_proyecto_ruta,
    sanear_html_o_markdown,
)


def _fila_a_dict(fila: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": fila["id"],
        "proyecto_ruta": fila["proyecto_ruta"],
        "titulo": fila["titulo"],
        "descripcion": fila["descripcion"],
        "severidad": fila["severidad"],
        "estado": fila["estado"],
        "archivo_relacionado": fila["archivo_relacionado"],
        "etiquetas": json.loads(fila["etiquetas_json"] or "[]"),
        "creado_en": fila["creado_en"],
        "actualizado_en": fila["actualizado_en"],
    }


def guardar_hallazgo(
    proyecto_ruta: str,
    titulo: str,
    descripcion: str = "",
    severidad: str = "media",
    estado: str = "abierto",
    archivo_relacionado: str = "",
    etiquetas: list[str] | None = None,
) -> dict[str, Any]:
    """Registra un hallazgo tecnico para el proyecto indicado."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    titulo_limpio = limpiar_texto_invisible(titulo).strip()
    if not titulo_limpio:
        raise ValueError("El titulo del hallazgo no puede estar vacio.")

    desc_limpia = sanear_html_o_markdown(descripcion, max_bytes=65536)
    sev_limpia = limpiar_texto_invisible(severidad).strip().lower() or "media"
    estado_limpio = limpiar_texto_invisible(estado).strip().lower() or "abierto"
    archivo_limpio = limpiar_texto_invisible(archivo_relacionado).strip()
    etiquetas_json = json.dumps(normalizar_etiquetas(etiquetas), ensure_ascii=False)

    with base_datos.obtener_conexion() as conn:
        cur = conn.execute(
            """
            INSERT INTO mundo_hallazgos (
                proyecto_ruta, titulo, descripcion, severidad, estado, archivo_relacionado, etiquetas_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (ruta, titulo_limpio, desc_limpia, sev_limpia, estado_limpio, archivo_limpio, etiquetas_json),
        )
        fila = conn.execute(
            "SELECT * FROM mundo_hallazgos WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
    assert fila is not None
    return _fila_a_dict(fila)


def listar_hallazgos(
    proyecto_ruta: str,
    estado: str = "",
    limite: int = 100,
) -> list[dict[str, Any]]:
    """Lista hallazgos de un proyecto, opcionalmente filtrados por estado."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    tope = max(1, min(int(limite), 500))
    estado_limpio = limpiar_texto_invisible(estado).strip().lower()

    with base_datos.obtener_conexion() as conn:
        if estado_limpio:
            filas = conn.execute(
                """
                SELECT id, proyecto_ruta, titulo, descripcion, severidad, estado, archivo_relacionado, etiquetas_json, creado_en, actualizado_en FROM mundo_hallazgos
                WHERE proyecto_ruta = ? AND estado = ?
                ORDER BY actualizado_en DESC, id DESC
                LIMIT ?
                """,
                (ruta, estado_limpio, tope),
            ).fetchall()
        else:
            filas = conn.execute(
                """
                SELECT id, proyecto_ruta, titulo, descripcion, severidad, estado, archivo_relacionado, etiquetas_json, creado_en, actualizado_en FROM mundo_hallazgos
                WHERE proyecto_ruta = ?
                ORDER BY actualizado_en DESC, id DESC
                LIMIT ?
                """,
                (ruta, tope),
            ).fetchall()
    return [_fila_a_dict(f) for f in filas]


def eliminar_hallazgo(proyecto_ruta: str, hallazgo_id: int) -> bool:
    """Elimina un hallazgo por id dentro del proyecto indicado."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    with base_datos.obtener_conexion() as conn:
        cur = conn.execute(
            "DELETE FROM mundo_hallazgos WHERE proyecto_ruta = ? AND id = ?",
            (ruta, int(hallazgo_id)),
        )
    return cur.rowcount > 0
