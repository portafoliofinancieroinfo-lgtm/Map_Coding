"""Inicializacion y conexion SQLite centralizada para Map_Studio."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from Backend import rutas


def inicializar_bd(db_path: Path | None = None) -> Path:
    """Crea la base de datos SQLite y aplica Backend/esquema.sql."""
    rutas.asegurar_directorios()
    destino = db_path or rutas.DB_PATH
    destino.parent.mkdir(parents=True, exist_ok=True)
    esquema_sql = rutas.ESQUEMA_PATH.read_text(encoding="utf-8")
    conn = sqlite3.connect(destino)
    try:
        with conn:
            conn.executescript(esquema_sql)
            columnas = {
                fila[1] for fila in conn.execute("PRAGMA table_info(tareas_flujo)").fetchall()
            }
            if "fecha_programada" not in columnas:
                conn.execute("ALTER TABLE tareas_flujo ADD COLUMN fecha_programada TEXT DEFAULT ''")
            cols_ref = {
                fila[1] for fila in conn.execute("PRAGMA table_info(referentes_web)").fetchall()
            }
            if "etiquetas_json" not in cols_ref:
                conn.execute("ALTER TABLE referentes_web ADD COLUMN etiquetas_json TEXT NOT NULL DEFAULT '[]'")
            if "captura_archivo" not in cols_ref:
                conn.execute("ALTER TABLE referentes_web ADD COLUMN captura_archivo TEXT NOT NULL DEFAULT ''")
            if "guardado" not in cols_ref:
                conn.execute("ALTER TABLE referentes_web ADD COLUMN guardado INTEGER NOT NULL DEFAULT 0")
            if "contexto_app" not in cols_ref:
                conn.execute("ALTER TABLE referentes_web ADD COLUMN contexto_app TEXT NOT NULL DEFAULT 'general'")
    finally:
        conn.close()
    return destino


@contextmanager
def obtener_conexion(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Entrega una conexion SQLite con row_factory=sqlite3.Row y cierre seguro."""
    destino = db_path or rutas.DB_PATH
    if not destino.exists():
        inicializar_bd(destino)
    conn = sqlite3.connect(destino)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
