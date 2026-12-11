"""Tests del respaldo y la restauracion de la BD (Backend/respaldo.py)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from Backend import base_datos, respaldo


def _nombres(db: Path) -> list[str]:
    conn = sqlite3.connect(db)
    try:
        return [f[0] for f in conn.execute("SELECT nombre FROM referentes_web ORDER BY id").fetchall()]
    finally:
        conn.close()


def test_respaldar_y_restaurar_recupera_los_datos(tmp_path: Path) -> None:
    db = base_datos.inicializar_bd(tmp_path / "map_coding.db")
    with base_datos.obtener_conexion(db) as conn:
        conn.execute("INSERT INTO referentes_web (nombre, origen) VALUES ('uno', 'x')")

    copia = respaldo.respaldar(db, tmp_path / "copias")
    assert copia.parent == tmp_path / "copias"

    with base_datos.obtener_conexion(db) as conn:
        conn.execute("DELETE FROM referentes_web")
    assert _nombres(db) == []

    respaldo.restaurar(copia, db)
    assert _nombres(db) == ["uno"]
    assert (tmp_path / "map_coding_previo.db").is_file()


def test_restaurar_rechaza_archivo_inexistente_o_danado(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        respaldo.restaurar(tmp_path / "no_existe.db", tmp_path / "destino.db")

    danado = tmp_path / "danado.db"
    danado.write_bytes(b"esto no es sqlite" * 100)
    with pytest.raises((ValueError, sqlite3.DatabaseError)):
        respaldo.restaurar(danado, tmp_path / "destino.db")
    assert not (tmp_path / "destino.db").exists()


def test_cli_respaldar_imprime_la_ruta(tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    db = base_datos.inicializar_bd(tmp_path / "map_coding.db")
    monkeypatch.setattr("Backend.rutas.DB_PATH", db)
    monkeypatch.setattr(respaldo, "CARPETA_COPIAS", tmp_path / "copias")

    assert respaldo.main(["respaldar"]) == 0
    assert str(tmp_path / "copias") in capsys.readouterr().out
