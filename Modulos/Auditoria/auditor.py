"""Auto-auditoria: pytest, fronteras de arquitectura, salud de datos y build de Ui."""

import ast
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from Backend import base_datos, rutas

CARPETAS_PROHIBIDAS = {"utils", "helpers", "common", "misc"}
_IGNORAR = {".venv", "node_modules", "__pycache__", ".git", "dist", ".pytest_cache"}
_ENV_ANIDADA = "MAP_STUDIO_AUDITORIA_ANIDADA"
TIMEOUT_PYTEST = 60
TIMEOUT_UI = 90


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
    if not list(rutas.PLANTILLAS.glob("*.json")):
        problemas.append("No hay plantillas JSON en Plantillas/")
    if not (rutas.PLANTILLAS / "tokens_m13.css").exists():
        problemas.append("Falta Plantillas/tokens_m13.css")
    return (not problemas), ("Datos y plantillas OK." if not problemas else "; ".join(problemas))


def _check_ui() -> tuple[bool, str]:
    ui = rutas.RAIZ / "Ui"
    if not (ui / "package.json").exists():
        return False, "No existe Ui/package.json."
    ok, salida = _correr("npm run build", ui, TIMEOUT_UI, shell=True)
    return ok, "Build de Ui OK." if ok else salida


def _medir(nombre: str, funcion: Callable[[], tuple[bool, str]]) -> dict[str, Any]:
    inicio = time.perf_counter()
    try:
        ok, detalle = funcion()
    except Exception as exc:  # noqa: BLE001
        ok, detalle = False, f"Error inesperado: {exc}"
    return {"nombre": nombre, "ok": bool(ok), "detalle": detalle,
            "duracion_ms": int((time.perf_counter() - inicio) * 1000)}


def _auditar_externo(ruta_destino: Path, incluir_ui: bool) -> list[dict[str, Any]]:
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

    if (ruta_destino / "Tests").exists() or (ruta_destino / "tests").exists() or (ruta_destino / "pytest.ini").exists():
        def _chk_pytest_ext() -> tuple[bool, str]:
            ok, sal = _correr([sys.executable, "-m", "pytest", "-q"], ruta_destino, TIMEOUT_PYTEST)
            ultima = sal.strip().splitlines()[-1] if sal.strip() else "sin salida"
            return ok, ultima if ok else f"{ultima}\n{sal}"

        checks.append(_medir("pytest_externo", _chk_pytest_ext))

    if incluir_ui:
        ui_dir = ruta_destino / "Ui" if (ruta_destino / "Ui" / "package.json").exists() else ruta_destino
        if (ui_dir / "package.json").exists():
            def _chk_ui_ext() -> tuple[bool, str]:
                ok, sal = _correr("npm run build", ui_dir, TIMEOUT_UI, shell=True)
                return ok, "Build UI OK." if ok else sal

            checks.append(_medir("ui_build_externo", _chk_ui_ext))

    return checks


def ejecutar_auto_auditoria(
    incluir_ui: bool = True,
    analizar_con_ia: bool = False,
    proveedor: str = "ollama",
    funcion_ia: Callable[..., dict[str, Any]] | None = None,
    ruta_app: str | None = None,
) -> dict[str, Any]:
    """Ejecuta los checks sobre Map_Studio o sobre un proyecto externo y devuelve {ok, puntaje, checks, resumen_ia, timestamp}."""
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
        ]
        if incluir_ui:
            checks.append(_medir("ui_build", _check_ui))
    else:
        checks = _auditar_externo(destino, incluir_ui)
    puntaje = round(100 * sum(c["ok"] for c in checks) / len(checks)) if checks else 100

    resumen_ia = ""
    if analizar_con_ia and funcion_ia is not None:
        fallos = [
            "- " + c["nombre"] + ": " + re.sub(r"\s+", " ", c["detalle"])[:300] for c in checks if not c["ok"]
        ]
        prompt = (
            f"Auditoria de Map_Studio, puntaje {puntaje}/100. "
            + ("Checks fallidos:\n" + "\n".join(fallos) if fallos else "Todos los checks pasaron.")
            + "\nDa 3 recomendaciones accionables y concisas."
        )
        try:
            r = funcion_ia(proveedor, prompt)
            resumen_ia = r.get("respuesta", "") if r.get("ok") else f"IA no disponible: {r.get('error', '')}"
        except Exception as exc:  # noqa: BLE001
            resumen_ia = f"IA no disponible: {exc}"
    return {
        "ok": all(c["ok"] for c in checks),
        "puntaje": puntaje,
        "checks": checks,
        "resumen_ia": resumen_ia,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
