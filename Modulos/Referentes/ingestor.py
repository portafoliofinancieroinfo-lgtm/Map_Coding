"""Registro y escaneo de repositorios web locales o URLs para extraer tokens visuales."""

import json
from pathlib import Path
import re
import subprocess
from typing import Any

from Backend import base_datos, rutas

_PATRON_HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
_PATRON_VAR_CSS = re.compile(r"--[a-zA-Z0-9_-]+")
_PATRON_FUENTE = re.compile(r"font-family\s*:\s*([^;}{\n]+)", re.IGNORECASE)
_PATRON_SECCION = re.compile(r"<(section|header|main|footer|article)\b", re.IGNORECASE)
_PATRON_DISENO = re.compile(r"\b(grid|bento|flex|hero)\b", re.IGNORECASE)
_EXTENSIONES_ESCANEO = {".css", ".html", ".htm", ".tsx", ".jsx"}
_CARPETAS_IGNORADAS = {"node_modules", ".git", "dist", "build", ".next", "__pycache__"}


def registrar_referente(
    nombre: str,
    origen: str,
    tipo: str = "local",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Registra un repositorio o URL de referencia en SQLite."""
    with base_datos.obtener_conexion(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO referentes_web (nombre, origen, tipo, estado)
            VALUES (?, ?, ?, 'pendiente')
            """,
            (nombre, origen, tipo),
        )
        referente_id = cursor.lastrowid
        fila = conn.execute(
            "SELECT * FROM referentes_web WHERE id = ?",
            (referente_id,),
        ).fetchone()
    return dict(fila) if fila else {}


def listar_referentes(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Devuelve todos los referentes registrados ordenados por fecha."""
    with base_datos.obtener_conexion(db_path) as conn:
        filas = conn.execute(
            "SELECT * FROM referentes_web ORDER BY id DESC"
        ).fetchall()
    return [dict(fila) for fila in filas]


def escanear_directorio_local(ruta_repo: str | Path, max_archivos: int = 40) -> dict[str, Any]:
    """Escanea archivos CSS, HTML, TSX y JSX locales para extraer tokens y patrones."""
    raiz = Path(ruta_repo)
    if not raiz.exists():
        raise FileNotFoundError(f"No existe la ruta de referente: {raiz}")

    colores: list[str] = []
    variables_css: list[str] = []
    fuentes: list[str] = []
    secciones: list[str] = []
    patrones: list[str] = []
    archivos_analizados = 0

    for archivo in sorted(raiz.rglob("*")):
        if archivos_analizados >= max_archivos:
            break
        if not archivo.is_file() or archivo.suffix.lower() not in _EXTENSIONES_ESCANEO:
            continue
        if any(p in archivo.parts for p in _CARPETAS_IGNORADAS):
            continue
        try:
            texto = archivo.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        archivos_analizados += 1
        colores.extend(_PATRON_HEX.findall(texto))
        variables_css.extend(_PATRON_VAR_CSS.findall(texto))
        fuentes.extend(m.strip().strip("\"'") for m in _PATRON_FUENTE.findall(texto))
        secciones.extend(m.lower() for m in _PATRON_SECCION.findall(texto))
        patrones.extend(m.lower() for m in _PATRON_DISENO.findall(texto))

    return {
        "ruta": str(raiz),
        "archivos_analizados": archivos_analizados,
        "colores": sorted(set(c.upper() for c in colores))[:30],
        "variables_css": sorted(set(variables_css))[:40],
        "fuentes": sorted(set(f for f in fuentes if f))[:15],
        "patrones": sorted(set(patrones)),
        "secciones": sorted(set(secciones)),
    }


def _es_url_git(origen: str) -> bool:
    """Determina si el origen corresponde a un repositorio Git remoto."""
    limpio = origen.strip().lower()
    # Solo https: evita opciones inyectadas ("--upload-pack=...") y transportes como ext:: o file://.
    if not limpio.startswith("https://") or any(c.isspace() for c in limpio):
        return False
    return limpio.endswith(".git") or limpio.startswith("https://github.com/")


def _slug_repositorio(origen: str) -> str:
    """Construye un nombre de carpeta seguro para cachear un repositorio remoto."""
    segmento = origen.rstrip("/").split("/")[-1]
    if segmento.endswith(".git"):
        segmento = segmento[:-4]
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", segmento).strip("_").lower()
    return slug or "referente_git"


def _clonar_si_necesario(origen: str) -> Path:
    """Clona superficialmente un repositorio Git en REFERENTES_CACHE si aun no existe."""
    rutas.REFERENTES_CACHE.mkdir(parents=True, exist_ok=True)
    destino = rutas.REFERENTES_CACHE / _slug_repositorio(origen)
    if destino.exists() and any(destino.iterdir()):
        return destino
    subprocess.run(
        ["git", "clone", "--depth", "1", "--", origen, str(destino)],
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    return destino


def _guardar_tendencias(
    conn: Any,
    referente_id: int,
    resumen: dict[str, Any],
) -> None:
    """Registra el resumen de tokens extraidos en la tabla tendencias_extraidas."""
    conn.execute("DELETE FROM tendencias_extraidas WHERE referente_id = ?", (referente_id,))
    conn.execute(
        """
        INSERT INTO tendencias_extraidas (referente_id, categoria, tokens_json, notas)
        VALUES (?, ?, ?, ?)
        """,
        (
            referente_id,
            "tokens_visuales",
            json.dumps(resumen, ensure_ascii=False),
            f"Escaneo de {resumen.get('archivos_analizados', 0)} archivos.",
        ),
    )


def analizar_referente(referente_id: int, db_path: Path | None = None) -> dict[str, Any]:
    """Escanea un referente local o Git y guarda el resumen en SQLite."""
    with base_datos.obtener_conexion(db_path) as conn:
        fila = conn.execute(
            "SELECT * FROM referentes_web WHERE id = ?",
            (referente_id,),
        ).fetchone()
        if not fila:
            raise LookupError(f"Referente {referente_id} no encontrado.")
        ref = dict(fila)

    origen = str(ref["origen"]).strip()
    ruta_local = Path(origen)

    if ruta_local.exists() and ruta_local.is_dir():
        resumen = escanear_directorio_local(ruta_local)
        estado = "analizado"
    elif _es_url_git(origen):
        try:
            destino_cache = _clonar_si_necesario(origen)
            resumen = escanear_directorio_local(destino_cache)
            resumen["origen"] = origen
            estado = "analizado"
        except (subprocess.SubprocessError, OSError, FileNotFoundError) as exc:
            resumen = {
                "origen": origen,
                "nota": "No se pudo clonar el repositorio remoto.",
                "error": str(exc),
                "colores": [],
                "variables_css": [],
                "fuentes": [],
                "patrones": [],
                "secciones": [],
            }
            estado = "pendiente_red"
    else:
        resumen = {
            "origen": origen,
            "nota": "Pendiente de descarga o captura web con navegador.",
            "colores": [],
            "variables_css": [],
            "fuentes": [],
            "patrones": [],
            "secciones": [],
        }
        estado = "pendiente_red"

    with base_datos.obtener_conexion(db_path) as conn:
        conn.execute(
            """
            UPDATE referentes_web
            SET estado = ?, resumen_json = ?, actualizado_en = datetime('now')
            WHERE id = ?
            """,
            (estado, json.dumps(resumen, ensure_ascii=False), referente_id),
        )
        if estado == "analizado":
            _guardar_tendencias(conn, referente_id, resumen)

    return {"id": referente_id, "estado": estado, "resumen": resumen}
