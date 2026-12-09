"""Inicio y estado de motores de IA local. Los comandos salen de la configuracion, nunca de la peticion."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from typing import Any
import urllib.error
import urllib.request

from Backend import rutas
from Backend.configuracion import URL_OLLAMA

ARCHIVO_MOTORES = "motores_ia.json"

_MOTORES_DEFECTO: list[dict[str, Any]] = [
    {
        "id": "ollama",
        "nombre": "Ollama",
        "comando": ["ollama", "serve"],
        "url_salud": f"{URL_OLLAMA}/api/version",
    }
]


def _rutas_alternativas(ejecutable: str) -> list[Path]:
    """Ubicaciones habituales en Windows cuando el instalador no deja el programa en el PATH."""
    local = os.environ.get("LOCALAPPDATA", "")
    if ejecutable.lower() in ("ollama", "ollama.exe") and local:
        return [Path(local) / "Programs" / "Ollama" / "ollama.exe"]
    return []


def _resolver_ejecutable(ejecutable: str) -> str | None:
    encontrado = shutil.which(ejecutable)
    if encontrado:
        return encontrado
    return next((str(p) for p in _rutas_alternativas(ejecutable) if p.is_file()), None)


def _motor_valido(motor: Any) -> bool:
    return (
        isinstance(motor, dict)
        and isinstance(motor.get("id"), str)
        and motor["id"].replace("_", "").replace("-", "").isalnum()
        and isinstance(motor.get("nombre"), str)
        and isinstance(motor.get("comando"), list)
        and bool(motor["comando"])
        and all(isinstance(c, str) for c in motor["comando"])
        and isinstance(motor.get("url_salud"), str)
        and motor["url_salud"].startswith(("http://127.0.0.1", "http://localhost"))
    )


def cargar_motores() -> list[dict[str, Any]]:
    """Motores por defecto mas los de Datos/motores_ia.json (un id repetido reemplaza al de defecto)."""
    motores = {m["id"]: m for m in _MOTORES_DEFECTO}
    archivo = rutas.DATOS / ARCHIVO_MOTORES
    if archivo.is_file():
        try:
            extra = json.loads(archivo.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            extra = []
        for motor in extra if isinstance(extra, list) else []:
            if _motor_valido(motor):
                motores[motor["id"]] = motor
    return list(motores.values())


def _buscar(motor_id: str) -> dict[str, Any]:
    for motor in cargar_motores():
        if motor["id"] == motor_id:
            return motor
    raise LookupError(f"Motor de IA desconocido: {motor_id}")


def _activo(url_salud: str) -> bool:
    try:
        with urllib.request.urlopen(url_salud, timeout=1.5) as resp:
            return 200 <= resp.status < 300
    except (urllib.error.URLError, OSError, ValueError):
        return False


def estado_motor(motor: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": motor["id"],
        "nombre": motor["nombre"],
        "instalado": _resolver_ejecutable(motor["comando"][0]) is not None,
        "activo": _activo(motor["url_salud"]),
    }


def listar_motores() -> list[dict[str, Any]]:
    return [estado_motor(m) for m in cargar_motores()]


def iniciar_motor(motor_id: str, espera_s: float = 25.0) -> dict[str, Any]:
    """Arranca el motor en segundo plano (sobrevive al servidor) y espera a que responda."""
    motor = _buscar(motor_id)
    if _activo(motor["url_salud"]):
        return {**estado_motor(motor), "resultado": "ya_activo"}
    ejecutable = _resolver_ejecutable(motor["comando"][0])
    if ejecutable is None:
        raise FileNotFoundError(f"{motor['nombre']} no esta instalado o no se encuentra en el PATH.")

    banderas = 0
    if os.name == "nt":
        banderas = subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    subprocess.Popen(
        [ejecutable, *motor["comando"][1:]],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=banderas,
        close_fds=True,
    )
    limite = time.monotonic() + espera_s
    while time.monotonic() < limite:
        if _activo(motor["url_salud"]):
            return {**estado_motor(motor), "resultado": "iniciado"}
        time.sleep(0.5)
    return {**estado_motor(motor), "resultado": "iniciando"}


def detener_motor(motor_id: str, espera_s: float = 5.0) -> dict[str, Any]:
    """Apaga el proceso del motor local y espera a que deje de responder."""
    motor = _buscar(motor_id)
    if not _activo(motor["url_salud"]):
        return {**estado_motor(motor), "resultado": "ya_apagado"}
    ruta = Path(motor["comando"][0])
    if os.name == "nt":
        nombre = ruta.name if ruta.suffix.lower() == ".exe" else f"{ruta.name}.exe"
        subprocess.run(["taskkill", "/F", "/IM", nombre], capture_output=True, text=True, check=False)
    else:
        subprocess.run(["pkill", "-x", ruta.stem], capture_output=True, text=True, check=False)
    limite = time.monotonic() + espera_s
    while time.monotonic() < limite:
        if not _activo(motor["url_salud"]):
            return {**estado_motor(motor), "resultado": "detenido"}
        time.sleep(0.2)
    return {**estado_motor(motor), "resultado": "sin_respuesta"}
