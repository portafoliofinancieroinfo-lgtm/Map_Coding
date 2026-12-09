"""Registro de herramientas MCP y despachador JSON-RPC stdio ligero para Map_Studio."""

import importlib.util
import json
import shutil
import sys
from typing import Any, Callable

from Backend import cola_gpu, rutas
from Backend.configuracion import MODELO_REDACCION_DEFECTO

EjecutorMcp = Callable[[dict[str, Any]], dict[str, Any]]
_EJECUTORES_REGISTRADOS: dict[str, EjecutorMcp] = {}

_CATALOGO_HERRAMIENTAS_MCP: list[dict[str, Any]] = [
    {
        "nombre": "listar_plantillas",
        "descripcion": "Lista las plantillas JSON disponibles en Plantillas/.",
        "parametros": {},
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "nombre": "exportar_pieza",
        "descripcion": "Compila una plantilla HTML con tokens M13 y la exporta a PNG o WebP.",
        "parametros": {
            "plantilla_codigo": "string",
            "formato": "4:5|9:16|16:9|landing",
            "titular": "string",
            "subtitulo": "string (opcional)",
            "cta": "string (opcional)",
            "tipo_imagen": "png|webp",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "plantilla_codigo": {"type": "string"},
                "formato": {"type": "string", "default": "4:5"},
                "titular": {"type": "string"},
                "subtitulo": {"type": "string"},
                "cta": {"type": "string"},
                "tipo_imagen": {"type": "string", "default": "png"},
            },
            "required": ["titular"],
        },
    },
    {
        "nombre": "generar_copy_marca",
        "descripcion": "Genera copy estructurado para una pieza grafica usando Ollama local.",
        "parametros": {
            "tema": "string",
            "formato": "4:5|9:16|16:9|landing",
            "tono": "string",
            "modelo": "string (opcional)",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "tema": {"type": "string"},
                "formato": {"type": "string", "default": "4:5"},
                "tono": {"type": "string", "default": "directo"},
                "modelo": {"type": "string", "default": MODELO_REDACCION_DEFECTO},
            },
            "required": ["tema"],
        },
    },
    {
        "nombre": "analizar_referente",
        "descripcion": "Escanea un referente web registrado y extrae su resumen de tokens.",
        "parametros": {"referente_id": "integer"},
        "inputSchema": {
            "type": "object",
            "properties": {"referente_id": {"type": "integer"}},
            "required": ["referente_id"],
        },
    },
    {
        "nombre": "planificar_repurposing",
        "descripcion": "Crea tarjetas Kanban de repurposing para multiples canales.",
        "parametros": {"tema": "string", "canales": "list[string] (opcional)"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "tema": {"type": "string"},
                "canales": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["tema"],
        },
    },
    {
        "nombre": "estado_multimedia",
        "descripcion": "Informa disponibilidad de FFmpeg, Faster-Whisper y cola_gpu.",
        "parametros": {},
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "nombre": "generar_app_estructurada",
        "descripcion": "Genera una app con arquitectura modular (Api -> Modulos -> Backend) enriquecida por IA.",
        "parametros": {
            "nombre": "string",
            "ruta_destino": "string (ruta absoluta)",
            "arquetipo": "fullstack-modular|api-fastapi-modular|landing-react-ts",
            "descripcion": "string",
            "proveedor": "ollama|gemini|claude (opcional)",
            "modelo": "string (opcional)",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "nombre": {"type": "string"},
                "ruta_destino": {"type": "string"},
                "arquetipo": {"type": "string", "default": "fullstack-modular"},
                "descripcion": {"type": "string"},
                "proveedor": {"type": "string", "default": "ollama"},
                "modelo": {"type": "string"},
            },
            "required": ["nombre", "ruta_destino"],
        },
    },
    {
        "nombre": "consultar_ia_codigo",
        "descripcion": "Consulta un proveedor de IA (ollama, gemini o claude) con un prompt de codigo.",
        "parametros": {
            "proveedor": "ollama|gemini|claude",
            "prompt": "string",
            "modelo": "string (opcional)",
            "sistema": "string (opcional)",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "proveedor": {"type": "string", "default": "ollama"},
                "prompt": {"type": "string"},
                "modelo": {"type": "string"},
                "sistema": {"type": "string"},
            },
            "required": ["prompt"],
        },
    },
    {
        "nombre": "auditar_estudio",
        "descripcion": "Ejecuta la auto-auditoria: tests, fronteras, salud de datos y build de la Ui.",
        "parametros": {
            "incluir_ui": "boolean (opcional)",
            "analizar_con_ia": "boolean (opcional)",
            "proveedor": "string (opcional)",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "incluir_ui": {"type": "boolean", "default": True},
                "analizar_con_ia": {"type": "boolean", "default": False},
                "proveedor": {"type": "string", "default": "ollama"},
            },
            "required": [],
        },
    },
    {
        "nombre": "analizar_app_automatico",
        "descripcion": "Modo Automatico: escanea una app (o Map_Studio), detecta stack, faltantes, mejoras y alcance.",
        "parametros": {
            "ruta_app": "string (opcional)",
            "proveedor": "ollama|gemini|claude (opcional)",
            "usar_ia": "boolean (opcional)",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "ruta_app": {"type": "string"},
                "proveedor": {"type": "string", "default": "ollama"},
                "usar_ia": {"type": "boolean", "default": True},
            },
            "required": [],
        },
    },
    {
        "nombre": "ejecutar_swarm_codigo",
        "descripcion": "Modo Swarm: planifica y ejecuta subtareas en paralelo asignando el proveedor de IA mas adecuado.",
        "parametros": {
            "objetivo": "string",
            "ruta_app": "string (opcional)",
            "plan": "list[object] (opcional)",
            "ejecutar_ia": "boolean (opcional)",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "objetivo": {"type": "string"},
                "ruta_app": {"type": "string"},
                "plan": {"type": "array", "items": {"type": "object"}},
                "ejecutar_ia": {"type": "boolean", "default": True},
            },
            "required": ["objetivo"],
        },
    },
    {
        "nombre": "obtener_config_mcp_clientes",
        "descripcion": "Devuelve los JSON de configuracion MCP para Gemini CLI y Claude Desktop/Code.",
        "parametros": {},
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
]


