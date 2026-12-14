"""Examen PISA determinista para documentacion, front, back y seguridad (OWASP ASVS)."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
from typing import Any

_CARPETAS_IGNORADAS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".next",
    ".turbo",
}
_CARPETAS_PROHIBIDAS = {"utils", "helpers", "common", "misc"}
_EXTENSIONES_FRONT = {".tsx", ".jsx", ".ts", ".js", ".css", ".scss", ".html", ".htm", ".vue", ".svelte"}
_EXTENSIONES_BACK = {".py", ".go", ".rs", ".java", ".kt", ".rb", ".php", ".cs"}
_EXTENSIONES_CODIGO = _EXTENSIONES_FRONT | _EXTENSIONES_BACK | {".json", ".yaml", ".yml", ".toml", ".sql"}

_RE_VAR_CSS = re.compile(r"--[a-zA-Z0-9_-]{2,}\s*:")
# Estilo inline ESTATICO: objeto `style={{...}}` (una o varias lineas) cuyos valores son todos literales, o atributo
# HTML `style="..."`. Los que llevan un valor calculado (variable, ternario, plantilla) son legitimos y no cuentan.
_RE_STYLE_OBJETO = re.compile(r"""\bstyle\s*=\s*\{\{([^{}]*)\}\}""")
_RE_STYLE_ATRIBUTO = re.compile(r"""\bstyle\s*=\s*["'][^"']+["']""")
_RE_PAR_LITERAL = re.compile(r"""\s*\w+\s*:\s*(?:-?\d+(?:\.\d+)?|"[^"]*"|'[^']*')\s*(?:,|$)""")


def _es_objeto_estatico(contenido: str) -> bool:
    pos = 0
    contenido = contenido.strip()
    while pos < len(contenido):
        m = _RE_PAR_LITERAL.match(contenido, pos)
        if not m or m.end() == pos:
            return False
        pos = m.end()
    return bool(contenido)


def _estilos_inline_estaticos(archivos: list[tuple[Path, str]], extensiones: set[str], limite: int = 100_000) -> list[str]:
    """Evidencia `archivo:linea` de cada estilo inline estatico (ver criterios_limites_pisa.md)."""
    hallazgos: list[str] = []
    for ruta, rel in archivos:
        if ruta.suffix.lower() not in extensiones or _es_archivo_test(rel):
            continue
        texto = "\n".join(_leer_lineas_seguras(ruta))
        posiciones = [m.start() for m in _RE_STYLE_OBJETO.finditer(texto) if _es_objeto_estatico(m.group(1))]
        posiciones += [m.start() for m in _RE_STYLE_ATRIBUTO.finditer(texto)]
        for pos in sorted(posiciones):
            hallazgos.append(f"{rel}:{texto.count(chr(10), 0, pos) + 1}")
            if len(hallazgos) >= limite:
                return hallazgos
    return hallazgos


_RE_A11Y = re.compile(r"""\b(?:aria-[a-z-]+|alt\s*=|htmlFor\s*=|for\s*=)""")
_RE_ERROR_UI = re.compile(r"""(?:role\s*=\s*["']alert["']|ErrorBoundary|error\s*&&|setError\(|catch\s*\()""")
_RE_RESPONSIVE = re.compile(r"""(?:@media\s*\(|sm:|md:|lg:|xl:)""")
_RE_CARGA_DIFERIDA = re.compile(
    r"""(?:React\.lazy\s*\(|\blazy\s*\(|\bSuspense\b|\bdynamic\s*\(|\bimport\s*\(|loading\s*=\s*["']lazy["']|\bfetchPriority\b|\bfetchpriority\b)"""
)
_RE_SEO_TITLE = re.compile(r"""(?:<title\b|document\.title\s*=|\bmetadata\s*[:=])""", re.IGNORECASE)
_RE_SEO_META = re.compile(
    r"""(?:<meta\b[^>]*name\s*=\s*["'](?:description|viewport)["']|\bdescription\s*:)""",
    re.IGNORECASE,
)
_RE_I18N = re.compile(
    r"""(?:\bi18next\b|\breact-intl\b|\bvue-i18n\b|\b@lingui\b|\bformatjs\b|\buseTranslation\b|\bIntl\.\w+|\btoLocale\w*String\s*\(|<html\b[^>]*\blang\s*=)""",
    re.IGNORECASE,
)
_RE_METRICAS = re.compile(
    r"""(?:\bprometheus_client\b|\bopentelemetry\b|\bstatsd\b|\bsentry_sdk\b|\bdatadog\b|["']/(?:api/)?metri(?:cs|cas)\b)""",
    re.IGNORECASE,
)
_RE_PRUEBAS_UI = re.compile(
    r"""(?:\bvitest\b|\bjest\b|@playwright/test|\bcypress\b|@testing-library|\bmocha\b|\bkarma\b)""",
    re.IGNORECASE,
)
_RE_ROUTING_O_ESTADO = re.compile(
    r"""(?:\bBrowserRouter\b|\bcreateBrowserRouter\b|\bRoutes\b|\bRoute\b|\buseNavigate\b|\buseLocation\b|\buseSearchParams\b|\buseRouter\b|\bcreateContext\b|\buseReducer\b|\buseState\b|\bzustand\b|\bvue-router\b)"""
)
_RE_CARGA_O_VACIO = re.compile(
    r"""(?:cargando|loading|isLoading|vacio|empty|sinResultados|noData)""",
    re.IGNORECASE,
)
_RE_IMPORT_PESADO_FRONT = re.compile(
    r"""(?:import\s+\w+\s+from\s+["'](?:lodash|moment)["']|import\s+\*\s+as\s+\w+\s+from\s+["'](?:lodash|moment|rxjs|antd|@mui/material)["']|require\s*\(\s*["'](?:lodash|moment)["']\s*\))"""
)
_EXTENSIONES_ASSETS_ESTATICOS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".avif",
    ".svg",
    ".ico",
    ".bmp",
    ".tiff",
    ".mp4",
    ".webm",
    ".woff",
    ".woff2",
    ".ttf",
    ".otf",
}
# Valores por defecto de las variables del examen; un perfil_pisa.json aprobado puede reemplazarlos.
VARIABLES_POR_DEFECTO: dict[str, int] = {
    "limite_inline_max": 8,
    "limite_asset_kb": 500,
    "limite_archivos_recorrido": 800,
}
# Criterio de cada limite (detalle y fuentes: Documentacion/planes/criterios_limites_pisa.md).
CRITERIOS_VARIABLES: dict[str, dict[str, str]] = {
    "limite_inline_max": {
        "tipo": "heuristica propia",
        "fuente": "https://content-security-policy.com/examples/allow-inline-style",
        "razon": "Los estilos inline estaticos debilitan la CSP y no se pueden tematizar; solo cuentan los estaticos. El numero no tiene norma.",
    },
    "limite_asset_kb": {
        "tipo": "referencia de herramienta",
        "fuente": "https://v4.vite.dev/config/build-options",
        "razon": "Aviso por defecto de Vite: 500 kB sin comprimir por chunk, ligado al tiempo de ejecucion.",
    },
    "limite_archivos_recorrido": {
        "tipo": "operativo",
        "fuente": "",
        "razon": "Tope de seguridad del escaner para no recorrer arboles enormes; no mide calidad ni puntua.",
    },
}

CONTEXTOS = ("publico", "interno")
CONTEXTO_POR_DEFECTO = "publico"  # el mas estricto; un proyecto local/interno lo declara en su perfil aprobado
NOMBRE_PERFIL = "perfil_pisa.json"
_RE_VALIDACION_BACK = re.compile(r"""\b(?:BaseModel|field_validator|model_validator|TypedDict|dataclass|zod|z\.object|Joi\.)\b""")
_RE_ERRORES_BACK = re.compile(r"""(?:exception_handler|HTTPException|@app\.errorhandler|try\s*:)""")
_RE_HTTP_SERVER_STDLIB = re.compile(r"""(?:\bfrom\s+http\.server\s+import\b|\bimport\s+http\.server\b|\bHTTPServer\s*\()""")
_RE_IMPORT_LIB_DOMINIO = re.compile(
    r"""^\s*import\b[^;\n]*\bfrom\s+["'](?:chart\.js(?:/auto)?|echarts|monaco-editor|@monaco-editor/react|codemirror|@codemirror/[\w-]+|leaflet|react-leaflet|mapbox-gl)["']"""
)
_RE_FASTIFY = re.compile(r"""(?:from\s+["']fastify["']|require\s*\(\s*["']fastify["']\s*\))""")
_RE_FASTIFY_LOGGER = re.compile(r"""\blogger(?:Instance)?\s*:\s*(?!false\b)[\w{]""")
_RE_MYISAM = re.compile(r"""\bENGINE\s*=\s*MyISAM\b""", re.IGNORECASE)
_RE_SELECT_ASTERISCO = re.compile(r"""\bSELECT\s+\*(?!\w)""", re.IGNORECASE)
_RE_CREATE_TABLE = re.compile(r"""\bCREATE\s+TABLE\b""", re.IGNORECASE)
_RE_INDICE_O_PAGINACION = re.compile(
    r"""(?:\bCREATE\s+(?:UNIQUE\s+)?INDEX\b|\bindex\s*=\s*True\b|@@index\b|\bLIMIT\b)""",
    re.IGNORECASE,
)
_RE_MIGRACIONES = re.compile(
    r"""(?:\balembic\b|\bflyway\b|\bliquibase\b|\bprisma\s+migrate\b|\bknex\.migrate\b|PRAGMA\s+user_version|\bschema_version\b|\bversion_esquema\b|django\.db\.migrations)""",
    re.IGNORECASE,
)
_RE_RESPALDO_BD = re.compile(
    r"""(?:\.backup\s*\(|\bVACUUM\s+INTO\b|\bpg_dump\b|\bmysqldump\b|\bmongodump\b)""",
    re.IGNORECASE,
)
_RE_AUDITORIA_DEPS = re.compile(
    r"""(?:\bpip-audit\b|\bnpm\s+audit\b|\byarn\s+audit\b|\bpnpm\s+audit\b|\bosv-scanner\b|\bsafety\s+check\b|\bsnyk\b|\btrivy\b|\bcargo\s+audit\b|\bgovulncheck\b)""",
    re.IGNORECASE,
)
_ARCHIVOS_ACTUALIZACION_DEPS = {"dependabot.yml", "dependabot.yaml", "renovate.json", ".renovaterc", ".renovaterc.json"}
_LOCKFILES_DEPENDENCIAS = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "poetry.lock",
    "uv.lock",
    "Pipfile.lock",
    "go.sum",
    "Cargo.lock",
}
_RE_ESPECIFICADOR_PIP = re.compile(r"(?:===|==|>=|<=|~=|!=|>|<|@)")
_RE_OBSERVABILIDAD = re.compile(
    r"""(?:\blogging\.(?:getLogger|basicConfig|info|warning|error|exception)\b|\bstructlog\b|\bpino\b|\bwinston\b|\blog/slog\b|\bzerolog\b|\bzap\.|tracing::|\bslog\.)"""
)
_ARCHIVOS_CICD = {
    ".gitlab-ci.yml",
    "Jenkinsfile",
    "Dockerfile",
    "docker-compose.yml",
    "compose.yaml",
    "Procfile",
    "fly.toml",
    "render.yaml",
}

