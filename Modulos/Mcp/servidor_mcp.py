"""Registro de herramientas MCP y despachador JSON-RPC stdio ligero para Map_Coding."""

import json
import sys
import time
from typing import Any, Callable

from Backend import base_datos, rutas

EjecutorMcp = Callable[[dict[str, Any]], dict[str, Any]]
_EJECUTORES_REGISTRADOS: dict[str, EjecutorMcp] = {}

_CATALOGO_HERRAMIENTAS_MCP: list[dict[str, Any]] = [
    {
        "nombre": "analizar_referente",
        "modulo": "referentes",
        "escritura": False,
        "descripcion": "Escanea un referente web registrado y extrae su resumen de tokens.",
        "parametros": {"referente_id": "integer"},
        "inputSchema": {
            "type": "object",
            "properties": {"referente_id": {"type": "integer"}},
            "required": ["referente_id"],
            "additionalProperties": False,
        },
    },
    {
        "nombre": "generar_app_estructurada",
        "modulo": "codigo",
        "escritura": True,
        "descripcion": "Genera una app con arquitectura modular (Api -> Modulos -> Backend).",
        "parametros": {
            "nombre": "string",
            "ruta_destino": "string (ruta absoluta)",
            "arquetipo": "fullstack-modular|api-fastapi-modular|landing-react-ts",
            "descripcion": "string",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "nombre": {"type": "string"},
                "ruta_destino": {"type": "string"},
                "arquetipo": {"type": "string", "enum": ["fullstack-modular", "api-fastapi-modular", "landing-react-ts"], "default": "fullstack-modular"},
                "descripcion": {"type": "string"},
            },
            "required": ["nombre", "ruta_destino"],
            "additionalProperties": False,
        },
    },
    {
        "nombre": "auditar_estudio",
        "modulo": "codigo",
        "escritura": False,
        "descripcion": "Ejecuta la auto-auditoria: tests, fronteras, salud de datos, cohesion y build de la Ui.",
        "parametros": {
            "incluir_ui": "boolean (opcional)",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "incluir_ui": {"type": "boolean", "default": True},
            },
            "required": [],
            "additionalProperties": False,
        },
    },
    {
        "nombre": "analizar_app_automatico",
        "modulo": "codigo",
        "escritura": False,
        "descripcion": "Modo Automatico: escanea una app (o Map_Coding), detecta stack, faltantes, mejoras y alcance.",
        "parametros": {
            "ruta_app": "string (opcional)",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "ruta_app": {"type": "string"},
            },
            "required": [],
            "additionalProperties": False,
        },
    },
    {
        "nombre": "obtener_config_mcp_clientes",
        "modulo": "general",
        "escritura": False,
        "descripcion": "Devuelve los JSON de configuracion MCP para Gemini CLI y Claude Desktop/Code.",
        "parametros": {},
        "inputSchema": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    },
    {
        "nombre": "explorar_proyecto",
        "modulo": "codigo",
        "escritura": False,
        "descripcion": "Lista carpetas y archivos del proyecto objetivo (o Map_Studio) en solo lectura.",
        "parametros": {"ruta_app": "string (opcional)", "profundidad": "integer (1-5)"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "ruta_app": {"type": "string"},
                "profundidad": {"type": "integer", "default": 3},
            },
            "required": [],
            "additionalProperties": False,
        },
    },
    {
        "nombre": "leer_archivo_proyecto",
        "modulo": "codigo",
        "escritura": False,
        "descripcion": "Lee el contenido de un archivo de texto del proyecto usando ruta relativa.",
        "parametros": {"ruta_relativa": "string", "ruta_app": "string (opcional)"},
        "inputSchema": {
            "type": "object",
            "properties": {
                "ruta_relativa": {"type": "string"},
                "ruta_app": {"type": "string"},
            },
            "required": ["ruta_relativa"],
            "additionalProperties": False,
        },
    },
    {
        "nombre": "editar_archivo_proyecto",
        "modulo": "codigo",
        "escritura": True,
        "descripcion": "Propone y aplica una edicion en un archivo del proyecto (requiere confirmacion con diff).",
        "parametros": {
            "ruta_relativa": "string",
            "buscar": "string (fragmento exacto a reemplazar)",
            "reemplazar": "string (nuevo fragmento)",
            "contenido_nuevo": "string (alternativa para crear o reemplazar completo)",
            "ruta_app": "string (opcional)",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "ruta_relativa": {"type": "string"},
                "buscar": {"type": "string"},
                "reemplazar": {"type": "string"},
                "contenido_nuevo": {"type": "string"},
                "ruta_app": {"type": "string"},
            },
            "required": ["ruta_relativa"],
            "additionalProperties": False,
        },
    },
    {
        "nombre": "generar_mapa_proyecto",
        "modulo": "codigo",
        "escritura": False,
        "descripcion": "Genera la cartografia Front <-> API <-> Back <-> SQL del proyecto (con cache en SQLite).",
        "parametros": {
            "ruta_app": "string (opcional)",
            "filtro": "string (opcional)",
            "forzar": "boolean (opcional)",
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "ruta_app": {"type": "string"},
                "filtro": {"type": "string", "default": ""},
                "forzar": {"type": "boolean", "default": False},
            },
            "required": [],
            "additionalProperties": False,
        },
    },
]

