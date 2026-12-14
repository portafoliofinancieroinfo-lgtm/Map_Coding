"""Sandbox de experimentos aislados (git worktree o snapshot), verificacion y rollback."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time
from typing import Any

from Backend import recorrido, rutas

_RE_SLUG = re.compile(r"[^a-z0-9_-]+")


def _slugify(nombre: str) -> str:
    limpio = _RE_SLUG.sub("-", (nombre or "").strip().lower()).strip("-_")
    if not limpio:
        raise ValueError("El nombre del experimento debe contener caracteres alfanumericos.")
    return limpio[:48]


def _resolver_proyecto(ruta_proyecto: str | None) -> Path:
    raiz = Path(ruta_proyecto).expanduser() if (ruta_proyecto or "").strip() else rutas.RAIZ
    if not raiz.exists() or not raiz.is_dir():
        raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {raiz}")
    return raiz.resolve()


def _dir_experimentos_proyecto(raiz: Path) -> Path:
    clave = hashlib.sha256(str(raiz).encode("utf-8")).hexdigest()[:12]
    return rutas.DATOS / "experimentos" / clave


def _archivo_registro(raiz: Path) -> Path:
    return _dir_experimentos_proyecto(raiz) / "registro.json"


def _cargar_registro(raiz: Path) -> dict[str, dict[str, Any]]:
    archivo = _archivo_registro(raiz)
    if not archivo.is_file():
        return {}
    try:
        datos = json.loads(archivo.read_text(encoding="utf-8"))
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def _guardar_registro(raiz: Path, registro: dict[str, dict[str, Any]]) -> None:
    archivo = _archivo_registro(raiz)
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text(json.dumps(registro, indent=2, ensure_ascii=False), encoding="utf-8")


def _ejecutar_cmd(cmd: list[str], cwd: Path, timeout: int = 120) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def _es_repo_git(raiz: Path) -> bool:
    try:
        res = _ejecutar_cmd(["git", "rev-parse", "--is-inside-work-tree"], cwd=raiz, timeout=10)
        return res.returncode == 0 and res.stdout.strip().lower() == "true"
    except (OSError, subprocess.SubprocessError):
        return False


def _copiar_proyecto_sin_ignorados(origen: Path, destino: Path) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    ignoradas = recorrido.IGNORADAS_PROYECTO | {"Datos", ".experimentos"}

    def _ignorar(_dir: str, nombres: list[str]) -> set[str]:
        return {n for n in nombres if n in ignoradas}

    shutil.copytree(origen, destino, ignore=_ignorar, dirs_exist_ok=True)


def crear_experimento(
    ruta_proyecto: str | None,
    nombre: str,
    descripcion: str = "",
) -> dict[str, Any]:
    """Crea un sandbox aislado para un experimento (git worktree + rama exp/<slug> o snapshot)."""
    raiz = _resolver_proyecto(ruta_proyecto)
    slug = _slugify(nombre)
    registro = _cargar_registro(raiz)
    if slug in registro:
        raise ValueError(f"Ya existe un experimento con slug '{slug}'.")

    base_dir = _dir_experimentos_proyecto(raiz) / slug
    sandbox_dir = base_dir / "sandbox"
    ahora = datetime.now(timezone.utc).isoformat()

    if _es_repo_git(raiz):
        head = _ejecutar_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=raiz)
        if head.returncode != 0:
            raise ValueError("El repositorio Git no tiene commits iniciales para crear un worktree.")
        rama_base = head.stdout.strip()
        if rama_base == "HEAD":
            rama_base = _ejecutar_cmd(["git", "rev-parse", "HEAD"], cwd=raiz).stdout.strip()
        rama_exp = f"exp/{slug}"
        sandbox_dir.parent.mkdir(parents=True, exist_ok=True)
        res = _ejecutar_cmd(
            ["git", "worktree", "add", "-b", rama_exp, str(sandbox_dir), rama_base],
            cwd=raiz,
        )
        if res.returncode != 0:
            raise RuntimeError(f"No se pudo crear git worktree: {res.stderr.strip() or res.stdout.strip()}")
        entrada: dict[str, Any] = {
            "slug": slug,
            "nombre": nombre.strip() or slug,
            "descripcion": descripcion.strip(),
            "modo": "git",
            "ruta_proyecto": str(raiz),
            "ruta_sandbox": str(sandbox_dir),
            "rama": rama_exp,
            "rama_base": rama_base,
            "estado": "activo",
            "creado_en": ahora,
            "ultimo_check": None,
        }
    else:
        respaldo_dir = base_dir / "respaldo"
        _copiar_proyecto_sin_ignorados(raiz, sandbox_dir)
        _copiar_proyecto_sin_ignorados(raiz, respaldo_dir)
        entrada = {
            "slug": slug,
            "nombre": nombre.strip() or slug,
            "descripcion": descripcion.strip(),
            "modo": "snapshot",
            "ruta_proyecto": str(raiz),
            "ruta_sandbox": str(sandbox_dir),
            "ruta_respaldo": str(respaldo_dir),
            "rama": "",
            "rama_base": "",
            "estado": "activo",
            "creado_en": ahora,
            "ultimo_check": None,
        }

    registro[slug] = entrada
    _guardar_registro(raiz, registro)
    return {"ok": True, "experimento": entrada}


def listar_experimentos(ruta_proyecto: str | None = None) -> dict[str, Any]:
    """Lista los experimentos registrados para un proyecto."""
    raiz = _resolver_proyecto(ruta_proyecto)
    registro = _cargar_registro(raiz)
    items = sorted(registro.values(), key=lambda x: x.get("creado_en", ""), reverse=True)
    return {"ok": True, "ruta_proyecto": str(raiz), "total": len(items), "experimentos": items}


def _detectar_comandos_verificacion(sandbox: Path) -> list[list[str]]:
    comandos: list[list[str]] = []
    py_venv = sandbox / ".venv" / "Scripts" / "python.exe"
    py_exe = str(py_venv) if py_venv.is_file() else sys.executable

    tiene_tests_py = (sandbox / "Tests").is_dir() or (sandbox / "tests").is_dir() or any(
        sandbox.glob("test_*.py")
    )
    if tiene_tests_py:
        comandos.append([py_exe, "-m", "pytest", "-q"])

    tiene_py = any(sandbox.glob("*.py")) or (sandbox / "Api").is_dir() or (sandbox / "Backend").is_dir()
    if tiene_py:
        comandos.append([py_exe, "-m", "ruff", "check", "."])

    if not comandos:
        comandos.append([py_exe, "--version"])
    return comandos


def verificar_experimento(
    ruta_proyecto: str | None,
    slug: str,
    comandos: list[str] | None = None,
) -> dict[str, Any]:
    """Ejecuta checks objetivos dentro del sandbox del experimento y guarda el resultado."""
    raiz = _resolver_proyecto(ruta_proyecto)
    registro = _cargar_registro(raiz)
    if slug not in registro:
        raise ValueError(f"Experimento no encontrado: '{slug}'.")
    exp = registro[slug]
    sandbox = Path(exp["ruta_sandbox"])
    if not sandbox.is_dir():
        raise ValueError(f"El sandbox del experimento '{slug}' no existe en disco.")

    lista_cmds = [shlex.split(c) for c in comandos if c.strip()] if comandos else _detectar_comandos_verificacion(sandbox)
    resultados: list[dict[str, Any]] = []
    todo_ok = True

    for cmd in lista_cmds:
        inicio = time.perf_counter()
        try:
            proc = _ejecutar_cmd(cmd, cwd=sandbox, timeout=180)
            ok = proc.returncode == 0
            salida = proc.stdout.strip()
            error = proc.stderr.strip()
            codigo = proc.returncode
        except (OSError, subprocess.SubprocessError) as exc:
            ok = False
            salida = ""
            error = str(exc)
            codigo = 1
        if not ok:
            todo_ok = False
        resultados.append({
            "comando": " ".join(cmd),
            "ok": ok,
            "codigo": codigo,
            "duracion_ms": int((time.perf_counter() - inicio) * 1000),
            "stdout": salida[-2000:],
            "stderr": error[-2000:],
        })

    resumen_check = {
        "ok": todo_ok,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checks": resultados,
    }
    exp["ultimo_check"] = resumen_check
    exp["estado"] = "verificado" if todo_ok else "fallido"
    _guardar_registro(raiz, registro)
    return {"ok": todo_ok, "experimento": exp, "verificacion": resumen_check}


def _limpiar_worktree_git(raiz: Path, sandbox: Path, rama: str) -> None:
    if sandbox.exists():
        _ejecutar_cmd(["git", "worktree", "remove", "--force", str(sandbox)], cwd=raiz)
    if sandbox.parent.exists():
        shutil.rmtree(sandbox.parent, ignore_errors=True)
    if rama:
        _ejecutar_cmd(["git", "branch", "-D", rama], cwd=raiz)


def promover_experimento(
    ruta_proyecto: str | None,
    slug: str,
    forzar: bool = False,
) -> dict[str, Any]:
    """Promueve los cambios del experimento al proyecto principal y limpia el sandbox."""
    raiz = _resolver_proyecto(ruta_proyecto)
    registro = _cargar_registro(raiz)
    if slug not in registro:
        raise ValueError(f"Experimento no encontrado: '{slug}'.")
    exp = registro[slug]
    ultimo = exp.get("ultimo_check")
    if ultimo is not None and not ultimo.get("ok") and not forzar:
        raise ValueError("El experimento tiene verificaciones fallidas. Corrige o usa forzar=True.")

    sandbox = Path(exp["ruta_sandbox"])
    if exp["modo"] == "git":
        rama = exp["rama"]
        res = _ejecutar_cmd(
            ["git", "merge", "--no-ff", rama, "-m", f"Promover experimento {rama}"],
            cwd=raiz,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Conflicto o error al promover '{rama}': {res.stderr.strip() or res.stdout.strip()}")
        _limpiar_worktree_git(raiz, sandbox, rama)
    else:
        _copiar_proyecto_sin_ignorados(sandbox, raiz)
        shutil.rmtree(sandbox.parent, ignore_errors=True)

    exp["estado"] = "promovido"
    del registro[slug]
    _guardar_registro(raiz, registro)
    return {"ok": True, "promovido": slug, "experimento": exp}


def revertir_experimento(ruta_proyecto: str | None, slug: str) -> dict[str, Any]:
    """Revierte y limpia el sandbox/worktree y la rama de un experimento."""
    raiz = _resolver_proyecto(ruta_proyecto)
    registro = _cargar_registro(raiz)
    if slug not in registro:
        raise ValueError(f"Experimento no encontrado: '{slug}'.")
    exp = registro[slug]
    sandbox = Path(exp["ruta_sandbox"])

    if exp["modo"] == "git":
        _limpiar_worktree_git(raiz, sandbox, exp.get("rama", ""))
    else:
        respaldo = Path(exp.get("ruta_respaldo", ""))
        if respaldo.is_dir():
            _copiar_proyecto_sin_ignorados(respaldo, raiz)
        shutil.rmtree(sandbox.parent, ignore_errors=True)

    del registro[slug]
    _guardar_registro(raiz, registro)
    return {"ok": True, "revertido": slug}
