"""Fixtures comunes: las pruebas nunca deben arrancar un Ollama real ni tocar Datos/map_studio.db."""

from pathlib import Path
import pytest


@pytest.fixture(autouse=True)
def _sin_arranque_real_de_ia(monkeypatch):
    from Api import servidor

    monkeypatch.setattr(servidor, "_asegurar_ia", lambda: None)


@pytest.fixture(autouse=True)
def _aislar_bd_tests(tmp_path: Path, monkeypatch):
    from Backend import base_datos, rutas

    db_tmp = tmp_path / "test_autouse.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_tmp)
    base_datos.inicializar_bd(db_tmp)
