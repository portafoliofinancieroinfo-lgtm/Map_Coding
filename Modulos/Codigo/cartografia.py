"""Cartografia estructural Front <-> API <-> Back <-> SQL de proyectos."""

import hashlib
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from Backend import base_datos, rutas

CARPETAS_IGNORADAS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
    ".pytest_cache",
    "Datos",
    "Datos_local",  # datos y perfiles del navegador de la app, no su codigo
}

EXTENSIONES_RELEVANTES = {".py", ".js", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".html", ".sql", ".go"}
EXTENSIONES_FRONT = {".ts", ".tsx", ".jsx", ".vue", ".svelte", ".html"}
MAX_ARCHIVOS = 5000

_RE_IMPORT_JS = re.compile(
    r"""(?:import\s+(?:[^'"]*?\s+from\s+)?|require\s*\(\s*)['"]((?:\.\.?/|@/)[^'"]+)['"]"""
)
_RE_LLAMADA_API = re.compile(r"""(/api/[a-zA-Z0-9_./${}()-]+)""")

_RE_FASTAPI_RUTA = re.compile(
    r"""^\s*@\w+\.(get|post|put|patch|delete)\(\s*['"]([^'"]+)['"]""",
    re.IGNORECASE,
)
_RE_ENRUTADOR_RUTA = re.compile(
    r"""^\s*@\w+\.ruta\(\s*['"](get|post|put|patch|delete)['"]\s*,\s*['"]([^'"]+)['"]""",
    re.IGNORECASE,
)
_RE_FLASK_RUTA = re.compile(
    r"""^\s*@\w+\.route\(\s*['"]([^'"]+)['"](?:[^)]*methods\s*=\s*\[([^\]]+)\])?""",
    re.IGNORECASE,
)
_RE_DEF_PYTHON = re.compile(r"""^\s*(?:async\s+)?def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(""")

_RE_GO_HANDLEFUNC = re.compile(
    r"""\bHandleFunc\(\s*['"]([^'"]+)['"]\s*,\s*([a-zA-Z0-9_.]+)?"""
)
_RE_GO_ROUTER = re.compile(
    r"""\b\w+\.(Get|Post|Put|Patch|Delete)\(\s*['"]([^'"]+)['"]\s*,\s*([a-zA-Z0-9_.]+)?"""
)

# Rutas declaradas como tabla Go: "nombre": {"GET", ..., Fn: funcion}  ->  /api/nombre
_RE_GO_TABLA = re.compile(r"""^\s*"([A-Za-z_]\w*)"\s*:\s*\{(.*)$""")
_RE_GO_TABLA_METODO = re.compile(r"""["'](GET|POST|PUT|PATCH|DELETE)["']""")
_RE_GO_TABLA_FN = re.compile(r"""\bFn:\s*([\w.]+)|,\s*([A-Za-z_][\w.]*)\s*\}""")
# Front que llama por nombre: api("nombre") / api<T>("nombre")  ->  /api/nombre
_RE_LLAMADA_NOMBRE = re.compile(r"""\bapi\w*\s*(?:<[^>()]*>)?\s*\(\s*['"]([\w-]+)['"]""")

_RE_CREATE_TABLE = re.compile(
    r"""CREATE\s+(?:TEMP(?:ORARY)?\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?["`\[]?([a-zA-Z0-9_.]+)["`\]]?""",
    re.IGNORECASE,
)


def _escanear_archivos_relevantes(raiz: Path) -> list[tuple[str, Path, float]]:
    """Recorre el proyecto y devuelve (ruta_relativa, ruta_absoluta, mtime) ordenados."""
    encontrados: list[tuple[str, Path, float]] = []
    pendientes = [raiz]
    while pendientes and len(encontrados) < MAX_ARCHIVOS:
        actual = pendientes.pop()
        try:
            entradas = sorted(actual.iterdir())
        except OSError:
            continue
        for entrada in entradas:
            if entrada.name in CARPETAS_IGNORADAS:
                continue
            if entrada.is_dir():
                pendientes.append(entrada)
            elif entrada.suffix.lower() in EXTENSIONES_RELEVANTES:
                try:
                    mtime = entrada.stat().st_mtime
                except OSError:
                    mtime = 0.0
                rel = entrada.relative_to(raiz).as_posix()
                encontrados.append((rel, entrada, mtime))
    encontrados.sort(key=lambda item: item[0])
    return encontrados


