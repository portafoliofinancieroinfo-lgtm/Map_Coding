"""Modo Swarm + /agent-model: planifica y ejecuta subtareas en paralelo con el proveedor mas adecuado."""

import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from Backend import rutas
from Modulos.Codigo import proveedores_ia

MAX_WORKERS = 4

# rol -> (preferencia de proveedores, modelo sugerido por proveedor)
_PREFERENCIA = {
    "exploracion": ("gemini", "claude"),
    "docs": ("gemini", "claude"),
    "frontend": ("gemini", "claude"),
    "backend": ("claude", "gemini"),
    "tests": ("claude", "gemini"),
    "auditoria": ("claude", "gemini"),
    "arquitectura": ("claude", "gemini"),
    "seguridad": ("claude", "gemini"),
}
_MODELO = {
    "ollama": "qwen2.5:7b",
    "gemini": "gemini-4-hydrogen-medium",
    "claude": "sonnet",
}
_MODELO_ALTO = {
    "claude": "opus",
    "gemini": "gemini-4-neon-high",
}
_PALABRAS_COMPLEJAS = ("seguridad", "auth", "autenticacion", "autenticación", "migracion", "migración",
                       "arquitectura", "security", "migration", "architecture")
_ARCHIVOS = {
    "exploracion": ["README.md", "docs/"],
    "docs": ["README.md", "docs/"],
    "backend": ["Backend/", "Modulos/", "Api/"],
    "frontend": ["Ui/"],
    "tests": ["Tests/"],
    "auditoria": ["Tests/"],
    "arquitectura": ["Modulos/", "Api/", "Backend/"],
    "seguridad": ["Api/", "Modulos/"],
}
_ROLES_VALIDOS = tuple(_PREFERENCIA)


def _elegir_proveedor(
    rol: str,
    disponibles: dict[str, bool],
    solo_local: bool = False,
    usar_local_complemento: bool = False,
) -> tuple[str, str]:
    if solo_local:
        return "ollama", f"Modo Local activo: {rol} asignado a Ollama local."
    if usar_local_complemento and rol in ("exploracion", "docs") and disponibles.get("ollama"):
        return "ollama", f"Complemento IA Local activo: {rol} asignado a Ollama local para ahorrar cuota de nube."
    preferencia = _PREFERENCIA.get(rol, _PREFERENCIA["backend"])
    for prov in preferencia:
        if disponibles.get(prov):
            return prov, f"{prov} disponible y es el mas economico/adecuado para {rol}."
    return preferencia[0], f"Ningun proveedor disponible; se simulara con {preferencia[0]} como preferido para {rol}."


def _es_complejo(rol: str, objetivo: str) -> bool:
    bajo = (objetivo or "").lower()
    return rol in {"arquitectura", "seguridad", "auditoria"} and any(p in bajo for p in _PALABRAS_COMPLEJAS)


def _elegir_modelo(rol: str, proveedor: str, objetivo: str) -> str:
    """Version/nivel del modelo segun rol y complejidad estilo /agent-model."""
    if proveedor == "ollama":
        return _MODELO["ollama"]
    if _es_complejo(rol, objetivo) and proveedor in _MODELO_ALTO:
        return _MODELO_ALTO[proveedor]
    if proveedor == "gemini":
        if rol == "frontend":
            return "gemini-4-neon-medium"
        if rol in ("exploracion", "docs"):
            return "gemini-4-carbon-medium"
        return _MODELO["gemini"]
    return _MODELO.get(proveedor, "sonnet")


def _normalizar_rol(valor: Any) -> str:
    rol = str(valor or "").strip().lower()
    return rol if rol in _ROLES_VALIDOS else "backend"


