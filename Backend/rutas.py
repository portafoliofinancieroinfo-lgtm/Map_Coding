"""Fuente unica de rutas del proyecto Map_Studio."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "Datos"
EXPORTACIONES = DATOS / "Exportaciones"
PLANTILLAS = RAIZ / "Plantillas"
REFERENTES_CACHE = DATOS / "ReferentesCache"
CAPTURAS_REFERENTES = DATOS / "CapturasReferentes"
DB_PATH = DATOS / "map_studio.db"
ESQUEMA_PATH = RAIZ / "Backend" / "esquema.sql"


def asegurar_directorios() -> None:
    """Crea los directorios de trabajo locales si no existen."""
    for carpeta in (DATOS, EXPORTACIONES, PLANTILLAS, REFERENTES_CACHE, CAPTURAS_REFERENTES):
        carpeta.mkdir(parents=True, exist_ok=True)
