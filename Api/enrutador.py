"""Enrutador HTTP puro sin sockets basado en libreria estandar."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
import inspect
import json
import mimetypes
from pathlib import Path
import re
import types
from typing import Any, Union, get_args, get_origin
from urllib.parse import unquote

from Backend.validacion import ErrorValidacion


_SIN_CUERPO: Any = object()

HOST_PERMITIDOS: frozenset[str] = frozenset({"localhost", "127.0.0.1", "[::1]", "testserver"})
ORIGENES_PERMITIDOS: frozenset[str] = frozenset(
    {
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8765",
        "http://127.0.0.1:8765",
    }
)
METODOS_MUTACION: frozenset[str] = frozenset({"POST", "PUT", "PATCH", "DELETE"})
TAMANO_MAXIMO_CUERPO_DEFECTO = 2 * 1024 * 1024  # 2 MB
_PATRON_PARAMETRO = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)(?::(int|path))?\}")
_TIPOS_TEXTO_MIME = frozenset({"application/javascript", "application/json", "image/svg+xml"})


class ErrorHttp(Exception):
    """Error HTTP explicito con codigo de estado y detalle."""

    def __init__(self, estado: int, detalle: str) -> None:
        super().__init__(detalle)
        self.estado = estado
        self.detalle = detalle


@dataclass
class Peticion:
    """Representacion inmutable-amigable de una peticion HTTP entrante."""

    metodo: str
    ruta: str
    query: dict[str, list[str]] = field(default_factory=dict)
    cabeceras: dict[str, str] = field(default_factory=dict)
    cuerpo_bytes: bytes = b""
    cuerpo_json: Any = _SIN_CUERPO

    def __post_init__(self) -> None:
        self.metodo = self.metodo.upper()

    def parametro_query(self, nombre: str, defecto: str | None = None) -> str | None:
        """Devuelve el primer valor del parametro query o el valor por defecto."""
        valores = self.query.get(nombre)
        if not valores:
            return defecto
        return valores[0]

    def cabecera(self, nombre: str, defecto: str = "") -> str:
        """Busca una cabecera HTTP sin distinguir mayusculas ni minusculas."""
        objetivo = nombre.lower()
        for clave, valor in self.cabeceras.items():
            if clave.lower() == objetivo:
                return valor
        return defecto


@dataclass
class Respuesta:
    """Representacion de una respuesta HTTP saliente."""

    estado: int = 200
    cuerpo: Any = None
    cabeceras: dict[str, str] = field(default_factory=dict)
    tipo_contenido: str = "application/json; charset=utf-8"


@dataclass
class _RutaRegistrada:
    """Entrada interna de ruta compilada para matching determinista."""

    metodos: frozenset[str]
    patron: str
    regex: re.Pattern[str]
    conversores: dict[str, Callable[[str], Any]]
    prioridad: tuple[int, int, int]
    estado_defecto: int
    handler: Callable[..., Any]
    firma: inspect.Signature


def _compilar_patron(patron: str) -> tuple[re.Pattern[str], dict[str, Callable[[str], Any]], tuple[int, int, int]]:
    """Compila un patron estilo `/api/item/{id:int}` a regex y clave de prioridad."""
    partes_regex = ["^"]
    conversores: dict[str, Callable[[str], Any]] = {}
    ultimo = 0
    tiene_path = False
    num_params = 0

    for coincidencia in _PATRON_PARAMETRO.finditer(patron):
        inicio, fin = coincidencia.span()
        if inicio > ultimo:
            partes_regex.append(re.escape(patron[ultimo:inicio]))
        nombre = coincidencia.group(1)
        tipo = coincidencia.group(2)
        num_params += 1
        if tipo == "int":
            partes_regex.append(f"(?P<{nombre}>\\d+)")
            conversores[nombre] = int
        elif tipo == "path":
            partes_regex.append(f"(?P<{nombre}>.+)")
            conversores[nombre] = unquote
            tiene_path = True
        else:
            partes_regex.append(f"(?P<{nombre}>[^/]+)")
            conversores[nombre] = unquote
        ultimo = fin

    if ultimo < len(patron):
        partes_regex.append(re.escape(patron[ultimo:]))
    partes_regex.append("$")

    categoria = 2 if tiene_path else (1 if num_params > 0 else 0)
    segmentos_literales = sum(
        1 for seg in patron.strip("/").split("/") if seg and not _PATRON_PARAMETRO.fullmatch(seg)
    )
    prioridad = (categoria, -segmentos_literales, -num_params if tiene_path else num_params)
    return re.compile("".join(partes_regex)), conversores, prioridad


def _extraer_host_sin_puerto(host: str) -> str:
    """Extrae y valida el hostname sin puerto, soportando IPv6 entre corchetes."""
    limpio = host.strip().lower()
    if not limpio or any(c.isspace() or c in "@/\\" for c in limpio):
        return ""
    if limpio.startswith("["):
        cierre = limpio.find("]")
        if cierre == -1:
            return ""
        resto = limpio[cierre + 1 :]
        if resto:
            if not resto.startswith(":") or not resto[1:].isdigit():
                return ""
            puerto = int(resto[1:])
            if not (1 <= puerto <= 65535):
                return ""
        return limpio[: cierre + 1]
    if ":" in limpio:
        nombre, puerto_str = limpio.split(":", 1)
        if not puerto_str.isdigit() or not (1 <= int(puerto_str) <= 65535):
            return ""
        return nombre.strip()
    return limpio


def _es_ruta_proxy(ruta: str) -> bool:
    """Indica si la ruta corresponde al proxy vivo que acepta payloads arbitrarios."""
    return ruta == "/api/inspector-vivo/proxy" or ruta.startswith("/api/inspector-vivo/proxy/")


def _desenvolver_opcional(anotacion: Any) -> Any:
    """Si la anotacion es `T | None` o `Optional[T]`, devuelve `T`."""
    origen = get_origin(anotacion)
    if origen in (Union, types.UnionType):
        args = [a for a in get_args(anotacion) if a is not type(None)]
        if len(args) == 1:
            return args[0]
    return anotacion


def _convertir_valor_query(nombre: str, valores: list[str], parametro: inspect.Parameter) -> Any:
    """Convierte valores de query string segun la anotacion o valor por defecto."""
    tipo_objetivo = _desenvolver_opcional(parametro.annotation)
    if tipo_objetivo is inspect.Parameter.empty and parametro.default is not inspect.Parameter.empty:
        if parametro.default is not None:
            tipo_objetivo = type(parametro.default)

    origen = get_origin(tipo_objetivo)
    if tipo_objetivo is list or origen is list:
        return valores

    valor = valores[0]
    if tipo_objetivo is bool:
        bajo = valor.strip().lower()
        if bajo in {"true", "1", "si", "yes", "on"}:
            return True
        if bajo in {"false", "0", "no", "off"}:
            return False
        raise ValueError(f"Parametro booleano invalido '{nombre}': {valor}")
    if tipo_objetivo is int:
        try:
            return int(valor)
        except ValueError as exc:
            raise ValueError(f"Parametro entero invalido '{nombre}': {valor}") from exc
    if tipo_objetivo is float:
        try:
            return float(valor)
        except ValueError as exc:
            raise ValueError(f"Parametro numerico invalido '{nombre}': {valor}") from exc
    return valor


def _tipo_mime_para(archivo: Path) -> str:
    """Calcula el Content-Type adecuado para un archivo estatico."""
    mime, _ = mimetypes.guess_type(str(archivo))
    if not mime:
        return "application/octet-stream"
    if mime.startswith("text/") or mime in _TIPOS_TEXTO_MIME:
        return f"{mime}; charset=utf-8"
    return mime


class Enrutador:
    """Enrutador HTTP puro con validacion de seguridad, inyeccion y estaticos."""

    def __init__(self, tamano_maximo_cuerpo: int = TAMANO_MAXIMO_CUERPO_DEFECTO) -> None:
        self.tamano_maximo_cuerpo = tamano_maximo_cuerpo
        self._rutas: list[_RutaRegistrada] = []
        self._directorio_estaticos: Path | None = None

    def ruta(
        self,
        metodo_o_metodos: str | Sequence[str],
        patron: str,
        estado_defecto: int = 200,
    ) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        """Registra un handler para uno o varios metodos HTTP y un patron de ruta."""
        if isinstance(metodo_o_metodos, str):
            metodos = frozenset({metodo_o_metodos.upper()})
        else:
            metodos = frozenset(m.upper() for m in metodo_o_metodos)

        regex, conversores, prioridad = _compilar_patron(patron)

        def decorador(handler: Callable[..., Any]) -> Callable[..., Any]:
            self._rutas.append(
                _RutaRegistrada(
                    metodos=metodos,
                    patron=patron,
                    regex=regex,
                    conversores=conversores,
                    prioridad=prioridad,
                    estado_defecto=estado_defecto,
                    handler=handler,
                    firma=inspect.signature(handler),
                )
            )
            self._rutas.sort(key=lambda r: r.prioridad)
            return handler

        return decorador

    def incluir_estaticos(self, directorio: Path) -> None:
        """Configura el directorio raiz de archivos estaticos para rutas no-`/api/`."""
        self._directorio_estaticos = directorio

    def _aplicar_cabeceras_seguridad(self, peticion: Peticion, respuesta: Respuesta) -> Respuesta:
        """Agrega X-Content-Type-Options y cabeceras CORS cuando corresponde."""
        cabeceras_bajas = {k.lower() for k in respuesta.cabeceras}
        if "x-content-type-options" not in cabeceras_bajas:
            respuesta.cabeceras["X-Content-Type-Options"] = "nosniff"

        origen = peticion.cabecera("origin")
        if origen and origen in ORIGENES_PERMITIDOS:
            respuesta.cabeceras["Access-Control-Allow-Origin"] = origen
            respuesta.cabeceras["Access-Control-Allow-Credentials"] = "true"
            respuesta.cabeceras["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            respuesta.cabeceras["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            respuesta.cabeceras.setdefault("Vary", "Origin")
        return respuesta

    def _validar_peticion(self, peticion: Peticion) -> Respuesta | None:
        """Valida Host, Origin, tamano de cuerpo y Content-Type antes de enrutar."""
        host = peticion.cabecera("host")
        if host and _extraer_host_sin_puerto(host) not in HOST_PERMITIDOS:
            return Respuesta(estado=400, cuerpo={"detail": "Host no permitido"})

        origen = peticion.cabecera("origin")
        sec_fetch_site = peticion.cabecera("sec-fetch-site").strip().lower()
        if peticion.metodo in METODOS_MUTACION:
            if origen and origen not in ORIGENES_PERMITIDOS:
                return Respuesta(estado=403, cuerpo={"detail": "Origen no permitido"})
            if sec_fetch_site == "cross-site":
                return Respuesta(estado=403, cuerpo={"detail": "Peticion cross-site no permitida"})

        if peticion.metodo == "OPTIONS":
            if origen and origen not in ORIGENES_PERMITIDOS:
                return Respuesta(estado=403, cuerpo={"detail": "Origen no permitido"})
            return Respuesta(estado=204, cuerpo=b"", tipo_contenido="text/plain; charset=utf-8")

        if len(peticion.cuerpo_bytes) > self.tamano_maximo_cuerpo:
            return Respuesta(estado=413, cuerpo={"detail": "Cuerpo de peticion demasiado grande"})

        es_api_no_proxy = peticion.ruta.startswith("/api/") and not _es_ruta_proxy(peticion.ruta)
        if peticion.metodo in {"POST", "PUT", "PATCH"} and peticion.cuerpo_bytes and es_api_no_proxy:
            tipo_contenido = peticion.cabecera("content-type").split(";", 1)[0].strip().lower()
            if tipo_contenido != "application/json" and not tipo_contenido.endswith("+json"):
                return Respuesta(estado=415, cuerpo={"detail": "Content-Type debe ser application/json"})

        return None

    def _parsear_cuerpo_json(self, peticion: Peticion) -> Any:
        """Obtiene el JSON pre-rellenado o lo parsea desde `cuerpo_bytes`."""
        if peticion.cuerpo_json is not _SIN_CUERPO:
            return peticion.cuerpo_json
        if not peticion.cuerpo_bytes:
            return _SIN_CUERPO

        es_api_no_proxy = peticion.ruta.startswith("/api/") and not _es_ruta_proxy(peticion.ruta)
        if not es_api_no_proxy:
            return _SIN_CUERPO

        try:
            return json.loads(peticion.cuerpo_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ErrorHttp(400, "JSON invalido en cuerpo de peticion") from exc

    def _construir_argumentos(
        self,
        ruta_reg: _RutaRegistrada,
        peticion: Peticion,
        params_ruta: dict[str, Any],
        cuerpo_json: Any,
    ) -> dict[str, Any]:
        """Construye los argumentos a inyectar segun la firma del handler."""
        kwargs: dict[str, Any] = {}
        for nombre, param in ruta_reg.firma.parameters.items():
            if nombre == "peticion":
                kwargs[nombre] = peticion
            elif nombre in params_ruta:
                kwargs[nombre] = params_ruta[nombre]
            elif nombre in {"datos", "cuerpo"}:
                if cuerpo_json is not _SIN_CUERPO:
                    kwargs[nombre] = cuerpo_json
                elif param.default is not inspect.Parameter.empty:
                    kwargs[nombre] = param.default
                else:
                    kwargs[nombre] = {}
            elif nombre in peticion.query and peticion.query[nombre]:
                kwargs[nombre] = _convertir_valor_query(nombre, peticion.query[nombre], param)
            elif param.default is not inspect.Parameter.empty:
                kwargs[nombre] = param.default
            else:
                raise ErrorValidacion(f"Falta parametro requerido: {nombre}")
        return kwargs

    def _ejecutar_handler(self, ruta_reg: _RutaRegistrada, kwargs: dict[str, Any]) -> Respuesta:
        """Ejecuta el handler sincrono o asincrono y normaliza su respuesta."""
        resultado = ruta_reg.handler(**kwargs)
        if inspect.iscoroutine(resultado):
            resultado = asyncio.run(resultado)
        if isinstance(resultado, Respuesta):
            return resultado
        return Respuesta(estado=ruta_reg.estado_defecto, cuerpo=resultado)

    def _servir_estatico(self, ruta_url: str) -> Respuesta | None:
        """Sirve un archivo estatico seguro o fallback a `index.html` para SPA."""
        if self._directorio_estaticos is None:
            return None
        if ruta_url == "/api" or ruta_url.startswith("/api/"):
            return None

        decodificada = unquote(ruta_url)
        if decodificada == "/api" or decodificada.startswith("/api/"):
            return None
        if "\x00" in decodificada or "\\" in decodificada:
            return Respuesta(estado=403, cuerpo={"detail": "Ruta no permitida"})

        segmentos = [seg for seg in decodificada.split("/") if seg]
        for seg in segmentos:
            seg_bajo = seg.lower()
            if (
                seg in {".", ".."}
                or seg.startswith(".")
                or ":" in seg
                or seg_bajo.startswith("id_rsa")
                or seg_bajo.endswith((".db", ".db-wal", ".db-shm", ".sqlite", ".sqlite3", ".pem", ".key"))
            ):
                return Respuesta(estado=403, cuerpo={"detail": "Ruta no permitida"})

        raiz = self._directorio_estaticos.resolve()
        if not raiz.is_dir():
            return None

        ruta_relativa = "/".join(segmentos)
        candidato = (raiz / ruta_relativa).resolve() if ruta_relativa else raiz
        if not candidato.is_relative_to(raiz):
            return Respuesta(estado=403, cuerpo={"detail": "Ruta no permitida"})

        if candidato.is_dir():
            indice = (candidato / "index.html").resolve()
            if indice.is_relative_to(raiz) and indice.is_file():
                return Respuesta(estado=200, cuerpo=indice.read_bytes(), tipo_contenido="text/html; charset=utf-8")

        if candidato.is_file():
            return Respuesta(estado=200, cuerpo=candidato.read_bytes(), tipo_contenido=_tipo_mime_para(candidato))

        indice_spa = (raiz / "index.html").resolve()
        if indice_spa.is_relative_to(raiz) and indice_spa.is_file():
            return Respuesta(estado=200, cuerpo=indice_spa.read_bytes(), tipo_contenido="text/html; charset=utf-8")

        return None

    def despachar(self, peticion: Peticion) -> Respuesta:
        """Valida, enruta y ejecuta una peticion devolviendo una Respuesta."""
        respuesta_previa = self._validar_peticion(peticion)
        if respuesta_previa is not None:
            return self._aplicar_cabeceras_seguridad(peticion, respuesta_previa)

        try:
            cuerpo_json = self._parsear_cuerpo_json(peticion)
            if cuerpo_json is not _SIN_CUERPO and peticion.cuerpo_json is _SIN_CUERPO:
                peticion.cuerpo_json = cuerpo_json

            coincidencia_ruta: _RutaRegistrada | None = None
            params_ruta: dict[str, Any] = {}
            ruta_coincidio_otro_metodo = False

            for ruta_reg in self._rutas:
                match = ruta_reg.regex.match(peticion.ruta)
                if not match:
                    continue
                if peticion.metodo not in ruta_reg.metodos:
                    ruta_coincidio_otro_metodo = True
                    continue
                coincidencia_ruta = ruta_reg
                params_ruta = {
                    clave: ruta_reg.conversores[clave](valor)
                    for clave, valor in match.groupdict().items()
                }
                break

            if coincidencia_ruta is not None:
                kwargs = self._construir_argumentos(coincidencia_ruta, peticion, params_ruta, cuerpo_json)
                respuesta = self._ejecutar_handler(coincidencia_ruta, kwargs)
            elif ruta_coincidio_otro_metodo:
                respuesta = Respuesta(estado=405, cuerpo={"detail": "Metodo no permitido"})
            elif peticion.metodo in {"GET", "HEAD"}:
                estatico = self._servir_estatico(peticion.ruta)
                respuesta = estatico if estatico is not None else Respuesta(estado=404, cuerpo={"detail": "No encontrado"})
            else:
                respuesta = Respuesta(estado=404, cuerpo={"detail": "No encontrado"})
        except ErrorHttp as exc:
            respuesta = Respuesta(estado=exc.estado, cuerpo={"detail": exc.detalle})
        except ErrorValidacion as exc:
            respuesta = Respuesta(estado=422, cuerpo={"detail": str(exc)})
        except ValueError as exc:
            respuesta = Respuesta(estado=400, cuerpo={"detail": str(exc)})
        except (LookupError, FileNotFoundError) as exc:
            respuesta = Respuesta(estado=404, cuerpo={"detail": str(exc)})
        except RuntimeError as exc:
            respuesta = Respuesta(estado=503, cuerpo={"detail": str(exc)})

        return self._aplicar_cabeceras_seguridad(peticion, respuesta)
