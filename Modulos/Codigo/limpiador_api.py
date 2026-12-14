"""Limpiador de API: diagnostico de APIs internas, SDKs instalados, variables y URLs externas."""

from __future__ import annotations

import ast
import json
import re
import tomllib
from pathlib import Path
from typing import Any

from Backend import rutas
from Modulos.Codigo import cartografia

EXTENSIONES_CODIGO = {
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".mjs",
    ".cjs",
    ".vue",
    ".svelte",
    ".go",
}

SDKS_API_CONOCIDOS: dict[str, dict[str, Any]] = {
    # Python HTTP y SDKs
    "requests": {"ecosistema": "python", "categoria": "cliente_http", "imports": ("requests",)},
    "httpx": {"ecosistema": "python", "categoria": "cliente_http", "imports": ("httpx",)},
    "aiohttp": {"ecosistema": "python", "categoria": "cliente_http", "imports": ("aiohttp",)},
    "urllib3": {"ecosistema": "python", "categoria": "cliente_http", "imports": ("urllib3",)},
    "openai": {"ecosistema": "python", "categoria": "ia", "imports": ("openai",)},
    "anthropic": {"ecosistema": "python", "categoria": "ia", "imports": ("anthropic",)},
    "google-genai": {"ecosistema": "python", "categoria": "ia", "imports": ("google.genai", "genai")},
    "google-generativeai": {
        "ecosistema": "python",
        "categoria": "ia",
        "imports": ("google.generativeai",),
    },
    "groq": {"ecosistema": "python", "categoria": "ia", "imports": ("groq",)},
    "cohere": {"ecosistema": "python", "categoria": "ia", "imports": ("cohere",)},
    "stripe": {"ecosistema": "python", "categoria": "pagos", "imports": ("stripe",)},
    "supabase": {"ecosistema": "python", "categoria": "baas", "imports": ("supabase",)},
    "firebase-admin": {"ecosistema": "python", "categoria": "baas", "imports": ("firebase_admin",)},
    "boto3": {"ecosistema": "python", "categoria": "cloud", "imports": ("boto3",)},
    "twilio": {"ecosistema": "python", "categoria": "mensajeria", "imports": ("twilio",)},
    "sendgrid": {"ecosistema": "python", "categoria": "mensajeria", "imports": ("sendgrid",)},
    "resend": {"ecosistema": "python", "categoria": "mensajeria", "imports": ("resend",)},
    "slack-sdk": {"ecosistema": "python", "categoria": "mensajeria", "imports": ("slack_sdk",)},
    "pygithub": {"ecosistema": "python", "categoria": "otros", "imports": ("github",)},
    "pinecone": {"ecosistema": "python", "categoria": "ia", "imports": ("pinecone",)},
    # Node / JS / TS HTTP y SDKs
    "axios": {"ecosistema": "node", "categoria": "cliente_http", "imports": ("axios",)},
    "got": {"ecosistema": "node", "categoria": "cliente_http", "imports": ("got",)},
    "ky": {"ecosistema": "node", "categoria": "cliente_http", "imports": ("ky",)},
    "node-fetch": {"ecosistema": "node", "categoria": "cliente_http", "imports": ("node-fetch",)},
    "undici": {"ecosistema": "node", "categoria": "cliente_http", "imports": ("undici",)},
    "@anthropic-ai/sdk": {
        "ecosistema": "node",
        "categoria": "ia",
        "imports": ("@anthropic-ai/sdk",),
    },
    "@google/genai": {"ecosistema": "node", "categoria": "ia", "imports": ("@google/genai",)},
    "@google/generative-ai": {
        "ecosistema": "node",
        "categoria": "ia",
        "imports": ("@google/generative-ai",),
    },
    "@supabase/supabase-js": {
        "ecosistema": "node",
        "categoria": "baas",
        "imports": ("@supabase/supabase-js",),
    },
    "firebase": {"ecosistema": "node", "categoria": "baas", "imports": ("firebase",)},
    "@sendgrid/mail": {
        "ecosistema": "node",
        "categoria": "mensajeria",
        "imports": ("@sendgrid/mail",),
    },
    "@slack/web-api": {
        "ecosistema": "node",
        "categoria": "mensajeria",
        "imports": ("@slack/web-api",),
    },
    "@octokit/rest": {"ecosistema": "node", "categoria": "otros", "imports": ("@octokit/rest",)},
    "@aws-sdk/client-s3": {
        "ecosistema": "node",
        "categoria": "cloud",
        "imports": ("@aws-sdk/client-s3",),
    },
}

