"""Modo Swarm + /agent-model: planifica y ejecuta subtareas en paralelo con el proveedor mas adecuado."""

import re
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from Modulos.Codigo import proveedores_ia

MAX_WORKERS = 4

# rol -> (preferencia de proveedores, modelo sugerido por proveedor)
_PREFERENCIA = {
    "exploracion": ("ollama", "gemini", "claude"),
    "docs": ("ollama", "gemini", "claude"),
    "frontend": ("gemini", "ollama", "claude"),
    "backend": ("claude", "gemini", "ollama"),
    "tests": ("claude", "gemini", "ollama"),
    "auditoria": ("claude", "gemini", "ollama"),
    "arquitectura": ("claude", "gemini", "ollama"),
    "seguridad": ("claude", "gemini", "ollama"),
}
_MODELO = {"ollama": "qwen2.5:7b (ligero local)", "gemini": "gemini-2.5-flash (medio)", "claude": "claude-sonnet-4-5 (medio)"}
_MODELO_ALTO = {"claude": "claude-opus-4-5 (alto)", "gemini": "gemini-2.5-pro (alto)"}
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


def _elegir_proveedor(rol: str, disponibles: dict[str, bool]) -> tuple[str, str]:
    preferencia = _PREFERENCIA.get(rol, _PREFERENCIA["backend"])
    for prov in preferencia:
        if disponibles.get(prov):
            return prov, f"{prov} disponible y es el mas economico/adecuado para {rol}."
    return preferencia[0], f"Ningun proveedor disponible; se simulara con {preferencia[0]} como preferido para {rol}."


def _es_complejo(rol: str, objetivo: str) -> bool:
    bajo = (objetivo or "").lower()
    return rol in {"arquitectura", "seguridad", "auditoria"} and any(p in bajo for p in _PALABRAS_COMPLEJAS)


def _elegir_modelo(rol: str, proveedor: str, objetivo: str) -> str:
    """Version/nivel del modelo segun complejidad: alto solo en arquitectura/seguridad complejas."""
    if _es_complejo(rol, objetivo) and proveedor in _MODELO_ALTO:
        return _MODELO_ALTO[proveedor]
    return _MODELO[proveedor]


def _normalizar_rol(valor: Any) -> str:
    rol = str(valor or "").strip().lower()
    return rol if rol in _ROLES_VALIDOS else "backend"


def planificar_swarm(
    objetivo: str,
    ruta_app: str | None = None,
    alcance: list[dict] | None = None,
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
        proveedor, motivo = _elegir_proveedor(b["rol"], disponibles)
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
    return {"ok": True, "objetivo": objetivo, "ruta_app": ruta_app or "", "plan": plan}


def _prompt_subtarea(objetivo: str, ruta_app: str | None, tarea: dict[str, Any]) -> str:
    return (
        f"Objetivo: {objetivo}\n"
        f"Contexto: app en {ruta_app or 'Map_Studio'}; subtarea '{tarea.get('titulo')}' con rol {tarea.get('rol')}.\n"
        f"Limites: tocar solo {', '.join(tarea.get('archivos_objetivo') or [])}; respetar fronteras Api -> Modulos -> Backend.\n"
        "Hecho cuando: entregues un plan concreto de cambios, archivos y verificacion para esta subtarea."
    )


_RE_ARCHIVO = re.compile(r"<<<ARCHIVO:\s*(.+?)\s*>>>\r?\n(.*?)\r?\n?<<<FIN_ARCHIVO>>>", re.DOTALL)


def _aplicar_archivos(ruta_app: str | None, texto: str) -> list[str]:
    """Escribe bloques <<<ARCHIVO: ruta>>> solo si quedan estrictamente dentro de ruta_app."""
    if not ruta_app or not str(ruta_app).strip():
        return []
    base = Path(ruta_app)
    if not base.is_dir():
        return []
    base = base.resolve()
    escritos: list[str] = []
    for rel, contenido in _RE_ARCHIVO.findall(texto or ""):
        destino = (base / rel.strip()).resolve()
        if destino == base or base not in destino.parents:
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(contenido, encoding="utf-8")
        escritos.append(destino.relative_to(base).as_posix())
    return escritos


def _ejecutar_tarea(objetivo: str, ruta_app: str | None, tarea: dict[str, Any], ejecutar_ia: bool,
                    aplicar_archivos: bool = False) -> dict[str, Any]:
    inicio = time.perf_counter()
    res: dict[str, Any] = {k: tarea.get(k) for k in ("id", "titulo", "rol", "proveedor")}
    prompt = _prompt_subtarea(objetivo, ruta_app, tarea)
    if not ejecutar_ia:
        res.update(estado="simulado", resultado=f"[simulado] {prompt}")
    else:
        try:
            resp = proveedores_ia.consultar_proveedor_ia(
                str(tarea.get("proveedor") or ""), prompt, tarea.get("modelo") or None)
        except Exception as exc:  # noqa: BLE001 - un worker nunca debe tumbar el swarm
            resp = {"ok": False, "error": str(exc)}
        if resp.get("ok"):
            res.update(estado="ok", resultado=str(resp.get("respuesta", "")))
            if aplicar_archivos:
                res["archivos_escritos"] = _aplicar_archivos(ruta_app, res["resultado"])
        else:
            res.update(estado="error", resultado="", error=str(resp.get("error", "Error desconocido")))
    res["duracion_ms"] = int((time.perf_counter() - inicio) * 1000)
    return res


def ejecutar_swarm(
    objetivo: str,
    ruta_app: str | None = None,
    plan: list[dict] | None = None,
    ejecutar_ia: bool = True,
    aplicar_archivos: bool = False,
) -> dict[str, Any]:
    """Ejecuta las subtareas en paralelo (max 4) y consolida resultados."""
    if not plan:
        plan = planificar_swarm(objetivo, ruta_app)["plan"]
    plan = [t for t in plan if isinstance(t, dict)][:MAX_WORKERS]
    if not plan:
        raise ValueError("El plan del swarm esta vacio.")
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futuros = [pool.submit(_ejecutar_tarea, objetivo, ruta_app, t, ejecutar_ia, aplicar_archivos) for t in plan]
        resultados = [f.result() for f in futuros]
    completados = sum(1 for r in resultados if r["estado"] in {"ok", "simulado"})
    lineas = [f"Swarm: {objetivo} ({completados}/{len(resultados)} completados)"]
    for r in resultados:
        extra = (r.get("resultado") or r.get("error") or "").strip().splitlines()
        lineas.append(f"- [{r['estado']}] {r['titulo']} ({r['rol']}/{r['proveedor']}): {extra[0][:160] if extra else ''}")
    return {
        "ok": completados > 0,
        "objetivo": objetivo,
        "total_workers": len(resultados),
        "completados": completados,
        "resultados": resultados,
        "archivos_escritos": [a for r in resultados for a in r.get("archivos_escritos", [])],
        "resumen_integrado": "\n".join(lineas),
    }