def planificar_swarm(
    objetivo: str,
    ruta_app: str | None = None,
    alcance: list[dict] | None = None,
    solo_local: bool = False,
    usar_local_complemento: bool = False,
) -> dict[str, Any]:
    """Descompone el objetivo (o alcance) en 2-4 subtareas aisladas y asigna proveedor."""
    objetivo = (objetivo or "").strip()
    if not objetivo:
        raise ValueError("El objetivo del swarm esta vacio.")
    estado = proveedores_ia.detectar_proveedores()
    disponibles = {k: bool(v.get("disponible")) for k, v in estado.items()}

    base: list[dict[str, Any]] = []
    for item in alcance or []:
        if isinstance(item, dict):
            base.append({"titulo": str(item.get("fase") or item.get("objetivo") or "Subtarea"),
                         "rol": _normalizar_rol(item.get("rol_sugerido")),
                         "detalle": str(item.get("objetivo", ""))})
    # un rol por subtarea para garantizar aislamiento de archivos
    vistos: dict[str, dict[str, Any]] = {}
    for b in base:
        vistos.setdefault(b["rol"], b)
    base = list(vistos.values())
    if len(base) < 2:
        base = [
            {"titulo": "Explorar contexto y documentar", "rol": "exploracion", "detalle": objetivo},
            {"titulo": "Implementar backend/logica", "rol": "backend", "detalle": objetivo},
            {"titulo": "Implementar frontend/UI", "rol": "frontend", "detalle": objetivo},
            {"titulo": "Pruebas y auditoria", "rol": "tests", "detalle": objetivo},
        ]
    base = base[:MAX_WORKERS]

    plan: list[dict[str, Any]] = []
    ids_por_rol: dict[str, str] = {}
    for i, b in enumerate(base, start=1):
        proveedor, motivo = _elegir_proveedor(
            b["rol"],
            disponibles,
            solo_local=solo_local,
            usar_local_complemento=usar_local_complemento,
        )
        tid = f"t{i}"
        ids_por_rol[b["rol"]] = tid
        dep: list[str] = []
        if b["rol"] in {"tests", "auditoria"}:
            dep = [ids_por_rol[r] for r in ("backend", "frontend") if r in ids_por_rol]
        plan.append({
            "id": tid, "titulo": b["titulo"], "rol": b["rol"], "proveedor": proveedor,
            "modelo_sugerido": _elegir_modelo(b["rol"], proveedor, objetivo), "motivo": motivo,
            "archivos_objetivo": list(_ARCHIVOS[b["rol"]]), "depende_de": dep,
        })
    return {"ok": True, "objetivo": objetivo, "ruta_app": ruta_app or "", "solo_local": solo_local, "plan": plan}


_BLOQUEADOS = {"datos", ".env", ".venv", ".git", "node_modules"}
_MAX_CONTEXTO_CHARS = 4000
_MAX_ARCHIVOS_CONTEXTO = 3
_MAX_LINEAS_CONTEXTO = 120
_EXT_CONTEXTO = {".py", ".ts", ".tsx", ".js", ".jsx", ".md", ".css", ".json", ".sql", ".toml"}


def _base_efectiva(ruta_app: str | None) -> Path | None:
    """Base de lectura/escritura: ruta_app o, si esta vacia, la RAIZ de Map_Studio."""
    texto = str(ruta_app or "").strip()
    base = Path(texto) if texto else Path(rutas.RAIZ)
    if not base.is_dir():
        return None
    return base.resolve()


def _destino_permitido(base: Path, rel: str) -> Path | None:
    """Devuelve el destino resuelto solo si queda estrictamente dentro de base y no es zona protegida."""
    rel = (rel or "").strip().replace("\\", "/")
    if not rel or Path(rel).is_absolute():
        return None
    destino = (base / rel).resolve()
    if destino == base or base not in destino.parents:
        return None
    for parte in destino.relative_to(base).parts:
        bajo = parte.lower()
        if bajo in _BLOQUEADOS or bajo.startswith(".env"):
            return None
    return destino


