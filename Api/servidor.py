"""Servidor HTTP puro de Map_Coding basado en libreria estandar (Documentacion, Front y Back)."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
import sys
import threading
import time
from typing import Any
from urllib.parse import parse_qs, urlsplit

from Api.enrutador import Enrutador, Peticion
from Api.rutas_auditoria import (
    ejecutar_auditoria_sello,
    registrar_rutas as registrar_rutas_auditoria,
)
from Api.rutas_estilos import registrar_rutas as registrar_rutas_estilos
from Api.rutas_mundo import (
    registrar_decision_mundo_endpoint,
    registrar_rutas as registrar_rutas_mundo,
)
from Api.rutas_proxy import registrar_rutas as registrar_rutas_proxy
from Api.rutas_referentes import registrar_rutas as registrar_rutas_referentes
from Backend import base_datos, rutas

__all__ = [
    "ManejadorHttp",
    "ejecutar_auditoria_sello",
    "enrutador",
    "iniciar_servidor",
    "obtener_salud",
    "registrar_decision_mundo_endpoint",
]

enrutador = Enrutador()
enrutador.incluir_estaticos(rutas.RAIZ / "Ui" / "dist")


registro = logging.getLogger("map_coding")


class _FormatoJson(logging.Formatter):
    """Una linea JSON por evento (OWASP Logging); solo campos explicitos, nunca cabeceras ni cuerpos."""

    def format(self, record: logging.LogRecord) -> str:
        evento = {"ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"), "nivel": record.levelname, "mensaje": record.getMessage()}
        evento.update(getattr(record, "campos", {}))
        if record.exc_info:
            evento["excepcion"] = self.formatException(record.exc_info)
        return json.dumps(evento, ensure_ascii=False)


def _configurar_logs() -> None:
    if registro.handlers:
        return
    manejador = logging.StreamHandler(sys.stderr)
    manejador.setFormatter(_FormatoJson())
    registro.addHandler(manejador)
    registro.setLevel(logging.INFO)
    registro.propagate = False


_METRICAS: dict[str, float] = {"peticiones": 0, "errores_5xx": 0, "tiempo_total_ms": 0.0}
_BLOQUEO_METRICAS = threading.Lock()


def _registrar_metrica(estado: int, duracion_ms: float) -> None:
    with _BLOQUEO_METRICAS:
        _METRICAS["peticiones"] += 1
        _METRICAS["tiempo_total_ms"] += duracion_ms
        if estado >= 500:
            _METRICAS["errores_5xx"] += 1


@enrutador.ruta("GET", "/api/metricas")
def obtener_metricas() -> dict[str, Any]:
    """Contadores de peticiones atendidas por el servidor HTTP desde que arranco."""
    with _BLOQUEO_METRICAS:
        copia = dict(_METRICAS)
    peticiones = int(copia["peticiones"])
    return {
        "peticiones": peticiones,
        "errores_5xx": int(copia["errores_5xx"]),
        "tiempo_medio_ms": round(copia["tiempo_total_ms"] / peticiones, 2) if peticiones else 0.0,
    }


@enrutador.ruta("GET", "/api/salud")
def obtener_salud() -> dict[str, Any]:
    """Verifica el estado del servidor de Map_Coding."""
    return {
        "estado": "ok",
        "servicio": "Map_Coding",
    }



registrar_rutas_referentes(enrutador)
registrar_rutas_auditoria(enrutador)
registrar_rutas_estilos(enrutador)
registrar_rutas_mundo(enrutador)
registrar_rutas_proxy(enrutador)


class ManejadorHttp(BaseHTTPRequestHandler):
    """Adaptador HTTP de libreria estandar sobre Enrutador."""

    def _atender_peticion(self) -> None:
        partes = urlsplit(self.path)
        query = parse_qs(partes.query, keep_blank_values=True)

        longitud_raw = self.headers.get("Content-Length")
        cuerpo_bytes = b""
        if longitud_raw:
            try:
                longitud = int(longitud_raw)
            except ValueError:
                longitud = 0
            if longitud > 0:
                cuerpo_bytes = self.rfile.read(min(longitud, enrutador.tamano_maximo_cuerpo + 1))

        peticion = Peticion(
            metodo=self.command,
            ruta=partes.path,
            query=query,
            cabeceras=dict(self.headers.items()),
            cuerpo_bytes=cuerpo_bytes,
        )
        inicio = time.perf_counter()
        respuesta = enrutador.despachar(peticion)
        duracion_ms = (time.perf_counter() - inicio) * 1000
        _registrar_metrica(respuesta.estado, duracion_ms)
        registro.log(
            logging.ERROR if respuesta.estado >= 500 else logging.INFO,
            "peticion",
            extra={"campos": {"metodo": self.command, "ruta": partes.path, "estado": respuesta.estado, "ms": round(duracion_ms, 1)}},
        )

        if isinstance(respuesta.cuerpo, bytes):
            payload = respuesta.cuerpo
        elif isinstance(respuesta.cuerpo, str):
            payload = respuesta.cuerpo.encode("utf-8")
        elif respuesta.cuerpo is None:
            payload = b""
        else:
            payload = json.dumps(respuesta.cuerpo, ensure_ascii=False).encode("utf-8")

        self.send_response(respuesta.estado)
        self.send_header("Content-Type", respuesta.tipo_contenido)
        self.send_header("Content-Length", str(len(payload)))
        for clave, valor in respuesta.cabeceras.items():
            if clave.lower() not in {"content-type", "content-length"}:
                self.send_header(clave, valor)
        self.end_headers()

        if self.command != "HEAD" and payload:
            self.wfile.write(payload)

    def log_message(self, format: str, *args: Any) -> None:
        """Silencia el log de texto plano de http.server: las peticiones se registran en JSON arriba."""

    def do_GET(self) -> None:
        """Atiende peticiones GET."""
        self._atender_peticion()

    def do_POST(self) -> None:
        """Atiende peticiones POST."""
        self._atender_peticion()

    def do_PUT(self) -> None:
        """Atiende peticiones PUT."""
        self._atender_peticion()

    def do_PATCH(self) -> None:
        """Atiende peticiones PATCH."""
        self._atender_peticion()

    def do_DELETE(self) -> None:
        """Atiende peticiones DELETE."""
        self._atender_peticion()

    def do_OPTIONS(self) -> None:
        """Atiende peticiones OPTIONS."""
        self._atender_peticion()

    def do_HEAD(self) -> None:
        """Atiende peticiones HEAD."""
        self._atender_peticion()


def iniciar_servidor(host: str = "127.0.0.1", puerto: int = 8765) -> None:
    """Inicializa la base de datos y arranca el servidor HTTP multi-hilo solo en loopback."""
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError(f"Host de escucha no permitido (solo loopback local): {host}")
    _configurar_logs()
    base_datos.inicializar_bd()
    servidor = ThreadingHTTPServer((host, puerto), ManejadorHttp)
    registro.info("arranque", extra={"campos": {"host": host, "puerto": puerto}})
    try:
        servidor.serve_forever()
    finally:
        servidor.server_close()


if __name__ == "__main__":
    iniciar_servidor()
