"""Ingestor de referentes web/Git/locales y coordinador de templates extraidos."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket  # noqa: F401 - reexportado para pruebas de monkeypatch
import subprocess
from typing import Any

from Backend import base_datos, rutas
from Modulos.Referentes.analisis_visual import (
    _PALETA_DEFECTO,
    _contraste,
    _normalizar_etiquetas,
    _parsear_hex,
    _rgb_a_hex,
    asignar_paleta,
    capturar_sitio_web,
    elegir_fuentes,
    escanear_directorio_local,
    extraer_interaccion_ux,
)
from Modulos.Referentes.catalogo_referentes_base import _REFERENTES_BASE_CURADOS
from Modulos.Referentes.red_ssrf import (
    _errores_playwright,
    _es_url_git,
    _es_url_web,
    _instalar_bloqueador_ssrf_playwright,
)
from Modulos.Referentes.templates_extraidos import (
    crear_template_extraido,
    eliminar_template_extraido,
    extraer_template_local,
    extraer_template_web,
    extraer_y_guardar_template,
    listar_templates_extraidos,
    obtener_template_extraido,
)

__all__ = [
    "CONTEXTOS_APP",
    "_PALETA_DEFECTO",
    "_REFERENTES_BASE_CURADOS",
    "_contraste",
    "_es_url_git",
    "_es_url_web",
    "_instalar_bloqueador_ssrf_playwright",
    "_normalizar_etiquetas",
    "_parsear_hex",
    "_rgb_a_hex",
    "actualizar_referente",
    "analizar_referente",
    "asignar_paleta",
    "capturar_sitio_web",
    "crear_template_extraido",
    "elegir_fuentes",
    "eliminar_referente",
    "eliminar_template_extraido",
    "escanear_directorio_local",
    "extraer_interaccion_ux",
    "extraer_template_local",
    "extraer_template_web",
    "extraer_y_guardar_template",
    "listar_referentes",
    "listar_templates_extraidos",
    "nombre_referente",
    "normalizar_contexto_app",
    "obtener_template_extraido",
    "registrar_referente",
    "sembrar_referentes_base",
]

CONTEXTOS_APP: tuple[str, ...] = (
    "general",
    "saas_dashboard",
    "herramienta_dev",
    "landing_editorial",
    "ecommerce",
    "fintech",
)


def normalizar_contexto_app(contexto_app: str | None) -> str:
    """Valida y normaliza contexto_app contra CONTEXTOS_APP (vacio -> 'general')."""
    limpio = (contexto_app or "").strip().lower()
    if not limpio:
        return "general"
    if limpio not in CONTEXTOS_APP:
        raise ValueError(
            f"Contexto de app no valido: '{contexto_app}'. Usa: {', '.join(CONTEXTOS_APP)}."
        )
    return limpio



def _construir_scorecard_referente(
    resumen: dict[str, Any],
    etiquetas: list[str],
    captura: str,
    contexto_app: str,
) -> dict[str, Any]:
    """Calcula un scorecard determinista y sus interconexiones para un referente web."""
    tiene_captura = bool(captura)
    colores = resumen.get("colores") if isinstance(resumen.get("colores"), list) else []
    fuentes = resumen.get("fuentes") if isinstance(resumen.get("fuentes"), list) else []
    secciones = resumen.get("secciones") if isinstance(resumen.get("secciones"), list) else []
    patrones = resumen.get("patrones") if isinstance(resumen.get("patrones"), list) else []
    tiene_colores = len(colores) > 0
    tiene_fuentes = len(fuentes) > 0
    tiene_layout = len(secciones) > 0 or len(patrones) > 0
    tiene_etiquetas = len(etiquetas) > 0
    tiene_contexto = contexto_app != "general"

    reglas: list[tuple[str, bool, int]] = [
        ("Captura visual", tiene_captura, 20),
        ("Colores extraidos", tiene_colores, 25),
        ("Tipografias detectadas", tiene_fuentes, 15),
        ("Secciones o layout", tiene_layout, 20),
        ("Etiquetas asignadas", tiene_etiquetas, 10),
        ("Contexto de app especifico", tiene_contexto, 10),
    ]
    puntaje = sum(peso for _, ok, peso in reglas if ok)
    criterios = [{"nombre": nombre, "ok": ok} for nombre, ok, _ in reglas]

    resumen_tokens = (
        f"Aporta {len(colores)} colores y {len(fuentes)} fuentes para interpolacion en '{contexto_app}'."
        if (tiene_colores or tiene_fuentes)
        else f"Pendiente de extraccion visual para alimentar tokens de '{contexto_app}'."
    )
    return {
        "puntaje": max(0, min(100, int(puntaje))),
        "criterios": criterios,
        "interconexiones": {
            "front": resumen_tokens,
            "back": "Persistido en referentes_web; alimenta /api/frontend/diseno-optimo y /api/codigo/puntaje-proyecto.",
            "documentacion": f"Registrar tokens y referencias de '{contexto_app}' en la guia de estilos del proyecto.",
        },
    }


def _serializar_referente(fila: Any) -> dict[str, Any]:
    item = dict(fila)
    try:
        resumen = json.loads(item.get("resumen_json") or "{}")
    except json.JSONDecodeError:
        resumen = {}
    if not isinstance(resumen, dict):
        resumen = {}
    try:
        etiquetas = json.loads(item.get("etiquetas_json") or "[]")
    except json.JSONDecodeError:
        etiquetas = []
    if not isinstance(etiquetas, list):
        etiquetas = []
    captura = str(item.get("captura_archivo") or "").strip()
    ctx = str(item.get("contexto_app") or "").strip().lower()
    etiquetas_limpias = [str(e) for e in etiquetas if str(e).strip()]
    contexto_normalizado = ctx if ctx in CONTEXTOS_APP else "general"
    item["resumen"] = resumen
    item["etiquetas"] = etiquetas_limpias
    item["guardado"] = bool(item.get("guardado", 0))
    item["contexto_app"] = contexto_normalizado
    item["captura_archivo"] = captura
    item["captura_url"] = f"/api/referentes/capturas/{captura}" if captura else ""
    item["scorecard"] = _construir_scorecard_referente(
        resumen=resumen,
        etiquetas=etiquetas_limpias,
        captura=captura,
        contexto_app=contexto_normalizado,
    )
    return item


def registrar_referente(
    nombre: str,
    origen: str,
    tipo: str = "local",
    etiquetas: list[str] | None = None,
    contexto_app: str = "general",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Registra un repositorio o URL de referencia en SQLite."""
    etiquetas_limpias = _normalizar_etiquetas(etiquetas)
    ctx_limpio = normalizar_contexto_app(contexto_app)
    with base_datos.obtener_conexion(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO referentes_web (nombre, origen, tipo, estado, etiquetas_json, contexto_app)
            VALUES (?, ?, ?, 'pendiente', ?, ?)
            """,
            (nombre, origen, tipo, json.dumps(etiquetas_limpias, ensure_ascii=False), ctx_limpio),
        )
        referente_id = cursor.lastrowid
        fila = conn.execute(
            "SELECT * FROM referentes_web WHERE id = ?",
            (referente_id,),
        ).fetchone()
    return _serializar_referente(fila) if fila else {}


def listar_referentes(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Devuelve todos los referentes registrados ordenados por fecha."""
    with base_datos.obtener_conexion(db_path) as conn:
        filas = conn.execute(
            "SELECT id, nombre, origen, tipo, estado, resumen_json, etiquetas_json, captura_archivo, guardado, contexto_app, actualizado_en FROM referentes_web ORDER BY id DESC"
        ).fetchall()
    return [_serializar_referente(fila) for fila in filas]


def actualizar_referente(
    referente_id: int,
    guardado: bool | None = None,
    etiquetas: list[str] | None = None,
    contexto_app: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Actualiza estado guardado, etiquetas y/o contexto_app de un referente web."""
    with base_datos.obtener_conexion(db_path) as conn:
        fila = conn.execute("SELECT * FROM referentes_web WHERE id = ?", (referente_id,)).fetchone()
        if not fila:
            raise LookupError(f"Referente {referente_id} no encontrado.")
        val_guardado = (1 if guardado else 0) if guardado is not None else None
        val_etiquetas = (
            json.dumps(_normalizar_etiquetas(etiquetas), ensure_ascii=False)
            if etiquetas is not None
            else None
        )
        val_contexto = normalizar_contexto_app(contexto_app) if contexto_app is not None else None
        conn.execute(
            """
            UPDATE referentes_web
            SET guardado = COALESCE(?, guardado),
                etiquetas_json = COALESCE(?, etiquetas_json),
                contexto_app = COALESCE(?, contexto_app),
                actualizado_en = datetime('now')
            WHERE id = ?
            """,
            (val_guardado, val_etiquetas, val_contexto, referente_id),
        )
        actualizada = conn.execute("SELECT * FROM referentes_web WHERE id = ?", (referente_id,)).fetchone()
    return _serializar_referente(actualizada) if actualizada else {}


def nombre_referente(referente_id: int, db_path: Path | None = None) -> str | None:
    """Nombre de un referente por id, o None si no existe."""
    with base_datos.obtener_conexion(db_path) as conn:
        fila = conn.execute(
            "SELECT nombre FROM referentes_web WHERE id = ?",
            (referente_id,),
        ).fetchone()
    return fila["nombre"] if fila else None


def eliminar_referente(referente_id: int, db_path: Path | None = None) -> dict[str, Any]:
    """Elimina un referente web por id y su captura local si existe."""
    with base_datos.obtener_conexion(db_path) as conn:
        fila = conn.execute(
            "SELECT id, captura_archivo FROM referentes_web WHERE id = ?",
            (referente_id,),
        ).fetchone()
        if not fila:
            raise LookupError(f"Referente {referente_id} no encontrado.")
        captura = str(fila["captura_archivo"] or "").strip()
        conn.execute("DELETE FROM referentes_web WHERE id = ?", (referente_id,))
    if captura:
        carpeta = rutas.CAPTURAS_REFERENTES.resolve()
        archivo = (carpeta / Path(captura).name).resolve()
        if archivo.parent == carpeta and archivo.is_file():
            try:
                archivo.unlink()
            except OSError:
                pass
    return {"ok": True, "eliminado_id": referente_id}



def _slug_repositorio(origen: str) -> str:
    """Construye un nombre de carpeta seguro para cachear un repositorio remoto."""
    segmento = origen.rstrip("/").split("/")[-1]
    if segmento.endswith(".git"):
        segmento = segmento[:-4]
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", segmento).strip("_").lower() or "referente_git"
    return f"{slug}_{hashlib.sha1(origen.encode('utf-8')).hexdigest()[:8]}"  # repos homonimos no comparten cache


def _clonar_si_necesario(origen: str) -> Path:
    """Clona superficialmente un repositorio Git en REFERENTES_CACHE si aun no existe."""
    if not _es_url_git(origen):
        raise ValueError("URL Git no permitida: debe ser https:// hacia un host publico.")
    rutas.REFERENTES_CACHE.mkdir(parents=True, exist_ok=True)
    destino = rutas.REFERENTES_CACHE / _slug_repositorio(origen)
    if destino.exists() and any(destino.iterdir()):
        return destino
    parcial = destino.with_name(destino.name + ".parcial")
    shutil.rmtree(parcial, ignore_errors=True)
    entorno_git = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        subprocess.run(
            [
                "git",
                "-c",
                "protocol.file.allow=never",
                "-c",
                "protocol.ext.allow=never",
                "-c",
                "http.followRedirects=false",
                "clone",
                "--depth",
                "1",
                "--",
                origen,
                str(parcial),
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
            env=entorno_git,
        )
    except (subprocess.SubprocessError, OSError):
        shutil.rmtree(parcial, ignore_errors=True)  # un clon a medias no debe reutilizarse
        raise
    parcial.rename(destino)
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

    if ruta_local.exists() and (ruta_local.is_dir() or ruta_local.is_file()):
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
    elif _es_url_web(origen):
        try:
            resumen = capturar_sitio_web(origen, guardar_captura_id=referente_id)
            estado = "analizado"
        except (ImportError, OSError, ValueError, *_errores_playwright()) as exc:
            resumen = {
                "origen": origen,
                "nota": "No se pudo capturar el sitio web.",
                "error": str(exc)[:300],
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
            "nota": "Origen no valido: usa una carpeta local, un repositorio https o una URL http(s) publica.",
            "colores": [],
            "variables_css": [],
            "fuentes": [],
            "patrones": [],
            "secciones": [],
        }
        estado = "pendiente_red"

    captura_archivo = str(resumen.get("captura_archivo") or ref.get("captura_archivo") or "").strip()
    with base_datos.obtener_conexion(db_path) as conn:
        conn.execute(
            """
            UPDATE referentes_web
            SET estado = ?, resumen_json = ?, captura_archivo = ?, actualizado_en = datetime('now')
            WHERE id = ?
            """,
            (estado, json.dumps(resumen, ensure_ascii=False), captura_archivo, referente_id),
        )
        if estado == "analizado":
            _guardar_tendencias(conn, referente_id, resumen)
        fila_act = conn.execute("SELECT * FROM referentes_web WHERE id = ?", (referente_id,)).fetchone()

    return {
        "id": referente_id,
        "estado": estado,
        "resumen": resumen,
        "referente": _serializar_referente(fila_act) if fila_act else None,
    }



def sembrar_referentes_base(db_path: Path | None = None) -> dict[str, Any]:
    """Siembra 6 referentes visuales de alta gama de forma idempotente (por origen)."""
    insertados = 0
    existentes = 0
    with base_datos.obtener_conexion(db_path) as conn:
        origenes_actuales = {
            str(fila[0]).strip().lower()
            for fila in conn.execute("SELECT origen FROM referentes_web").fetchall()
        }
        for ref in _REFERENTES_BASE_CURADOS:
            origen_norm = ref["origen"].strip().lower()
            if origen_norm in origenes_actuales:
                existentes += 1
                continue
            conn.execute(
                """
                INSERT INTO referentes_web
                (nombre, origen, tipo, estado, resumen_json, etiquetas_json, guardado, contexto_app)
                VALUES (?, ?, ?, 'analizado', ?, ?, 1, ?)
                """,
                (
                    ref["nombre"],
                    ref["origen"],
                    ref["tipo"],
                    json.dumps(ref["resumen"], ensure_ascii=False),
                    json.dumps(_normalizar_etiquetas(ref["etiquetas"]), ensure_ascii=False),
                    normalizar_contexto_app(ref["contexto_app"]),
                ),
            )
            origenes_actuales.add(origen_norm)
            insertados += 1

    referentes = listar_referentes(db_path=db_path)
    return {
        "ok": True,
        "insertados": insertados,
        "existentes": existentes,
        "total": len(referentes),
        "referentes": referentes,
    }
