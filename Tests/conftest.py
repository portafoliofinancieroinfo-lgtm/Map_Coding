"""Fixtures comunes: las pruebas nunca deben tocar Datos/map_coding.db ni correr pytest recursivo."""

from pathlib import Path
import pytest


@pytest.fixture(autouse=True)
def _evitar_pytest_recursivo(monkeypatch):
    monkeypatch.setenv("MAP_CODING_AUDITORIA_ANIDADA", "1")


@pytest.fixture(autouse=True)
def _aislar_bd_tests(tmp_path: Path, monkeypatch):
    from Backend import base_datos, rutas

    db_tmp = tmp_path / "test_autouse.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_tmp)
    base_datos.inicializar_bd(db_tmp)