def _calcular_hash_proyecto(archivos: list[tuple[str, Path, float]]) -> str:
    """Calcula un hash ligero basado en rutas relativas y fechas de modificacion."""
    hasher = hashlib.sha256()
    for rel, _, mtime in archivos:
        hasher.update(f"{rel}:{mtime:.6f}\n".encode("utf-8"))
    return hasher.hexdigest()


def _normalizar_ruta_api(ruta: str) -> str:
    """Normaliza una ruta /api/... para cruzar Front y Back."""
    limpia = ruta.split("?", 1)[0].strip()
    limpia = re.sub(r"(?<!/)\$\{[^}]+\}$", "", limpia)
    limpia = re.sub(r"\$\{[^}]+\}", "{param}", limpia)
    limpia = re.sub(r"/\$\{[^}]*$", "/{param}", limpia)
    limpia = re.sub(r"\{[^}]+\}", "{param}", limpia)
    if len(limpia) > 1 and limpia.endswith("/"):
        limpia = limpia.rstrip("/")
    return limpia


def _analizar_front(rel: str, texto: str) -> dict[str, Any]:
    """Extrae imports locales y llamadas /api/... de un archivo frontend."""
    imports = sorted(set(_RE_IMPORT_JS.findall(texto)))
    llamadas_raw = _RE_LLAMADA_API.findall(texto)
    llamadas = {
        _normalizar_ruta_api(ruta)
        for ruta in llamadas_raw
        if ruta.startswith("/api/") and "..." not in ruta
    }
    llamadas |= {"/api/" + nombre for nombre in _RE_LLAMADA_NOMBRE.findall(texto)}
    llamadas = sorted(llamadas)
    return {
        "archivo": rel,
        "imports": imports,
        "llamadas_api": llamadas,
    }


def _buscar_funcion_python(lineas: list[str], indice_inicio: int) -> str:
    """Busca la definicion def/async def inmediatamente posterior a un decorador."""
    limite = min(len(lineas), indice_inicio + 8)
    for idx in range(indice_inicio + 1, limite):
        coincidencia = _RE_DEF_PYTHON.match(lineas[idx])
        if coincidencia:
            return coincidencia.group(1)
    return "anonima"


def _analizar_python_back(rel: str, lineas: list[str]) -> list[dict[str, Any]]:
    """Detecta rutas FastAPI, del enrutador propio (@x.ruta("GET", "/api/...")) y Flask en un archivo Python."""
    endpoints: list[dict[str, Any]] = []
    for idx, linea in enumerate(lineas):
        m_fastapi = _RE_FASTAPI_RUTA.match(linea) or _RE_ENRUTADOR_RUTA.match(linea)
        if m_fastapi:
            endpoints.append({
                "archivo": rel,
                "linea": idx + 1,
                "metodo": m_fastapi.group(1).upper(),
                "ruta": m_fastapi.group(2),
                "funcion": _buscar_funcion_python(lineas, idx),
            })
            continue
        m_flask = _RE_FLASK_RUTA.match(linea)
        if m_flask:
            metodos_raw = m_flask.group(2) or '"GET"'
            metodos = [m.strip().strip("'\"").upper() for m in metodos_raw.split(",") if m.strip()]
            funcion = _buscar_funcion_python(lineas, idx)
            for metodo in metodos or ["GET"]:
                endpoints.append({
                    "archivo": rel,
                    "linea": idx + 1,
                    "metodo": metodo,
                    "ruta": m_flask.group(1),
                    "funcion": funcion,
                })
    return endpoints


