"""Extraccion de huellas funcionales y verificacion de conservacion entre ediciones."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from Backend import base_datos
from Modulos.Mundo.saneado import limpiar_texto_invisible, normalizar_proyecto_ruta

_CATEGORIAS_HUELLA = ("enlaces", "campos", "handlers", "encabezados", "llamadas_api")

_PATRON_ENLACES = re.compile(r"""\b(?:href|to)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
_PATRON_CAMPOS = re.compile(r"""\b(?:name|id|type)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
_PATRON_HANDLERS = re.compile(r"\b(on[A-Z]\w*)\s*=")
_PATRON_ENCABEZADOS = re.compile(
    r"<h([1-6])\b[^>]*>(.*?)</h\1>",
    re.IGNORECASE | re.DOTALL,
)
_PATRON_ETIQUETAS_INTERNAS = re.compile(r"<[^>]+>")
_PATRON_APIS = re.compile(r"/api/[a-zA-Z0-9_/\-{}\.]+")


def _extraer_grupo_no_vacio(coincidencias: list[tuple[str, str]]) -> list[str]:
    valores = {
        (doble or simple).strip()
        for doble, simple in coincidencias
        if (doble or simple).strip()
    }
    return sorted(valores)


def extraer_huella_archivo(ruta_archivo: Path) -> dict[str, Any]:
    """Extrae enlaces, campos, handlers, encabezados y llamadas API de un JSX/TSX/HTML."""
    archivo = Path(ruta_archivo)
    if not archivo.is_file():
        raise FileNotFoundError(f"Archivo no encontrado para extraer huella: {archivo}")

    texto = archivo.read_text(encoding="utf-8", errors="replace")

    enlaces = _extraer_grupo_no_vacio(_PATRON_ENLACES.findall(texto))
    campos = _extraer_grupo_no_vacio(_PATRON_CAMPOS.findall(texto))
    handlers = sorted({m.strip() for m in _PATRON_HANDLERS.findall(texto) if m.strip()})

    encabezados_set: set[str] = set()
    for _nivel, contenido in _PATRON_ENCABEZADOS.findall(texto):
        sin_tags = _PATRON_ETIQUETAS_INTERNAS.sub(" ", contenido)
        limpio = re.sub(r"\s+", " ", sin_tags).strip()
        if limpio:
            encabezados_set.add(limpio)
    encabezados = sorted(encabezados_set)

    llamadas_api = sorted({m.strip() for m in _PATRON_APIS.findall(texto) if m.strip()})

    return {
        "enlaces": enlaces,
        "campos": campos,
        "handlers": handlers,
        "encabezados": encabezados,
        "llamadas_api": llamadas_api,
    }


def _resolver_archivo_en_proyecto(raiz: Path, ruta_relativa: str) -> tuple[Path, str]:
    rel = limpiar_texto_invisible(str(ruta_relativa or "")).strip()
    if not rel:
        raise ValueError("La ruta del archivo no puede estar vacia.")
    objetivo = (raiz / rel).resolve()
    try:
        rel_obj = objetivo.relative_to(raiz)
    except ValueError as exc:
        raise ValueError(f"Acceso denegado fuera del proyecto: {rel}") from exc
    if not objetivo.is_file():
        raise FileNotFoundError(f"Archivo no encontrado en el proyecto: {rel}")
    return objetivo, str(rel_obj).replace("\\", "/")


def guardar_instantanea(
    proyecto_ruta: str,
    archivos: list[str] | str,
    etapa: str = "antes",
    grupo: str = "",
) -> dict[str, Any]:
    """Guarda instantaneas de huella funcional para una lista de archivos del proyecto."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    raiz = Path(ruta).expanduser().resolve()
    if not raiz.is_dir():
        raise ValueError(f"Directorio de proyecto no valido: {raiz}")

    etapa_limpia = limpiar_texto_invisible(etapa).strip().lower() or "antes"
    if etapa_limpia not in {"antes", "despues"}:
        raise ValueError("La etapa debe ser 'antes' o 'despues'.")

    grupo_limpio = limpiar_texto_invisible(grupo).strip() or "default"
    lista_archivos = [archivos] if isinstance(archivos, str) else list(archivos)
    if not lista_archivos:
        raise ValueError("Debes indicar al menos un archivo para la instantanea.")

    resultados: list[dict[str, Any]] = []
    filas_a_insertar: list[tuple[str, str, str]] = []
    for item in lista_archivos:
        objetivo, rel_norm = _resolver_archivo_en_proyecto(raiz, str(item))
        huella = extraer_huella_archivo(objetivo)
        nombre = f"{grupo_limpio}:{etapa_limpia}:{rel_norm}"
        payload = json.dumps(
            {
                "grupo": grupo_limpio,
                "etapa": etapa_limpia,
                "archivo": rel_norm,
                "huella": huella,
            },
            ensure_ascii=False,
        )
        filas_a_insertar.append((ruta, nombre, payload))
        resultados.append({"archivo": rel_norm, "huella": huella})

    with base_datos.obtener_conexion() as conn:
        conn.executemany(
            """
            INSERT INTO mundo_instantaneas (proyecto_ruta, nombre, resumen_json)
            VALUES (?, ?, ?)
            """,
            filas_a_insertar,
        )

    return {
        "ok": True,
        "grupo": grupo_limpio,
        "etapa": etapa_limpia,
        "archivos": resultados,
    }


def verificar_conservacion(
    proyecto_ruta: str,
    grupo: str,
    retirados: list[str] | None = None,
) -> dict[str, Any]:
    """Compara la huella actual de los archivos contra la instantanea 'antes' del grupo."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)
    grupo_limpio = limpiar_texto_invisible(grupo).strip()
    if not grupo_limpio:
        raise ValueError("El grupo de conservacion no puede estar vacio.")

    with base_datos.obtener_conexion() as conn:
        filas = conn.execute(
            """
            SELECT resumen_json FROM mundo_instantaneas
            WHERE proyecto_ruta = ?
            ORDER BY id ASC
            """,
            (ruta,),
        ).fetchall()

    antes_por_archivo: dict[str, dict[str, list[str]]] = {}
    for fila in filas:
        try:
            datos = json.loads(fila["resumen_json"] or "{}")
        except json.JSONDecodeError:
            continue
        if datos.get("grupo") != grupo_limpio or datos.get("etapa") != "antes":
            continue
        archivo = str(datos.get("archivo") or "").strip()
        huella = datos.get("huella")
        if archivo and isinstance(huella, dict):
            antes_por_archivo[archivo] = huella

    if not antes_por_archivo:
        raise ValueError(f"No hay instantaneas 'antes' registradas para el grupo '{grupo_limpio}'.")

    despues = guardar_instantanea(
        proyecto_ruta=ruta,
        archivos=list(antes_por_archivo.keys()),
        etapa="despues",
        grupo=grupo_limpio,
    )
    despues_por_archivo = {
        item["archivo"]: item["huella"] for item in despues["archivos"]
    }

    retirados_set = {
        limpiar_texto_invisible(str(item)).strip()
        for item in (retirados or [])
        if str(item).strip()
    }

    perdidos: list[dict[str, str]] = []
    for archivo, huella_antes in antes_por_archivo.items():
        huella_despues = despues_por_archivo.get(archivo, {})
        for categoria in _CATEGORIAS_HUELLA:
            actuales = set(huella_despues.get(categoria) or [])
            for valor in huella_antes.get(categoria) or []:
                if (
                    valor not in actuales
                    and valor not in retirados_set
                    and f"{categoria}:{valor}" not in retirados_set
                ):
                    perdidos.append(
                        {"archivo": archivo, "categoria": categoria, "valor": valor}
                    )

    return {
        "ok": len(perdidos) == 0,
        "grupo": grupo_limpio,
        "perdidos": perdidos,
        "total_perdidos": len(perdidos),
    }
