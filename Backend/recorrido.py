"""Utilidades compartidas de recorrido de proyectos, lectura segura y validacion de URL local."""

from __future__ import annotations

import fnmatch
import os
from pathlib import Path
import re
from urllib.parse import urlparse

IGNORADAS_PROYECTO: set[str] = {
    ".git",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    "out",
    "vendor",
    "site-packages",
    "galeria",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    ".next",
    ".turbo",
    "coverage",
    "htmlcov",
    ".idea",
    ".vscode",
    "fixtures",
    "__fixtures__",
    "Datos_local",
}

_RE_MINIFICADO_O_HASH = re.compile(
    r"(?:\.min\.(?:css|js|mjs)$|-[0-9a-f]{6,}\.(?:css|js|mjs)$|-(?=[^.]*[0-9])[A-Za-z0-9_-]{6,}\.(?:css|js|mjs)$|-(?=[^.]*[A-Z])(?=[^.]*[a-z])[A-Za-z0-9_-]{8,}\.(?:css|js|mjs)$)",
    re.IGNORECASE,
)


def ruta_relativa_posix(ruta: Path, raiz: Path) -> str:
    """Devuelve la ruta relativa en formato POSIX o la ruta completa si esta fuera de raiz."""
    try:
        return ruta.relative_to(raiz).as_posix()
    except ValueError:
        return str(ruta).replace("\\", "/")


def leer_texto_seguro(ruta: Path, max_chars: int | None = None) -> str:
    """Lee texto UTF-8 tolerando errores de codificacion o acceso."""
    try:
        texto = ruta.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return texto[:max_chars] if max_chars is not None else texto


def cargar_reglas_gitignore(raiz: Path) -> list[str]:
    """Lee patrones basicos de exclusion desde .gitignore si existe en la raiz."""
    gitignore = raiz / ".gitignore"
    if not gitignore.is_file():
        return []
    reglas: list[str] = []
    texto = leer_texto_seguro(gitignore)
    for linea in texto.splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith("#") or limpia.startswith("!"):
            continue
        limpia = limpia.lstrip("/").rstrip("/")
        if limpia:
            reglas.append(limpia)
    return reglas


def es_artefacto_o_ignorado(rel_posix: str, nombre: str, reglas_gitignore: list[str]) -> bool:
    """Indica si un archivo es minificado/hash compilado o coincide con .gitignore."""
    if _RE_MINIFICADO_O_HASH.search(nombre):
        return True
    partes = rel_posix.split("/")
    for patron in reglas_gitignore:
        if "/" in patron:
            if rel_posix == patron or rel_posix.startswith(f"{patron}/") or fnmatch.fnmatch(rel_posix, patron):
                return True
        elif patron in partes or fnmatch.fnmatch(nombre, patron) or fnmatch.fnmatch(rel_posix, patron):
            return True
    return False


def listar_archivos_por_extension(
    raiz: Path,
    extensiones: set[str],
    ignoradas: set[str] | None = None,
) -> list[Path]:
    """Lista archivos ordenados filtrando directorios ignorados, .gitignore y minificados."""
    if not raiz.is_dir():
        return []
    dirs_omitir = ignoradas if ignoradas is not None else IGNORADAS_PROYECTO
    reglas_gitignore = cargar_reglas_gitignore(raiz)
    salida: list[Path] = []
    for actual, dirs, nombres in os.walk(raiz, followlinks=False):
        dirs[:] = [
            d for d in sorted(dirs)
            if d not in dirs_omitir and not os.path.islink(os.path.join(actual, d))
        ]
        for nombre in sorted(nombres):
            ruta = Path(actual) / nombre
            if ruta.suffix.lower() not in extensiones or ruta.is_symlink():
                continue
            rel = ruta_relativa_posix(ruta, raiz)
            if es_artefacto_o_ignorado(rel, nombre, reglas_gitignore):
                continue
            salida.append(ruta)
    return sorted(salida)


def escanear_arbol_proyecto(
    raiz: Path,
    ignoradas: set[str] | None = None,
    max_archivos: int = 4000,
) -> tuple[list[str], list[str]]:
    """Devuelve (archivos relativos, carpetas relativas) ignorando directorios pesados."""
    dirs_omitir = ignoradas if ignoradas is not None else IGNORADAS_PROYECTO
    archivos: list[str] = []
    carpetas: list[str] = []
    pendientes = [raiz]
    while pendientes and len(archivos) < max_archivos:
        actual = pendientes.pop()
        try:
            entradas = sorted(actual.iterdir())
        except OSError:
            continue
        for entrada in entradas:
            if entrada.name in dirs_omitir or entrada.is_symlink():
                continue
            rel = ruta_relativa_posix(entrada, raiz)
            if entrada.is_dir():
                carpetas.append(rel)
                pendientes.append(entrada)
            else:
                archivos.append(rel)
    return archivos, carpetas


def validar_url_local(url_app: str | None) -> str | None:
    """Valida que url_app, si se envia, apunte solo a http://127.0.0.1 o http://localhost."""
    limpia = (url_app or "").strip()
    if not limpia:
        return None
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in limpia):
        raise ValueError("url_app no puede contener espacios ni caracteres de control.")
    parsed = urlparse(limpia)
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("url_app no permite credenciales embebidas.")
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost"}:
        raise ValueError("url_app solo permite http://127.0.0.1 o http://localhost.")
    try:
        puerto = parsed.port
    except ValueError as exc:
        raise ValueError("url_app tiene un puerto invalido.") from exc
    if puerto is not None and not (1 <= puerto <= 65535):
        raise ValueError("url_app tiene un puerto fuera de rango.")
    return limpia
