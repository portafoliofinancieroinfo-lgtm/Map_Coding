"""Respaldo y restauracion de la BD SQLite. Uso: python -m Backend.respaldo respaldar | restaurar <archivo>."""

from __future__ import annotations

import argparse
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Sequence

from Backend import base_datos, rutas

CARPETA_COPIAS = rutas.DATOS / "copias"


def respaldar(db_path: Path | None = None, carpeta: Path | None = None) -> Path:
    """Crea Datos/copias/map_coding_AAAAMMDD_HHMMSS.db con una copia consistente de la BD."""
    origen = db_path or rutas.DB_PATH
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = (carpeta or CARPETA_COPIAS) / f"{origen.stem}_{marca}.db"
    return base_datos.respaldar_bd(destino, origen)


def restaurar(respaldo: Path, db_path: Path | None = None) -> Path:
    """Restaura la BD desde un respaldo tras verificar su integridad; guarda antes una copia de la actual."""
    if not respaldo.is_file():
        raise FileNotFoundError(f"No existe el respaldo: {respaldo}")
    conn_respaldo = sqlite3.connect(respaldo)
    try:
        if conn_respaldo.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError(f"El respaldo esta danado: {respaldo}")
        destino = db_path or rutas.DB_PATH
        if destino.exists():
            base_datos.respaldar_bd(destino.with_name(destino.stem + "_previo.db"), destino)
        conn_destino = sqlite3.connect(destino)
        try:
            conn_respaldo.backup(conn_destino)
        finally:
            conn_destino.close()
    finally:
        conn_respaldo.close()
    return destino


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Respalda o restaura la BD de Map_Coding.")
    sub = parser.add_subparsers(dest="accion", required=True)
    sub.add_parser("respaldar", help="Crea una copia en Datos/copias/.")
    restaurar_p = sub.add_parser("restaurar", help="Restaura la BD desde un respaldo.")
    restaurar_p.add_argument("archivo", type=Path)
    args = parser.parse_args(argv)

    if args.accion == "respaldar":
        print(respaldar())
    else:
        print(restaurar(args.archivo))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
