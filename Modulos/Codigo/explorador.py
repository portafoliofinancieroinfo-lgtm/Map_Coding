"""Explorador seguro de proyectos, inspector de SQLite y diagnostico de entorno tecnico."""

import importlib.util
from pathlib import Path
import platform
import shutil
import sys
from typing import Any

from Backend import base_datos, cola_gpu, rutas

_IGNORAR_DIRS = {".git", ".venv", "node_modules", "__pycache__", "dist", ".pytest_cache"}
_MAX_BYTES_LECTURA = 100 * 1024
_EXTENSIONES_SENSIBLES = {".db", ".sqlite", ".sqlite3", ".pem", ".key"}


def _resolver_raiz(ruta_app: str | None) -> Path:
    raiz = Path(ruta_app.strip()).resolve() if (ruta_app and ruta_app.strip()) else rutas.RAIZ.resolve()
    if not raiz.is_dir():
        raise ValueError(f"Directorio no valido: {raiz}")
    return raiz


def _es_archivo_sensible(ruta: Path) -> bool:
    nombre = ruta.name.lower()
    if nombre.startswith(".env") or nombre.startswith("id_rsa"):
        return True
    if ruta.suffix.lower() in _EXTENSIONES_SENSIBLES:
        return True
    return False


def listar_arbol_proyecto(ruta_app: str | None = None, profundidad: int = 3) -> dict[str, Any]:
    """Lista carpetas y archivos del proyecto sin entrar en directorios ignorados."""
    raiz = _resolver_raiz(ruta_app)
    prof_max = max(1, min(profundidad, 5))
    entradas: list[dict[str, Any]] = []

    def _recorrer(carpeta: Path, nivel: int) -> None:
        if nivel > prof_max or len(entradas) >= 400:
            return
        try:
            hijos = sorted(carpeta.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except OSError:
            return
        for hijo in hijos:
            if hijo.name in _IGNORAR_DIRS:
                continue
            rel = str(hijo.relative_to(raiz)).replace("\\", "/")
            es_dir = hijo.is_dir()
            entradas.append({"ruta": rel, "tipo": "dir" if es_dir else "archivo", "nivel": nivel})
            if es_dir and nivel < prof_max:
                _recorrer(hijo, nivel + 1)

    _recorrer(raiz, 1)
    return {"raiz": str(raiz), "entradas": entradas}


def leer_archivo_proyecto(ruta_app: str | None, ruta_relativa: str) -> dict[str, Any]:
    """Lee un archivo de texto del proyecto bloqueando path traversal y archivos sensibles."""
    raiz = _resolver_raiz(ruta_app)
    rel = (ruta_relativa or "").strip()
    if not rel:
        raise ValueError("Debes indicar una ruta relativa.")

    objetivo = (raiz / rel).resolve()
    try:
        objetivo.relative_to(raiz)
    except ValueError as exc:
        raise ValueError("Acceso denegado fuera de la raiz del proyecto.") from exc

    if _es_archivo_sensible(objetivo):
        raise ValueError(f"Lectura bloqueada por seguridad para archivo sensible: {objetivo.name}")
    if not objetivo.is_file():
        raise FileNotFoundError(f"Archivo no encontrado: {rel}")

    tamano = objetivo.stat().st_size
    if tamano > _MAX_BYTES_LECTURA:
        contenido = objetivo.read_bytes()[:_MAX_BYTES_LECTURA].decode("utf-8", errors="replace")
        truncado = True
    else:
        contenido = objetivo.read_text(encoding="utf-8", errors="replace")
        truncado = False

    return {
        "ruta": str(objetivo.relative_to(raiz)).replace("\\", "/"),
        "tamano_bytes": tamano,
        "truncado": truncado,
        "contenido": contenido,
    }


def inspeccionar_bd_estudio() -> dict[str, Any]:
    """Devuelve esquema de tablas, columnas y conteo de filas de SQLite."""
    with base_datos.obtener_conexion() as conn:
        tablas_raw = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        tablas: list[dict[str, Any]] = []
        for fila in tablas_raw:
            nombre = str(fila["name"])
            cols = [
                {"nombre": str(c["name"]), "tipo": str(c["type"]), "pk": bool(c["pk"])}
                for c in conn.execute(f'PRAGMA table_info("{nombre}")').fetchall()
            ]
            total = conn.execute(f'SELECT COUNT(*) FROM "{nombre}"').fetchone()[0]
            tablas.append({"nombre": nombre, "filas": int(total), "columnas": cols})
    return {"db_path": str(rutas.DB_PATH), "tablas": tablas}


def _leer_claves_env_example() -> list[str]:
    ejemplo = rutas.RAIZ / ".env.example"
    if not ejemplo.is_file():
        return []
    claves: list[str] = []
    for linea in ejemplo.read_text(encoding="utf-8", errors="replace").splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith("#") or "=" not in limpia:
            continue
        clave = limpia.split("=", 1)[0].strip()
        if clave and clave not in claves:
            claves.append(clave)
    return claves


def _leer_claves_env_presentes() -> set[str]:
    import os

    presentes = {k for k, v in os.environ.items() if v and v.strip()}
    archivo_env = rutas.RAIZ / ".env"
    if archivo_env.is_file():
        for linea in archivo_env.read_text(encoding="utf-8", errors="replace").splitlines():
            limpia = linea.strip()
            if not limpia or limpia.startswith("#") or "=" not in limpia:
                continue
            k, v = limpia.split("=", 1)
            if v.strip():
                presentes.add(k.strip())
    return presentes


def estado_entorno_tecnico() -> dict[str, Any]:
    """Diagnostica herramientas, runtime Python, GPU y estado booleano de variables .env."""
    herramientas = {
        "ffmpeg": shutil.which("ffmpeg") is not None,
        "git": shutil.which("git") is not None,
        "node": shutil.which("node") is not None,
        "npm": shutil.which("npm") is not None,
        "faster_whisper": importlib.util.find_spec("faster_whisper") is not None,
        "playwright": importlib.util.find_spec("playwright") is not None,
    }
    presentes = _leer_claves_env_presentes()
    variables_env = [
        {"clave": clave, "configurada": clave in presentes}
        for clave in _leer_claves_env_example()
    ]
    return {
        "python": sys.version.split()[0],
        "sistema": platform.platform(),
        "raiz": str(rutas.RAIZ),
        "motor_gpu_activo": cola_gpu.cola_gpu.motor_activo,
        "herramientas": herramientas,
        "variables_env": variables_env,
    }
