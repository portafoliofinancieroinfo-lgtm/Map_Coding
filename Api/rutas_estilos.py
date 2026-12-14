"""Rutas HTTP para gestion y preview en vivo de propuestas de estilos en `.map/`."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from Api.enrutador import Enrutador, ErrorHttp
from Backend import proyecto_local
from Modulos.Estilos import gestor as estilos_gestor


def _resolver_raiz(ruta: str | None) -> Path:
    limpia = (ruta or "").strip()
    if limpia:
        return Path(limpia).expanduser().resolve()
    return proyecto_local.encontrar_raiz_proyecto()


def _extraer_propuesta(cuerpo: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(cuerpo, dict):
        raise ValueError("El cuerpo debe ser un objeto JSON.")
    if isinstance(cuerpo.get("propuesta"), dict):
        return cuerpo["propuesta"]
    if "colores" in cuerpo or "nombre" in cuerpo:
        return cuerpo
    raise ValueError("Debes enviar 'propuesta' en el cuerpo JSON.")


def listar_propuestas_estilos_endpoint(ruta: str = "") -> dict[str, Any]:
    """Lista las propuestas en `.map/propuestas/` junto con su CSS listo para inyectar."""
    raiz = _resolver_raiz(ruta)
    res = estilos_gestor.listar_propuestas(raiz)
    propuestas_con_css: list[dict[str, Any]] = []
    for item in res["propuestas"]:
        slug = item.get("slug", "")
        completa = proyecto_local.cargar_propuesta_archivo(raiz, slug)
        propuestas_con_css.append(
            {
                **item,
                "css": estilos_gestor.generar_css_propuesta(completa),
            }
        )
    return {**res, "propuestas": propuestas_con_css}


def validar_propuesta_estilo_endpoint(cuerpo: dict[str, Any]) -> dict[str, Any]:
    """Valida una propuesta visual contra WCAG 2.1 AA."""
    try:
        propuesta = _extraer_propuesta(cuerpo)
        auto_corregir = bool(cuerpo.get("auto_corregir", False))
        return estilos_gestor.validar_propuesta_estilo(propuesta, auto_corregir=auto_corregir)
    except ValueError as exc:
        raise ErrorHttp(400, str(exc)) from exc


def guardar_propuesta_estilo_endpoint(cuerpo: dict[str, Any]) -> dict[str, Any]:
    """Valida y guarda una propuesta visual en `.map/propuestas/`."""
    try:
        propuesta = _extraer_propuesta(cuerpo)
        raiz = _resolver_raiz(str(cuerpo.get("ruta") or ""))
        auto_corregir = bool(cuerpo.get("auto_corregir", False))
        return estilos_gestor.guardar_propuesta(raiz, propuesta, auto_corregir=auto_corregir)
    except ValueError as exc:
        raise ErrorHttp(400, str(exc)) from exc


def aplicar_propuesta_estilo_endpoint(cuerpo: dict[str, Any]) -> dict[str, Any]:
    """Activa una propuesta en `.map/tokens.json` y registra la decision."""
    if not isinstance(cuerpo, dict):
        raise ErrorHttp(400, "El cuerpo debe ser un objeto JSON.")
    slug = str(cuerpo.get("slug") or "").strip()
    if not slug:
        raise ErrorHttp(400, "El campo 'slug' es obligatorio.")
    try:
        raiz = _resolver_raiz(str(cuerpo.get("ruta") or ""))
        formato = str(cuerpo.get("formato") or "css")
        archivo_salida = str(cuerpo.get("archivo_salida") or "")
        return estilos_gestor.aplicar_propuesta(
            raiz,
            slug,
            formato=formato,
            archivo_salida=archivo_salida,
        )
    except LookupError as exc:
        raise ErrorHttp(404, str(exc)) from exc
    except ValueError as exc:
        raise ErrorHttp(400, str(exc)) from exc


def registrar_rutas(enrutador: Enrutador) -> None:
    """Registra los endpoints de estilos en el enrutador HTTP."""
    enrutador.ruta("GET", "/api/estilos/propuestas")(listar_propuestas_estilos_endpoint)
    enrutador.ruta("POST", "/api/estilos/validar")(validar_propuesta_estilo_endpoint)
    enrutador.ruta("POST", "/api/estilos/guardar")(guardar_propuesta_estilo_endpoint)
    enrutador.ruta("POST", "/api/estilos/aplicar")(aplicar_propuesta_estilo_endpoint)
