"""Tests de migraciones versionadas (PRAGMA user_version) de Backend/base_datos.py."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from Backend import base_datos


def _version(db: Path) -> int:
    conn = sqlite3.connect(db)
    try:
        return conn.execute("PRAGMA user_version").fetchone()[0]
    finally:
        conn.close()


def test_bd_nueva_queda_en_la_ultima_version(tmp_path: Path) -> None:
    db = base_datos.inicializar_bd(tmp_path / "nueva.db")
    assert _version(db) == base_datos.MIGRACIONES[-1][0]


def test_bd_vieja_sin_columnas_migra_y_es_idempotente(tmp_path: Path) -> None:
    db = tmp_path / "vieja.db"
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE referentes_web (id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, origen TEXT NOT NULL)"
    )
    conn.commit()
    conn.close()

    base_datos.inicializar_bd(db)
    conn = sqlite3.connect(db)
    columnas = {f[1] for f in conn.execute("PRAGMA table_info(referentes_web)").fetchall()}
    conn.close()
    assert {"etiquetas_json", "captura_archivo", "guardado", "contexto_app"} <= columnas
    assert _version(db) == base_datos.MIGRACIONES[-1][0]

    base_datos.inicializar_bd(db)  # segunda ejecucion: sin cambios ni errores
    assert _version(db) == base_datos.MIGRACIONES[-1][0]


def test_respaldar_bd_copia_los_datos(tmp_path: Path) -> None:
    db = base_datos.inicializar_bd(tmp_path / "origen.db")
    with base_datos.obtener_conexion(db) as conn:
        conn.execute("INSERT INTO referentes_web (nombre, origen) VALUES ('a', 'b')")

    copia = base_datos.respaldar_bd(tmp_path / "copias" / "respaldo.db", db)

    conn = sqlite3.connect(copia)
    try:
        assert conn.execute("SELECT nombre FROM referentes_web").fetchone()[0] == "a"
    finally:
        conn.close()