def _leer_contexto(base: Path | None, objetivos: list[str]) -> str:
    """Lee hasta 3 archivos reales de archivos_objetivo (120 lineas c/u, 4000 chars en total)."""
    if base is None:
        return ""
    candidatos: list[Path] = []
    for obj in objetivos:
        destino = _destino_permitido(base, obj.rstrip("/"))
        if destino is None or not destino.exists():
            continue
        if destino.is_file():
            candidatos.append(destino)
        else:
            candidatos.extend(
                sorted(p for p in destino.iterdir() if p.is_file() and p.suffix.lower() in _EXT_CONTEXTO)[:1]
            )
    partes: list[str] = []
    restante = _MAX_CONTEXTO_CHARS
    for ruta in list(dict.fromkeys(candidatos))[:_MAX_ARCHIVOS_CONTEXTO]:
        if restante <= 200:
            break
        try:
            with ruta.open(encoding="utf-8", errors="replace") as fh:
                lineas = [ln.rstrip("\n") for _, ln in zip(range(_MAX_LINEAS_CONTEXTO), fh)]
        except OSError:
            continue
        bloque = f"--- {ruta.relative_to(base).as_posix()} ---\n" + "\n".join(lineas)
        bloque = bloque[:restante]
        restante -= len(bloque)
        partes.append(bloque)
    return "\n".join(partes)


def _prompt_subtarea(
    objetivo: str,
    ruta_app: str | None,
    tarea: dict[str, Any],
    incluir_contexto: bool = True,
    aplicar_archivos: bool = False,
) -> str:
    prompt = (
        f"Objetivo: {objetivo}\n"
        f"Contexto: app en {ruta_app or 'Map_Studio'}; subtarea '{tarea.get('titulo')}' con rol {tarea.get('rol')}.\n"
        f"Limites: tocar solo {', '.join(tarea.get('archivos_objetivo') or [])}; respetar fronteras Api -> Modulos -> Backend.\n"
    )
    if incluir_contexto:
        codigo = _leer_contexto(_base_efectiva(ruta_app), list(tarea.get("archivos_objetivo") or []))
        if codigo:
            prompt += f"Codigo actual relevante:\n{codigo}\n"
    if aplicar_archivos:
        prompt += (
            "Entrega cambios como parches quirurgicos, con rutas relativas a la raiz de la app:\n"
            "<<<PARCHE: ruta_relativa>>>\n<<<BUSCAR>>>\ntexto exacto y unico existente\n"
            "<<<REEMPLAZAR>>>\ntexto nuevo\n<<<FIN_PARCHE>>>\n"
            "Para un archivo nuevo usa: <<<ARCHIVO: ruta_relativa>>>\ncontenido completo\n<<<FIN_ARCHIVO>>>\n"
            "Nunca toques Datos/, .env, .venv/, .git/ ni node_modules/.\n"
            "Hecho cuando: los parches apliquen limpio y pasen lint."
        )
    else:
        prompt += "Hecho cuando: entregues un plan concreto de cambios, archivos y verificacion para esta subtarea."
    return prompt


_RE_ARCHIVO = re.compile(r"<<<ARCHIVO:\s*(.+?)\s*>>>\r?\n(.*?)\r?\n?<<<FIN_ARCHIVO>>>", re.DOTALL)
_RE_PARCHE = re.compile(
    r"<<<PARCHE:\s*(.+?)\s*>>>\r?\n<<<BUSCAR>>>\r?\n(.*?)\r?\n<<<REEMPLAZAR>>>\r?\n(.*?)\r?\n?<<<FIN_PARCHE>>>",
    re.DOTALL,
)


def _aplicar_archivos(
    ruta_app: str | None,
    texto: str,
    originales: dict[str, str | None] | None = None,
) -> list[str]:
    """Aplica bloques <<<PARCHE>>> (reemplazo exacto unico) y <<<ARCHIVO>>> dentro de la base efectiva.

    `originales` acumula el contenido previo de cada archivo tocado (None si era nuevo) para poder revertir.
    """
    base = _base_efectiva(ruta_app)
    if base is None:
        return []
    if originales is None:
        originales = {}
    escritos: list[str] = []

    def _guardar_original(destino: Path, rel: str) -> None:
        if rel not in originales:
            originales[rel] = destino.read_text(encoding="utf-8") if destino.is_file() else None

    for rel, buscar, reemplazar in _RE_PARCHE.findall(texto or ""):
        destino = _destino_permitido(base, rel)
        if destino is None or not destino.is_file():
            continue
        try:
            actual = destino.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if not buscar or actual.count(buscar) != 1:
            continue
        relp = destino.relative_to(base).as_posix()
        _guardar_original(destino, relp)
        destino.write_text(actual.replace(buscar, reemplazar, 1), encoding="utf-8")
        if relp not in escritos:
            escritos.append(relp)
    for rel, contenido in _RE_ARCHIVO.findall(texto or ""):
        destino = _destino_permitido(base, rel)
        if destino is None:
            continue
        relp = destino.relative_to(base).as_posix()
        _guardar_original(destino, relp)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(contenido, encoding="utf-8")
        if relp not in escritos:
            escritos.append(relp)
    return escritos