_RE_SECRETO_HARDCODED = re.compile(
    r"""(?:sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)"""
)
_RE_XSS_FRONT = re.compile(r"""(?:dangerouslySetInnerHTML|\.innerHTML\s*=|\beval\s*\(|new\s+Function\s*\()""")
_RE_HREF_JS = re.compile(r"""href\s*=\s*["']\s*javascript:""", re.IGNORECASE)
_RE_TARGET_BLANK = re.compile(r"""<a\b[^>]*target\s*=\s*["']_blank["'][^>]*>""", re.IGNORECASE)
_RE_REL_SEGURO = re.compile(r"""rel\s*=\s*["'][^"']*(?:noopener|noreferrer)[^"']*["']""", re.IGNORECASE)
_RE_DOC_WRITE = re.compile(r"""\bdocument\.write\s*\(""")
_RE_EXEC_INSEGURA_BACK = re.compile(
    r"""(?:\bos\.system\s*\(|\bpickle\.loads\s*\(|\byaml\.load\s*\((?![^)]*Loader\s*=\s*(?:yaml\.)?SafeLoader)|subprocess\.[a-z_]+\([^)]*shell\s*=\s*True)"""
)
_RE_SQL_FSTRING = re.compile(
    r"""\.execute(?:many)?\s*\(\s*f["'][^"']*\b(?:SELECT|INSERT|UPDATE|DELETE|DROP|ALTER)\b""",
    re.IGNORECASE,
)
_RE_CORS_WILDCARD = re.compile(r"""allow_origins\s*=\s*\[\s*["']\*["']\s*\]""")
_RE_CORS_CREDS = re.compile(r"""allow_credentials\s*=\s*True""")
_RE_PATH_RESOLVE = re.compile(r"""\.resolve\s*\(|is_relative_to\s*\(""")
_RE_RUTA_API_BACK = re.compile(
    r"""(?:@(?:app|router)\.(?:get|post|put|patch|delete)\s*\(|\b(?:app|router)\.(?:get|post|put|patch|delete)\s*\(|http\.HandleFunc\s*\(|["']/api/)"""
)
_RE_PATH_API = re.compile(r"""["'](/api/[a-zA-Z0-9_{}/.-]+|/[a-zA-Z0-9_{}/.-]+)["']""")
_RE_VERSION_OPENAPI = re.compile(r"""(?:"version"\s*:|\bversion\s*:)""")
_RE_DOC_ENDPOINTS = re.compile(r"""(?:/api/|\b(?:GET|POST|PUT|PATCH|DELETE)\s+/)""")
_NOMBRES_OPENAPI = {"openapi.yaml", "openapi.yml", "openapi.json", "swagger.json", "swagger.yaml"}
_RE_RUTA_MUTANTE_BACK = re.compile(
    r"""(?:@(?:app|router)\.(?:post|put|patch|delete)\s*\(|\b(?:app|router)\.(?:post|put|patch|delete)\s*\(|\bdo_(?:POST|PUT|PATCH|DELETE)\b|["'](?:POST|PUT|PATCH|DELETE)["'])"""
)
_RE_GUARDIA_AUTH_O_ORIGEN = re.compile(
    r"""\b(?:Depends|Bearer|Authorization|jwt|session|token|login_required|permission|role|Origin|localhost)\b|127\.0\.0\.1""",
    re.IGNORECASE,
)


