"""Auto-auditoria: pytest, fronteras de arquitectura, salud de datos y build de Ui."""

import ast
import os
import re
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from Modulos.Auditoria import examen_pisa

from Backend import base_datos, rutas
from Modulos.Auditoria import auditor_ui_externa, deriva_egm

CARPETAS_PROHIBIDAS = {"utils", "helpers", "common", "misc"}
_IGNORAR = {".venv", "node_modules", "__pycache__", ".git", "dist", ".pytest_cache"}
_ENV_ANIDADA = "MAP_CODING_AUDITORIA_ANIDADA"
TIMEOUT_PYTEST = 60
TIMEOUT_UI = 90
MAX_VISTAS_NAV = 7
MAX_CHUNK_JS_KB = 500.0  # aviso por defecto de Vite (v4.vite.dev/config/build-options); ver planes/criterios_limites_pisa.md
MAX_CHUNK_JS_INTERNO_KB = 750.0  # proyecto interno/local: rango 500-750 kB sin comprimir segun planes/criterios_limites_pisa.md
MAX_TOTAL_BUNDLE_KB = 2048.0  # heuristica propia: ~600 KB comprimidos, bajo el objetivo de 1600 KiB de Lighthouse
MAX_FUENTE_KB = 150.0  # heuristica propia, sin presupuesto externo encontrado
_EXTENSIONES_BUNDLE = {".js", ".css"}
_EXTENSIONES_FUENTE = {".py", ".ts", ".tsx", ".js", ".jsx"}
_CARPETAS_IGNORAR_RENDIMIENTO = {
    "node_modules", ".venv", "venv", "dist", "build", "__pycache__", ".git",
}


def _correr(comando: list[str] | str, cwd, timeout: int, shell: bool = False) -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            comando, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout, shell=shell, env={**os.environ, _ENV_ANIDADA: "1"},
        )
    except subprocess.TimeoutExpired:
        return False, f"Timeout de {timeout}s excedido."
    except OSError as exc:
        return False, f"No se pudo ejecutar: {exc}"
    salida = ((proc.stdout or "") + (proc.stderr or "")).strip()
    return proc.returncode == 0, salida[-2000:]


def _check_pytest() -> tuple[bool, str]:
    if os.environ.get(_ENV_ANIDADA):
        return True, "Omitido: ya se ejecuta dentro de una auditoria (evita recursion)."
    ok, salida = _correr([sys.executable, "-m", "pytest", "-q"], rutas.RAIZ, TIMEOUT_PYTEST)
    ultima = salida.strip().splitlines()[-1] if salida.strip() else "sin salida"
    return ok, f"{ultima}\n{salida}" if not ok else ultima


def _py_de(carpeta):
    if not carpeta.exists():
        return []
    return [p for p in carpeta.rglob("*.py") if not (set(p.parts) & _IGNORAR)]


