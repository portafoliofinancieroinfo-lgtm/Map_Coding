"""Cartografia estructural Front <-> API <-> Back <-> SQL de proyectos."""

import ast
from collections import deque
import hashlib
import json
import posixpath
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
    r"""^\s*@?\w+\.ruta\(\s*['"](get|post|put|patch|delete)['"]\s*,\s*['"]([^'"]+)['"][^)]*\)(?:\s*\(\s*([a-zA-Z_][a-zA-Z0-9_.]*)\s*\))?""",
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
# Despacho Go por nombre: if nombre == "ruta" && r.Method == http.MethodPost
_RE_GO_NOMBRE_IF = re.compile(r"""\bnombre\s*==\s*['"]([A-Za-z_]\w*)['"]""")
_RE_GO_TRIM_API = re.compile(r"""TrimPrefix\([^,]+,\s*['"]((?:/[a-zA-Z0-9_-]+)?/api/)['"]\)""")
_RE_GO_CASE = re.compile(r"""^\s*case\s+['"]([a-zA-Z0-9_/-]+)['"]\s*:""")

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
        _normalizar_ruta_api(ruta.rstrip(")."))
        for ruta in llamadas_raw
        if ruta.startswith("/api/") and "..." not in ruta and not ruta.endswith((")", "."))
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
        m_fastapi = _RE_FASTAPI_RUTA.match(linea)
        if m_fastapi:
            endpoints.append({
                "archivo": rel,
                "linea": idx + 1,
                "metodo": m_fastapi.group(1).upper(),
                "ruta": m_fastapi.group(2),
                "funcion": _buscar_funcion_python(lineas, idx),
            })
            continue
        m_enrutador = _RE_ENRUTADOR_RUTA.match(linea)
        if m_enrutador:
            endpoints.append({
                "archivo": rel,
                "linea": idx + 1,
                "metodo": m_enrutador.group(1).upper(),
                "ruta": m_enrutador.group(2),
                "funcion": m_enrutador.group(3) or _buscar_funcion_python(lineas, idx),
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
    usa_switch_api = any(_RE_GO_TRIM_API.search(linea) for linea in lineas)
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
            ruta_h = m_handle.group(1)
            if "/api/" in ruta_h and not ruta_h.startswith("/api/"):
                ruta_h = ruta_h[ruta_h.index("/api/"):]
            endpoints.append({
                "archivo": rel,
                "linea": idx + 1,
                "metodo": "ANY",
                "ruta": ruta_h,
                "funcion": m_handle.group(2) or "anonima",
            })
            continue
        m_nombre_if = _RE_GO_NOMBRE_IF.search(linea)
        if m_nombre_if:
            m_met = _RE_GO_TABLA_METODO.search(linea.upper())
            endpoints.append({
                "archivo": rel,
                "linea": idx + 1,
                "metodo": m_met.group(1) if m_met else "ANY",
                "ruta": "/api/" + m_nombre_if.group(1),
                "funcion": m_nombre_if.group(1),
            })
            continue
        if usa_switch_api:
            m_case = _RE_GO_CASE.match(linea)
            if m_case:
                endpoints.append({
                    "archivo": rel,
                    "linea": idx + 1,
                    "metodo": "ANY",
                    "ruta": "/api/" + m_case.group(1),
                    "funcion": m_case.group(1),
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


def _es_archivo_prueba(rel: str) -> bool:
    """Detecta archivos de prueba para no contar endpoints o fixtures sinteticos como produccion."""
    norm = rel.replace("\\", "/").lower()
    partes = norm.split("/")
    if any(p in {"tests", "test", "__tests__"} for p in partes[:-1]):
        return True
    nombre = partes[-1]
    return nombre.startswith("test_") or nombre.endswith(("_test.py", ".test.ts", ".test.tsx", ".spec.ts", ".spec.tsx"))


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
        if _es_archivo_prueba(rel):
            continue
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


def _resolver_import_python(raiz: Path, rel_actual: str, modulo: str, nivel: int) -> str | None:
    """Resuelve un import Python a una ruta relativa existente dentro del proyecto."""
    partes_actual = Path(rel_actual).with_suffix("").parts
    if nivel > 0:
        base_partes = list(partes_actual[: max(0, len(partes_actual) - nivel)])
        if modulo:
            base_partes.extend(modulo.split("."))
        candidatos = [base_partes]
    else:
        partes_mod = [p for p in modulo.split(".") if p]
        if not partes_mod:
            return None
        candidatos = [partes_mod]

    for partes in candidatos:
        ruta_py = raiz.joinpath(*partes).with_suffix(".py")
        if ruta_py.is_file():
            return ruta_py.relative_to(raiz).as_posix()
        ruta_init = raiz.joinpath(*partes, "__init__.py")
        if ruta_init.is_file():
            return ruta_init.relative_to(raiz).as_posix()
    return None


def _extraer_imports_python_locales(raiz: Path, rel: str, texto: str) -> list[str]:
    """Extrae rutas relativas de modulos Python locales importados por un archivo."""
    try:
        arbol = ast.parse(texto, filename=rel)
    except SyntaxError:
        return []
    destinos: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                resuelto = _resolver_import_python(raiz, rel, alias.name, 0)
                if resuelto and resuelto != rel:
                    destinos.add(resuelto)
        elif isinstance(nodo, ast.ImportFrom):
            mod = nodo.module or ""
            resuelto = _resolver_import_python(raiz, rel, mod, nodo.level)
            if resuelto and resuelto != rel:
                destinos.add(resuelto)
            for alias in nodo.names:
                sub = f"{mod}.{alias.name}" if mod else alias.name
                resuelto_sub = _resolver_import_python(raiz, rel, sub, nodo.level)
                if resuelto_sub and resuelto_sub != rel:
                    destinos.add(resuelto_sub)
    return sorted(destinos)


def _resolver_import_front(raiz: Path, rel_actual: str, spec: str) -> str | None:
    """Resuelve un import JS/TS relativo a una ruta existente en el proyecto."""
    if not spec.startswith("."):
        return None
    base_dir = posixpath.dirname(rel_actual)
    objetivo = posixpath.normpath(posixpath.join(base_dir, spec))
    for ext in ("", ".ts", ".tsx", ".js", ".jsx", "/index.ts", "/index.tsx", "/index.js", "/index.jsx"):
        cand = objetivo + ext
        if (raiz / cand).is_file():
            return cand
    return None


def _calcular_impacto_desde_objetivo(
    archivo_objetivo: str,
    nodos: list[dict[str, Any]],
    aristas: list[dict[str, Any]],
) -> tuple[str, list[str], list[str], list[str]]:
    """Calcula archivos, rutas API y nodos impactados si cambia archivo_objetivo."""
    objetivo_norm = archivo_objetivo.strip().replace("\\", "/").lstrip("./")
    if not objetivo_norm:
        return "", [], [], []

    nodos_por_id = {n["id"]: n for n in nodos}
    semillas = [
        n["id"]
        for n in nodos
        if n.get("archivo") == objetivo_norm
        or (n.get("archivo") and n["archivo"].endswith(f"/{objetivo_norm}"))
    ]
    if not semillas:
        return objetivo_norm, [], [], []

    # Propagacion inversa (quien depende de mi) + rutas API servidas por el archivo
    padres: dict[str, list[str]] = {}
    hijos_api: dict[str, list[str]] = {}
    for arista in aristas:
        padres.setdefault(arista["destino"], []).append(arista["origen"])
        if nodos_por_id.get(arista["destino"], {}).get("tipo") == "api":
            hijos_api.setdefault(arista["origen"], []).append(arista["destino"])
        if nodos_por_id.get(arista["origen"], {}).get("tipo") == "api":
            padres.setdefault(arista["origen"], []).append(arista["destino"])

    visitados: set[str] = set(semillas)
    cola: deque[str] = deque(semillas)
    while cola:
        actual = cola.popleft()
        for vecino in padres.get(actual, []) + hijos_api.get(actual, []):
            if vecino not in visitados:
                visitados.add(vecino)
                cola.append(vecino)

    archivos_semilla = {nodos_por_id[s].get("archivo") for s in semillas if nodos_por_id[s].get("archivo")}
    impactados = sorted({
        nodos_por_id[nid]["archivo"]
        for nid in visitados
        if nid in nodos_por_id
        and nodos_por_id[nid].get("archivo")
        and nodos_por_id[nid]["archivo"] not in archivos_semilla
    })
    rutas_impactadas = sorted({
        nodos_por_id[nid]["etiqueta"]
        for nid in visitados
        if nid in nodos_por_id and nodos_por_id[nid].get("tipo") == "api"
    })
    nodos_impactados = sorted(visitados - set(semillas))
    objetivo_resuelto = next(iter(archivos_semilla), objetivo_norm)
    return objetivo_resuelto, impactados, rutas_impactadas, nodos_impactados


def construir_grafo_impacto(
    ruta_proyecto: str | None = None,
    archivo_objetivo: str = "",
) -> dict[str, Any]:
    """Construye grafo de dependencias (front, api, modulo, sql) y calcula impacto de un archivo."""
    raiz = Path(ruta_proyecto).expanduser() if (ruta_proyecto or "").strip() else rutas.RAIZ
    if not raiz.exists() or not raiz.is_dir():
        raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {raiz}")
    raiz = raiz.resolve()

    mapa = generar_mapa_proyecto(ruta_app=str(raiz), forzar=True)
    archivos = _escanear_archivos_relevantes(raiz)

    nodos_map: dict[str, dict[str, Any]] = {}
    aristas_set: set[tuple[str, str, str]] = set()

    def agregar_nodo(nid: str, tipo: str, etiqueta: str, archivo: str = "") -> None:
        if nid not in nodos_map:
            nodo: dict[str, Any] = {"id": nid, "tipo": tipo, "etiqueta": etiqueta}
            if archivo:
                nodo["archivo"] = archivo
            nodos_map[nid] = nodo

    def agregar_arista(origen: str, destino: str, tipo: str) -> None:
        if origen != destino:
            aristas_set.add((origen, destino, tipo))

    # 1. Nodos Front y llamadas API
    for item in mapa.get("front") or []:
        rel = item["archivo"]
        nid_front = f"front:{rel}"
        agregar_nodo(nid_front, "front", rel, rel)
        for llamada in item.get("llamadas_api") or []:
            ruta_norm = _normalizar_ruta_api(llamada)
            nid_api = f"api:{ruta_norm}"
            agregar_nodo(nid_api, "api", ruta_norm)
            agregar_arista(nid_front, nid_api, "llama")
        for imp in item.get("imports") or []:
            destino_rel = _resolver_import_front(raiz, rel, imp)
            if destino_rel:
                nid_dest = f"front:{destino_rel}"
                agregar_nodo(nid_dest, "front", destino_rel, destino_rel)
                agregar_arista(nid_front, nid_dest, "importa")

    # 2. Nodos API -> Modulo backend
    for ep in mapa.get("endpoints_back") or []:
        ruta_norm = _normalizar_ruta_api(ep["ruta"])
        nid_api = f"api:{ruta_norm}"
        agregar_nodo(nid_api, "api", ruta_norm)
        rel_back = ep["archivo"]
        nid_mod = f"modulo:{rel_back}"
        agregar_nodo(nid_mod, "modulo", rel_back, rel_back)
        agregar_arista(nid_api, nid_mod, "llama")

    # 3. Nodos SQL
    tablas_sql: dict[str, str] = {}
    for sq in mapa.get("esquemas_sql") or []:
        tabla = str(sq["tabla"]).strip()
        rel_sql = sq["archivo"]
        tablas_sql[tabla.lower()] = tabla
        nid_sql = f"sql:{tabla}"
        agregar_nodo(nid_sql, "sql", tabla, rel_sql)

    # 4. Imports Python y consultas SQL en modulos
    re_sql_ref = (
        re.compile(
            r"\b(?:FROM|INTO|UPDATE|JOIN|TABLE)\s+([a-zA-Z_][a-zA-Z0-9_]*)\b",
            re.IGNORECASE,
        )
        if tablas_sql
        else None
    )
    for rel, ruta_abs, _ in archivos:
        if _es_archivo_prueba(rel):
            continue
        ext = ruta_abs.suffix.lower()
        if ext not in {".py", ".go", ".js", ".ts"}:
            continue
        try:
            texto = ruta_abs.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        nid_mod = f"modulo:{rel}"
        if ext == ".py":
            agregar_nodo(nid_mod, "modulo", rel, rel)
            for dest in _extraer_imports_python_locales(raiz, rel, texto):
                nid_dest = f"modulo:{dest}"
                agregar_nodo(nid_dest, "modulo", dest, dest)
                agregar_arista(nid_mod, nid_dest, "importa")

        if re_sql_ref is not None and (nid_mod in nodos_map or ext in {".py", ".go"}):
            for match in re_sql_ref.finditer(texto):
                tabla_hit = tablas_sql.get(match.group(1).lower())
                if tabla_hit:
                    agregar_nodo(nid_mod, "modulo", rel, rel)
                    agregar_arista(nid_mod, f"sql:{tabla_hit}", "consulta")

    nodos = sorted(nodos_map.values(), key=lambda n: n["id"])
    aristas = [
        {"origen": o, "destino": d, "tipo": t}
        for o, d, t in sorted(aristas_set)
    ]

    objetivo_resuelto, impactados, rutas_impactadas, nodos_impactados = _calcular_impacto_desde_objetivo(
        archivo_objetivo=archivo_objetivo,
        nodos=nodos,
        aristas=aristas,
    )

    por_tipo_nodo: dict[str, int] = {}
    for n in nodos:
        por_tipo_nodo[n["tipo"]] = por_tipo_nodo.get(n["tipo"], 0) + 1
    por_tipo_arista: dict[str, int] = {}
    for a in aristas:
        por_tipo_arista[a["tipo"]] = por_tipo_arista.get(a["tipo"], 0) + 1

    return {
        "ok": True,
        "ruta_app": str(raiz),
        "archivo_objetivo": objetivo_resuelto,
        "resumen": {
            "total_nodos": len(nodos),
            "total_aristas": len(aristas),
            "por_tipo_nodo": por_tipo_nodo,
            "por_tipo_arista": por_tipo_arista,
            "total_impactados": len(impactados),
        },
        "nodos": nodos,
        "aristas": aristas,
        "impactados": impactados,
        "rutas_impactadas": rutas_impactadas,
        "nodos_impactados": nodos_impactados,
    }
