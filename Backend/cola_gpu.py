"""Gestor exclusivo de VRAM (RTX 3050 6GB) para alternar Ollama y Faster-Whisper."""

from contextlib import contextmanager
import json
import threading
import urllib.error
import urllib.request
from typing import Iterator

from Backend.configuracion import URL_OLLAMA


class ColaGpu:
    """Coordina el uso exclusivo de la GPU local entre cargas de trabajo pesadas."""

    def __init__(self, url_ollama: str = URL_OLLAMA) -> None:
        self._lock = threading.Lock()
        self._motor_activo: str | None = None
        self._url_ollama = url_ollama.rstrip("/")

    @property
    def motor_activo(self) -> str | None:
        """Devuelve el nombre del motor que posee el turno actual o None."""
        return self._motor_activo

    def liberar_ollama(self, modelo: str | None = None) -> bool:
        """Solicita a Ollama descargar el modelo de VRAM enviando keep_alive=0."""
        if not modelo:
            return False
        payload = json.dumps({"model": modelo, "keep_alive": 0}).encode("utf-8")
        req = urllib.request.Request(
            f"{self._url_ollama}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=3) as resp:
                return 200 <= resp.status < 300
        except (urllib.error.URLError, TimeoutError):
            return False

    @contextmanager
    def turno_gpu(self, motor: str, modelo_ollama_previo: str | None = None) -> Iterator[str]:
        """Adquiere el lock de VRAM, descarga Ollama si cambia de motor y ejecuta el bloque."""
        with self._lock:
            if motor != "ollama" and modelo_ollama_previo:
                self.liberar_ollama(modelo_ollama_previo)
            self._motor_activo = motor
            try:
                yield motor
            finally:
                self._motor_activo = None


cola_gpu = ColaGpu()