def _analizar_go_back(rel: str, lineas: list[str]) -> list[dict[str, Any]]:
    """Detecta handlers HTTP en archivos Go (net/http, chi, gorilla/mux)."""
    endpoints: list[dict[str, Any]] = []
    for idx, linea in enumerate(lineas):
        m_tabla = _RE_GO_TABLA.match(linea)
        metodo_tabla = m_tabla and _RE_GO_TABLA_METODO.search(m_tabla.group(2).split("//")[0])
        if metodo_tabla:
            fn = _RE_GO_TABLA_FN.search(m_tabla.group(2))
            nombre_fn = (fn.group(1) or fn.group(2)) if fn else None
            endpoints.append({
                "archivo": rel,
                "linea": idx + 1,
                "metodo": metodo_tabla.group(1),
                "ruta": "/api/" + m_tabla.group(1),
                "funcion": nombre_fn if nombre_fn not in (None, "true", "false", "nil", "func") else "anonima",
            })
            continue
        m_handle = _RE_GO_HANDLEFUNC.search(linea)
        if m_handle:
            endpoints.append({
                "archivo": rel,
                "linea": idx + 1,
                "metodo": "ANY",
                "ruta": m_handle.group(1),
                "funcion": m_handle.group(2) or "anonima",
            })
            continue
        m_router = _RE_GO_ROUTER.search(linea)
        if m_router:
            endpoints.append({
                "archivo": rel,
                "linea": idx + 1,
                "metodo": m_router.group(1).upper(),
                "ruta": m_router.group(2),
                "funcion": m_router.group(3) or "anonima",
            })
    return endpoints


def _analizar_js_back(rel: str, lineas: list[str]) -> list[dict[str, Any]]:
    """Detecta rutas Express/Fastify o comparaciones Node http (url === '/api/...') en JS/TS."""
    endpoints: list[dict[str, Any]] = []
    re_express = re.compile(
        r"""\b(?:app|router|server)\.(get|post|put|patch|delete|all)\(\s*["'](/api/[^"']+)["']""",
        re.IGNORECASE,
    )
    re_node_url = re.compile(
        r"""\b(?:urlPath|reqPath|pathname|path|ruta|req\.url|url)\s*===\s*["'](/api/[^"']+)["']"""
    )
    vistos: set[tuple[str, str]] = set()
    for idx, linea in enumerate(lineas):
        m_exp = re_express.search(linea)
        if m_exp:
            metodo = m_exp.group(1).upper()
            ruta = m_exp.group(2)
            if (metodo, ruta) not in vistos:
                vistos.add((metodo, ruta))
                endpoints.append({
                    "archivo": rel,
                    "linea": idx + 1,
                    "metodo": metodo,
                    "ruta": ruta,
                    "funcion": "handler_js",
                })
            continue
        m_node = re_node_url.search(linea)
        if m_node:
            ruta = m_node.group(1)
            if ("ANY", ruta) not in vistos:
                vistos.add(("ANY", ruta))
                endpoints.append({
                    "archivo": rel,
                    "linea": idx + 1,
                    "metodo": "ANY",
                    "ruta": ruta,
                    "funcion": "handler_node",
                })
    return endpoints


def _analizar_sql(rel: str, lineas: list[str]) -> list[dict[str, Any]]:
    """Detecta tablas CREATE TABLE en archivos .sql."""
    tablas: list[dict[str, Any]] = []
    for idx, linea in enumerate(lineas):
        for coincidencia in _RE_CREATE_TABLE.finditer(linea):
            tablas.append({
                "archivo": rel,
                "linea": idx + 1,
                "tabla": coincidencia.group(1),
            })
    return tablas


