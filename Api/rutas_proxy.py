"""Rutas HTTP del inspector vivo y proxy local."""

import re
from typing import Any
from urllib.parse import quote, unquote, urlsplit

from Api import validacion
from Api.enrutador import Enrutador, Peticion, Respuesta
from Modulos.Referentes import (
    proxy_vivo,
)

def iniciar_sesion_inspector_vivo(datos: dict[str, Any]) -> dict[str, Any]:
    """Valida una URL local e inicia una sesion de proxy mismo-origen para el inspector."""
    entrada = validacion.validar_inspector_vivo_sesion_entrada(datos)
    url_limpia, puerto = proxy_vivo.registrar_sesion_puerto(entrada["url_app"])
    return {
        "ok": True,
        "url_app": url_limpia,
        "puerto": puerto,
        "url_proxy": f"/api/inspector-vivo/proxy/{puerto}/",
        "url_proxy_target": f"/api/inspector-vivo/proxy/?target={quote(url_limpia, safe='')}",
    }


def _extraer_target_desde_referer(peticion: Peticion) -> str | None:
    """Intenta recuperar el target local desde el header Referer si falta ?target=."""
    referer = peticion.cabecera("referer")
    if not referer:
        return None
    partes_ref = urlsplit(referer)
    match_puerto = re.search(r"/api/inspector-vivo/proxy/(\d+)(?:/|$)", partes_ref.path)
    if match_puerto:
        return proxy_vivo.resolver_url_por_puerto(int(match_puerto.group(1)))
    for clave, valor in (
        par.split("=", 1) for par in partes_ref.query.split("&") if "=" in par
    ):
        if clave == "target":
            return unquote(valor)
    return None


def _ejecutar_proxy_local(
    peticion: Peticion,
    url_base: str,
    ruta: str,
    prefijo_proxy: str,
) -> Respuesta:
    """Reenvia la peticion al servidor local y devuelve la respuesta sin headers de bloqueo."""
    cuerpo = peticion.cuerpo_bytes if peticion.metodo in {"POST", "PUT", "PATCH"} else None
    pares_query = [
        f"{k}={quote(v, safe='')}"
        for k, valores in peticion.query.items()
        for v in valores
        if k != "target"
    ]
    ruta_con_query = f"/{ruta.lstrip('/')}" if ruta else "/"
    if pares_query:
        ruta_con_query = f"{ruta_con_query}?{'&'.join(pares_query)}"

    estado, tipo_contenido, contenido = proxy_vivo.reenviar_peticion_local(
        url_base=url_base,
        ruta=ruta_con_query,
        metodo=peticion.metodo,
        cuerpo=cuerpo,
        cabeceras=dict(peticion.cabeceras),
        prefijo_proxy=prefijo_proxy,
    )
    return Respuesta(estado=estado, cuerpo=contenido, tipo_contenido=tipo_contenido)


_METODOS_PROXY = ("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD")


def proxy_inspector_vivo_puerto(
    peticion: Peticion,
    puerto: int,
    ruta: str = "",
) -> Respuesta:
    """Proxy mismo-origen por puerto para que assets relativos y root-relative carguen directo."""
    target_param = peticion.parametro_query("target")
    url_base = (
        proxy_vivo.validar_url_local(target_param)
        if target_param
        else proxy_vivo.resolver_url_por_puerto(puerto)
    )
    return _ejecutar_proxy_local(
        peticion=peticion,
        url_base=url_base,
        ruta=ruta,
        prefijo_proxy=f"/api/inspector-vivo/proxy/{puerto}/",
    )


def proxy_inspector_vivo_target(
    peticion: Peticion,
    ruta: str = "",
) -> Respuesta:
    """Proxy mismo-origen usando query param ?target=http://localhost:<puerto>."""
    target = peticion.parametro_query("target") or _extraer_target_desde_referer(peticion)
    if not target:
        raise ValueError("Parametro 'target' requerido para el proxy del inspector vivo.")
    url_limpia, puerto = proxy_vivo.registrar_sesion_puerto(target)
    return _ejecutar_proxy_local(
        peticion=peticion,
        url_base=url_limpia,
        ruta=ruta,
        prefijo_proxy=f"/api/inspector-vivo/proxy/{puerto}/",
    )


def generar_cambios_inspector_vivo(datos: dict[str, Any]) -> dict[str, Any]:
    """Genera el bloque estructurado CAMBIOS MAPA con los marcadores del inspector vivo."""
    entrada = validacion.validar_inspector_vivo_cambios_entrada(datos)
    cambios_mapa = proxy_vivo.formatear_cambios_mapa(entrada["url_app"], entrada["marcadores"])
    return {
        "ok": True,
        "cambios_mapa": cambios_mapa,
        "total": len(entrada["marcadores"]),
    }




def registrar_rutas(enrutador: Enrutador) -> None:
    enrutador.ruta("POST", "/api/inspector-vivo/sesion")(iniciar_sesion_inspector_vivo)
    enrutador.ruta(_METODOS_PROXY, "/api/inspector-vivo/proxy/{puerto:int}/{ruta:path}")(proxy_inspector_vivo_puerto)
    enrutador.ruta(_METODOS_PROXY, "/api/inspector-vivo/proxy/{puerto:int}/")(proxy_inspector_vivo_puerto)
    enrutador.ruta(_METODOS_PROXY, "/api/inspector-vivo/proxy/{puerto:int}")(proxy_inspector_vivo_puerto)
    enrutador.ruta(_METODOS_PROXY, "/api/inspector-vivo/proxy/{ruta:path}")(proxy_inspector_vivo_target)
    enrutador.ruta(_METODOS_PROXY, "/api/inspector-vivo/proxy/")(proxy_inspector_vivo_target)
    enrutador.ruta(_METODOS_PROXY, "/api/inspector-vivo/proxy")(proxy_inspector_vivo_target)
    enrutador.ruta("POST", "/api/inspector-vivo/cambios")(generar_cambios_inspector_vivo)
