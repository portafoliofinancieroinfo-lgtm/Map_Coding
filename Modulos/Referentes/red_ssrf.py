"""Validacion de URLs y proteccion SSRF para captura web y clonado Git."""

from __future__ import annotations

import ipaddress
import socket
from typing import Any
from urllib.parse import urlparse

def _errores_playwright() -> tuple[type[Exception], ...]:
    """Excepcion base de Playwright (timeouts, red, navegador ausente), si el paquete esta instalado."""
    try:
        from playwright.sync_api import Error  # type: ignore
    except ImportError:
        return ()
    return (Error,)



_HOSTS_INTERNOS_BLOQUEADOS = frozenset(
    {"localhost", "metadata", "metadata.google.internal", "instance-data"}
)
_SUFIJOS_INTERNOS_BLOQUEADOS = (".localhost", ".local", ".internal", ".arpa")
_RED_NAT64 = ipaddress.IPv6Network("64:ff9b::/96")
_MAX_REDIRECCIONES_WEB = 5


def _es_ip_publica_segura(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """Devuelve True solo si la IP es global y no encapsula destinos privados o locales."""
    if (
        not ip_obj.is_global
        or ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    ):
        return False
    if isinstance(ip_obj, ipaddress.IPv6Address):
        if ip_obj.ipv4_mapped is not None:
            return _es_ip_publica_segura(ip_obj.ipv4_mapped)
        if ip_obj.sixtofour is not None:
            return _es_ip_publica_segura(ip_obj.sixtofour)
        if ip_obj.teredo is not None:
            return _es_ip_publica_segura(ip_obj.teredo[0]) and _es_ip_publica_segura(ip_obj.teredo[1])
        if ip_obj in _RED_NAT64:
            ipv4_embebida = ipaddress.IPv4Address(int(ip_obj) & 0xFFFFFFFF)
            return _es_ip_publica_segura(ipv4_embebida)
    return True


def _parsear_ip_flexible(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    """Parsea IPs estandar y variantes IPv4 enteras, octales, hexadecimales o cortas."""
    limpio = host.strip("[]")
    try:
        return ipaddress.ip_address(limpio)
    except ValueError:
        pass
    try:
        crudo = socket.inet_aton(limpio)
        return ipaddress.IPv4Address(crudo)
    except OSError:
        return None


def _resolver_y_validar_host_publico(host: str) -> bool:
    """Resuelve DNS y valida que todas las IPs resultantes sean publicas (anti-SSRF/rebinding)."""
    host_limpio = host.strip().rstrip(".").lower()
    if not host_limpio:
        return False
    if host_limpio in _HOSTS_INTERNOS_BLOQUEADOS or host_limpio.endswith(_SUFIJOS_INTERNOS_BLOQUEADOS):
        return False

    ip_literal = _parsear_ip_flexible(host_limpio)
    if ip_literal is not None:
        return _es_ip_publica_segura(ip_literal)

    try:
        infos = socket.getaddrinfo(host_limpio, None, type=socket.SOCK_STREAM)
    except OSError:
        return False
    if not infos:
        return False
    for info in infos:
        ip_str = str(info[4][0]).split("%", 1)[0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
        except ValueError:
            return False
        if not _es_ip_publica_segura(ip_obj):
            return False
    return True


def _validar_estructura_url(origen: str, esquemas_permitidos: tuple[str, ...]) -> tuple[bool, Any]:
    limpio = (origen or "").strip()
    if not limpio or "\\" in limpio:
        return False, None
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in limpio):
        return False, None
    partes = urlparse(limpio)
    if partes.scheme.lower() not in esquemas_permitidos or not partes.hostname:
        return False, None
    if partes.username is not None or partes.password is not None:
        return False, None
    try:
        puerto = partes.port
    except ValueError:
        return False, None
    if puerto is not None and not (1 <= puerto <= 65535):
        return False, None
    return True, partes


def _es_url_git(origen: str) -> bool:
    """Determina si el origen corresponde a un repositorio Git remoto https publico."""
    ok, partes = _validar_estructura_url(origen, ("https",))
    if not ok or partes is None:
        return False
    limpio = origen.strip().lower()
    if not (limpio.endswith(".git") or limpio.startswith("https://github.com/")):
        return False
    return _resolver_y_validar_host_publico(partes.hostname or "")


def _es_url_web(origen: str) -> bool:
    """Indica si el origen es una URL http(s) publica que resuelve exclusivamente a IPs publicas."""
    ok, partes = _validar_estructura_url(origen, ("http", "https"))
    if not ok or partes is None:
        return False
    return _resolver_y_validar_host_publico(partes.hostname or "")


def _instalar_bloqueador_ssrf_playwright(pagina: Any, url_data_permitida: str | None = None) -> None:
    """Bloquea redirecciones y sub-peticiones hacia destinos privados o locales en Playwright."""
    if not hasattr(pagina, "route"):
        return
    navegaciones = {"conteo": 0}

    def _interceptar(route: Any, request: Any | None = None) -> None:
        req = request if request is not None else route.request
        req_url = str(getattr(req, "url", "") or "")
        if url_data_permitida and req_url == url_data_permitida:
            route.continue_()
            return
        if callable(getattr(req, "is_navigation_request", None)) and req.is_navigation_request():
            navegaciones["conteo"] += 1
            if navegaciones["conteo"] > _MAX_REDIRECCIONES_WEB + 1:
                route.abort("blockedbyclient")
                return
        if not _es_url_web(req_url):
            route.abort("blockedbyclient")
            return
        route.continue_()

    pagina.route("**/*", _interceptar)


