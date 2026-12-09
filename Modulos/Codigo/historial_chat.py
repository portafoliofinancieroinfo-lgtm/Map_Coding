"""Persistencia SQLite de conversaciones y mensajes para el Chat de Map_Studio."""

import json
from typing import Any

from Backend import base_datos


def listar_conversaciones(limite: int = 50) -> list[dict[str, Any]]:
    """Devuelve las conversaciones ordenadas por actividad reciente."""
    with base_datos.obtener_conexion() as conn:
        filas = conn.execute(
            """
            SELECT c.id, c.titulo, c.proveedor, c.ruta_app, c.sistema_prompt,
                   c.creado_en, c.actualizado_en,
                   COUNT(m.id) AS total_mensajes
            FROM conversaciones_chat c
            LEFT JOIN mensajes_chat m ON m.conversacion_id = c.id
            GROUP BY c.id
            ORDER BY c.actualizado_en DESC, c.id DESC
            LIMIT ?
            """,
            (max(1, min(limite, 200)),),
        ).fetchall()
    return [dict(fila) for fila in filas]


def crear_conversacion(
    titulo: str = "Nueva conversacion",
    proveedor: str = "ollama",
    ruta_app: str = "",
    sistema_prompt: str = "",
) -> dict[str, Any]:
    """Crea una conversacion nueva y devuelve su registro."""
    titulo_limpio = (titulo or "Nueva conversacion").strip()[:120] or "Nueva conversacion"
    with base_datos.obtener_conexion() as conn:
        cursor = conn.execute(
            """
            INSERT INTO conversaciones_chat (titulo, proveedor, ruta_app, sistema_prompt)
            VALUES (?, ?, ?, ?)
            """,
            (titulo_limpio, proveedor.strip() or "ollama", ruta_app.strip(), sistema_prompt.strip()),
        )
        conv_id = int(cursor.lastrowid)
        fila = conn.execute(
            "SELECT * FROM conversaciones_chat WHERE id = ?",
            (conv_id,),
        ).fetchone()
    resultado = dict(fila)
    resultado["total_mensajes"] = 0
    return resultado


def obtener_conversacion(conv_id: int) -> dict[str, Any]:
    """Obtiene una conversacion con su lista completa de mensajes."""
    with base_datos.obtener_conexion() as conn:
        fila = conn.execute(
            "SELECT * FROM conversaciones_chat WHERE id = ?",
            (conv_id,),
        ).fetchone()
        if not fila:
            raise LookupError(f"Conversacion {conv_id} no encontrada.")
        mensajes_raw = conn.execute(
            """
            SELECT id, conversacion_id, autor, texto, accion, datos_json, adjunto_nombre, creado_en
            FROM mensajes_chat
            WHERE conversacion_id = ?
            ORDER BY id ASC
            """,
            (conv_id,),
        ).fetchall()

    mensajes: list[dict[str, Any]] = []
    for m in mensajes_raw:
        item = dict(m)
        try:
            item["datos"] = json.loads(item.pop("datos_json") or "{}")
        except json.JSONDecodeError:
            item["datos"] = {}
        mensajes.append(item)

    datos_conv = dict(fila)
    datos_conv["mensajes"] = mensajes
    return datos_conv


def actualizar_conversacion(
    conv_id: int,
    titulo: str | None = None,
    proveedor: str | None = None,
    ruta_app: str | None = None,
    sistema_prompt: str | None = None,
) -> dict[str, Any]:
    """Actualiza metadatos de una conversacion existente."""
    campos: list[str] = []
    valores: list[Any] = []
    if titulo is not None:
        campos.append("titulo = ?")
        valores.append(titulo.strip()[:120] or "Conversacion")
    if proveedor is not None:
        campos.append("proveedor = ?")
        valores.append(proveedor.strip() or "ollama")
    if ruta_app is not None:
        campos.append("ruta_app = ?")
        valores.append(ruta_app.strip())
    if sistema_prompt is not None:
        campos.append("sistema_prompt = ?")
        valores.append(sistema_prompt.strip())

    with base_datos.obtener_conexion() as conn:
        existe = conn.execute(
            "SELECT id FROM conversaciones_chat WHERE id = ?", (conv_id,)
        ).fetchone()
        if not existe:
            raise LookupError(f"Conversacion {conv_id} no encontrada.")
        if campos:
            campos.append("actualizado_en = datetime('now')")
            valores.append(conv_id)
            conn.execute(
                f"UPDATE conversaciones_chat SET {', '.join(campos)} WHERE id = ?",
                valores,
            )
    return obtener_conversacion(conv_id)


def eliminar_conversacion(conv_id: int) -> dict[str, Any]:
    """Elimina una conversacion y sus mensajes en cascada."""
    with base_datos.obtener_conexion() as conn:
        cursor = conn.execute(
            "DELETE FROM conversaciones_chat WHERE id = ?",
            (conv_id,),
        )
        if cursor.rowcount == 0:
            raise LookupError(f"Conversacion {conv_id} no encontrada.")
    return {"eliminada": True, "id": conv_id}


def eliminar_todas_conversaciones() -> dict[str, Any]:
    """Vacia todas las conversaciones y mensajes del historial de chat."""
    with base_datos.obtener_conexion() as conn:
        cursor = conn.execute("DELETE FROM conversaciones_chat")
    return {"eliminadas": int(cursor.rowcount)}


def agregar_mensaje(
    conv_id: int,
    autor: str,
    texto: str,
    accion: str = "",
    datos: dict[str, Any] | None = None,
    adjunto_nombre: str = "",
) -> dict[str, Any]:
    """Inserta un mensaje y actualiza la marca temporal de la conversacion."""
    if autor not in {"usuario", "asistente"}:
        raise ValueError("El autor del mensaje debe ser 'usuario' o 'asistente'.")
    datos_str = json.dumps(datos or {}, ensure_ascii=False)
    with base_datos.obtener_conexion() as conn:
        existe = conn.execute(
            "SELECT id FROM conversaciones_chat WHERE id = ?", (conv_id,)
        ).fetchone()
        if not existe:
            raise LookupError(f"Conversacion {conv_id} no encontrada.")
        cursor = conn.execute(
            """
            INSERT INTO mensajes_chat (conversacion_id, autor, texto, accion, datos_json, adjunto_nombre)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (conv_id, autor, texto, accion, datos_str, adjunto_nombre.strip()),
        )
        conn.execute(
            "UPDATE conversaciones_chat SET actualizado_en = datetime('now') WHERE id = ?",
            (conv_id,),
        )
        msg_id = int(cursor.lastrowid)
        fila = conn.execute(
            "SELECT id, conversacion_id, autor, texto, accion, datos_json, adjunto_nombre, creado_en FROM mensajes_chat WHERE id = ?",
            (msg_id,),
        ).fetchone()
    item = dict(fila)
    item["datos"] = json.loads(item.pop("datos_json") or "{}")
    return item


def obtener_contexto_reciente(conv_id: int, limite: int = 8) -> list[dict[str, str]]:
    """Devuelve los ultimos N mensajes en orden cronologico para memoria multi-turno."""
    with base_datos.obtener_conexion() as conn:
        filas = conn.execute(
            """
            SELECT autor, texto, adjunto_nombre
            FROM mensajes_chat
            WHERE conversacion_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (conv_id, max(1, min(limite, 20))),
        ).fetchall()
    return [
        {
            "autor": str(f["autor"]),
            "texto": str(f["texto"]),
            "adjunto_nombre": str(f["adjunto_nombre"] or ""),
        }
        for f in reversed(filas)
    ]
