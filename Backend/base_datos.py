"""Inicializacion y conexion SQLite centralizada para Map_Coding."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from Backend import rutas


def migrar_bd_legado(destino: Path) -> None:
    """Migra Datos/map_studio.db a Datos/map_coding.db si la nueva BD aun no existe."""
    if destino.name != "map_coding.db" or destino.exists():
        return
    legado = destino.parent / "map_studio.db"
    if not legado.exists():
        return

    wal_legado = destino.parent / "map_studio.db-wal"
    shm_legado = destino.parent / "map_studio.db-shm"
    if wal_legado.exists() or shm_legado.exists():
        conn_legado = sqlite3.connect(legado)
        try:
            conn_legado.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        finally:
            conn_legado.close()

    destino.parent.mkdir(parents=True, exist_ok=True)
    legado.replace(destino)
    for aux in (wal_legado, shm_legado):
        if aux.exists():
            aux.unlink()


def _migracion_1_columnas_referentes(conn: sqlite3.Connection) -> None:
    """Agrega a referentes_web las columnas posteriores al esquema original (idempotente)."""
    cols_ref = {fila[1] for fila in conn.execute("PRAGMA table_info(referentes_web)").fetchall()}
    nuevas = (
        ("etiquetas_json", "ALTER TABLE referentes_web ADD COLUMN etiquetas_json TEXT NOT NULL DEFAULT '[]'"),
        ("captura_archivo", "ALTER TABLE referentes_web ADD COLUMN captura_archivo TEXT NOT NULL DEFAULT ''"),
        ("guardado", "ALTER TABLE referentes_web ADD COLUMN guardado INTEGER NOT NULL DEFAULT 0"),
        ("contexto_app", "ALTER TABLE referentes_web ADD COLUMN contexto_app TEXT NOT NULL DEFAULT 'general'"),
    )
    for columna, sentencia in nuevas:
        if columna not in cols_ref:
            conn.execute(sentencia)


# Migraciones ordenadas (version, funcion). Para cambiar el esquema: agregar una al final.
MIGRACIONES = ((1, _migracion_1_columnas_referentes),)


def aplicar_migraciones(conn: sqlite3.Connection) -> int:
    """Aplica las migraciones pendientes segun PRAGMA user_version y devuelve la version final."""
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for numero, migracion in MIGRACIONES:
        if numero > version:
            migracion(conn)
            conn.execute(f"PRAGMA user_version = {int(numero)}")
            version = numero
    return version


def inicializar_bd(db_path: Path | None = None) -> Path:
    """Crea la base de datos SQLite y aplica Backend/esquema.sql."""
    rutas.asegurar_directorios()
    destino = db_path or rutas.DB_PATH
    destino.parent.mkdir(parents=True, exist_ok=True)
    migrar_bd_legado(destino)
    esquema_sql = rutas.ESQUEMA_PATH.read_text(encoding="utf-8")
    conn = sqlite3.connect(destino)
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        with conn:
            conn.executescript(esquema_sql)
            aplicar_migraciones(conn)
    finally:
        conn.close()
    return destino


def respaldar_bd(destino_respaldo: Path, db_path: Path | None = None) -> Path:
    """Copia consistente de la BD (incluye WAL) a destino_respaldo con la API de backup de SQLite."""
    origen = db_path or rutas.DB_PATH
    destino_respaldo.parent.mkdir(parents=True, exist_ok=True)
    conn_origen = sqlite3.connect(origen)
    conn_destino = sqlite3.connect(destino_respaldo)
    try:
        conn_origen.backup(conn_destino)
    finally:
        conn_destino.close()
        conn_origen.close()
    return destino_respaldo


@contextmanager
def obtener_conexion(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Entrega una conexion SQLite con row_factory=sqlite3.Row y cierre seguro."""
    destino = db_path or rutas.DB_PATH
    if not destino.exists():
        inicializar_bd(destino)
    conn = sqlite3.connect(destino)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