def _revertir(base: Path, originales: dict[str, str | None]) -> None:
    """Restaura el contenido original o borra los archivos creados."""
    for rel, previo in originales.items():
        destino = _destino_permitido(base, rel)
        if destino is None:
            continue
        try:
            if previo is None:
                destino.unlink(missing_ok=True)
            else:
                destino.write_text(previo, encoding="utf-8")
        except OSError:
            pass


def _correr_verificacion(comando: list[str], cwd: Path) -> tuple[bool, str]:
    try:
        p = subprocess.run(
            comando, cwd=str(cwd), capture_output=True, text=True, timeout=180, encoding="utf-8", errors="replace"
        )
    except FileNotFoundError:
        return True, "herramienta no disponible; verificacion omitida"
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"{comando[0]}: {exc}"
    salida = ((p.stdout or "") + (p.stderr or "")).strip()
    if p.returncode != 0 and "No module named" in salida:
        return True, "herramienta no disponible; verificacion omitida"
    return p.returncode == 0, salida[-600:]


def _verificar_cambios(
    base: Path,
    escritos: list[str],
    originales: dict[str, str | None] | None = None,
) -> dict[str, Any]:
    """Corre ruff/lint sobre lo escrito; si falla, revierte (si hay `originales`) y reporta errores."""
    base = Path(base)
    errores: list[str] = []
    es_proyecto = (base / "pyproject.toml").is_file() or (base / "Ui" / "package.json").is_file()
    if escritos and es_proyecto:
        py = [e for e in escritos if e.endswith(".py") and (base / e).is_file()]
        if py:
            ok, salida = _correr_verificacion([sys.executable, "-m", "ruff", "check", *py], base)
            if not ok:
                errores.append(f"ruff: {salida}")
        ui = [e for e in escritos if e.startswith("Ui/") and e.endswith((".ts", ".tsx")) and (base / e).is_file()]
        if ui and (base / "Ui" / "package.json").is_file():
            ok, salida = _correr_verificacion(["npm.cmd", "run", "lint"], base / "Ui")
            if not ok:
                errores.append(f"lint: {salida}")
    if errores:
        if originales:
            _revertir(base, originales)
        return {"ok": False, "revertido": bool(originales), "errores": errores}
    return {"ok": True, "revertido": False, "errores": []}