_NUCLEO_OLLAMA = (
    "explorar_proyecto",
    "leer_archivo_proyecto",
    "editar_archivo_proyecto",
    "generar_mapa_proyecto",
    "analizar_app_automatico",
    "auditar_estudio",
    "analizar_referente",
    "generar_app_estructurada",
    "obtener_config_mcp_clientes",
)

_MOTORES_MCP_DEFINICION: tuple[dict[str, str], ...] = (
    {
        "id": "codigo",
        "nombre": "Codigo, cartografia y auditoria",
        "descripcion": "Exploracion, lectura y edicion con diff de proyectos, cartografia, auditoria y generacion de apps.",
    },
    {
        "id": "referentes",
        "nombre": "Referentes y Front",
        "descripcion": "Escaneo y extraccion de tokens y componentes desde referentes web.",
    },
    {
        "id": "general",
        "nombre": "Utilidades MCP",
        "descripcion": "Configuracion MCP para clientes externos (Antigravity, Claude, Gemini CLI).",
    },
)


def _ruta_estado_motores_mcp() -> Any:
    return rutas.DATOS / "mcp_motores.json"


def _cargar_estado_motores_mcp() -> dict[str, bool]:
    ruta_cfg = _ruta_estado_motores_mcp()
    estado = {m["id"]: True for m in _MOTORES_MCP_DEFINICION}
    if not ruta_cfg.is_file():
        return estado
    try:
        crudo = json.loads(ruta_cfg.read_text(encoding="utf-8"))
        if isinstance(crudo, dict):
            for clave in estado:
                if clave in crudo:
                    estado[clave] = bool(crudo[clave])
    except (OSError, json.JSONDecodeError):
        pass
    return estado


def _guardar_estado_motores_mcp(estado: dict[str, bool]) -> None:
    ruta_cfg = _ruta_estado_motores_mcp()
    ruta_cfg.parent.mkdir(parents=True, exist_ok=True)
    ruta_cfg.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")


def listar_motores_mcp() -> list[dict[str, Any]]:
    """Lista los motores MCP logicos, su estado activo/inactivo y sus herramientas."""
    estado = _cargar_estado_motores_mcp()
    salida: list[dict[str, Any]] = []
    for meta in _MOTORES_MCP_DEFINICION:
        mid = meta["id"]
        activo = estado.get(mid, True)
        herrs = [h["nombre"] for h in _CATALOGO_HERRAMIENTAS_MCP if h.get("modulo") == mid]
        salida.append({
            "id": mid,
            "nombre": meta["nombre"],
            "descripcion": meta["descripcion"],
            "activo": activo,
            "estado": "activo" if activo else "desactivado",
            "herramientas": herrs,
        })
    return salida


def actualizar_motor_mcp(motor_id: str, activo: bool) -> dict[str, Any]:
    """Activa o desactiva un motor MCP y persiste el cambio en Datos/mcp_motores.json."""
    limpio = (motor_id or "").strip().lower()
    validos = {m["id"] for m in _MOTORES_MCP_DEFINICION}
    if limpio not in validos:
        raise LookupError(f"Motor MCP desconocido: {motor_id}")
    estado = _cargar_estado_motores_mcp()
    estado[limpio] = bool(activo)
    _guardar_estado_motores_mcp(estado)
    for item in listar_motores_mcp():
        if item["id"] == limpio:
            return item
    raise LookupError(f"Motor MCP desconocido: {motor_id}")


def listar_herramientas_mcp() -> list[dict[str, Any]]:
    """Describe el catalogo de herramientas MCP expuestas por Map_Studio."""
    return [dict(item) for item in _CATALOGO_HERRAMIENTAS_MCP]