DOMINIOS_IGNORADOS_EXTERNOS = {
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    "example.com",
    "example.org",
    "w3.org",
    "www.w3.org",
    "schema.org",
    "json-schema.org",
    "mozilla.org",
    "developer.mozilla.org",
    "fonts.googleapis.com",
    "fonts.gstatic.com",
}

SUFIJOS_VARIABLES_API = (
    "_API_KEY",
    "_TOKEN",
    "_URL",
    "_ENDPOINT",
    "_WEBHOOK",
    "_ACCESS_KEY",
)

_RE_RUTA_LEGACY_SEG = re.compile(
    r"(?:^|/)(?:ping|test|debug|legacy|old|tmp)(?:/|$)",
    re.IGNORECASE,
)
_RE_IMPORT_JS_PAQUETE = re.compile(
    r"""(?:import\s+(?:[^'"]*?\s+from\s+)?|require\s*\(\s*|import\s*\(\s*)['"]([^.'"/][^'"]*)['"]"""
)
_RE_URL_EXTERNA = re.compile(r"""https?://([a-zA-Z0-9.-]+(?::\d+)?)(/[^\s'"`<>)\]}]+)?""")
_RE_ENV_CLAVE = re.compile(r"^\s*(?:export\s+)?([A-Z][A-Z0-9_]{2,})\s*=")
_RE_REQ_PAQUETE = re.compile(r"^\s*([A-Za-z0-9_.-]+)")


def _normalizar_nombre_paquete(nombre: str) -> str:
    return nombre.strip().lower().replace("_", "-")


def _escanear_archivos_proyecto(raiz: Path) -> tuple[list[tuple[str, Path]], list[tuple[str, Path]], list[tuple[str, Path]]]:
    """Recorre el proyecto y separa archivos de codigo, manifiestos y plantillas .env."""
    codigo: list[tuple[str, Path]] = []
    manifiestos: list[tuple[str, Path]] = []
    plantillas_env: list[tuple[str, Path]] = []

    pendientes = [raiz]
    vistos = 0
    while pendientes and vistos < cartografia.MAX_ARCHIVOS:
        actual = pendientes.pop()
        try:
            entradas = sorted(actual.iterdir())
        except OSError:
            continue
        for entrada in entradas:
            nombre = entrada.name
            if nombre in cartografia.CARPETAS_IGNORADAS:
                continue
            if entrada.is_dir():
                pendientes.append(entrada)
                continue
            vistos += 1
            rel = entrada.relative_to(raiz).as_posix()
            nombre_lower = nombre.lower()
            if nombre_lower == "package.json" or nombre_lower == "pyproject.toml" or (
                nombre_lower.startswith("requirements") and nombre_lower.endswith(".txt")
            ):
                manifiestos.append((rel, entrada))
            if nombre_lower in {".env.example", ".env.sample", ".env.template"}:
                plantillas_env.append((rel, entrada))
            if entrada.suffix.lower() in EXTENSIONES_CODIGO and not cartografia._es_archivo_prueba(rel):
                codigo.append((rel, entrada))

    codigo.sort(key=lambda item: item[0])
    manifiestos.sort(key=lambda item: item[0])
    plantillas_env.sort(key=lambda item: item[0])
    return codigo, manifiestos, plantillas_env


def _leer_textos_codigo(archivos_codigo: list[tuple[str, Path]]) -> dict[str, str]:
    textos: dict[str, str] = {}
    for rel, ruta_abs in archivos_codigo:
        try:
            textos[rel] = ruta_abs.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
    return textos