def _es_archivo_test(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/").lower()
    partes = norm.split("/")
    nombre = partes[-1]
    if any(p in {"tests", "test", "__tests__", "spec", "specs"} for p in partes[:-1]):
        return True
    return (
        nombre.startswith("test_")
        or nombre.endswith("_test.py")
        or nombre.endswith("_test.go")
        or ".test." in nombre
        or ".spec." in nombre
    )


def _iterar_archivos(raiz: Path, limite: int = 800) -> list[tuple[Path, str]]:
    """Lista archivos del proyecto de forma determinista excluyendo carpetas ignoradas."""
    encontrados: list[tuple[Path, str]] = []
    for carpeta, subcarpetas, archivos in os.walk(raiz):
        subcarpetas[:] = sorted(d for d in subcarpetas if d not in _CARPETAS_IGNORADAS)
        for nombre in sorted(archivos):
            ruta = Path(carpeta) / nombre
            try:
                rel = ruta.relative_to(raiz).as_posix()
            except ValueError:
                continue
            encontrados.append((ruta, rel))
            if len(encontrados) >= limite:
                return encontrados
    return encontrados


def _leer_lineas_seguras(ruta: Path, max_bytes: int = 200_000) -> list[str]:
    try:
        if ruta.stat().st_size > max_bytes:
            return []
        return ruta.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return []


def _buscar_patron(
    archivos: list[tuple[Path, str]],
    patron: re.Pattern[str],
    extensiones: set[str] | None = None,
    excluir_tests: bool = False,
    limite: int = 8,
    ignorar_comentarios: bool = False,
) -> list[str]:
    hallazgos: list[str] = []
    for ruta, rel in archivos:
        if extensiones and ruta.suffix.lower() not in extensiones:
            continue
        if excluir_tests and _es_archivo_test(rel):
            continue
        if rel.endswith("Modulos/Auditoria/examen_pisa.py"):
            continue
        for idx, linea in enumerate(_leer_lineas_seguras(ruta), start=1):
            if ignorar_comentarios and linea.lstrip().startswith(("#", "--", "//", "/*", "*")):
                continue
            if patron.search(linea):
                hallazgos.append(f"{rel}:{idx}")
                if len(hallazgos) >= limite:
                    return hallazgos
    return hallazgos


_RE_LECTURA_UNA_FILA = re.compile(r"""\bWHERE\b[^;]*?\bid\s*=|\bLIMIT\s+1\b""", re.IGNORECASE | re.DOTALL)
_RE_PRIMER_FETCH = re.compile(r"""\.fetch(one|all)\s*\(""")


def _select_asterisco_en_listados(archivos: list[tuple[Path, str]], extensiones: set[str]) -> list[str]:
    """SELECT * que devuelve varias filas. Leer una sola fila (por id, LIMIT 1 o fetchone) para serializarla entera no cuenta.

    Criterio en planes/criterios_limites_pisa.md: el daño real es traer columnas anchas en listados y acoplarse al esquema.
    shortcut: la consulta se acota por comillas en lineas vecinas; un SQL armado por partes puede escapar, usar un parser SQL si hace falta.
    """
    candidatos = _buscar_patron(archivos, _RE_SELECT_ASTERISCO, extensiones, excluir_tests=True, limite=100_000, ignorar_comentarios=True)
    rutas = {rel: ruta for ruta, rel in archivos}
    listados: list[str] = []
    for hallazgo in candidatos:
        rel, _, numero = hallazgo.rpartition(":")
        lineas = _leer_lineas_seguras(rutas[rel])
        inicio = int(numero) - 1
        consulta = [lineas[inicio]]
        if lineas[inicio].count('"') < 2:  # SQL de varias lineas: sigue hasta el cierre del bloque
            for linea in lineas[inicio + 1 : inicio + 9]:
                consulta.append(linea)
                if '"""' in linea:
                    break
        sql = "\n".join(consulta)
        primer_fetch = _RE_PRIMER_FETCH.search("\n".join(lineas[inicio : inicio + 13]))
        una_fila = bool(_RE_LECTURA_UNA_FILA.search(sql)) or bool(primer_fetch and primer_fetch.group(1) == "one")
        if not una_fila:
            listados.append(hallazgo)
    return listados


def _pregunta(
    qid: str,
    eje: str,
    pilar_asociado: str,
    pregunta: str,
    aprobado: bool,
    que_si: str,
    que_no: str,
    peso: int,
    evidencia: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "id": qid,
        "eje": eje,
        "pilar_asociado": pilar_asociado,
        "pregunta": pregunta,
        "aprobado": bool(aprobado),
        "que_si": que_si,
        "que_no": que_no,
        "peso": int(peso),
        "evidencia": list(evidencia or []),
    }


def _evaluar_contrato_api(
    raiz: Path,
    archivos: list[tuple[Path, str]],
) -> tuple[bool, str, str, list[str]]:
    rutas_api_ev: list[str] = []
    rutas_extraidas: list[str] = []
    for ruta, rel in archivos:
        if ruta.suffix.lower() not in _EXTENSIONES_BACK or _es_archivo_test(rel):
            continue
        if rel.endswith("Modulos/Auditoria/examen_pisa.py"):
            continue
        for idx, linea in enumerate(_leer_lineas_seguras(ruta), start=1):
            if _RE_RUTA_API_BACK.search(linea):
                if len(rutas_api_ev) < 8:
                    rutas_api_ev.append(f"{rel}:{idx}")
                for m in _RE_PATH_API.finditer(linea):
                    ruta_str = m.group(1)
                    if ruta_str not in rutas_extraidas:
                        rutas_extraidas.append(ruta_str)

    archivos_openapi = [
        (ruta, rel)
        for ruta, rel in archivos
        if Path(rel).name.lower() in _NOMBRES_OPENAPI
    ]

    if not rutas_api_ev and not archivos_openapi:
        return (
            True,
            "Sin rutas API ni contrato OpenAPI para contrastar.",
            "",
            [],
        )

    if archivos_openapi:
        coherentes: list[str] = []
        for ruta_oa, rel_oa in archivos_openapi:
            texto_oa = "\n".join(_leer_lineas_seguras(ruta_oa))
            tiene_version = bool(_RE_VERSION_OPENAPI.search(texto_oa))
            if rutas_extraidas:
                coincide_ruta = any(r in texto_oa for r in rutas_extraidas)
            else:
                coincide_ruta = ("/v1" in texto_oa) or ("/api/" in texto_oa) or ("paths" in texto_oa)
            if tiene_version and coincide_ruta:
                coherentes.append(rel_oa)
        if coherentes:
            return (
                True,
                "Contrato OpenAPI/Swagger versionado y coherente con rutas API.",
                "",
                coherentes[:5],
            )
        return (
            False,
            "",
            "Contrato OpenAPI/Swagger sin versionado o desalineado con las rutas API detectadas.",
            [rel for _, rel in archivos_openapi[:5]],
        )

    docs_objetivo = [
        (raiz / "Documentacion" / "1_PROGRAMA.md", "Documentacion/1_PROGRAMA.md"),
        (raiz / "README.md", "README.md"),
    ]
    ev_doc: list[str] = []
    for ruta_doc, rel_doc in docs_objetivo:
        if not ruta_doc.is_file():
            continue
        texto_doc = "\n".join(_leer_lineas_seguras(ruta_doc))
        if _RE_DOC_ENDPOINTS.search(texto_doc) or any(r in texto_doc for r in rutas_extraidas):
            ev_doc.append(rel_doc)

    if ev_doc:
        return (
            True,
            "Rutas API documentadas en Documentacion/1_PROGRAMA.md o README.md.",
            "",
            ev_doc,
        )

    return (
        False,
        "",
        "Hay rutas API en backend sin contrato OpenAPI ni documentacion de endpoints en Documentacion/1_PROGRAMA.md o README.md.",
        rutas_api_ev[:5],
    )


def _evaluar_guia_uso_coherente(raiz: Path, guias_uso: list[str]) -> tuple[bool, str, str, list[str]]:
    """Contrasta las rutas de archivos y scripts citadas en las guias de uso contra el proyecto real."""
    if not guias_uso:
        return True, "Sin guia de uso para contrastar.", "", []

    re_ref = re.compile(r"`([A-Za-z0-9_./-]+\.(?:py|md|ts|tsx|go|bat|ps1|sh|yaml|yml|json))`")
    faltantes: list[str] = []
    verificadas = 0

    for rel_guia in guias_uso:
        ruta_guia = raiz / rel_guia
        if not ruta_guia.is_file():
            continue
        texto = ruta_guia.read_text(encoding="utf-8", errors="ignore")
        for m in re_ref.finditer(texto):
            ref = m.group(1).strip()
            if ref.startswith("http") or ref.endswith(".xlsx") or "*" in ref:
                continue
            verificadas += 1
            candidato = raiz / ref
            if not candidato.exists():
                # Permitir referencias por basename dentro de Documentacion/ o docs/
                encontrado = any((raiz / c / ref).exists() for c in ("Documentacion", "docs"))
                if not encontrado and f"{rel_guia}:{ref}" not in faltantes:
                    faltantes.append(f"{rel_guia}:{ref}")

    if faltantes:
        return (
            False,
            "",
            "La guia de uso referencia archivos o scripts inexistentes en el proyecto.",
            faltantes[:5],
        )
    if verificadas == 0:
        return True, "Guia de uso presente sin referencias rotas.", "", guias_uso[:3]
    return True, f"Guia de uso coherente ({verificadas} referencias verificadas).", "", guias_uso[:3]


def _evaluar_documentacion(raiz: Path, archivos: list[tuple[Path, str]]) -> list[dict[str, Any]]:
    readme = raiz / "README.md"
    readme_ok = readme.is_file() and readme.stat().st_size > 50
    agents = raiz / "AGENTS.md"
    agents_ok = agents.is_file() and agents.stat().st_size > 20

    docs_md = [
        rel
        for _, rel in archivos
        if (rel.startswith("docs/") or rel.startswith("Documentacion/")) and rel.endswith(".md")
    ]
    for carpeta_doc in ("docs", "Documentacion"):
        dir_doc = raiz / carpeta_doc
        if dir_doc.is_dir():
            for p in sorted(dir_doc.rglob("*.md")):
                rel = p.relative_to(raiz).as_posix()
                if rel not in docs_md:
                    docs_md.append(rel)
    adrs_md = [
        rel
        for rel in docs_md
        if rel.startswith("docs/adr/") or rel.startswith("Documentacion/adr/")
    ]
    ejemplos_env = [
        rel
        for _, rel in archivos
        if Path(rel).name in {".env.example", ".env.template", "config.example.json", "config.example.yaml"}
    ]
    contratos = [
        rel
        for _, rel in archivos
        if rel.endswith(".sql") or "openapi" in rel.lower() or "schema" in Path(rel).name.lower()
    ]
    sufijos_tmp = {".tmp", ".bak", ".old", ".orig"}
    nombres_tmp = {"thumbs.db", ".ds_store", "debug.log", "nul"}
    temporales = [
        rel
        for _, rel in archivos
        if "/" not in rel and (Path(rel).suffix.lower() in sufijos_tmp or Path(rel).name.lower() in nombres_tmp)
    ]
    guias_uso = [
        rel
        for rel in sorted(set(docs_md + [rel for _, rel in archivos if rel.endswith(".md")]))
        if any(
            k in Path(rel).name.lower()
            for k in ("guia", "uso", "manual", "usuario", "tutorial", "howto", "usage")
        )
    ]
    if not guias_uso:
        for ruta, rel in archivos:
            if rel in {"README.md", "Documentacion/1_PROGRAMA.md", "docs/README.md"} and ruta.is_file():
                txt = ruta.read_text(encoding="utf-8", errors="ignore").lower()
                if any(h in txt for h in ("## uso", "## guia de uso", "## como usar", "## cómo usar", "## usage")):
                    guias_uso.append(rel)
    contrato_ok, contrato_si, contrato_no, contrato_ev = _evaluar_contrato_api(raiz, archivos)
    guia_coherente_ok, guia_si, guia_no, guia_ev = _evaluar_guia_uso_coherente(raiz, guias_uso)

    return [
        _pregunta(
            "doc_readme", "documentacion", "documentacion",
            "Existe README.md con descripcion util del proyecto?",
            readme_ok,
            "README.md presente con contenido base.",
            "Falta README.md o esta practicamente vacio en la raiz.",
            4, ["README.md"] if readme_ok else [],
        ),
        _pregunta(
            "doc_agents", "documentacion", "documentacion",
            "Existe AGENTS.md con reglas y comandos reales de verificacion?",
            agents_ok,
            "AGENTS.md presente en la raiz.",
            "Falta AGENTS.md para guiar a agentes y colaboradores.",
            5, ["AGENTS.md"] if agents_ok else [],
        ),
        _pregunta(
            "doc_carpeta", "documentacion", "documentacion",
            "Existe carpeta docs/ o Documentacion/ con guias Markdown?",
            bool(docs_md),
            f"Documentacion encontrada ({len(docs_md)} archivos).",
            "No hay archivos .md en docs/ ni Documentacion/.",
            4, docs_md[:5],
        ),
        _pregunta(
            "doc_guia_uso", "documentacion", "documentacion",
            "Existe guia de uso practica de como usar el programa (flujos de usuario, front y back)?",
            bool(guias_uso),
            f"Guia de uso encontrada ({len(guias_uso)} archivos).",
            "Falta guia de uso (ej. Documentacion/2_GUIA_DE_USO.md o seccion de uso en README.md).",
            4, guias_uso[:5],
        ),
        _pregunta(
            "doc_guia_uso_coherente", "documentacion", "documentacion",
            "La guia de uso coincide con los archivos y comandos reales del proyecto?",
            guia_coherente_ok,
            guia_si,
            guia_no,
            3, guia_ev,
        ),
        _pregunta(
            "doc_adr", "documentacion", "documentacion",
            "Se registran decisiones arquitectonicas (ADR) en docs/adr/?",
            bool(adrs_md),
            "Registros ADR presentes.",
            "Faltan ADRs en docs/adr/.",
            3, adrs_md[:5],
        ),
        _pregunta(
            "doc_env_example", "documentacion", "documentacion",
            "Existe .env.example o plantilla de configuracion sin secretos?",
            bool(ejemplos_env),
            "Plantilla de configuracion encontrada.",
            "Falta .env.example para documentar variables de entorno.",
            3, ejemplos_env[:3],
        ),
        _pregunta(
            "doc_contratos", "documentacion", "documentacion",
            "Existen contratos o esquemas versionados (SQL, OpenAPI o schema)?",
            bool(contratos),
            "Contratos/esquemas versionados presentes.",
            "No se detectaron archivos .sql, OpenAPI o schema.",
            4, contratos[:5],
        ),
        _pregunta(
            "doc_contrato_api_coherente", "documentacion", "documentacion",
            "El contrato OpenAPI o la documentacion de endpoints coincide con las rutas API reales?",
            contrato_ok,
            contrato_si,
            contrato_no,
            3, contrato_ev,
        ),
        _pregunta(
            "doc_sin_temporales", "documentacion", "documentacion",
            "La raiz esta libre de archivos temporales o basura (.tmp, .bak, debug.log)?",
            not temporales,
            "Raiz limpia de archivos temporales.",
            f"Archivos temporales en raiz: {', '.join(temporales[:4])}.",
            3, temporales[:5],
        ),
    ]


def _evaluar_front(
    raiz: Path,
    archivos: list[tuple[Path, str]],
    variables: dict[str, int] | None = None,
    contexto: str = CONTEXTO_POR_DEFECTO,
) -> list[dict[str, Any]]:
    valores = {**VARIABLES_POR_DEFECTO, **(variables or {})}
    max_inline = valores["limite_inline_max"]
    limite_asset_kb = valores["limite_asset_kb"]
    archivos_front = [(r, rel) for r, rel in archivos if r.suffix.lower() in _EXTENSIONES_FRONT]
    if not archivos_front:
        return [
            _pregunta(
                "front_tokens_css", "front", "front",
                "Existen variables/tokens CSS definidos?",
                True, "Proyecto sin capa frontend detectada (no aplica penalizacion).", "", 3, [],
            ),
            _pregunta(
                "front_sin_inline_excesivo", "front", "front",
                "El frontend evita estilos inline excesivos?",
                True, "Sin archivos frontend.", "", 3, [],
            ),
            _pregunta(
                "front_accesibilidad", "front", "front",
                "Se usan atributos de accesibilidad (aria-, alt, htmlFor)?",
                True, "Sin archivos frontend.", "", 4, [],
            ),
            _pregunta(
                "front_tooling", "front", "front",
                "Existe configuracion de TypeScript o linter en UI?",
                True, "Sin archivos frontend.", "", 3, [],
            ),
            _pregunta(
                "front_componentes_compartidos", "front", "front",
                "Existen componentes reutilizables separados?",
                True, "Sin archivos frontend.", "", 4, [],
            ),
            _pregunta(
                "front_manejo_errores", "front", "front",
                "La UI contempla estados o alertas de error?",
                True, "Sin archivos frontend.", "", 3, [],
            ),
            _pregunta(
                "front_responsive", "front", "front",
                "La interfaz contempla reglas responsive (@media o breakpoints)?",
                True, "Sin archivos frontend.", "", 3, [],
            ),
            _pregunta(
                "front_carga_diferida", "front", "front",
                "El frontend usa carga diferida o code splitting?",
                True, "Sin archivos frontend.", "", 3, [],
            ),
            _pregunta(
                "front_optimizacion_assets_y_imports", "front", "front",
                "El frontend evita imports pesados sin tree-shaking y assets > 500 KB?",
                True, "Sin archivos frontend.", "", 3, [],
            ),
            _pregunta(
                "front_seo_metadatos", "front", "front",
                "La app web incluye titulo y metadatos SEO/viewport?",
                True, "Sin archivos frontend.", "", 2, [],
            ),
            _pregunta(
                "front_estado_y_routing", "front", "front",
                "La UI contempla gestion de estado/rutas y estados de carga/vacio?",
                True, "Sin archivos frontend.", "", 3, [],
            ),
            _pregunta(
                "front_i18n", "front", "front",
                "La UI contempla internacionalizacion (libreria i18n, Intl o idioma declarado)?",
                True, "Sin archivos frontend.", "", 2, [],
            ),
            _pregunta(
                "front_pruebas_ui", "front", "front",
                "La UI tiene pruebas automatizadas (vitest, jest, playwright, cypress o archivos .test/.spec)?",
                True, "Sin archivos frontend.", "", 3, [],
            ),
        ]

    tokens_ev = _buscar_patron(archivos_front, _RE_VAR_CSS, {".css", ".scss", ".html"})
    inline_ev = _estilos_inline_estaticos(archivos_front, {".tsx", ".jsx", ".html", ".htm", ".vue", ".svelte"}, limite=max_inline + 1)
    a11y_ev = _buscar_patron(archivos_front, _RE_A11Y, {".tsx", ".jsx", ".html", ".htm", ".vue", ".svelte"})
    err_ev = _buscar_patron(archivos_front, _RE_ERROR_UI, {".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte"})
    resp_ev = _buscar_patron(archivos_front, _RE_RESPONSIVE, {".css", ".scss", ".tsx", ".jsx", ".html"})
    carga_ev = _buscar_patron(
        archivos_front,
        _RE_CARGA_DIFERIDA,
        {".tsx", ".jsx", ".ts", ".js", ".html", ".vue", ".svelte"},
    )
    archivos_html = [rel for r, rel in archivos_front if r.suffix.lower() in {".html", ".htm"}]
    seo_title_ev = _buscar_patron(archivos_front, _RE_SEO_TITLE, {".html", ".htm", ".tsx", ".jsx", ".ts", ".js"})
    seo_meta_ev = _buscar_patron(archivos_front, _RE_SEO_META, {".html", ".htm", ".tsx", ".jsx", ".ts", ".js"})
    seo_ok = (not archivos_html) or (bool(seo_title_ev) and bool(seo_meta_ev))
    seo_ev = list(dict.fromkeys(seo_title_ev + seo_meta_ev))[:5]

    ext_ui_script = {".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte"}
    tiene_ui_script = any(r.suffix.lower() in ext_ui_script and not _es_archivo_test(rel) for r, rel in archivos_front)
    estado_ev = _buscar_patron(archivos_front, _RE_ROUTING_O_ESTADO, ext_ui_script, excluir_tests=True)
    carga_vacio_ev = _buscar_patron(archivos_front, _RE_CARGA_O_VACIO, ext_ui_script, excluir_tests=True)
    estado_ok = (not tiene_ui_script) or (bool(estado_ev) and bool(carga_vacio_ev))
    estado_routing_ev = list(dict.fromkeys(estado_ev + carga_vacio_ev))[:5]
    pruebas_ui_ev = [
        rel
        for r, rel in archivos_front
        if r.suffix.lower() in ext_ui_script
        and "fixtures" not in rel.lower().replace("\\", "/").split("/")
        and (
            re.search(r"\.(?:test|spec)\.", Path(rel).name, re.IGNORECASE)
            or {"__tests__", "e2e"} & set(rel.lower().replace("\\", "/").split("/"))
        )
    ]
    pruebas_ui_ev += _buscar_patron(
        [(r, rel) for r, rel in archivos if Path(rel).name == "package.json"], _RE_PRUEBAS_UI
    )
    i18n_ev = _buscar_patron(archivos_front, _RE_I18N, ext_ui_script | {".html", ".htm"}, excluir_tests=True)
    imports_pesados_ev = _buscar_patron(
        archivos_front,
        _RE_IMPORT_PESADO_FRONT,
        {".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte"},
        excluir_tests=True,
    )
    assets_pesados_ev: list[str] = []
    for ruta, rel in archivos:
        rel_norm = rel.replace("\\", "/").lower()
        en_carpeta_assets = (
            rel_norm.startswith("public/")
            or "/public/" in rel_norm
            or rel_norm.startswith("assets/")
            or "/assets/" in rel_norm
        )
        if not en_carpeta_assets or ruta.suffix.lower() not in _EXTENSIONES_ASSETS_ESTATICOS:
            continue
        try:
            tam = ruta.stat().st_size
        except OSError:
            continue
        if tam > limite_asset_kb * 1024:
            assets_pesados_ev.append(f"{rel} ({tam // 1024} KB)")
            if len(assets_pesados_ev) >= 8:
                break
    # En un proyecto interno/local los assets viajan empaquetados, no por red lenta: el peso no es error (ver criterios_limites_pisa.md).
    opt_ev = imports_pesados_ev + ([] if contexto == "interno" else assets_pesados_ev)
    libs_dominio_ev = _buscar_patron(
        archivos_front, _RE_IMPORT_LIB_DOMINIO, {".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte"}, excluir_tests=True
    )

    tooling_ev = [
        rel
        for _, rel in archivos
        if Path(rel).name in {"tsconfig.json", "eslint.config.js", "eslint.config.mjs", ".eslintrc.json", "biome.json"}
    ]
    comp_ev = [
        rel
        for _, rel in archivos_front
        if any(seg in rel.lower() for seg in ("/base/", "/components/", "/shared/", "/ui/"))
        and Path(rel).suffix.lower() in {".tsx", ".jsx", ".vue", ".svelte"}
    ]

    return [
        _pregunta(
            "front_tokens_css", "front", "front",
            "Existen variables/tokens CSS definidos para mantener consistencia visual?",
            bool(tokens_ev),
            "Tokens CSS (--*) detectados.",
            "No se detectaron variables CSS (--*) en estilos.",
            4, tokens_ev[:5],
        ),
        _pregunta(
            "front_sin_inline_excesivo", "front", "front",
            f"Se evitan estilos inline excesivos (<= {max_inline} ocurrencias)?",
            len(inline_ev) <= max_inline,
            "Uso controlado de estilos inline.",
            f"Exceso de estilos inline ({len(inline_ev)}+ ocurrencias).",
            3, inline_ev[:5],
        ),
        _pregunta(
            "front_accesibilidad", "front", "front",
            "Se incluyen atributos de accesibilidad (aria-*, alt, htmlFor)?",
            bool(a11y_ev),
            "Atributos de accesibilidad presentes.",
            "No se detectaron atributos aria-*, alt ni htmlFor.",
            4, a11y_ev[:5],
        ),
        _pregunta(
            "front_tooling", "front", "front",
            "Esta configurado tsconfig.json o linter de frontend?",
            bool(tooling_ev),
            "Configuracion de tipado/lint UI presente.",
            "Falta tsconfig.json o configuracion de linter UI.",
            3, tooling_ev[:4],
        ),
        _pregunta(
            "front_componentes_compartidos", "front", "front",
            "Se organizan componentes reutilizables (Base/, components/, shared/)?",
            bool(comp_ev),
            "Componentes reutilizables detectados.",
            "Falta separacion en componentes reutilizables.",
            4, comp_ev[:5],
        ),
        _pregunta(
            "front_manejo_errores", "front", "front",
            "La interfaz maneja y muestra errores (role='alert', catch, estados de error)?",
            bool(err_ev),
            "Manejo de errores en UI detectado.",
            "No se detecto manejo explicito de errores en UI.",
            3, err_ev[:5],
        ),
        _pregunta(
            "front_responsive", "front", "front",
            "Se contemplan estilos responsive (@media o utilidades responsive)?",
            bool(resp_ev),
            "Reglas responsive detectadas.",
            "Sin media queries ni breakpoints responsive detectados.",
            3, resp_ev[:5],
        ),
        _pregunta(
            "front_carga_diferida", "front", "front",
            "Se utiliza carga diferida o code splitting (lazy, Suspense, dynamic, import(), loading='lazy')?",
            bool(carga_ev),
            "Uso de carga diferida o code splitting detectado.",
            "No se detecto carga diferida (React.lazy, Suspense, dynamic, import(), loading='lazy' o fetchPriority).",
            3, carga_ev[:5],
        ),
        _pregunta(
            "front_optimizacion_assets_y_imports", "front", "front",
            f"Se evitan imports pesados sin tree-shaking (lodash/moment) y assets estaticos > {limite_asset_kb} KB?",
            not opt_ev,
            f"Sin imports pesados sin tree-shaking ni assets sobredimensionados (> {limite_asset_kb} KB).",
            f"Se detectaron imports pesados o assets > {limite_asset_kb} KB ({len(opt_ev)} hallazgos).",
            3, opt_ev[:5],
        ),
        _pregunta(
            "front_libs_dominio_lazy", "front", "front",
            "Las librerias de graficos, editores y mapas (chart.js, echarts, monaco, codemirror, leaflet, mapbox) se cargan de forma diferida?",
            not libs_dominio_ev or contexto == "interno",
            "Sin importaciones estaticas de librerias pesadas de dominio." if not libs_dominio_ev else "Importadas de forma estatica, aceptado porque el perfil declara un proyecto interno/local.",
            "Importacion estatica de una libreria pesada de dominio: cargarla con import() o lazy() fuera del chunk inicial.",
            2, libs_dominio_ev[:5],
        ),
        _pregunta(
            "front_seo_metadatos", "front", "front",
            "El HTML o punto de entrada incluye titulo y metadatos SEO/viewport?",
            seo_ok,
            "Titulo y metadatos SEO/viewport detectados." if archivos_html else "Sin documento HTML de entrada; metadatos no requeridos.",
            "Falta <title> o <meta name='description'|'viewport'> en el HTML de entrada.",
            2, seo_ev,
        ),
        _pregunta(
            "front_estado_y_routing", "front", "front",
            "La UI contempla gestion de estado/routing y estados explicitos de carga o vacio?",
            estado_ok,
            "Gestion de estado/routing y estados de carga/vacio detectados." if tiene_ui_script else "Sin scripts UI interactivos.",
            "Falta gestion explicita de estado/routing o estados de carga/vacio en componentes UI.",
            3, estado_routing_ev,
        ),
        _pregunta(
            "front_i18n", "front", "front",
            "La UI contempla internacionalizacion (libreria i18n, Intl/toLocale*String o <html lang>)?",
            (not tiene_ui_script) or bool(i18n_ev),
            "Internacionalizacion o idioma declarado detectado." if tiene_ui_script else "Sin scripts UI interactivos.",
            "No se detecto libreria i18n, Intl/toLocale*String ni <html lang>.",
            2, i18n_ev[:5],
        ),
        _pregunta(
            "front_pruebas_ui", "front", "front",
            "La UI tiene pruebas automatizadas (vitest, jest, playwright, cypress o archivos .test/.spec)?",
            (not tiene_ui_script) or bool(pruebas_ui_ev),
            "Pruebas de UI detectadas." if tiene_ui_script else "Sin scripts UI interactivos.",
            "No se detectaron pruebas de UI (runner en package.json ni archivos .test/.spec).",
            3, pruebas_ui_ev[:5],
        ),
    ]


def _evaluar_dependencias_fijadas(
    archivos: list[tuple[Path, str]],
    manifiestos: list[str],
) -> tuple[bool, str, str, list[str]]:
    """Valida presencia de lockfiles o versiones acotadas en manifiestos."""
    if not manifiestos:
        return True, "Sin manifiestos de dependencias para validar.", "", []

    lockfiles = [rel for _, rel in archivos if Path(rel).name in _LOCKFILES_DEPENDENCIAS]
    if lockfiles:
        return (
            True,
            f"Dependencias respaldadas por lockfile ({', '.join(lockfiles[:3])}).",
            "",
            lockfiles[:5],
        )

    manifiestos_set = set(manifiestos)
    sin_fijar: list[str] = []
    for ruta, rel in archivos:
        if rel not in manifiestos_set:
            continue
        nombre = Path(rel).name
        if nombre == "requirements.txt":
            for raw in ruta.read_text(encoding="utf-8", errors="ignore").splitlines():
                linea = re.sub(r"(?:^|\s+)#.*$", "", raw.strip()).strip()
                if not linea or linea.startswith(("-r", "--")):
                    continue
                if not _RE_ESPECIFICADOR_PIP.search(linea) or re.search(r"==\s*\*", linea):
                    sin_fijar.append(f"{rel}: {linea}")
        elif nombre == "package.json":
            try:
                datos = json.loads(ruta.read_text(encoding="utf-8", errors="ignore"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(datos, dict):
                continue
            for seccion in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
                deps = datos.get(seccion)
                if not isinstance(deps, dict):
                    continue
                for pkg, ver in deps.items():
                    if not isinstance(ver, str):
                        continue
                    if ver.strip().lower() in {"*", "latest", ""}:
                        sin_fijar.append(f"{rel}: {pkg}@{ver}")

    if sin_fijar:
        return (
            False,
            "",
            f"Dependencias sin version fijada o con comodines abiertos: {', '.join(sin_fijar[:4])}.",
            sin_fijar[:5],
        )
    return (
        True,
        "Dependencias en manifiestos con versiones acotadas sin comodines abiertos.",
        "",
        manifiestos[:4],
    )


def _evaluar_back(raiz: Path, archivos: list[tuple[Path, str]], contexto: str = CONTEXTO_POR_DEFECTO) -> list[dict[str, Any]]:
    tests_ev = [rel for _, rel in archivos if _es_archivo_test(rel)]
    manifiestos = [
        rel
        for _, rel in archivos
        if Path(rel).name in {"requirements.txt", "pyproject.toml", "package.json", "go.mod", "Cargo.toml"}
    ]
    prohibidas: list[str] = []
    for carpeta, subcarpetas, _ in os.walk(raiz):
        subcarpetas[:] = sorted(d for d in subcarpetas if d not in _CARPETAS_IGNORADAS)
        for d in subcarpetas:
            if d.lower() in _CARPETAS_PROHIBIDAS:
                prohibidas.append((Path(carpeta) / d).relative_to(raiz).as_posix())

    valid_ev = _buscar_patron(archivos, _RE_VALIDACION_BACK, _EXTENSIONES_BACK | {".ts", ".js"}, excluir_tests=True)
    err_ev = _buscar_patron(archivos, _RE_ERRORES_BACK, _EXTENSIONES_BACK | {".ts", ".js"}, excluir_tests=True)

    dirs_n1 = {p.name.lower() for p in raiz.iterdir() if p.is_dir() and p.name not in _CARPETAS_IGNORADAS}
    capas_ok = (
        {"api", "modulos", "backend"} <= dirs_n1
        or {"routes", "services", "repositories"} <= dirs_n1
        or {"domain", "application", "adapters"} <= dirs_n1
        or len(dirs_n1 & {"api", "backend", "modulos", "src", "app", "server", "services"}) >= 2
    )
    capas_ev = sorted(d + "/" for d in dirs_n1 if d in {"api", "modulos", "backend", "routes", "services", "repositories", "domain", "application", "adapters", "src"})

    lint_back_ev = [
        rel
        for _, rel in archivos
        if Path(rel).name in {"pyproject.toml", "ruff.toml", ".ruff.toml", "mypy.ini", ".golangci.yml", "pytest.ini"}
    ]

    ext_bd = _EXTENSIONES_BACK | {".sql", ".ts", ".js"}
    http_server_ev = _buscar_patron(archivos, _RE_HTTP_SERVER_STDLIB, {".py"}, excluir_tests=True)
    usa_fastify = bool(_buscar_patron(archivos, _RE_FASTIFY, {".js", ".ts", ".mjs", ".cjs"}, excluir_tests=True, limite=1))
    fastify_logger_ok = (not usa_fastify) or bool(
        _buscar_patron(archivos, _RE_FASTIFY_LOGGER, {".js", ".ts", ".mjs", ".cjs"}, excluir_tests=True, limite=1)
    )
    myisam_ev = _buscar_patron(archivos, _RE_MYISAM, ext_bd, excluir_tests=True, ignorar_comentarios=True)
    select_asterisco_ev = _select_asterisco_en_listados(archivos, ext_bd)
    archivos_sql = [rel for _, rel in archivos if Path(rel).suffix.lower() == ".sql" and not _es_archivo_test(rel)]
    tablas_ev = _buscar_patron(
        archivos, _RE_CREATE_TABLE, ext_bd, excluir_tests=True, limite=3, ignorar_comentarios=True
    )
    tiene_bd = bool(archivos_sql or tablas_ev)
    indices_pag_ev = (
        _buscar_patron(archivos, _RE_INDICE_O_PAGINACION, ext_bd, excluir_tests=True, ignorar_comentarios=True)
        if tiene_bd
        else []
    )
    indices_ok = (not tiene_bd) or bool(indices_pag_ev)
    migraciones_ev = [
        rel for _, rel in archivos if re.search(r"(?:^|/)(?:migrations|migraciones)/", rel.replace("\\", "/"), re.IGNORECASE)
    ] + (
        _buscar_patron(archivos, _RE_MIGRACIONES, ext_bd, excluir_tests=True, ignorar_comentarios=True)
        if tiene_bd
        else []
    )
    migraciones_ok = (not tiene_bd) or bool(migraciones_ev)
    respaldo_ev = (
        _buscar_patron(archivos, _RE_RESPALDO_BD, ext_bd | {".sh", ".ps1", ".yml", ".yaml"}, excluir_tests=True, ignorar_comentarios=True)
        if tiene_bd
        else []
    )
    respaldo_ok = (not tiene_bd) or bool(respaldo_ev)
    auditoria_deps_ev = [
        rel
        for _, rel in archivos
        if Path(rel).name in _ARCHIVOS_ACTUALIZACION_DEPS
    ]
    # .github suele quedar fuera del recorrido: se leen aparte workflows y dependabot.
    dir_github = raiz / ".github"
    if dir_github.is_dir():
        for p in sorted(dir_github.rglob("*")):
            if not p.is_file():
                continue
            rel_gh = p.relative_to(raiz).as_posix()
            if p.name in _ARCHIVOS_ACTUALIZACION_DEPS:
                auditoria_deps_ev.append(rel_gh)
            elif p.suffix.lower() in {".yml", ".yaml"} and any(
                _RE_AUDITORIA_DEPS.search(linea) for linea in _leer_lineas_seguras(p)
            ):
                auditoria_deps_ev.append(rel_gh)
    auditoria_deps_ev += _buscar_patron(
        archivos, _RE_AUDITORIA_DEPS, {".yml", ".yaml", ".sh", ".ps1", ".json", ".toml"}, excluir_tests=True, ignorar_comentarios=True
    )
    auditoria_deps_ev = list(dict.fromkeys(auditoria_deps_ev))
    auditoria_deps_ok = (not manifiestos) or bool(auditoria_deps_ev)
    dep_ok, dep_msg_ok, dep_msg_fail, dep_ev = _evaluar_dependencias_fijadas(archivos, manifiestos)
    tiene_back = any(r.suffix.lower() in _EXTENSIONES_BACK and not _es_archivo_test(rel) for r, rel in archivos)
    obs_ev = (
        _buscar_patron(
            archivos,
            _RE_OBSERVABILIDAD,
            _EXTENSIONES_BACK | {".ts", ".js"},
            excluir_tests=True,
            ignorar_comentarios=True,
        )
        if tiene_back
        else []
    )
    obs_ok = (not tiene_back) or bool(obs_ev)
    metricas_ev = (
        _buscar_patron(
            archivos, _RE_METRICAS, _EXTENSIONES_BACK | {".ts", ".js"}, excluir_tests=True, ignorar_comentarios=True
        )
        if tiene_back
        else []
    )
    metricas_ok = (not tiene_back) or bool(metricas_ev)
    cicd_ev = [
        rel
        for _, rel in archivos
        if Path(rel).name in _ARCHIVOS_CICD or rel.startswith(".github/workflows/")
    ]
    workflows_dir = raiz / ".github" / "workflows"
    if not cicd_ev and workflows_dir.is_dir():
        cicd_ev = [
            p.relative_to(raiz).as_posix()
            for p in sorted(workflows_dir.iterdir())
            if p.is_file() and p.suffix.lower() in {".yml", ".yaml"}
        ]

    return [
        _pregunta(
            "back_tests", "back", "back",
            "Existen tests automatizados en el proyecto?",
            bool(tests_ev),
            f"Tests automatizados presentes ({len(tests_ev)} archivos).",
            "No se detectaron archivos de test.",
            5, tests_ev[:5],
        ),
        _pregunta(
            "back_manifiesto", "back", "back",
            "Existe manifiesto de dependencias (requirements.txt, pyproject.toml, package.json, go.mod)?",
            bool(manifiestos),
            "Manifiesto de dependencias presente.",
            "Falta manifiesto de dependencias.",
            4, manifiestos[:4],
        ),
        _pregunta(
            "back_sin_carpetas_prohibidas", "back", "back",
            "El proyecto evita carpetas genericas prohibidas (utils/, helpers/, common/, misc/)?",
            not prohibidas,
            "Sin carpetas genericas prohibidas.",
            f"Carpetas prohibidas detectadas: {', '.join(prohibidas[:4])}.",
            4, prohibidas[:5],
        ),
        _pregunta(
            "back_validacion_esquemas", "back", "back",
            "Se validan entradas con esquemas tipados (Pydantic, Zod, dataclass, etc.)?",
            bool(valid_ev),
            "Validacion de esquemas detectada.",
            "No se detectaron modelos/esquemas de validacion en backend.",
            4, valid_ev[:5],
        ),
        _pregunta(
            "back_manejo_errores", "back", "back",
            "Existe manejo centralizado o estructurado de errores en backend?",
            bool(err_ev),
            "Manejo de errores detectado en backend.",
            "No se detectaron manejadores de excepciones en backend.",
            3, err_ev[:5],
        ),
        _pregunta(
            "back_separacion_capas", "back", "back",
            "Existe separacion clara de capas (ej. Api/Modulos/Backend)?",
            capas_ok,
            "Separacion de capas detectada.",
            "Estructura plana sin separacion clara de capas.",
            4, capas_ev[:5],
        ),
        _pregunta(
            "back_lint_o_tipos", "back", "back",
            "Existe configuracion de linter o pruebas/tipado (ruff, pytest, mypy)?",
            bool(lint_back_ev),
            "Configuracion de calidad backend presente.",
            "Falta pyproject.toml, ruff.toml o pytest.ini.",
            3, lint_back_ev[:4],
        ),
        _pregunta(
            "back_consultas_sin_select_asterisco", "back", "back",
            "Los listados SQL del backend evitan SELECT * (columnas explicitas)?",
            not select_asterisco_ev,
            "Sin listados con SELECT * en codigo backend/SQL.",
            f"Se detectaron listados con SELECT * ({len(select_asterisco_ev)} hallazgos); especificar columnas explicitas (leer una fila por id esta exento).",
            3, select_asterisco_ev[:5],
        ),
        _pregunta(
            "back_indices_o_paginacion", "back", "back",
            "El esquema o consultas BD contemplan indices (CREATE INDEX/index=True/@@index) o paginacion (LIMIT)?",
            indices_ok,
            "Indices/paginacion presentes en BD." if tiene_bd else "Sin archivos .sql ni CREATE TABLE; chequeo de indices/paginacion no aplica.",
            "Se detecto esquema/consultas BD sin indices ni paginacion (LIMIT).",
            3, indices_pag_ev[:5] if tiene_bd else [],
        ),
        _pregunta(
            "back_migraciones", "back", "back",
            "El esquema BD se versiona con migraciones (carpeta migrations/, alembic, PRAGMA user_version, schema_version)?",
            migraciones_ok,
            "Migraciones o version de esquema detectadas." if tiene_bd else "Sin BD detectada; chequeo de migraciones no aplica.",
            "Hay esquema BD sin migraciones versionadas (ALTER TABLE ad hoc sin control de version).",
            2, migraciones_ev[:5] if tiene_bd else [],
        ),
        _pregunta(
            "back_respaldos", "back", "back",
            "Existe un mecanismo de respaldo de la BD (Connection.backup, VACUUM INTO, pg_dump, mysqldump)?",
            respaldo_ok,
            "Mecanismo de respaldo de BD detectado." if tiene_bd else "Sin BD detectada; chequeo de respaldos no aplica.",
            "Hay BD pero no se detecto ningun mecanismo de respaldo.",
            2, respaldo_ev[:5] if tiene_bd else [],
        ),
        _pregunta(
            "back_auditoria_dependencias", "back", "back",
            "Hay auditoria o actualizacion automatica de dependencias (pip-audit, npm audit, osv-scanner, dependabot, renovate)?",
            auditoria_deps_ok,
            "Auditoria o actualizacion de dependencias detectada." if manifiestos else "Sin manifiestos; chequeo de auditoria de dependencias no aplica.",
            "Hay manifiestos de dependencias pero no se detecto auditoria de vulnerabilidades ni dependabot/renovate.",
            2, auditoria_deps_ev[:5] if manifiestos else [],
        ),
        _pregunta(
            "back_dependencias_fijadas", "back", "back",
            "Las dependencias cuentan con lockfile o versiones acotadas sin comodines abiertos?",
            dep_ok,
            dep_msg_ok,
            dep_msg_fail,
            3, dep_ev,
        ),
        _pregunta(
            "back_observabilidad_logs", "back", "back",
            "El backend usa logging estructurado o logger configurado?",
            obs_ok,
            "Logging configurado detectado en backend." if tiene_back else "Sin codigo backend para evaluar observabilidad.",
            "No se detecto uso de logger configurado (logging, structlog, pino, winston, slog).",
            3, obs_ev[:5] if tiene_back else [],
        ),
        _pregunta(
            "back_metricas_trazas", "back", "back",
            "El backend expone metricas o trazas (endpoint /metrics, prometheus, opentelemetry, statsd, sentry)?",
            metricas_ok,
            "Metricas o trazas detectadas en backend." if tiene_back else "Sin codigo backend para evaluar metricas.",
            "No se detectaron metricas ni trazas (endpoint /metrics, prometheus_client, opentelemetry, statsd, sentry_sdk).",
            2, metricas_ev[:5] if tiene_back else [],
        ),
        _pregunta(
            "back_http_server_produccion", "back", "back",
            "El proyecto evita http.server de la libreria estandar de Python como servidor en produccion?",
            not http_server_ev or contexto == "interno",
            "Sin http.server en uso." if not http_server_ev else "Usa http.server, aceptado porque el perfil declara un proyecto interno/local.",
            "Usa http.server (solo controles basicos de seguridad segun la documentacion de Python); usar un servidor de produccion o declarar contexto interno en el perfil.",
            3, http_server_ev[:5],
        ),
        _pregunta(
            "back_fastify_logger", "back", "back",
            "Si se usa Fastify, el logger (Pino) esta activado con logger: true o loggerInstance?",
            fastify_logger_ok,
            "Fastify con logger activado." if usa_fastify else "No se usa Fastify; no aplica.",
            "Fastify trae el logger desactivado por defecto (logger: false); activarlo en la creacion del servidor.",
            2, [],
        ),
        _pregunta(
            "back_mysql_innodb", "back", "back",
            "Las tablas MySQL evitan el motor MyISAM (sin claves foraneas ni transacciones)?",
            not myisam_ev,
            "Sin tablas MyISAM.",
            "Hay tablas con ENGINE=MyISAM; usar InnoDB.",
            2, myisam_ev[:5],
        ),
        _pregunta(
            "back_cicd_despliegue", "back", "back",
            "Existe pipeline CI/CD o configuracion reproducible de despliegue?",
            bool(cicd_ev),
            "Configuracion CI/CD o despliegue reproducible detectada.",
            "Falta pipeline CI/CD (.github/workflows, .gitlab-ci.yml) o manifiesto de despliegue (Dockerfile/compose).",
            2, cicd_ev[:4],
        ),
    ]


def _evaluar_seguridad(raiz: Path, archivos: list[tuple[Path, str]]) -> list[dict[str, Any]]:
    # Pilar Documentacion (OWASP ASVS: gestion de secretos y configuracion)
    gitignore = raiz / ".gitignore"
    gi_ok = False
    if gitignore.is_file():
        gi_txt = gitignore.read_text(encoding="utf-8", errors="ignore").lower()
        gi_ok = ".env" in gi_txt and (".db" in gi_txt or "*.db" in gi_txt or ".sqlite" in gi_txt)

    secretos_ev = _buscar_patron(archivos, _RE_SECRETO_HARDCODED, _EXTENSIONES_CODIGO, excluir_tests=True)
    claves_expuestas = [
        rel
        for _, rel in archivos
        if (Path(rel).name == ".env" or Path(rel).suffix.lower() in {".pem", ".key"})
        and not rel.startswith("Datos/")
    ]

    # Pilar Front (OWASP ASVS: XSS, DOM seguro)
    xss_ev = _buscar_patron(archivos, _RE_XSS_FRONT, _EXTENSIONES_FRONT, excluir_tests=True)
    href_js_ev = _buscar_patron(archivos, _RE_HREF_JS, _EXTENSIONES_FRONT, excluir_tests=True)
    doc_write_ev = _buscar_patron(archivos, _RE_DOC_WRITE, _EXTENSIONES_FRONT, excluir_tests=True)

    enlaces_inseguros: list[str] = []
    for ruta, rel in archivos:
        if ruta.suffix.lower() not in _EXTENSIONES_FRONT or _es_archivo_test(rel):
            continue
        for idx, linea in enumerate(_leer_lineas_seguras(ruta), start=1):
            if _RE_TARGET_BLANK.search(linea) and not _RE_REL_SEGURO.search(linea):
                enlaces_inseguros.append(f"{rel}:{idx}")
                if len(enlaces_inseguros) >= 5:
                    break
        if len(enlaces_inseguros) >= 5:
            break

    # Pilar Back (OWASP ASVS: ejecucion, SQLi, CORS, Path Traversal)
    exec_ev = _buscar_patron(archivos, _RE_EXEC_INSEGURA_BACK, _EXTENSIONES_BACK, excluir_tests=True)
    sql_ev = _buscar_patron(archivos, _RE_SQL_FSTRING, _EXTENSIONES_BACK, excluir_tests=True)

    cors_inseguro: list[str] = []
    tiene_resolve = bool(_buscar_patron(archivos, _RE_PATH_RESOLVE, _EXTENSIONES_BACK, excluir_tests=True))
    usa_rutas_archivo = bool(_buscar_patron(archivos, re.compile(r"\bPath\s*\("), _EXTENSIONES_BACK, excluir_tests=True))
    for ruta, rel in archivos:
        if ruta.suffix.lower() not in _EXTENSIONES_BACK or _es_archivo_test(rel):
            continue
        txt = "\n".join(_leer_lineas_seguras(ruta))
        if _RE_CORS_WILDCARD.search(txt) and _RE_CORS_CREDS.search(txt):
            cors_inseguro.append(rel)

    rutas_ok = (not usa_rutas_archivo) or tiene_resolve

    mutantes_ev = _buscar_patron(archivos, _RE_RUTA_MUTANTE_BACK, _EXTENSIONES_BACK, excluir_tests=True)
    guardias_ev = (
        _buscar_patron(archivos, _RE_GUARDIA_AUTH_O_ORIGEN, _EXTENSIONES_BACK, excluir_tests=True)
        if mutantes_ev
        else []
    )
    auth_ok = (not mutantes_ev) or bool(guardias_ev)

    return [
        _pregunta(
            "seg_doc_gitignore", "seguridad", "documentacion",
            "El archivo .gitignore ignora .env y bases de datos (.db/.sqlite)?",
            gi_ok,
            ".gitignore protege .env y archivos .db.",
            "Falta .gitignore o no ignora .env y .db.",
            5, [".gitignore"] if gi_ok else [],
        ),
        _pregunta(
            "seg_doc_sin_secretos_repo", "seguridad", "documentacion",
            "El codigo esta libre de API keys, tokens o claves privadas hardcodeadas?",
            not secretos_ev,
            "Sin secretos hardcodeados detectados.",
            "Posibles secretos o claves hardcodeadas en codigo.",
            6, secretos_ev[:5],
        ),
        _pregunta(
            "seg_doc_sin_env_expuesto", "seguridad", "documentacion",
            "No hay archivos .env ni llaves (.pem/.key) expuestas fuera de Datos/?",
            not claves_expuestas,
            "Sin archivos .env o llaves expuestas en el arbol.",
            f"Archivos sensibles expuestos: {', '.join(claves_expuestas[:4])}.",
            4, claves_expuestas[:5],
        ),
        _pregunta(
            "seg_front_sin_xss", "seguridad", "front",
            "El frontend esta libre de dangerouslySetInnerHTML, innerHTML y eval()?",
            not xss_ev,
            "Sin vectores XSS directos en frontend.",
            "Uso inseguro de dangerouslySetInnerHTML, innerHTML o eval().",
            6, xss_ev[:5],
        ),
        _pregunta(
            "seg_front_enlaces_seguros", "seguridad", "front",
            "Los enlaces externos usan rel='noopener' y evitan href='javascript:'?",
            not href_js_ev and not enlaces_inseguros,
            "Enlaces y esquemas de URL seguros.",
            "Enlaces _blank sin noopener o uso de javascript: en href.",
            4, (href_js_ev + enlaces_inseguros)[:5],
        ),
        _pregunta(
            "seg_front_sin_document_write", "seguridad", "front",
            "El frontend evita document.write()?",
            not doc_write_ev,
            "Sin llamadas a document.write().",
            "Uso detectado de document.write().",
            3, doc_write_ev[:5],
        ),
        _pregunta(
            "seg_back_sin_ejecucion_insegura", "seguridad", "back",
            "El backend evita os.system, pickle.loads, yaml.load inseguro y shell=True?",
            not exec_ev,
            "Sin primitivas de ejecucion o deserializacion insegura.",
            "Uso de ejecucion o deserializacion insegura en backend.",
            6, exec_ev[:5],
        ),
        _pregunta(
            "seg_back_sql_parametrizado", "seguridad", "back",
            "Las consultas SQL evitan f-strings (execute(f'...')) y usan parametros?",
            not sql_ev,
            "Consultas SQL sin f-strings interpolados.",
            "SQL construido con f-string detectado (riesgo de SQL injection).",
            6, sql_ev[:5],
        ),
        _pregunta(
            "seg_back_cors_y_rutas", "seguridad", "back",
            "CORS evita '*' con credenciales y las rutas validan traversal (.resolve())?",
            (not cors_inseguro) and rutas_ok,
            "Configuracion CORS y validacion de rutas seguras.",
            "CORS wildcard con credenciales o manejo de rutas sin .resolve().",
            5, cors_inseguro[:4],
        ),
        _pregunta(
            "seg_back_autenticacion_y_roles", "seguridad", "back",
            "Los endpoints mutantes (POST/PUT/PATCH/DELETE) tienen guardias de autenticacion, roles o restriccion de origen?",
            auth_ok,
            "Sin endpoints mutantes detectados." if not mutantes_ev else "Endpoints mutantes con guardias de autenticacion, autorizacion o restriccion de origen.",
            "Hay endpoints mutantes sin guardias de autenticacion/autorizacion ni restriccion de origen.",
            4, guardias_ev[:5] if mutantes_ev else [],
        ),
    ]


def _calcular_puntaje(preguntas: list[dict[str, Any]]) -> int:
    total_peso = sum(int(p["peso"]) for p in preguntas)
    if total_peso <= 0:
        return 100
    ganado = sum(int(p["peso"]) for p in preguntas if p["aprobado"])
    return max(0, min(100, round((ganado / total_peso) * 100)))


_PILA_NPM = {
    "react": "react", "next": "nextjs", "vue": "vue", "nuxt": "nuxt", "svelte": "svelte",
    "@sveltejs/kit": "sveltekit", "@angular/core": "angular", "vite": "vite", "electron": "electron",
    "express": "express", "fastify": "fastify", "@nestjs/core": "nestjs",
}
_PILA_PY = {"fastapi": "fastapi", "django": "django", "flask": "flask"}


def detectar_pila(raiz: Path, archivos: list[tuple[Path, str]]) -> dict[str, list[str]]:
    """Lenguajes, frameworks y motores de BD detectados por manifiestos e imports (solo lectura, sin ejecutar nada)."""
    tecnologias: set[str] = set()
    for ruta, rel in archivos:
        nombre = Path(rel).name.lower()
        if nombre == "package.json":
            try:
                datos = json.loads(ruta.read_text(encoding="utf-8", errors="replace"))
            except ValueError:
                continue
            tecnologias.add("javascript")
            dependencias = {**(datos.get("dependencies") or {}), **(datos.get("devDependencies") or {})}
            tecnologias.update(valor for clave, valor in _PILA_NPM.items() if clave in dependencias)
            if "typescript" in dependencias:
                tecnologias.add("typescript")
        elif nombre.startswith("requirements") or nombre == "pyproject.toml":
            tecnologias.add("python")
            texto = ruta.read_text(encoding="utf-8", errors="replace").lower()
            tecnologias.update(valor for clave, valor in _PILA_PY.items() if re.search(rf"(?<![\w-]){clave}(?![\w-])", texto))
    if _buscar_patron(archivos, _RE_HTTP_SERVER_STDLIB, {".py"}, excluir_tests=True, limite=1):
        tecnologias.update({"python", "http.server"})
    motores = {"sqlite": r"\bsqlite3\b", "postgresql": r"\b(?:psycopg2?|asyncpg)\b", "mysql": r"\b(?:mysql\.connector|pymysql|mysqlclient)\b"}
    for motor, patron in motores.items():
        if _buscar_patron(archivos, re.compile(patron, re.IGNORECASE), {".py", ".js", ".ts"}, excluir_tests=True, limite=1):
            tecnologias.add(motor)
    grupos = {
        "lenguajes": {"python", "javascript", "typescript"},
        "frameworks": set(_PILA_NPM.values()) | set(_PILA_PY.values()),
        "servidores": {"http.server"},
        "bases_de_datos": {"sqlite", "postgresql", "mysql"},
    }
    return {grupo: sorted(tecnologias & miembros) for grupo, miembros in grupos.items()}


def _contexto_del_perfil(perfil: dict[str, Any]) -> str:
    entrada = perfil.get("contexto")
    valor = entrada.get("valor") if isinstance(entrada, dict) else None
    return valor if valor in CONTEXTOS else CONTEXTO_POR_DEFECTO


def _leer_perfil_aprobado(raiz: Path) -> dict[str, Any]:
    """Lee perfil_pisa.json; solo un perfil con estado 'aprobado' y JSON valido altera el examen."""
    archivo = raiz / NOMBRE_PERFIL
    if not archivo.is_file():
        return {}
    try:
        perfil = json.loads(archivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(perfil, dict) or perfil.get("estado") != "aprobado":
        return {}
    return perfil


def _variables_del_perfil(perfil: dict[str, Any]) -> dict[str, int]:
    variables: dict[str, int] = {}
    for nombre, entrada in (perfil.get("variables") or {}).items():
        valor = entrada.get("valor") if isinstance(entrada, dict) else None
        if nombre in VARIABLES_POR_DEFECTO and isinstance(valor, int) and not isinstance(valor, bool) and valor >= 0:
            variables[nombre] = valor
    return variables


def _aplicar_perfil_a_preguntas(preguntas: list[dict[str, Any]], perfil: dict[str, Any]) -> list[dict[str, Any]]:
    """Quita las preguntas que no aplican y ajusta pesos. El eje de seguridad nunca se relaja."""
    ajustes = perfil.get("preguntas") or {}
    resultado: list[dict[str, Any]] = []
    for q in preguntas:
        ajuste = ajustes.get(q["id"])
        if not isinstance(ajuste, dict):
            resultado.append(q)
            continue
        es_suelo = q["eje"] == "seguridad"
        if ajuste.get("aplica") is False and not es_suelo:
            continue
        peso = ajuste.get("peso")
        if isinstance(peso, int) and not isinstance(peso, bool) and peso > 0 and (not es_suelo or peso >= q["peso"]):
            q = {**q, "peso": peso}
        resultado.append(q)
    return resultado


def ejecutar_examen_pisa(
    ruta_destino: Path | str,
    alcance: list[str] | None = None,
    perfil: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Ejecuta el Examen PISA completo (documentacion, front, back y seguridad OWASP ASVS).

    perfil=None usa el perfil_pisa.json aprobado del proyecto si existe; perfil={} fuerza los valores por defecto.
    """
    raiz = Path(ruta_destino).expanduser().resolve()
    if not raiz.exists() or not raiz.is_dir():
        raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {raiz}")

    if perfil is None:
        perfil = _leer_perfil_aprobado(raiz)
    variables = _variables_del_perfil(perfil)
    contexto = _contexto_del_perfil(perfil)

    archivos = _iterar_archivos(raiz, variables.get("limite_archivos_recorrido", VARIABLES_POR_DEFECTO["limite_archivos_recorrido"]))
    por_eje = {
        "documentacion": _evaluar_documentacion(raiz, archivos),
        "front": _evaluar_front(raiz, archivos, variables, contexto),
        "back": _evaluar_back(raiz, archivos, contexto),
        "seguridad": _evaluar_seguridad(raiz, archivos),
    }
    por_eje = {eje: _aplicar_perfil_a_preguntas(lista, perfil) for eje, lista in por_eje.items()}

    alcance_norm = {str(a).strip().lower() for a in (alcance or []) if str(a).strip()}
    if not alcance_norm:
        preguntas = (
            por_eje["documentacion"]
            + por_eje["front"]
            + por_eje["back"]
            + por_eje["seguridad"]
        )
    else:
        preguntas = []
        for eje in ("documentacion", "front", "back"):
            if eje in alcance_norm:
                preguntas.extend(por_eje[eje])
        for q in por_eje["seguridad"]:
            if "seguridad" in alcance_norm or q["pilar_asociado"] in alcance_norm:
                preguntas.append(q)

    seg_eval = [q for q in preguntas if q["eje"] == "seguridad"] or por_eje["seguridad"]
    seguridad_por_pilar = {
        pilar: _calcular_puntaje([q for q in por_eje["seguridad"] if q["pilar_asociado"] == pilar])
        for pilar in ("documentacion", "front", "back")
    }
    aprobadas = sum(1 for q in preguntas if q["aprobado"])
    reprobadas = len(preguntas) - aprobadas

    return {
        "puntaje_pisa": _calcular_puntaje(preguntas),
        "puntaje_seguridad": _calcular_puntaje(seg_eval),
        "seguridad_por_pilar": seguridad_por_pilar,
        "total_preguntas": len(preguntas),
        "aprobadas": aprobadas,
        "reprobadas": reprobadas,
        "perfil_aplicado": bool(perfil),
        "contexto": contexto,
        "pila": detectar_pila(raiz, archivos),
        "preguntas": preguntas,
    }