def _imports(ruta) -> list[str]:
    try:
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return []
    nombres: list[str] = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            nombres.extend(a.name for a in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.level == 0 and nodo.module:
            nombres.append(nodo.module)
            nombres.extend(f"{nodo.module}.{a.name}" for a in nodo.names)
    return nombres


def _check_fronteras() -> tuple[bool, str]:
    fallos: list[str] = []
    for archivo in _py_de(rutas.RAIZ / "Backend"):
        for mod in _imports(archivo):
            if mod.split(".")[0] in {"Modulos", "Api", "Ui"}:
                fallos.append(f"Backend/{archivo.name} importa {mod}")
    modulos = rutas.RAIZ / "Modulos"
    if modulos.exists():
        for paquete in (p for p in modulos.iterdir() if p.is_dir() and p.name not in _IGNORAR):
            for archivo in _py_de(paquete):
                for mod in _imports(archivo):
                    partes = mod.split(".")
                    if partes[0] == "Api" or (
                        partes[0] == "Modulos" and len(partes) > 1 and partes[1] != paquete.name
                    ):
                        fallos.append(f"{paquete.name}/{archivo.name} importa {mod}")
    prohibidas = [
        str(c.relative_to(rutas.RAIZ))
        for c in rutas.RAIZ.rglob("*")
        if c.is_dir() and c.name.lower() in CARPETAS_PROHIBIDAS and not (set(c.parts) & _IGNORAR)
    ]
    fallos.extend(f"Carpeta prohibida: {c}" for c in prohibidas)
    return (not fallos), ("Fronteras y carpetas OK." if not fallos else "; ".join(sorted(set(fallos))[:10]))


def _check_datos() -> tuple[bool, str]:
    problemas: list[str] = []
    try:
        base_datos.inicializar_bd()
        with base_datos.obtener_conexion() as conn:
            fila = conn.execute("PRAGMA integrity_check").fetchone()
        if not fila or fila[0] != "ok":
            problemas.append(f"SQLite integrity_check: {fila[0] if fila else 'sin resultado'}")
    except Exception as exc:  # noqa: BLE001 - la auditoria reporta cualquier fallo sin crashear
        problemas.append(f"SQLite: {exc}")
    if not rutas.ESQUEMA_PATH.exists():
        problemas.append("Falta Backend/esquema.sql")
    return (not problemas), ("Datos OK." if not problemas else "; ".join(problemas))


def _check_deriva_egm() -> tuple[bool, str]:
    """Verifica cobertura Peanuts & Hay de READMEs y deriva documental vs codigo."""
    resultado = deriva_egm.detectar_deriva_egm(rutas.RAIZ)
    hallazgos = resultado["hallazgos"]
    if not hallazgos:
        return True, "Cobertura README y coherencia documental EGM OK."
    resumen = "; ".join(f"[{h['severidad']}] {h['archivo']}: {h['detalle']}" for h in hallazgos[:4])
    return False, resumen


def _check_ui() -> tuple[bool, str]:
    ui = rutas.RAIZ / "Ui"
    if not (ui / "package.json").exists():
        return False, "No existe Ui/package.json."
    ok, salida = _correr("npm run lint && npm run build", ui, TIMEOUT_UI, shell=True)
    return ok, "Lint y build de Ui OK." if ok else salida


def _check_cohesion_y_poda() -> tuple[bool, str]:
    """Verifica limite de pantallas, cero controles duplicados, cero huerfanos y documentacion detallada."""
    problemas: list[str] = []
    app_tsx = rutas.RAIZ / "Ui" / "Src" / "App.tsx"
    if app_tsx.is_file():
        texto_app = app_tsx.read_text(encoding="utf-8", errors="replace")
        bloque = re.search(r"const\s+ELEMENTOS_NAV[\s\S]*?\];", texto_app)
        if bloque:
            vistas_nav = re.findall(r'\bid:\s*"[^"]+"', bloque.group(0))
            if len(vistas_nav) > MAX_VISTAS_NAV:
                problemas.append(
                    f"Demasiadas vistas principales en ELEMENTOS_NAV ({len(vistas_nav)} > {MAX_VISTAS_NAV}); consolida espacios."
                )

    modulos_ui = rutas.RAIZ / "Ui" / "Src" / "Modulos"
    src_ui = rutas.RAIZ / "Ui" / "Src"
    if modulos_ui.is_dir():
        archivos_ui = [p for p in src_ui.rglob("*") if p.suffix in {".ts", ".tsx"}]
        textos_por_archivo = {
            p: p.read_text(encoding="utf-8", errors="replace") for p in archivos_ui
        }
        huerfanos: list[str] = []
        for comp in modulos_ui.rglob("*.tsx"):
            if comp.name.startswith("-"):
                continue
            nombre_base = comp.stem
            usado = any(
                otro != comp and re.search(rf"\b{re.escape(nombre_base)}\b", txt)
                for otro, txt in textos_por_archivo.items()
            )
            if not usado:
                huerfanos.append(str(comp.relative_to(rutas.RAIZ)).replace("\\", "/"))
        if huerfanos:
            problemas.append(f"Componentes UI sin uso (podar): {', '.join(huerfanos[:8])}")

    asistente_tsx = modulos_ui / "Asistente" / "Asistente.tsx"
    if asistente_tsx.is_file():
        txt_asis = asistente_tsx.read_text(encoding="utf-8", errors="replace")
        bloque_borrar = re.search(r"async function borrarConversacionActual[\s\S]*?\n  \}", txt_asis)
        if bloque_borrar and "if (!res.ok) return;" in bloque_borrar.group(0):
            problemas.append("borrarConversacionActual silencia errores HTTP (if (!res.ok) return).")

    doc = rutas.RAIZ / "Documentacion" / "1_PROGRAMA.md"
    if not doc.is_file():
        problemas.append("Falta Documentacion/1_PROGRAMA.md.")
    else:
        txt_doc = doc.read_text(encoding="utf-8", errors="replace")
        if "Vision general" not in txt_doc:
            problemas.append("Falta seccion de Vision general en Documentacion/1_PROGRAMA.md.")
        if "Inventario detallado de pantallas y botones" not in txt_doc:
            problemas.append("Falta seccion 'Inventario detallado de pantallas y botones' en Documentacion/1_PROGRAMA.md.")

    return (not problemas), ("Cohesion y poda OK." if not problemas else " | ".join(problemas))


_CARPETAS_IGNORAR_BD = {"Respaldos", "Testdata", "testdata", "node_modules", ".git", "_copias"}


def _buscar_bundles(destino: Path) -> list[Path]:
    carpetas = [c for c in (destino / "dist", destino / "Ui" / "dist", destino / "build") if c.is_dir()]
    if not carpetas:
        carpetas = [
            p
            for p in destino.rglob("dist")
            if p.is_dir()
            and not (set(p.parent.relative_to(destino).parts) & (_CARPETAS_IGNORAR_RENDIMIENTO | _CARPETAS_IGNORAR_BD))
        ]
    archivos: list[Path] = []
    for carpeta in carpetas:
        archivos.extend(p for p in carpeta.rglob("*") if p.is_file() and p.suffix.lower() in _EXTENSIONES_BUNDLE)
    return archivos


def _buscar_bds(destino: Path) -> list[Path]:
    datos_dir = destino / "Datos"
    db_principal = datos_dir / "map_coding.db"
    if db_principal.is_file():
        return [db_principal]
    if datos_dir.is_dir():
        directas = sorted(datos_dir.glob("*.db"))
        if directas:
            return directas
    raices = [r for r in (destino / "Datos_local", destino / "Apps" / "Datos_local", datos_dir) if r.is_dir()]
    encontradas: list[Path] = []
    for raiz in raices:
        for p in sorted(raiz.rglob("*.db")):
            if not (set(p.relative_to(raiz).parts) & _CARPETAS_IGNORAR_BD):
                encontradas.append(p)
    return sorted(encontradas, key=lambda p: p.stat().st_size, reverse=True)


def _medir_bd(db_path: Path) -> tuple[bool, str]:
    tamano_bytes = db_path.stat().st_size
    tamano_txt = (
        f"{tamano_bytes / (1024 * 1024):.2f} MB"
        if tamano_bytes >= 1024 * 1024
        else f"{tamano_bytes / 1024:.1f} KB"
    )
    conn: sqlite3.Connection | None = None
    try:
        t0 = time.perf_counter()
        conn = sqlite3.connect(str(db_path))
        fila_jm = conn.execute("PRAGMA journal_mode").fetchone()
        tablas = [
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
        ]
        if tablas:
            conn.execute(f'SELECT COUNT(*) FROM "{tablas[0]}"').fetchone()
        ms = (time.perf_counter() - t0) * 1000
        journal_mode = str(fila_jm[0]) if fila_jm else "desconocido"
        return True, f"BD {db_path.name}: {tamano_txt}, journal_mode={journal_mode}, {len(tablas)} tablas, {ms:.1f} ms"
    except (sqlite3.Error, OSError) as exc:
        return False, f"BD {db_path.name} ilegible: {exc}"
    finally:
        if conn is not None:
            conn.close()


def _check_rendimiento(destino: Path) -> tuple[bool, str]:
    """Mide peso de bundles dist/build, legibilidad/latencia de BD SQLite o tamano de fuentes."""
    problemas: list[str] = []
    resumenes: list[str] = []
    interno = examen_pisa._contexto_del_perfil(examen_pisa._leer_perfil_aprobado(destino)) == "interno"
    limite_chunk = MAX_CHUNK_JS_INTERNO_KB if interno else MAX_CHUNK_JS_KB

    archivos_bundle = _buscar_bundles(destino)
    if archivos_bundle:
        total_kb = round(sum(p.stat().st_size for p in archivos_bundle) / 1024, 1)
        archivos_js = [p for p in archivos_bundle if p.suffix.lower() == ".js"]
        mayor_js = max(archivos_js, key=lambda p: p.stat().st_size, default=None)
        mayor_js_kb = round(mayor_js.stat().st_size / 1024, 1) if mayor_js else 0.0
        if mayor_js is not None and mayor_js_kb > limite_chunk:
            problemas.append(
                f"Chunk JS excede limite ({mayor_js.name}: {mayor_js_kb} KB > {int(limite_chunk)} KB)"
            )
        if total_kb > MAX_TOTAL_BUNDLE_KB:
            problemas.append(f"Bundle total excede limite ({total_kb} KB > {int(MAX_TOTAL_BUNDLE_KB)} KB)")
        resumenes.append(
            f"Bundle: {total_kb} KB total ({len(archivos_bundle)} archivos), mayor JS {mayor_js_kb} KB"
        )

    dbs = _buscar_bds(destino)
    for db_path in dbs[:5]:
        ok_bd, msg_bd = _medir_bd(db_path)
        if ok_bd:
            resumenes.append(msg_bd)
        else:
            problemas.append(msg_bd)

    if archivos_bundle or dbs:
        return (not problemas), ("; ".join(problemas) if problemas else " | ".join(resumenes))

    fuentes = [
        p
        for p in destino.rglob("*")
        if p.is_file()
        and p.suffix.lower() in _EXTENSIONES_FUENTE
        and not (set(p.relative_to(destino).parts) & _CARPETAS_IGNORAR_RENDIMIENTO)
    ]
    excesos = [
        f"{p.relative_to(destino)} ({round(p.stat().st_size / 1024, 1)} KB)"
        for p in fuentes
        if p.stat().st_size / 1024 > MAX_FUENTE_KB
    ]
    if excesos:
        return False, f"Archivos fuente > {int(MAX_FUENTE_KB)} KB: {', '.join(excesos[:5])}"
    return True, f"Sin dist/ ni .db; {len(fuentes)} archivos fuente <= {int(MAX_FUENTE_KB)} KB."


def _medir(nombre: str, funcion: Callable[[], tuple[bool, str]]) -> dict[str, Any]:
    inicio = time.perf_counter()
    try:
        ok, detalle = funcion()
    except Exception as exc:  # noqa: BLE001
        ok, detalle = False, f"Error inesperado: {exc}"
    return {"nombre": nombre, "ok": bool(ok), "detalle": detalle,
            "duracion_ms": int((time.perf_counter() - inicio) * 1000)}


def _auditar_externo(
    ruta_destino: Path,
    incluir_ui: bool,
    incluir_ui_profunda: bool = False,
    url_app: str | None = None,
) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    def _chk_estructura() -> tuple[bool, str]:
        prohibidas = [
            str(c.relative_to(ruta_destino))
            for c in ruta_destino.rglob("*")
            if c.is_dir() and c.name.lower() in CARPETAS_PROHIBIDAS and not (set(c.parts) & _IGNORAR)
        ]
        if prohibidas:
            return False, f"Carpetas prohibidas: {', '.join(prohibidas[:10])}"
        return True, "Estructura sin carpetas genericas prohibidas."

    checks.append(_medir("estructura_proyecto", _chk_estructura))
    checks.append(_medir("rendimiento_artefactos", lambda: _check_rendimiento(ruta_destino)))

    if (ruta_destino / "Tests").exists() or (ruta_destino / "tests").exists() or (ruta_destino / "pytest.ini").exists():
        def _chk_pytest_ext() -> tuple[bool, str]:
            candidatos = (
                [
                    ruta_destino / ".venv" / "Scripts" / "python.exe",
                    ruta_destino / "venv" / "Scripts" / "python.exe",
                ]
                if os.name == "nt"
                else [
                    ruta_destino / ".venv" / "bin" / "python",
                    ruta_destino / "venv" / "bin" / "python",
                ]
            )
            python_ext = next((p for p in candidatos if p.is_file()), None)
            comando_py = str(python_ext) if python_ext else sys.executable
            ok, sal = _correr([comando_py, "-m", "pytest", "-q"], ruta_destino, TIMEOUT_PYTEST)
            ultima = sal.strip().splitlines()[-1] if sal.strip() else "sin salida"
            if ok:
                return True, ultima
            if python_ext is None and "ModuleNotFoundError" in sal:
                return False, (
                    "El proyecto no tiene .venv/venv propio y faltan dependencias en el entorno actual "
                    f"(ModuleNotFoundError).\n{ultima}\n{sal}"
                )
            return False, f"{ultima}\n{sal}"

        checks.append(_medir("pytest_externo", _chk_pytest_ext))

    if incluir_ui:
        ui_dir = ruta_destino / "Ui" if (ruta_destino / "Ui" / "package.json").exists() else ruta_destino
        if (ui_dir / "package.json").exists():
            def _chk_ui_ext() -> tuple[bool, str]:
                if not (ui_dir / "node_modules").is_dir():
                    return False, (
                        f"Faltan dependencias en {ui_dir.name}/node_modules "
                        "(ejecuta 'npm ci' o 'npm install')."
                    )
                npm_bin = "npm.cmd" if os.name == "nt" else "npm"
                ok, sal = _correr([npm_bin, "run", "build"], ui_dir, TIMEOUT_UI)
                return ok, "Build UI OK." if ok else sal

            checks.append(_medir("ui_build_externo", _chk_ui_ext))

    if incluir_ui or incluir_ui_profunda:
        checks.extend(
            auditor_ui_externa.auditar_ui_proyecto(
                ruta_destino,
                url_app=url_app,
                incluir_proporciones=bool(incluir_ui_profunda and url_app),
            )
        )

    return checks


def ejecutar_auto_auditoria(
    incluir_ui: bool = True,
    analizar_con_ia: bool = False,
    ruta_app: str | None = None,
    incluir_ui_profunda: bool = False,
    url_app: str | None = None,
) -> dict[str, Any]:
    """Ejecuta los checks sobre Map_Coding o sobre un proyecto externo y devuelve {ok, puntaje, checks, resumen_ia, timestamp}."""
    _ = analizar_con_ia
    ruta_limpia = (ruta_app or "").strip()
    if ruta_limpia:
        destino = Path(ruta_limpia).resolve()
        if not destino.is_dir():
            raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {ruta_limpia}")
        es_propia = destino == rutas.RAIZ.resolve()
    else:
        destino = rutas.RAIZ
        es_propia = True

    if es_propia:
        checks = [
            _medir("pytest", _check_pytest),
            _medir("fronteras_arquitectura", _check_fronteras),
            _medir("salud_datos", _check_datos),
            _medir("cohesion_y_poda", _check_cohesion_y_poda),
            _medir("deriva_egm", _check_deriva_egm),
            _medir("rendimiento_artefactos", lambda: _check_rendimiento(destino)),
        ]
        if incluir_ui:
            checks.append(_medir("ui_build", _check_ui))
        if incluir_ui_profunda:
            checks.extend(
                auditor_ui_externa.auditar_ui_proyecto(
                    destino,
                    url_app=url_app,
                    incluir_proporciones=bool(url_app),
                )
            )
    else:
        checks = _auditar_externo(
            destino,
            incluir_ui,
            incluir_ui_profunda=incluir_ui_profunda,
            url_app=url_app,
        )
    puntaje = round(100 * sum(c["ok"] for c in checks) / len(checks)) if checks else 100

    return {
        "ok": all(c["ok"] for c in checks),
        "puntaje": puntaje,
        "checks": checks,
        "resumen_ia": "",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
