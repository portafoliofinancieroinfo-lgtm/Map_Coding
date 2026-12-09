"""Gestion de Brand Kits (marcas), piezas guardadas (con carrusel) y galeria de activos exportados."""

import json
from datetime import datetime, timezone
from typing import Any

from Backend import base_datos, rutas

_EXT_IMAGEN = {".png", ".jpg", ".jpeg", ".webp"}
_EXT_VIDEO = {".mp4", ".mov", ".webm"}


def listar_marcas() -> list[dict[str, Any]]:
    """Lista las marcas (Brand Kits) guardadas."""
    with base_datos.obtener_conexion() as conn:
        filas = conn.execute(
            "SELECT id, nombre, paleta_json, tipografia_json, creado_en FROM marcas ORDER BY id DESC"
        ).fetchall()
    salida: list[dict[str, Any]] = []
    for fila in filas:
        item = dict(fila)
        try:
            item["paleta"] = json.loads(item.pop("paleta_json") or "{}")
        except json.JSONDecodeError:
            item["paleta"] = {}
        try:
            item["tipografia"] = json.loads(item.pop("tipografia_json") or "{}")
        except json.JSONDecodeError:
            item["tipografia"] = {}
        salida.append(item)
    return salida


def crear_marca(
    nombre: str,
    paleta: dict[str, str] | None = None,
    tipografia: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Crea un Brand Kit nuevo."""
    nombre_limpio = (nombre or "").strip()
    if not nombre_limpio:
        raise ValueError("El nombre de la marca no puede estar vacio.")
    with base_datos.obtener_conexion() as conn:
        existe = conn.execute(
            "SELECT id FROM marcas WHERE lower(nombre) = lower(?)",
            (nombre_limpio,),
        ).fetchone()
        if existe:
            raise ValueError(f"Ya existe una marca llamada '{nombre_limpio}'.")
        cursor = conn.execute(
            "INSERT INTO marcas (nombre, paleta_json, tipografia_json) VALUES (?, ?, ?)",
            (
                nombre_limpio,
                json.dumps(paleta or {}, ensure_ascii=False),
                json.dumps(tipografia or {}, ensure_ascii=False),
            ),
        )
        marca_id = int(cursor.lastrowid)
        fila = conn.execute(
            "SELECT id, nombre, paleta_json, tipografia_json, creado_en FROM marcas WHERE id = ?",
            (marca_id,),
        ).fetchone()
    return {
        "id": fila["id"],
        "nombre": fila["nombre"],
        "paleta": json.loads(fila["paleta_json"] or "{}"),
        "tipografia": json.loads(fila["tipografia_json"] or "{}"),
        "creado_en": fila["creado_en"],
    }


def eliminar_marca(marca_id: int) -> dict[str, Any]:
    """Elimina un Brand Kit por id."""
    with base_datos.obtener_conexion() as conn:
        cursor = conn.execute("DELETE FROM marcas WHERE id = ?", (marca_id,))
        if cursor.rowcount == 0:
            raise LookupError(f"Marca {marca_id} no encontrada.")
    return {"eliminada": True, "id": marca_id}


def listar_piezas() -> list[dict[str, Any]]:
    """Lista las piezas guardadas en SQLite."""
    with base_datos.obtener_conexion() as conn:
        filas = conn.execute(
            """
            SELECT p.id, p.marca_id, p.plantilla_id, p.titulo, p.formato, p.contenido_json, p.ruta_salida, p.creado_en,
                   m.nombre AS marca_nombre
            FROM piezas p
            LEFT JOIN marcas m ON m.id = p.marca_id
            ORDER BY p.id DESC
            """
        ).fetchall()
    salida: list[dict[str, Any]] = []
    for fila in filas:
        item = dict(fila)
        try:
            item["contenido"] = json.loads(item.pop("contenido_json") or "{}")
        except json.JSONDecodeError:
            item["contenido"] = {}
        salida.append(item)
    return salida


def guardar_pieza(
    titulo: str,
    formato: str,
    contenido: dict[str, Any],
    marca_id: int | None = None,
    ruta_salida: str = "",
) -> dict[str, Any]:
    """Guarda una pieza grafica (incluyendo diapositivas de carrusel en contenido_json)."""
    titulo_limpio = (titulo or "").strip() or "Pieza sin titulo"
    formato_limpio = (formato or "4:5").strip()
    with base_datos.obtener_conexion() as conn:
        if marca_id is not None:
            marca_ok = conn.execute("SELECT id FROM marcas WHERE id = ?", (marca_id,)).fetchone()
            if not marca_ok:
                raise LookupError(f"Marca {marca_id} no encontrada.")
        cursor = conn.execute(
            """
            INSERT INTO piezas (marca_id, titulo, formato, contenido_json, ruta_salida)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                marca_id,
                titulo_limpio,
                formato_limpio,
                json.dumps(contenido or {}, ensure_ascii=False),
                (ruta_salida or "").strip(),
            ),
        )
        pieza_id = int(cursor.lastrowid)
        fila = conn.execute(
            """
            SELECT p.id, p.marca_id, p.plantilla_id, p.titulo, p.formato, p.contenido_json, p.ruta_salida, p.creado_en,
                   m.nombre AS marca_nombre
            FROM piezas p
            LEFT JOIN marcas m ON m.id = p.marca_id
            WHERE p.id = ?
            """,
            (pieza_id,),
        ).fetchone()
    item = dict(fila)
    item["contenido"] = json.loads(item.pop("contenido_json") or "{}")
    return item


def eliminar_pieza(pieza_id: int) -> dict[str, Any]:
    """Elimina una pieza guardada por id."""
    with base_datos.obtener_conexion() as conn:
        cursor = conn.execute("DELETE FROM piezas WHERE id = ?", (pieza_id,))
        if cursor.rowcount == 0:
            raise LookupError(f"Pieza {pieza_id} no encontrada.")
    return {"eliminada": True, "id": pieza_id}


def listar_activos_exportados() -> list[dict[str, Any]]:
    """Lista imagenes y videos exportados en Datos/Exportaciones para seleccion rapida."""
    rutas.asegurar_directorios()
    activos: list[dict[str, Any]] = []
    for archivo in rutas.EXPORTACIONES.iterdir():
        if not archivo.is_file():
            continue
        ext = archivo.suffix.lower()
        if ext in _EXT_IMAGEN:
            tipo = "imagen"
        elif ext in _EXT_VIDEO:
            tipo = "video"
        else:
            continue
        stat = archivo.stat()
        activos.append(
            {
                "nombre": archivo.name,
                "tipo": tipo,
                "tamano_bytes": stat.st_size,
                "actualizado_en": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                "ruta_archivo": str(archivo),
                "url_descarga": f"/api/render/exportaciones/{archivo.name}",
            }
        )
    activos.sort(key=lambda a: a["actualizado_en"], reverse=True)
    return activos
