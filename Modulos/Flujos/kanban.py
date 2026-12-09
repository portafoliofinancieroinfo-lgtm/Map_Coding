"""CRUD de tarjetas Kanban en SQLite y disparo de hooks hacia n8n local."""

import json
from pathlib import Path
from typing import Any
import urllib.error
import urllib.request

from Backend import base_datos

ESTADOS_KANBAN = ("idea", "guion_ia", "diseno", "aprobado", "publicado")


def listar_tareas(estado: str | None = None, db_path: Path | None = None) -> list[dict[str, Any]]:
    """Lista tarjetas del tablero Kanban, opcionalmente filtradas por estado."""
    with base_datos.obtener_conexion(db_path) as conn:
        if estado:
            if estado not in ESTADOS_KANBAN:
                raise ValueError(f"Estado Kanban invalido: {estado}")
            filas = conn.execute(
                "SELECT * FROM tareas_flujo WHERE estado = ? ORDER BY prioridad ASC, id DESC",
                (estado,),
            ).fetchall()
        else:
            filas = conn.execute(
                "SELECT * FROM tareas_flujo ORDER BY prioridad ASC, id DESC"
            ).fetchall()
    return [dict(f) for f in filas]


def crear_tarea(
    titulo: str,
    descripcion: str = "",
    estado: str = "idea",
    prioridad: int = 2,
    webhook_n8n: str = "",
    fecha_programada: str = "",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Crea una nueva tarjeta Kanban en SQLite."""
    if estado not in ESTADOS_KANBAN:
        raise ValueError(f"Estado Kanban invalido: {estado}")
    with base_datos.obtener_conexion(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO tareas_flujo (titulo, descripcion, estado, prioridad, webhook_n8n, fecha_programada)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (titulo, descripcion, estado, prioridad, webhook_n8n, (fecha_programada or "").strip()),
        )
        fila = conn.execute(
            "SELECT * FROM tareas_flujo WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    return dict(fila) if fila else {}


def mover_tarea(
    tarea_id: int,
    nuevo_estado: str,
    notificar_n8n: bool = True,
    fecha_programada: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Actualiza el estado de una tarjeta Kanban y dispara el webhook n8n si aplica."""
    if nuevo_estado not in ESTADOS_KANBAN:
        raise ValueError(f"Estado Kanban invalido: {nuevo_estado}")
    with base_datos.obtener_conexion(db_path) as conn:
        if fecha_programada is not None:
            conn.execute(
                """
                UPDATE tareas_flujo
                SET estado = ?, fecha_programada = ?, actualizado_en = datetime('now')
                WHERE id = ?
                """,
                (nuevo_estado, fecha_programada.strip(), tarea_id),
            )
        else:
            conn.execute(
                """
                UPDATE tareas_flujo
                SET estado = ?, actualizado_en = datetime('now')
                WHERE id = ?
                """,
                (nuevo_estado, tarea_id),
            )
        fila = conn.execute(
            "SELECT * FROM tareas_flujo WHERE id = ?",
            (tarea_id,),
        ).fetchone()
        if not fila:
            raise LookupError(f"Tarea {tarea_id} no encontrada.")
        tarea = dict(fila)

    if notificar_n8n and tarea.get("webhook_n8n"):
        tarea["n8n_notificado"] = disparar_hook_n8n(tarea["webhook_n8n"], tarea)
    return tarea


def eliminar_tarea(tarea_id: int, db_path: Path | None = None) -> bool:
    """Elimina una tarjeta Kanban por id; lanza LookupError si no existe."""
    with base_datos.obtener_conexion(db_path) as conn:
        cursor = conn.execute("DELETE FROM tareas_flujo WHERE id = ?", (tarea_id,))
        if cursor.rowcount == 0:
            raise LookupError(f"Tarea {tarea_id} no encontrada.")
        return True


def planificar_repurposing(
    tema: str,
    canales: list[str] | None = None,
    webhook_n8n: str = "",
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Crea tarjetas Kanban de repurposing para multiples canales a partir de un tema."""
    tema_limpio = tema.strip()
    if not tema_limpio:
        raise ValueError("El tema no puede estar vacio.")

    if canales is None:
        canales_objetivo = ["4:5 Instagram", "9:16 TikTok/Reels", "16:9 YouTube"]
    else:
        canales_objetivo = [c.strip() for c in canales if c and c.strip()]
        if not canales_objetivo:
            raise ValueError("Debe indicar al menos un canal valido.")

    tareas_creadas: list[dict[str, Any]] = []
    for canal in canales_objetivo:
        tarea = crear_tarea(
            titulo=f"[{canal}] {tema_limpio}",
            descripcion=f"Pieza de repurposing para {canal} sobre: {tema_limpio}",
            estado="idea",
            prioridad=2,
            webhook_n8n=webhook_n8n,
            db_path=db_path,
        )
        tareas_creadas.append(tarea)
    return tareas_creadas


def disparar_hook_n8n(url_webhook: str, carga: dict[str, Any], timeout: float = 3.0) -> bool:
    """Envia un evento JSON a un webhook local de n8n (puerto 5678)."""
    if not url_webhook.lower().startswith(("http://", "https://")):
        return False  # evita file:// y otros esquemas
    req = urllib.request.Request(
        url_webhook,
        data=json.dumps(carga, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return 200 <= resp.status < 300
    except (ValueError, OSError):  # URL sin esquema, red caida o conexion reseteada (URLError es OSError)
        return False