def _construir_conexiones(
    front: list[dict[str, Any]],
    endpoints_back: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Cruza llamadas /api/... del frontend con endpoints del backend."""
    por_ruta_back: dict[str, list[dict[str, Any]]] = {}
    ruta_canonica_display: dict[str, str] = {}
    for ep in endpoints_back:
        norm = _normalizar_ruta_api(ep["ruta"])
        por_ruta_back.setdefault(norm, []).append(ep)
        ruta_canonica_display.setdefault(norm, ep["ruta"])

    por_ruta_front: dict[str, list[str]] = {}
    for item in front:
        for llamada in item["llamadas_api"]:
            norm = _normalizar_ruta_api(llamada)
            archivos = por_ruta_front.setdefault(norm, [])
            if item["archivo"] not in archivos:
                archivos.append(item["archivo"])
            ruta_canonica_display.setdefault(norm, llamada)

    todas_rutas = sorted(set(por_ruta_back) | set(por_ruta_front))
    conexiones: list[dict[str, Any]] = []
    for norm in todas_rutas:
        eps = por_ruta_back.get(norm, [])
        archivos_f = sorted(por_ruta_front.get(norm, []))
        if eps and archivos_f:
            estado = "conectada"
        elif eps:
            estado = "sin_consumidor"
        else:
            estado = "sin_handler"
        conexiones.append({
            "ruta": ruta_canonica_display.get(norm, norm),
            "estado": estado,
            "metodos_back": sorted({ep["metodo"] for ep in eps}),
            "archivos_front": archivos_f,
            "endpoints_back": [
                {
                    "archivo": ep["archivo"],
                    "linea": ep["linea"],
                    "metodo": ep["metodo"],
                    "funcion": ep["funcion"],
                }
                for ep in eps
            ],
        })
    return conexiones


def _construir_resumen(
    front: list[dict[str, Any]],
    endpoints_back: list[dict[str, Any]],
    conexiones: list[dict[str, Any]],
    esquemas_sql: list[dict[str, Any]],
) -> dict[str, int]:
    """Calcula los totales del mapa."""
    return {
        "total_front": len(front),
        "total_endpoints_back": len(endpoints_back),
        "total_conexiones": len(conexiones),
        "total_esquemas_sql": len(esquemas_sql),
        "conectadas": sum(1 for c in conexiones if c["estado"] == "conectada"),
        "sin_consumidor": sum(1 for c in conexiones if c["estado"] == "sin_consumidor"),
        "sin_handler": sum(1 for c in conexiones if c["estado"] == "sin_handler"),
    }


def _aplicar_filtro(mapa: dict[str, Any], filtro: str) -> dict[str, Any]:
    """Filtra listas del mapa por subcadena case-insensitive y recalcula el resumen."""
    termino = filtro.strip().lower()
    if not termino:
        return mapa
    def filtrar(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            item for item in items if termino in json.dumps(item, ensure_ascii=False).lower()
        ]
    front = filtrar(mapa["front"])
    endpoints_back = filtrar(mapa["endpoints_back"])
    conexiones = filtrar(mapa["conexiones"])
    esquemas_sql = filtrar(mapa["esquemas_sql"])
    return {
        **mapa,
        "filtro": filtro.strip(),
        "front": front,
        "endpoints_back": endpoints_back,
        "conexiones": conexiones,
        "esquemas_sql": esquemas_sql,
        "resumen": _construir_resumen(front, endpoints_back, conexiones, esquemas_sql),
    }


def _leer_cache_mapa(ruta_clave: str, hash_actual: str) -> dict[str, Any] | None:
    """Devuelve el mapa cacheado en SQLite si coincide el hash del proyecto."""
    try:
        with base_datos.obtener_conexion() as conn:
            fila = conn.execute(
                "SELECT hash_proyecto, mapa_json FROM mapas_proyectos WHERE ruta_app = ?",
                (ruta_clave,),
            ).fetchone()
    except sqlite3.OperationalError:
        return None
    if not fila or fila["hash_proyecto"] != hash_actual:
        return None
    try:
        datos = json.loads(fila["mapa_json"])
        return datos if isinstance(datos, dict) else None
    except ValueError:
        return None


def _guardar_cache_mapa(ruta_clave: str, hash_actual: str, mapa: dict[str, Any]) -> None:
    """Guarda o actualiza el mapa en la tabla mapas_proyectos."""
    payload = json.dumps(mapa, ensure_ascii=False)
    try:
        with base_datos.obtener_conexion() as conn:
            conn.execute(
                """
                INSERT INTO mapas_proyectos (ruta_app, hash_proyecto, mapa_json, actualizado_en)
                VALUES (?, ?, ?, datetime('now'))
                ON CONFLICT(ruta_app) DO UPDATE SET
                    hash_proyecto = excluded.hash_proyecto,
                    mapa_json = excluded.mapa_json,
                    actualizado_en = excluded.actualizado_en
                """,
                (ruta_clave, hash_actual, payload),
            )
    except sqlite3.OperationalError:
        base_datos.inicializar_bd()
        with base_datos.obtener_conexion() as conn:
            conn.execute(
                """
                INSERT INTO mapas_proyectos (ruta_app, hash_proyecto, mapa_json, actualizado_en)
                VALUES (?, ?, ?, datetime('now'))
                ON CONFLICT(ruta_app) DO UPDATE SET
                    hash_proyecto = excluded.hash_proyecto,
                    mapa_json = excluded.mapa_json,
                    actualizado_en = excluded.actualizado_en
                """,
                (ruta_clave, hash_actual, payload),
            )


def generar_mapa_proyecto(
    ruta_app: str | None = None,
    filtro: str = "",
    forzar: bool = False,
) -> dict[str, Any]:
    """Genera (o recupera de cache) la cartografia Front <-> API <-> Back <-> SQL de un proyecto."""
    raiz = Path(ruta_app).expanduser() if (ruta_app or "").strip() else rutas.RAIZ
    if not raiz.exists() or not raiz.is_dir():
        raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {raiz}")
    raiz = raiz.resolve()
    ruta_clave = str(raiz)

    archivos = _escanear_archivos_relevantes(raiz)
    hash_proyecto = _calcular_hash_proyecto(archivos)

    if not forzar:
        cacheado = _leer_cache_mapa(ruta_clave, hash_proyecto)
        if cacheado is not None:
            cacheado["cacheado"] = True
            return _aplicar_filtro(cacheado, filtro)

    front: list[dict[str, Any]] = []
    endpoints_back: list[dict[str, Any]] = []
    esquemas_sql: list[dict[str, Any]] = []

    for rel, ruta_abs, _ in archivos:
        ext = ruta_abs.suffix.lower()
        try:
            texto = ruta_abs.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if ext in EXTENSIONES_FRONT and not rel.lower().endswith(".d.ts"):
            front.append(_analizar_front(rel, texto))
            if ext in (".js", ".ts"):
                endpoints_back.extend(_analizar_js_back(rel, texto.splitlines()))
        elif ext == ".js":
            endpoints_back.extend(_analizar_js_back(rel, texto.splitlines()))
        elif ext == ".py":
            endpoints_back.extend(_analizar_python_back(rel, texto.splitlines()))
        elif ext == ".go":
            endpoints_back.extend(_analizar_go_back(rel, texto.splitlines()))
        elif ext == ".sql":
            esquemas_sql.extend(_analizar_sql(rel, texto.splitlines()))

    conexiones = _construir_conexiones(front, endpoints_back)
    mapa_base: dict[str, Any] = {
        "ok": True,
        "ruta_app": ruta_clave,
        "hash_proyecto": hash_proyecto,
        "cacheado": False,
        "filtro": "",
        "resumen": _construir_resumen(front, endpoints_back, conexiones, esquemas_sql),
        "front": front,
        "endpoints_back": endpoints_back,
        "conexiones": conexiones,
        "esquemas_sql": esquemas_sql,
    }
    _guardar_cache_mapa(ruta_clave, hash_proyecto, mapa_base)
    return _aplicar_filtro(mapa_base, filtro)
