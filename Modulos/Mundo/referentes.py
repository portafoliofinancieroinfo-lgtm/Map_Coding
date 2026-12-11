"""Gestion de referentes externos asociados al mundo de un proyecto."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from Backend import base_datos
from Modulos.Mundo.saneado import (
    contiene_secreto,
    envolver_contenido_externo,
    limpiar_texto_invisible,
    normalizar_etiquetas,
    normalizar_proyecto_ruta,
    normalizar_url_externa,
    sanear_html_o_markdown,
)


def _fila_a_dict(fila: sqlite3.Row, envolver: bool = False) -> dict[str, Any]:
    notas = fila["notas"]
    if envolver:
        notas = envolver_contenido_externo(
            notas,
            origen=fila["url"] or fila["titulo"],
            confianza=fila["confianza"],
        )
    return {
        "id": fila["id"],
        "proyecto_ruta": fila["proyecto_ruta"],
        "url": fila["url"],
        "titulo": fila["titulo"],
        "categoria": fila["categoria"],
        "notas": notas,
        "etiquetas": json.loads(fila["etiquetas_json"] or "[]"),
        "confianza": fila["confianza"],
        "creado_en": fila["creado_en"],
        "actualizado_en": fila["actualizado_en"],
    }


def guardar_referente(
    proyecto_ruta: str,
    url: str,
    titulo: str = "",
    categoria: str = "general",
    notas: str = "",
    etiquetas: list[str] | None = None,
) -> dict[str, Any]:
    """Crea o actualiza un referente externo por (proyecto_ruta, url) con confianza='externo'."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    url_norm = normalizar_url_externa(url)
    titulo_limpio = sanear_html_o_markdown(titulo, max_bytes=512).strip()
    categoria_limpia = limpiar_texto_invisible(categoria).strip() or "general"
    notas_limpias = sanear_html_o_markdown(notas, max_bytes=65536)
    if contiene_secreto(notas) or contiene_secreto(titulo) or contiene_secreto(url_norm):
        raise ValueError("El referente contiene posibles secretos o credenciales y fue rechazado.")
    etiquetas_json = json.dumps(normalizar_etiquetas(etiquetas), ensure_ascii=False)

    with base_datos.obtener_conexion() as conn:
        conn.execute(
            """
            INSERT INTO mundo_referentes (
                proyecto_ruta, url, titulo, categoria, notas, etiquetas_json, confianza
            )
            VALUES (?, ?, ?, ?, ?, ?, 'externo')
            ON CONFLICT(proyecto_ruta, url) DO UPDATE SET
                titulo = excluded.titulo,
                categoria = excluded.categoria,
                notas = excluded.notas,
                etiquetas_json = excluded.etiquetas_json,
                confianza = 'externo',
                actualizado_en = datetime('now')
            """,
            (ruta, url_norm, titulo_limpio, categoria_limpia, notas_limpias, etiquetas_json),
        )
        fila = conn.execute(
            "SELECT * FROM mundo_referentes WHERE proyecto_ruta = ? AND url = ?",
            (ruta, url_norm),
        ).fetchone()
    assert fila is not None
    return _fila_a_dict(fila)


def listar_referentes(
    proyecto_ruta: str,
    filtro: str = "",
    limite: int = 50,
    envolver: bool = False,
) -> list[dict[str, Any]]:
    """Lista referentes de un proyecto filtrando opcionalmente por url, titulo o categoria."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    tope = max(1, min(int(limite), 500))
    termino = limpiar_texto_invisible(filtro).strip()

    with base_datos.obtener_conexion() as conn:
        if termino:
            patron = f"%{termino}%"
            filas = conn.execute(
                """
                SELECT id, proyecto_ruta, url, titulo, categoria, notas, etiquetas_json, confianza, creado_en, actualizado_en FROM mundo_referentes
                WHERE proyecto_ruta = ?
                  AND (url LIKE ? OR titulo LIKE ? OR categoria LIKE ? OR notas LIKE ?)
                ORDER BY actualizado_en DESC, id DESC
                LIMIT ?
                """,
                (ruta, patron, patron, patron, patron, tope),
            ).fetchall()
        else:
            filas = conn.execute(
                """
                SELECT id, proyecto_ruta, url, titulo, categoria, notas, etiquetas_json, confianza, creado_en, actualizado_en FROM mundo_referentes
                WHERE proyecto_ruta = ?
                ORDER BY actualizado_en DESC, id DESC
                LIMIT ?
                """,
                (ruta, tope),
            ).fetchall()
    return [_fila_a_dict(f, envolver=envolver) for f in filas]


def eliminar_referente(proyecto_ruta: str, referente_id: int) -> bool:
    """Elimina un referente por id dentro del proyecto indicado."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    with base_datos.obtener_conexion() as conn:
        cur = conn.execute(
            "DELETE FROM mundo_referentes WHERE proyecto_ruta = ? AND id = ?",
            (ruta, int(referente_id)),
        )
    return cur.rowcount > 0
