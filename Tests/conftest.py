"""Fixtures comunes: las pruebas nunca deben arrancar un Ollama real."""

import pytest


@pytest.fixture(autouse=True)
def _sin_arranque_real_de_ia(monkeypatch):
    from Api import servidor

    monkeypatch.setattr(servidor, "_asegurar_ia", lambda: None)