def registrar_ejecutores_mcp(ejecutores: dict[str, EjecutorMcp]) -> None:
    """Registra ejecutores inyectados desde Api/servidor.py sin acoplar Modulos entre si."""
    _EJECUTORES_REGISTRADOS.update(ejecutores)


def _catalogo_por_nombre(nombre: str) -> dict[str, Any] | None:
    for item in _CATALOGO_HERRAMIENTAS_MCP:
        if item["nombre"] == nombre:
            return item
    return None


def es_herramienta_escritura(nombre: str) -> bool:
    """Indica si una herramienta modifica estado y requiere confirmacion."""
    item = _catalogo_por_nombre(nombre)
    return bool(item.get("escritura", False)) if item else False


def validar_argumentos_esquema(esquema: dict[str, Any], argumentos: Any) -> str | None:
    """Valida argumentos contra un JSON Schema ligero sin dependencias externas."""
    if not isinstance(argumentos, dict):
        return "Los argumentos deben ser un objeto JSON."
    props = esquema.get("properties") or {}
    requeridos = esquema.get("required") or []
    for req in requeridos:
        if req not in argumentos or argumentos[req] is None:
            return f"Falta el parametro obligatorio '{req}'."
    if esquema.get("additionalProperties") is False:
        extras = [k for k in argumentos if k not in props]
        if extras:
            return f"Parametros no permitidos: {', '.join(extras)}."

    tipos_py = {
        "string": str,
        "boolean": bool,
        "array": list,
        "object": dict,
    }
    for clave, valor in argumentos.items():
        if clave not in props or valor is None:
            continue
        regla = props[clave]
        tipo_esperado = regla.get("type")
        if tipo_esperado == "integer":
            if isinstance(valor, bool) or not isinstance(valor, int):
                return f"El parametro '{clave}' debe ser un entero."
        elif tipo_esperado in tipos_py:
            if not isinstance(valor, tipos_py[tipo_esperado]):
                return f"El parametro '{clave}' debe ser de tipo {tipo_esperado}."
        if "enum" in regla and valor not in regla["enum"]:
            return f"El parametro '{clave}' debe ser uno de: {', '.join(map(str, regla['enum']))}."
    return None


def herramientas_para_ollama(modulo: str | None = None, limite: int = 9) -> list[dict[str, Any]]:
    """Devuelve hasta `limite` herramientas activas en formato Ollama function calling."""
    tope = max(1, min(limite, 12))
    estado_motores = _cargar_estado_motores_mcp()
    if modulo:
        candidatas = [
            h for h in _CATALOGO_HERRAMIENTAS_MCP
            if h.get("modulo") == modulo and estado_motores.get(str(h.get("modulo", "")), True)
        ]
    else:
        por_nombre = {h["nombre"]: h for h in _CATALOGO_HERRAMIENTAS_MCP}
        candidatas = [
            por_nombre[n] for n in _NUCLEO_OLLAMA
            if n in por_nombre and estado_motores.get(str(por_nombre[n].get("modulo", "")), True)
        ]
    return [
        {
            "type": "function",
            "function": {
                "name": h["nombre"],
                "description": h["descripcion"],
                "parameters": h["inputSchema"],
            },
        }
        for h in candidatas[:tope]
    ]