def _detectar_rutas_duplicadas(endpoints_back: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Detecta mismo metodo HTTP + ruta normalizada definidos mas de una vez."""
    grupos: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for ep in endpoints_back:
        metodo = str(ep.get("metodo") or "ANY").upper()
        ruta_norm = cartografia._normalizar_ruta_api(str(ep.get("ruta") or ""))
        if not ruta_norm:
            continue
        grupos.setdefault((metodo, ruta_norm), []).append(ep)

    duplicadas: list[dict[str, Any]] = []
    for (metodo, ruta_norm), ocurrencias in sorted(grupos.items()):
        if len(ocurrencias) < 2:
            continue
        duplicadas.append(
            {
                "metodo": metodo,
                "ruta_normalizada": ruta_norm,
                "cantidad": len(ocurrencias),
                "ocurrencias": [
                    {
                        "archivo": ep["archivo"],
                        "linea": ep["linea"],
                        "ruta": ep["ruta"],
                        "funcion": ep["funcion"],
                        "ubicacion": f"{ep['archivo']}:{ep['linea']}",
                    }
                    for ep in ocurrencias
                ],
                "motivo": f"La ruta {metodo} {ruta_norm} esta definida {len(ocurrencias)} veces en el backend.",
            }
        )
    return duplicadas


def _buscar_referencias_internas(
    ruta_norm: str,
    endpoints: list[dict[str, Any]],
    textos_codigo: dict[str, str],
) -> list[str]:
    """Verifica si un endpoint sin consumidor Front tiene uso en CLI, MCP u otros modulos."""
    archivos_def = {ep["archivo"] for ep in endpoints}
    funciones = {
        str(ep.get("funcion") or "").strip()
        for ep in endpoints
        if str(ep.get("funcion") or "").strip() not in {"", "anonima", "handler_js", "handler_node"}
    }
    referencias: list[str] = []
    for rel, texto in textos_codigo.items():
        if rel in archivos_def:
            continue
        ext = Path(rel).suffix.lower()
        if ext in cartografia.EXTENSIONES_FRONT:
            continue
        if ruta_norm in texto:
            referencias.append(rel)
            continue
        for fn in funciones:
            if re.search(rf"\b{re.escape(fn)}\b", texto):
                referencias.append(rel)
                break
    return sorted(set(referencias))[:5]


def _detectar_endpoints_huerfanos(
    conexiones: list[dict[str, Any]],
    textos_codigo: dict[str, str],
) -> list[dict[str, Any]]:
    """Detecta endpoints del backend sin consumidor Front, distinguiendo cobertura CLI/interna."""
    huerfanos: list[dict[str, Any]] = []
    for con in conexiones:
        if con.get("estado") != "sin_consumidor":
            continue
        ruta = str(con.get("ruta") or "")
        ruta_norm = cartografia._normalizar_ruta_api(ruta)
        eps = list(con.get("endpoints_back") or [])
        refs = _buscar_referencias_internas(ruta_norm, eps, textos_codigo)
        tiene_cobertura = bool(refs)
        tipo = "cli_o_interno" if tiene_cobertura else "posible_muerto"
        huerfanos.append(
            {
                "ruta": ruta,
                "metodos": list(con.get("metodos_back") or []),
                "cobertura_interna": tiene_cobertura,
                "tipo_huerfano": tipo,
                "referencias_internas": refs,
                "endpoints": [
                    {
                        "archivo": ep["archivo"],
                        "linea": ep["linea"],
                        "metodo": ep["metodo"],
                        "funcion": ep["funcion"],
                        "ubicacion": f"{ep['archivo']}:{ep['linea']}",
                    }
                    for ep in eps
                ],
                "motivo": (
                    f"Sin consumidor Front, pero referenciado internamente en {', '.join(refs[:2])}."
                    if tiene_cobertura
                    else "Endpoint sin llamadas detectadas en Front ni referencias en CLI/modulos internos."
                ),
            }
        )
    return huerfanos


def _ubicar_llamadas_front(ruta: str, archivos_front: list[str], textos_codigo: dict[str, str]) -> list[str]:
    """Busca archivo:linea aproximada donde el Front invoca una ruta /api/... rota."""
    prefijo = ruta.split("{param}", 1)[0].rstrip("/") or ruta
    ubicaciones: list[str] = []
    for rel in archivos_front:
        texto = textos_codigo.get(rel, "")
        encontrado = False
        for idx, linea in enumerate(texto.splitlines(), start=1):
            if ruta in linea or (prefijo and prefijo in linea):
                ubicaciones.append(f"{rel}:{idx}")
                encontrado = True
                break
        if not encontrado:
            ubicaciones.append(f"{rel}:1")
    return ubicaciones


def _detectar_llamadas_rotas(
    conexiones: list[dict[str, Any]],
    textos_codigo: dict[str, str],
) -> list[dict[str, Any]]:
    """Detecta llamadas Front /api/... sin handler backend correspondiente."""
    rotas: list[dict[str, Any]] = []
    for con in conexiones:
        if con.get("estado") != "sin_handler":
            continue
        ruta = str(con.get("ruta") or "")
        archivos_f = list(con.get("archivos_front") or [])
        ubicaciones = _ubicar_llamadas_front(ruta, archivos_f, textos_codigo)
        rotas.append(
            {
                "ruta": ruta,
                "archivos_front": archivos_f,
                "ubicaciones": ubicaciones,
                "motivo": f"El frontend invoca {ruta} pero no existe un handler backend registrado.",
            }
        )
    return rotas


def _detectar_rutas_legacy(endpoints_back: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Detecta rutas residuales o de depuracion candidatas a podar."""
    legacy: list[dict[str, Any]] = []
    for ep in endpoints_back:
        ruta = str(ep.get("ruta") or "")
        ruta_norm = cartografia._normalizar_ruta_api(ruta).lower()
        motivo = ""
        if ruta_norm == "/api/mcp" or ruta_norm.startswith("/api/mcp/"):
            motivo = "Ruta residual del prefijo legacy /api/mcp/*."
        elif ruta_norm == "/api/ia/estado":
            motivo = "Ruta residual /api/ia/estado candidata a podar."
        elif _RE_RUTA_LEGACY_SEG.search(ruta_norm):
            motivo = f"Ruta residual/depuracion ({ruta_norm}) candidata a podar."
        if motivo:
            legacy.append(
                {
                    "metodo": str(ep.get("metodo") or "ANY").upper(),
                    "ruta": ruta,
                    "archivo": ep["archivo"],
                    "linea": ep["linea"],
                    "ubicacion": f"{ep['archivo']}:{ep['linea']}",
                    "funcion": ep["funcion"],
                    "motivo": motivo,
                }
            )
    return legacy


def _extraer_dependencias_manifiestos(
    manifiestos: list[tuple[str, Path]],
) -> list[dict[str, Any]]:
    """Extrae SDKs/clientes HTTP conocidos declarados en package.json, requirements*.txt y pyproject.toml."""
    encontrados: list[dict[str, Any]] = []
    vistos: set[tuple[str, str]] = set()

    def registrar(nombre_raw: str, ecosistema_esperado: str, rel: str, linea: int) -> None:
        norm = _normalizar_nombre_paquete(nombre_raw)
        meta = SDKS_API_CONOCIDOS.get(norm)
        if not meta:
            return
        if meta["ecosistema"] != ecosistema_esperado and norm not in {"openai", "anthropic", "stripe", "resend", "twilio", "sendgrid", "supabase"}:
            return
        clave = (norm, rel)
        if clave in vistos:
            return
        vistos.add(clave)
        encontrados.append(
            {
                "paquete": norm,
                "ecosistema": ecosistema_esperado,
                "categoria": meta["categoria"],
                "imports": list(meta["imports"]),
                "fuente_manifiesto": rel,
                "linea": linea,
                "ubicacion": f"{rel}:{linea}",
            }
        )

    for rel, ruta_abs in manifiestos:
        nombre = ruta_abs.name.lower()
        try:
            texto = ruta_abs.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        if nombre == "package.json":
            try:
                datos = json.loads(texto)
            except ValueError:
                continue
            if not isinstance(datos, dict):
                continue
            lineas = texto.splitlines()
            for seccion in ("dependencies", "devDependencies"):
                bloque = datos.get(seccion)
                if not isinstance(bloque, dict):
                    continue
                for pkg in bloque:
                    linea_pkg = 1
                    patron = f'"{pkg}"'
                    for idx, lin in enumerate(lineas, start=1):
                        if patron in lin:
                            linea_pkg = idx
                            break
                    registrar(str(pkg), "node", rel, linea_pkg)

        elif nombre.startswith("requirements") and nombre.endswith(".txt"):
            for idx, linea in enumerate(texto.splitlines(), start=1):
                limpia = linea.strip()
                if not limpia or limpia.startswith(("#", "-")):
                    continue
                m = _RE_REQ_PAQUETE.match(limpia)
                if m:
                    registrar(m.group(1), "python", rel, idx)

        elif nombre == "pyproject.toml":
            lineas = texto.splitlines()
            specs: list[str] = []
            try:
                datos_toml = tomllib.loads(texto)
            except ValueError:
                datos_toml = {}
            proyecto = datos_toml.get("project") if isinstance(datos_toml, dict) else None
            if isinstance(proyecto, dict):
                deps = proyecto.get("dependencies")
                if isinstance(deps, list):
                    specs.extend(str(d) for d in deps)
                opt_deps = proyecto.get("optional-dependencies")
                if isinstance(opt_deps, dict):
                    for lista in opt_deps.values():
                        if isinstance(lista, list):
                            specs.extend(str(d) for d in lista)
            tool = datos_toml.get("tool") if isinstance(datos_toml, dict) else None
            if isinstance(tool, dict):
                poetry = tool.get("poetry")
                if isinstance(poetry, dict) and isinstance(poetry.get("dependencies"), dict):
                    specs.extend(str(k) for k in poetry["dependencies"].keys())
            for spec in specs:
                m = _RE_REQ_PAQUETE.match(spec)
                if not m:
                    continue
                pkg = m.group(1)
                linea_pkg = 1
                for idx, lin in enumerate(lineas, start=1):
                    if pkg.lower() in lin.lower():
                        linea_pkg = idx
                        break
                registrar(pkg, "python", rel, linea_pkg)

    return encontrados


def _extraer_imports_por_archivo(textos_codigo: dict[str, str]) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Extrae conjuntos de modulos importados en archivos Python y JS/TS."""
    imports_py: dict[str, set[str]] = {}
    imports_js: dict[str, set[str]] = {}

    for rel, texto in textos_codigo.items():
        ext = Path(rel).suffix.lower()
        if ext == ".py":
            mods: set[str] = set()
            try:
                arbol = ast.parse(texto, filename=rel)
                for nodo in ast.walk(arbol):
                    if isinstance(nodo, ast.Import):
                        for alias in nodo.names:
                            mods.add(alias.name.lower())
                            mods.add(alias.name.split(".", 1)[0].lower())
                    elif isinstance(nodo, ast.ImportFrom) and nodo.module:
                        mods.add(nodo.module.lower())
                        mods.add(nodo.module.split(".", 1)[0].lower())
            except SyntaxError:
                for m in re.finditer(r"^\s*(?:from|import)\s+([a-zA-Z0-9_.]+)", texto, re.MULTILINE):
                    mods.add(m.group(1).lower())
                    mods.add(m.group(1).split(".", 1)[0].lower())
            imports_py[rel] = mods
        elif ext in {".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs", ".vue", ".svelte"}:
            paquetes: set[str] = set()
            for spec in _RE_IMPORT_JS_PAQUETE.findall(texto):
                spec_l = spec.lower()
                paquetes.add(spec_l)
                if spec_l.startswith("@"):
                    partes = spec_l.split("/")
                    if len(partes) >= 2:
                        paquetes.add(f"{partes[0]}/{partes[1]}")
                else:
                    paquetes.add(spec_l.split("/", 1)[0])
            imports_js[rel] = paquetes

    return imports_py, imports_js


def _analizar_sdks(
    manifiestos: list[tuple[str, Path]],
    textos_codigo: dict[str, str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Cruza SDKs declarados en manifiestos con imports reales en codigo fuente."""
    declarados = _extraer_dependencias_manifiestos(manifiestos)
    imports_py, imports_js = _extraer_imports_por_archivo(textos_codigo)

    sdks_en_uso: list[dict[str, Any]] = []
    sdks_sin_uso: list[dict[str, Any]] = []

    for item in declarados:
        ecosistema = item["ecosistema"]
        patrones = [p.lower() for p in item["imports"]]
        mapa_imports = imports_py if ecosistema == "python" else imports_js
        archivos_uso: list[str] = []
        for rel, mods in mapa_imports.items():
            if any(p in mods or any(m.startswith(f"{p}.") or m.startswith(f"{p}/") for m in mods) for p in patrones):
                archivos_uso.append(rel)

        if archivos_uso:
            sdks_en_uso.append(
                {
                    "paquete": item["paquete"],
                    "ecosistema": ecosistema,
                    "categoria": item["categoria"],
                    "fuente_manifiesto": item["fuente_manifiesto"],
                    "ubicacion": item["ubicacion"],
                    "archivos_uso": sorted(archivos_uso)[:10],
                    "total_usos": len(archivos_uso),
                }
            )
        else:
            cmd = (
                f"npm uninstall {item['paquete']}"
                if ecosistema == "node"
                else f"pip uninstall -y {item['paquete']}"
            )
            sdks_sin_uso.append(
                {
                    "paquete": item["paquete"],
                    "ecosistema": ecosistema,
                    "categoria": item["categoria"],
                    "fuente_manifiesto": item["fuente_manifiesto"],
                    "ubicacion": item["ubicacion"],
                    "comando_desinstalar": cmd,
                    "motivo": f"El SDK/cliente '{item['paquete']}' esta declarado en {item['fuente_manifiesto']} pero no se importa en el codigo fuente.",
                }
            )

    return sdks_en_uso, sdks_sin_uso


def _analizar_variables_api(
    plantillas_env: list[tuple[str, Path]],
    textos_codigo: dict[str, str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Escanea variables *_API_KEY, *_TOKEN, *_URL, *_ENDPOINT en .env.example y verifica su uso."""
    en_uso: list[dict[str, Any]] = []
    sin_uso: list[dict[str, Any]] = []
    vistas: set[str] = set()

    for rel_env, ruta_env in plantillas_env:
        try:
            lineas = ruta_env.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for idx, linea in enumerate(lineas, start=1):
            m = _RE_ENV_CLAVE.match(linea)
            if not m:
                continue
            nombre = m.group(1)
            if not any(nombre.endswith(suf) for suf in SUFIJOS_VARIABLES_API):
                continue
            if nombre in vistas:
                continue
            vistas.add(nombre)
            patron_var = re.compile(rf"\b{re.escape(nombre)}\b")
            archivos_uso = sorted(
                rel for rel, texto in textos_codigo.items() if patron_var.search(texto)
            )
            registro = {
                "variable": nombre,
                "archivo": rel_env,
                "linea": idx,
                "ubicacion": f"{rel_env}:{idx}",
                "archivos_uso": archivos_uso[:10],
                "total_usos": len(archivos_uso),
            }
            if archivos_uso:
                en_uso.append(registro)
            else:
                registro["motivo"] = (
                    f"La variable {nombre} esta declarada en {rel_env}:{idx} pero no se referencia en el codigo."
                )
                sin_uso.append(registro)

    return en_uso, sin_uso


def _detectar_apis_externas_dispersas(textos_codigo: dict[str, str]) -> list[dict[str, Any]]:
    """Detecta dominios externos llamados en varios archivos (candidatos a consolidar en un cliente)."""
    por_dominio: dict[str, list[dict[str, Any]]] = {}

    for rel, texto in textos_codigo.items():
        for idx, linea in enumerate(texto.splitlines(), start=1):
            strip = linea.lstrip()
            if strip.startswith(("#", "//", "/*", "*")):
                continue
            for m in _RE_URL_EXTERNA.finditer(linea):
                host_raw = m.group(1).lower()
                host_sin_puerto = host_raw.split(":", 1)[0]
                if (
                    host_sin_puerto in DOMINIOS_IGNORADOS_EXTERNOS
                    or host_sin_puerto.endswith(".local")
                    or "." not in host_sin_puerto
                ):
                    continue
                por_dominio.setdefault(host_sin_puerto, []).append(
                    {
                        "archivo": rel,
                        "linea": idx,
                        "ubicacion": f"{rel}:{idx}",
                    }
                )

    dispersas: list[dict[str, Any]] = []
    for dominio, ocurrencias in sorted(por_dominio.items()):
        archivos = sorted({o["archivo"] for o in ocurrencias})
        if len(archivos) < 2:
            continue
        dispersas.append(
            {
                "dominio": dominio,
                "total_archivos": len(archivos),
                "total_ocurrencias": len(ocurrencias),
                "archivos": archivos,
                "ubicaciones": [o["ubicacion"] for o in ocurrencias[:10]],
                "motivo": (
                    f"El dominio externo '{dominio}' se invoca desde {len(archivos)} archivos distintos; "
                    "conviene consolidarlo en un unico cliente/adaptador."
                ),
            }
        )
    return dispersas


def _construir_plan_limpieza(
    rutas_duplicadas: list[dict[str, Any]],
    llamadas_rotas: list[dict[str, Any]],
    rutas_legacy: list[dict[str, Any]],
    endpoints_huerfanos: list[dict[str, Any]],
    sdks_sin_uso: list[dict[str, Any]],
    variables_api_sin_uso: list[dict[str, Any]],
    apis_externas_dispersas: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Genera un plan accionable dry-run seguro ordenado por prioridad."""
    plan: list[dict[str, Any]] = []
    contador = 1

    def agregar(
        tipo: str,
        prioridad: str,
        titulo: str,
        ubicacion: str,
        accion_sugerida: str,
    ) -> None:
        nonlocal contador
        plan.append(
            {
                "id": f"API-{contador:02d}",
                "tipo": tipo,
                "prioridad": prioridad,
                "titulo": titulo,
                "ubicacion": ubicacion,
                "accion_sugerida": accion_sugerida,
                "segura": True,
            }
        )
        contador += 1

    for dup in rutas_duplicadas:
        ubicaciones = ", ".join(o["ubicacion"] for o in dup["ocurrencias"][:3])
        agregar(
            "ruta_duplicada",
            "alta",
            f"Consolidar ruta duplicada {dup['metodo']} {dup['ruta_normalizada']}",
            ubicaciones,
            f"Mantener un unico handler para {dup['metodo']} {dup['ruta_normalizada']} y retirar los duplicados en {ubicaciones}.",
        )

    for rota in llamadas_rotas:
        ubicacion = ", ".join(rota["ubicaciones"][:3])
        agregar(
            "llamada_rota",
            "alta",
            f"Reparar llamada Front sin handler: {rota['ruta']}",
            ubicacion,
            f"Registrar el endpoint {rota['ruta']} en el backend o actualizar/retirar la llamada en {ubicacion}.",
        )

    for leg in rutas_legacy:
        agregar(
            "ruta_legacy",
            "media",
            f"Podar ruta legacy {leg['metodo']} {leg['ruta']}",
            leg["ubicacion"],
            f"Verificar que no tenga clientes externos y eliminar {leg['funcion']} en {leg['ubicacion']}.",
        )

    for sdk in sdks_sin_uso:
        agregar(
            "sdk_sin_uso",
            "media",
            f"Retirar SDK/cliente sin uso: {sdk['paquete']}",
            sdk["ubicacion"],
            f"Eliminar '{sdk['paquete']}' de {sdk['fuente_manifiesto']} y ejecutar: {sdk['comando_desinstalar']}",
        )

    for disp in apis_externas_dispersas:
        ubicacion = ", ".join(disp["ubicaciones"][:3])
        agregar(
            "api_externa_dispersa",
            "media",
            f"Centralizar llamadas externas a {disp['dominio']}",
            ubicacion,
            f"Extraer las {disp['total_ocurrencias']} llamadas a '{disp['dominio']}' en un modulo cliente unico con timeout y reintentos.",
        )

    for var in variables_api_sin_uso:
        agregar(
            "variable_api_sin_uso",
            "baja",
            f"Revisar variable API sin uso: {var['variable']}",
            var["ubicacion"],
            f"Eliminar {var['variable']} de {var['archivo']} si la integracion ya no existe o cablearla en el cliente correspondiente.",
        )

    for huerf in endpoints_huerfanos:
        if huerf["tipo_huerfano"] != "posible_muerto":
            continue
        ubicacion = ", ".join(ep["ubicacion"] for ep in huerf["endpoints"][:2])
        agregar(
            "endpoint_huerfano",
            "baja",
            f"Revisar endpoint posiblemente muerto: {huerf['ruta']}",
            ubicacion,
            f"Confirmar si {huerf['ruta']} se usa por webhook/CLI externo; si no, deprecar y retirar en {ubicacion}.",
        )

    return plan


def _calcular_puntaje_limpieza(
    rutas_duplicadas: list[dict[str, Any]],
    llamadas_rotas: list[dict[str, Any]],
    rutas_legacy: list[dict[str, Any]],
    endpoints_huerfanos: list[dict[str, Any]],
    sdks_sin_uso: list[dict[str, Any]],
    variables_api_sin_uso: list[dict[str, Any]],
    apis_externas_dispersas: list[dict[str, Any]],
) -> int:
    """Calcula un puntaje 0-100 de salud y limpieza de APIs."""
    huerfanos_muertos = sum(1 for h in endpoints_huerfanos if h["tipo_huerfano"] == "posible_muerto")
    penalizacion = 0
    penalizacion += min(36, len(rutas_duplicadas) * 12)
    penalizacion += min(30, len(llamadas_rotas) * 10)
    penalizacion += min(18, len(rutas_legacy) * 6)
    penalizacion += min(16, huerfanos_muertos * 4)
    penalizacion += min(18, len(sdks_sin_uso) * 6)
    penalizacion += min(12, len(variables_api_sin_uso) * 4)
    penalizacion += min(15, len(apis_externas_dispersas) * 5)
    return max(0, 100 - penalizacion)


def _construir_texto_para_ia(resultado: dict[str, Any]) -> str:
    """Genera bloque markdown compacto listo para copiar y pegar en un agente IA."""
    res = resultado["resumen"]
    lineas = [
        f"# Plan Limpiador de API ({resultado['ruta_proyecto']})",
        f"- Puntaje limpieza API: **{resultado['puntaje_limpieza_api']}/100**",
        (
            f"- Internas: {res['total_rutas_duplicadas']} duplicadas | "
            f"{res['total_llamadas_rotas']} llamadas rotas | "
            f"{res['total_rutas_legacy']} legacy | "
            f"{res['total_endpoints_huerfanos']} huerfanos ({res['total_huerfanos_muertos']} posibles muertos)"
        ),
        (
            f"- Externas y SDKs: {res['total_sdks_en_uso']} SDKs en uso | "
            f"{res['total_sdks_sin_uso']} SDKs sin uso | "
            f"{res['total_variables_api_sin_uso']} variables API sin uso | "
            f"{res['total_apis_externas_dispersas']} APIs externas dispersas"
        ),
    ]
    plan = resultado.get("plan_limpieza") or []
    if plan:
        lineas.append("\n## Acciones recomendadas (dry-run seguro)")
        for item in plan[:20]:
            lineas.append(
                f"- [{item['id']}] ({item['prioridad']}) {item['titulo']} — `{item['ubicacion']}`: {item['accion_sugerida']}"
            )
    else:
        lineas.append("\nSin hallazgos pendientes de limpieza de API.")
    return "\n".join(lineas)


def analizar_limpieza_api(ruta_proyecto: str | Path | None = None) -> dict[str, Any]:
    """Analiza APIs internas, SDKs instalados, variables de entorno y llamadas externas de un proyecto."""
    ruta_texto = str(ruta_proyecto).strip() if ruta_proyecto is not None else ""
    raiz = Path(ruta_texto).expanduser() if ruta_texto else rutas.RAIZ
    if not raiz.exists() or not raiz.is_dir():
        raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {raiz}")
    raiz = raiz.resolve()

    mapa = cartografia.generar_mapa_proyecto(ruta_app=str(raiz), forzar=True)
    archivos_codigo, manifiestos, plantillas_env = _escanear_archivos_proyecto(raiz)
    textos_codigo = _leer_textos_codigo(archivos_codigo)

    endpoints_back = list(mapa.get("endpoints_back") or [])
    conexiones = list(mapa.get("conexiones") or [])

    rutas_duplicadas = _detectar_rutas_duplicadas(endpoints_back)
    endpoints_huerfanos = _detectar_endpoints_huerfanos(conexiones, textos_codigo)
    llamadas_rotas = _detectar_llamadas_rotas(conexiones, textos_codigo)
    rutas_legacy = _detectar_rutas_legacy(endpoints_back)

    sdks_en_uso, sdks_sin_uso = _analizar_sdks(manifiestos, textos_codigo)
    variables_api_en_uso, variables_api_sin_uso = _analizar_variables_api(plantillas_env, textos_codigo)
    apis_externas_dispersas = _detectar_apis_externas_dispersas(textos_codigo)

    plan_limpieza = _construir_plan_limpieza(
        rutas_duplicadas=rutas_duplicadas,
        llamadas_rotas=llamadas_rotas,
        rutas_legacy=rutas_legacy,
        endpoints_huerfanos=endpoints_huerfanos,
        sdks_sin_uso=sdks_sin_uso,
        variables_api_sin_uso=variables_api_sin_uso,
        apis_externas_dispersas=apis_externas_dispersas,
    )
    puntaje = _calcular_puntaje_limpieza(
        rutas_duplicadas=rutas_duplicadas,
        llamadas_rotas=llamadas_rotas,
        rutas_legacy=rutas_legacy,
        endpoints_huerfanos=endpoints_huerfanos,
        sdks_sin_uso=sdks_sin_uso,
        variables_api_sin_uso=variables_api_sin_uso,
        apis_externas_dispersas=apis_externas_dispersas,
    )

    huerfanos_muertos = sum(1 for h in endpoints_huerfanos if h["tipo_huerfano"] == "posible_muerto")
    huerfanos_cli = sum(1 for h in endpoints_huerfanos if h["tipo_huerfano"] == "cli_o_interno")

    resultado: dict[str, Any] = {
        "ok": True,
        "ruta_proyecto": str(raiz),
        "puntaje_limpieza_api": puntaje,
        "resumen": {
            "total_endpoints_back": len(endpoints_back),
            "total_rutas_duplicadas": len(rutas_duplicadas),
            "total_endpoints_huerfanos": len(endpoints_huerfanos),
            "total_huerfanos_muertos": huerfanos_muertos,
            "total_huerfanos_cli_interno": huerfanos_cli,
            "total_llamadas_rotas": len(llamadas_rotas),
            "total_rutas_legacy": len(rutas_legacy),
            "total_sdks_en_uso": len(sdks_en_uso),
            "total_sdks_sin_uso": len(sdks_sin_uso),
            "total_variables_api_en_uso": len(variables_api_en_uso),
            "total_variables_api_sin_uso": len(variables_api_sin_uso),
            "total_apis_externas_dispersas": len(apis_externas_dispersas),
            "total_acciones_plan": len(plan_limpieza),
        },
        "rutas_duplicadas": rutas_duplicadas,
        "endpoints_huerfanos": endpoints_huerfanos,
        "llamadas_rotas": llamadas_rotas,
        "rutas_legacy": rutas_legacy,
        "sdks_en_uso": sdks_en_uso,
        "sdks_sin_uso": sdks_sin_uso,
        "variables_api_en_uso": variables_api_en_uso,
        "variables_api_sin_uso": variables_api_sin_uso,
        "apis_externas_dispersas": apis_externas_dispersas,
        "plan_limpieza": plan_limpieza,
    }
    resultado["texto_para_ia"] = _construir_texto_para_ia(resultado)
    return resultado