def _ejecutar_tarea(
    objetivo: str,
    ruta_app: str | None,
    tarea: dict[str, Any],
    ejecutar_ia: bool,
    aplicar_archivos: bool = False,
    solo_local: bool = False,
) -> dict[str, Any]:
    inicio = time.perf_counter()
    res: dict[str, Any] = {k: tarea.get(k) for k in ("id", "titulo", "rol", "proveedor")}
    prov_objetivo = "ollama" if solo_local else str(tarea.get("proveedor") or "")
    if solo_local:
        res["proveedor"] = "ollama"
    prompt = _prompt_subtarea(objetivo, ruta_app, tarea, aplicar_archivos=aplicar_archivos)
    if not ejecutar_ia:
        res.update(estado="simulado", resultado=f"[simulado] {prompt}")
    else:
        try:
            modelo_tarea = None if solo_local else (tarea.get("modelo") or tarea.get("modelo_sugerido") or None)
            resp = proveedores_ia.consultar_proveedor_ia(
                prov_objetivo, prompt, modelo_tarea
            )
        except Exception as exc:  # noqa: BLE001 - un worker nunca debe tumbar el swarm
            resp = {"ok": False, "error": str(exc)}
        if resp.get("ok"):
            res.update(estado="ok", resultado=str(resp.get("respuesta", "")))
            if aplicar_archivos:
                res["archivos_escritos"] = _aplicar_archivos(ruta_app, res["resultado"], res.setdefault("_originales", {}))
        elif not solo_local and prov_objetivo in ("claude", "gemini"):
            error_original = str(resp.get("error", "Error desconocido"))
            prov_respaldo = "gemini" if prov_objetivo == "claude" else "claude"
            try:
                resp_fb = proveedores_ia.consultar_proveedor_ia(prov_respaldo, prompt, None)
            except Exception as exc:  # noqa: BLE001
                resp_fb = {"ok": False, "error": str(exc)}
            if resp_fb.get("ok"):
                res.update(
                    estado="ok",
                    proveedor=prov_respaldo,
                    fallback_de=prov_objetivo,
                    aviso_fallback=f"Fallback desde {prov_objetivo}: {error_original[:140]}",
                    resultado=str(resp_fb.get("respuesta", "")),
                )
                if aplicar_archivos:
                    res["archivos_escritos"] = _aplicar_archivos(ruta_app, res["resultado"], res.setdefault("_originales", {}))
            else:
                ollama_disp = bool(
                    (proveedores_ia.detectar_proveedores().get("ollama") or {}).get("disponible")
                )
                resp_local = (
                    proveedores_ia.consultar_proveedor_ia("ollama", prompt, None)
                    if ollama_disp
                    else {"ok": False, "error": "Ollama inactivo"}
                )
                if resp_local.get("ok"):
                    res.update(
                        estado="ok",
                        proveedor="ollama",
                        fallback_de=prov_objetivo,
                        aviso_fallback=f"Respaldo IA Local tras fallo en {prov_objetivo} y {prov_respaldo}",
                        resultado=str(resp_local.get("respuesta", "")),
                    )
                    if aplicar_archivos:
                        res["archivos_escritos"] = _aplicar_archivos(ruta_app, res["resultado"], res.setdefault("_originales", {}))
                else:
                    res.update(
                        estado="error",
                        resultado="",
                        error=f"{prov_objetivo}: {error_original} | Fallback {prov_respaldo}: {resp_fb.get('error', '')}",
                    )
        else:
            res.update(estado="error", resultado="", error=str(resp.get("error", "Error desconocido")))
    res["duracion_ms"] = int((time.perf_counter() - inicio) * 1000)
    return res


