"""Fuente unica de rutas del proyecto Map_Coding."""

from pathlib import Path
import re

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "Datos"
EXPORTACIONES = DATOS / "Exportaciones"
REFERENTES_CACHE = DATOS / "ReferentesCache"
CAPTURAS_REFERENTES = DATOS / "CapturasReferentes"
DB_PATH = DATOS / "map_coding.db"
ESQUEMA_PATH = RAIZ / "Backend" / "esquema.sql"


def asegurar_directorios() -> None:
    """Crea los directorios de trabajo locales si no existen."""
    for carpeta in (DATOS, EXPORTACIONES, REFERENTES_CACHE, CAPTURAS_REFERENTES):
        carpeta.mkdir(parents=True, exist_ok=True)


def resolver_ruta_segura(raiz: Path, ruta_relativa: str) -> Path:
    """Resuelve una ruta relativa dentro de `raiz`, bloqueando path traversal y escapes por symlink."""
    raiz_resuelta = raiz.resolve()
    limpia = (ruta_relativa or "").strip()
    if not limpia:
        raise ValueError("Debes indicar una ruta relativa valida.")
    if "\x00" in limpia or limpia.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", limpia):
        raise ValueError(f"Ruta relativa no permitida: {ruta_relativa}")

    rel = Path(limpia)
    if rel.is_absolute() or bool(rel.drive) or ".." in rel.parts:
        raise ValueError(f"Path traversal detectado fuera de la raiz del proyecto: {ruta_relativa}")

    actual = raiz_resuelta
    for parte in rel.parts:
        actual = actual / parte
        if actual.is_symlink() or (hasattr(actual, "is_junction") and actual.is_junction()):
            try:
                actual.resolve().relative_to(raiz_resuelta)
            except ValueError as exc:
                raise ValueError("Acceso denegado: enlace simbolico apunta fuera de la raiz.") from exc

    objetivo = (raiz_resuelta / rel).resolve()
    try:
        objetivo.relative_to(raiz_resuelta)
    except ValueError as exc:
        raise ValueError(f"Acceso denegado fuera de la raiz del proyecto: {ruta_relativa}") from exc
    return objetivo