def listar_herramientas_mcp() -> list[dict[str, Any]]:
    """Describe el catalogo de herramientas MCP expuestas por Map_Studio."""
    return [dict(item) for item in _CATALOGO_HERRAMIENTAS_MCP]


def registrar_ejecutores_mcp(ejecutores: dict[str, EjecutorMcp]) -> None:
    """Registra ejecutores inyectados desde Api/servidor.py sin acoplar Modulos entre si."""
    _EJECUTORES_REGISTRADOS.update(ejecutores)


def _ejecutor_base_local(nombre: str, argumentos: dict[str, Any]) -> dict[str, Any] | None:
    """Resuelve herramientas que solo dependen de Backend/ sin importar otros Modulos."""
    if nombre == "listar_plantillas":
        carpeta = rutas.PLANTILLAS
        if not carpeta.exists():
            return {"ok": True, "plantillas": []}
        plantillas: list[dict[str, Any]] = []
        for archivo in sorted(carpeta.glob("*.json")):
            try:
                contenido = json.loads(archivo.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            contenido.setdefault("codigo", archivo.stem)
            contenido["archivo"] = archivo.name
            plantillas.append(contenido)
        return {"ok": True, "plantillas": plantillas}

    if nombre == "estado_multimedia":
        ruta_ffmpeg = shutil.which("ffmpeg")
        whisper_ok = importlib.util.find_spec("faster_whisper") is not None
        return {
            "ok": True,
            "ffmpeg_disponible": ruta_ffmpeg is not None,
            "ruta_ffmpeg": ruta_ffmpeg,
            "faster_whisper_disponible": whisper_ok,
            "motor_gpu_activo": cola_gpu.cola_gpu.motor_activo,
        }

    return None


def ejecutar_herramienta_mcp(
    nombre: str,
    argumentos: dict[str, Any] | None = None,
    ejecutores: dict[str, EjecutorMcp] | None = None,
) -> dict[str, Any]:
    """Despachador local para llamadas de herramientas MCP."""
    args = argumentos or {}
    catalogo = {item["nombre"] for item in _CATALOGO_HERRAMIENTAS_MCP}
    if nombre not in catalogo:
        return {"ok": False, "error": f"Herramienta MCP desconocida: {nombre}"}

    mapa_ejecutores = dict(_EJECUTORES_REGISTRADOS)
    if ejecutores:
        mapa_ejecutores.update(ejecutores)

    handler = mapa_ejecutores.get(nombre)
    if handler is not None:
        try:
            resultado = handler(args)
            if isinstance(resultado, dict):
                resultado.setdefault("ok", True)
                return resultado
            return {"ok": True, "resultado": resultado}
        except (ValueError, LookupError, OSError, RuntimeError) as exc:
            return {"ok": False, "error": str(exc)}

    res_local = _ejecutor_base_local(nombre, args)
    if res_local is not None:
        return res_local

    return {
        "ok": False,
        "error": f"No hay ejecutor configurado para la herramienta: {nombre}",
        "argumentos": args,
    }


def manejar_mensaje_mcp(
    mensaje: dict[str, Any],
    ejecutores: dict[str, EjecutorMcp] | None = None,
) -> dict[str, Any] | None:
    """Despachador JSON-RPC 2.0 ligero para servidor MCP por stdio; None si es una notificacion."""
    if not isinstance(mensaje, dict):
        return {
            "jsonrpc": "2.0",
            "id": None,
            "error": {"code": -32600, "message": "Mensaje JSON-RPC invalido."},
        }

    req_id = mensaje.get("id")
    metodo = str(mensaje.get("method", "")).strip()
    params = mensaje.get("params") or {}

    if metodo == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "map_studio_mcp", "version": "0.1.0"},
            },
        }

    if "id" not in mensaje:
        return None  # las notificaciones JSON-RPC no llevan respuesta

    if metodo == "tools/list":
        herramientas = [
            {
                "name": item["nombre"],
                "description": item["descripcion"],
                "inputSchema": item["inputSchema"],
            }
            for item in _CATALOGO_HERRAMIENTAS_MCP
        ]
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": herramientas}}

    if metodo == "tools/call":
        nombre = str(params.get("name", "")).strip()
        argumentos = params.get("arguments") or {}
        if not nombre:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Falta 'name' en tools/call."},
            }
        resultado = ejecutar_herramienta_mcp(nombre, argumentos, ejecutores=ejecutores)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(resultado, ensure_ascii=False),
                    }
                ],
                "isError": not bool(resultado.get("ok", True)),
            },
        }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Metodo MCP no soportado: {metodo}"},
    }


def ejecutar_stdio_mcp() -> None:
    """Bucle principal JSON-RPC sobre stdin/stdout para clientes MCP locales."""
    for linea in sys.stdin:
        texto = linea.strip()
        if not texto:
            continue
        try:
            mensaje = json.loads(texto)
            respuesta = manejar_mensaje_mcp(mensaje)
            if respuesta is None:
                continue
        except json.JSONDecodeError as exc:
            respuesta = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"JSON invalido: {exc}"},
            }
        sys.stdout.write(json.dumps(respuesta, ensure_ascii=False) + "\n")
        sys.stdout.flush()