def _git(cwd: Path, *args: str) -> tuple[bool, str]:
    try:
        p = subprocess.run(
            ["git", "-c", "user.name=Map Studio", "-c", "user.email=map-studio@local", *args],
            cwd=str(cwd), capture_output=True, text=True, timeout=120, encoding="utf-8", errors="replace",
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    return p.returncode == 0, ((p.stdout or "") + (p.stderr or "")).strip()


def _crear_worktree(base: Path) -> tuple[Path, str] | None:
    """Crea worktree temporal con rama automejora-<timestamp> si base es la raiz de un repo git con HEAD."""
    if not (base / ".git").exists():
        return None
    ok, _ = _git(base, "rev-parse", "--verify", "HEAD")
    if not ok:
        return None
    rama = f"automejora-{time.strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:4]}"
    destino = Path(tempfile.mkdtemp(prefix="map_studio_am_")) / "wt"
    ok, _ = _git(base, "worktree", "add", "-b", rama, str(destino))
    if not ok:
        shutil.rmtree(destino.parent, ignore_errors=True)
        return None
    return destino.resolve(), rama


def _limpiar_worktree(base: Path, wt: Path, rama: str, borrar_rama: bool) -> None:
    _git(base, "worktree", "remove", "--force", str(wt))
    shutil.rmtree(wt.parent, ignore_errors=True)
    _git(base, "worktree", "prune")
    if borrar_rama:
        _git(base, "branch", "-D", rama)


def _integrar_worktree(base: Path, wt: Path, rama: str) -> dict[str, Any]:
    """Commit en la rama aislada y merge --no-ff a la base; si no es limpio, deja la rama lista."""
    _git(wt, "add", "-A")
    ok, salida = _git(wt, "commit", "-m", "Auto-mejora Map Studio")
    if not ok:
        _limpiar_worktree(base, wt, rama, True)
        return {"mergeado": False, "rama_aislada": None, "error_git": salida[-300:]}
    ok, salida = _git(base, "merge", "--no-ff", "-m", f"Merge {rama}", rama)
    if ok:
        _limpiar_worktree(base, wt, rama, True)
        return {"mergeado": True, "rama_aislada": rama}
    _git(base, "merge", "--abort")
    _limpiar_worktree(base, wt, rama, False)
    return {"mergeado": False, "rama_aislada": rama, "error_git": salida[-300:]}


def ejecutar_swarm(
    objetivo: str,
    ruta_app: str | None = None,
    plan: list[dict] | None = None,
    ejecutar_ia: bool = True,
    aplicar_archivos: bool = False,
    solo_local: bool = False,
    usar_local_complemento: bool = False,
    verificar: bool = True,
) -> dict[str, Any]:
    """Ejecuta las subtareas en paralelo (max 4) y consolida resultados."""
    if not (ruta_app or "").strip():
        ruta_app = str(rutas.RAIZ)
    if not plan:
        plan = planificar_swarm(
            objetivo,
            ruta_app,
            solo_local=solo_local,
            usar_local_complemento=usar_local_complemento,
        )["plan"]
    plan = [t for t in plan if isinstance(t, dict)][:MAX_WORKERS]
    if not plan:
        raise ValueError("El plan del swarm esta vacio.")
    max_hilos = 1 if (solo_local or all(str(t.get("proveedor") or "") == "ollama" for t in plan)) else MAX_WORKERS
    base = _base_efectiva(ruta_app)
    aislado = _crear_worktree(base) if (aplicar_archivos and verificar and base is not None) else None
    ruta_trabajo = str(aislado[0]) if aislado else ruta_app
    with ThreadPoolExecutor(max_workers=max_hilos) as pool:
        futuros = [
            pool.submit(_ejecutar_tarea, objetivo, ruta_trabajo, t, ejecutar_ia, aplicar_archivos, solo_local)
            for t in plan
        ]
        resultados = [f.result() for f in futuros]
    originales: dict[str, str | None] = {}
    for r in resultados:
        for k, v in (r.pop("_originales", None) or {}).items():
            originales.setdefault(k, v)
    escritos = list(dict.fromkeys(a for r in resultados for a in r.get("archivos_escritos", [])))
    verificacion: dict[str, Any] | None = None
    if aplicar_archivos:
        verificacion = {"ok": True, "revertido": False, "errores": []}
        if aislado and base is not None:
            wt, rama = aislado
            if verificar and escritos:
                verificacion = _verificar_cambios(wt, escritos, originales)
            if not verificacion.get("ok"):
                _limpiar_worktree(base, wt, rama, True)
                verificacion["revertido"] = True
            elif escritos:
                verificacion.update(_integrar_worktree(base, wt, rama))
            else:
                _limpiar_worktree(base, wt, rama, True)
            verificacion["aislado_git"] = True
        elif verificar and escritos and base is not None:
            verificacion = _verificar_cambios(base, escritos, originales)
            if not verificacion.get("ok") and not verificacion.get("revertido"):
                _revertir(base, originales)
                verificacion["revertido"] = True
        if verificacion.get("revertido"):
            for r in resultados:
                r["archivos_escritos"] = []
            escritos = []
    completados = sum(1 for r in resultados if r["estado"] in {"ok", "simulado"})
    lineas = [f"Swarm: {objetivo} ({completados}/{len(resultados)} completados)"]
    for r in resultados:
        extra = (r.get("resultado") or r.get("error") or "").strip().splitlines()
        lineas.append(f"- [{r['estado']}] {r['titulo']} ({r['rol']}/{r['proveedor']}): {extra[0][:160] if extra else ''}")
    salida = {
        "ok": completados > 0,
        "objetivo": objetivo,
        "total_workers": len(resultados),
        "completados": completados,
        "resultados": resultados,
        "archivos_escritos": escritos,
        "resumen_integrado": "\n".join(lineas),
    }
    if verificacion is not None:
        salida["verificacion"] = verificacion
    return salida