def registrar_auditoria_herramienta(
    herramienta: str,
    argumentos: dict[str, Any],
    escritura: bool,
    aprobada: bool,
    ok: bool,
    detalle: str,
    duracion_ms: int,
) -> None:
    """Registra la ejecucion de una herramienta en auditoria_herramientas."""
    try:
        with base_datos.obtener_conexion() as conn:
            conn.execute(
                """
                INSERT INTO auditoria_herramientas
                (herramienta, argumentos_json, escritura, aprobada, ok, detalle, duracion_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    herramienta,
                    json.dumps(argumentos or {}, ensure_ascii=False)[:4000],
                    1 if escritura else 0,
                    1 if aprobada else 0,
                    1 if ok else 0,
                    (detalle or "")[:1000],
                    int(max(0, duracion_ms)),
                ),
            )
    except Exception:  # noqa: BLE001 - no interrumpir ejecucion si falla auditoria
        pass


def listar_auditoria_herramientas(limite: int = 50) -> list[dict[str, Any]]:
    """Lista las ejecuciones recientes de herramientas MCP."""
    with base_datos.obtener_conexion() as conn:
        filas = conn.execute(
            """
            SELECT id, herramienta, argumentos_json, escritura, aprobada, ok, detalle, duracion_ms, creado_en
            FROM auditoria_herramientas
            ORDER BY id DESC
            LIMIT ?
            """,
            (max(1, min(limite, 200)),),
        ).fetchall()
    salida: list[dict[str, Any]] = []
    for fila in filas:
        item = dict(fila)
        item["escritura"] = bool(item["escritura"])
        item["aprobada"] = bool(item["aprobada"])
        item["ok"] = bool(item["ok"])
        try:
            item["argumentos"] = json.loads(item.pop("argumentos_json") or "{}")
        except json.JSONDecodeError:
            item["argumentos"] = {}
        salida.append(item)
    return salida


def obtener_snippets_mcp() -> dict[str, Any]:
    """Devuelve snippets de configuracion MCP para clientes externos."""
    entrada = {
        "command": sys.executable,
        "args": ["-m", "Api.mcp_stdio"],
        "cwd": str(rutas.RAIZ),
    }
    return {
        "gemini_cli": {"mcpServers": {"map_coding": entrada}},
        "claude_desktop": {"mcpServers": {"map_coding": entrada}},
    }


def _ejecutor_base_local(nombre: str, argumentos: dict[str, Any]) -> dict[str, Any] | None:
    """Resuelve herramientas que solo dependen de Backend/ sin importar otros Modulos."""
    _ = argumentos
    if nombre == "obtener_config_mcp_clientes":
        return {"ok": True, **obtener_snippets_mcp()}
    return None


def ejecutar_herramienta_mcp(
    nombre: str,
    argumentos: dict[str, Any] | None = None,
    ejecutores: dict[str, EjecutorMcp] | None = None,
) -> dict[str, Any]:
    """Despachador local para llamadas de herramientas MCP con validacion y auditoria."""
    inicio = time.perf_counter()
    args = argumentos if argumentos is not None else {}
    meta = _catalogo_por_nombre(nombre)
    if meta is None:
        return {"ok": False, "error": f"Herramienta MCP desconocida: {nombre}"}

    modulo_meta = str(meta.get("modulo", ""))
    if modulo_meta and not _cargar_estado_motores_mcp().get(modulo_meta, True):
        err_motor = f"Motor MCP '{modulo_meta}' desactivado en Ajustes."
        duracion = int((time.perf_counter() - inicio) * 1000)
        registrar_auditoria_herramienta(nombre, args if isinstance(args, dict) else {}, bool(meta.get("escritura", False)), False, False, err_motor, duracion)
        return {"ok": False, "error": err_motor}

    escritura = bool(meta.get("escritura", False))
    err_validacion = validar_argumentos_esquema(meta["inputSchema"], args)
    if err_validacion is not None:
        duracion = int((time.perf_counter() - inicio) * 1000)
        registrar_auditoria_herramienta(nombre, args if isinstance(args, dict) else {}, escritura, True, False, err_validacion, duracion)
        return {"ok": False, "error": f"Argumentos invalidos: {err_validacion}"}

    mapa_ejecutores = dict(_EJECUTORES_REGISTRADOS)
    if ejecutores:
        mapa_ejecutores.update(ejecutores)

    handler = mapa_ejecutores.get(nombre)
    if handler is not None:
        try:
            resultado = handler(args)
            if isinstance(resultado, dict):
                resultado.setdefault("ok", True)
                res_final = resultado
            else:
                res_final = {"ok": True, "resultado": resultado}
        except (ValueError, LookupError, OSError, RuntimeError) as exc:
            res_final = {"ok": False, "error": str(exc)}
        duracion = int((time.perf_counter() - inicio) * 1000)
        registrar_auditoria_herramienta(
            nombre, args, escritura, True, bool(res_final.get("ok", True)),
            str(res_final.get("error", ""))[:300], duracion,
        )
        return res_final

    res_local = _ejecutor_base_local(nombre, args)
    if res_local is not None:
        duracion = int((time.perf_counter() - inicio) * 1000)
        registrar_auditoria_herramienta(
            nombre, args, escritura, True, bool(res_local.get("ok", True)), "", duracion,
        )
        return res_local

    duracion = int((time.perf_counter() - inicio) * 1000)
    registrar_auditoria_herramienta(nombre, args, escritura, True, False, "Sin ejecutor configurado", duracion)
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
                "serverInfo": {"name": "map_coding_mcp", "version": "0.1.0"},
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

