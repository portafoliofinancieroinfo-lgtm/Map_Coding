"""Gestion de documentos Markdown externos asociados al mundo de un proyecto."""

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
    contenido = fila["contenido_md"]
    if envolver:
        origen = fila["fuente_url"] or fila["titulo"]
        contenido = envolver_contenido_externo(contenido, origen=origen, confianza=fila["confianza"])
    return {
        "id": fila["id"],
        "proyecto_ruta": fila["proyecto_ruta"],
        "referente_id": fila["referente_id"],
        "titulo": fila["titulo"],
        "fuente_url": fila["fuente_url"],
        "contenido_md": contenido,
        "etiquetas": json.loads(fila["etiquetas_json"] or "[]"),
        "confianza": fila["confianza"],
        "creado_en": fila["creado_en"],
        "actualizado_en": fila["actualizado_en"],
    }


def guardar_documento(
    proyecto_ruta: str,
    titulo: str,
    contenido_md: str,
    fuente_url: str = "",
    referente_id: int | None = None,
    etiquetas: list[str] | None = None,
) -> dict[str, Any]:
    """Valida URL y secretos, sanea Markdown a 200 KB y guarda un documento con confianza='externo'."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    titulo_limpio = sanear_html_o_markdown(titulo, max_bytes=512).strip()
    if not titulo_limpio:
        raise ValueError("El titulo del documento no puede estar vacio.")

    url_limpia = normalizar_url_externa(fuente_url) if fuente_url and fuente_url.strip() else ""
    if contiene_secreto(titulo) or contiene_secreto(contenido_md) or contiene_secreto(url_limpia):
        raise ValueError("El documento contiene posibles secretos o credenciales y fue rechazado.")

    contenido_saneado = sanear_html_o_markdown(contenido_md, max_bytes=204800)
    etiquetas_json = json.dumps(normalizar_etiquetas(etiquetas), ensure_ascii=False)

    with base_datos.obtener_conexion() as conn:
        cur = conn.execute(
            """
            INSERT INTO mundo_documentos (
                proyecto_ruta, referente_id, titulo, fuente_url, contenido_md, etiquetas_json, confianza
            )
            VALUES (?, ?, ?, ?, ?, ?, 'externo')
            """,
            (ruta, referente_id, titulo_limpio, url_limpia, contenido_saneado, etiquetas_json),
        )
        fila = conn.execute(
            "SELECT * FROM mundo_documentos WHERE id = ?",
            (cur.lastrowid,),
        ).fetchone()
    assert fila is not None
    return _fila_a_dict(fila)


def listar_documentos(
    proyecto_ruta: str,
    filtro: str = "",
    limite: int = 50,
    envolver: bool = False,
) -> list[dict[str, Any]]:
    """Lista documentos de un proyecto; si envolver=True, aisla contenido_md como dato externo."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    tope = max(1, min(int(limite), 500))
    termino = limpiar_texto_invisible(filtro).strip()

    with base_datos.obtener_conexion() as conn:
        if termino:
            patron = f"%{termino}%"
            filas = conn.execute(
                """
                SELECT id, proyecto_ruta, referente_id, titulo, fuente_url, contenido_md, etiquetas_json, confianza, creado_en, actualizado_en FROM mundo_documentos
                WHERE proyecto_ruta = ?
                  AND (titulo LIKE ? OR fuente_url LIKE ? OR contenido_md LIKE ?)
                ORDER BY actualizado_en DESC, id DESC
                LIMIT ?
                """,
                (ruta, patron, patron, patron, tope),
            ).fetchall()
        else:
            filas = conn.execute(
                """
                SELECT id, proyecto_ruta, referente_id, titulo, fuente_url, contenido_md, etiquetas_json, confianza, creado_en, actualizado_en FROM mundo_documentos
                WHERE proyecto_ruta = ?
                ORDER BY actualizado_en DESC, id DESC
                LIMIT ?
                """,
                (ruta, tope),
            ).fetchall()
    return [_fila_a_dict(f, envolver=envolver) for f in filas]


def eliminar_documento(proyecto_ruta: str, documento_id: int) -> bool:
    """Elimina un documento por id dentro del proyecto indicado."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    with base_datos.obtener_conexion() as conn:
        cur = conn.execute(
            "DELETE FROM mundo_documentos WHERE proyecto_ruta = ? AND id = ?",
            (ruta, int(documento_id)),
        )
    return cur.rowcount > 0
