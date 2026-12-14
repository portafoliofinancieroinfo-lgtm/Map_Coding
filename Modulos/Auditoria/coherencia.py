"""Examen de coherencia triple: Documentacion <-> Front <-> Back <-> Auto-CLI."""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from Backend import rutas

_RE_ARCHIVO_BACKTICK = re.compile(r"`([A-Za-z0-9_./-]+\.(?:py|md|ts|tsx|go|bat|ps1|sh|yaml|yml|json))`")
_RE_DIR_VERIFICACION = re.compile(r"(?:Push-Location|cd(?:\s+/d)?)\s+([A-Za-z0-9_./-]+)")
_RE_CLI_ENDPOINTS = re.compile(r'"metodo"\s*:\s*"[A-Z]+"')


def _buscar_guias_uso(raiz: Path) -> list[Path]:
    encontradas: list[Path] = []
    for carpeta in ("Documentacion", "docs"):
        d = raiz / carpeta
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*.md")):
            if any(k in p.name.lower() for k in ("guia", "uso", "manual", "usuario", "tutorial", "usage", "howto")):
                encontradas.append(p)
    return encontradas


def _evaluar_docs_y_comandos(raiz: Path) -> dict[str, Any]:
    hallazgos: list[dict[str, Any]] = []
    guias = _buscar_guias_uso(raiz)
    referencias_verificadas = 0
    referencias_rotas: list[str] = []

    if not guias:
        hallazgos.append({
            "eje": "documentacion",
            "severidad": "media",
            "detalle": "No se encontro guia de uso en Documentacion/ o docs/.",
        })

    for guia in guias:
        rel_guia = guia.relative_to(raiz).as_posix()
        texto = guia.read_text(encoding="utf-8", errors="ignore")
        for m in _RE_ARCHIVO_BACKTICK.finditer(texto):
            ref = m.group(1).strip()
            if ref.startswith("http") or ref.endswith(".xlsx") or "*" in ref:
                continue
            referencias_verificadas += 1
            if not (raiz / ref).exists() and not any((raiz / c / ref).exists() for c in ("Documentacion", "docs")):
                item = f"{rel_guia}:{ref}"
                if item not in referencias_rotas:
                    referencias_rotas.append(item)

    if referencias_rotas:
        hallazgos.append({
            "eje": "documentacion",
            "severidad": "alta",
            "detalle": "Guia de uso referencia archivos inexistentes: " + ", ".join(referencias_rotas[:5]),
        })

    dirs_rotos: list[str] = []
    agents = raiz / "AGENTS.md"
    if agents.is_file():
        texto_agents = agents.read_text(encoding="utf-8", errors="ignore")
        for m in _RE_DIR_VERIFICACION.finditer(texto_agents):
            d = m.group(1).strip().strip(";")
            if d and not (raiz / d).exists() and d not in dirs_rotos:
                dirs_rotos.append(d)
    if dirs_rotos:
        hallazgos.append({
            "eje": "documentacion",
            "severidad": "alta",
            "detalle": "AGENTS.md cita directorios inexistentes en comandos: " + ", ".join(dirs_rotos[:5]),
        })

    puntaje = 100
    if not guias:
        puntaje -= 30
    if referencias_rotas:
        puntaje -= min(40, 15 * len(referencias_rotas))
    if dirs_rotos:
        puntaje -= min(30, 15 * len(dirs_rotos))

    return {
        "puntaje": max(0, puntaje),
        "guias_uso": [g.relative_to(raiz).as_posix() for g in guias],
        "referencias_verificadas": referencias_verificadas,
        "referencias_rotas": referencias_rotas,
        "directorios_rotos_agents": dirs_rotos,
        "hallazgos": hallazgos,
    }


def _evaluar_front_back(mapa_codigo: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(mapa_codigo, dict):
        return {
            "puntaje": 100,
            "conectadas": 0,
            "sin_handler": 0,
            "sin_consumidor": 0,
            "sin_handler_rutas": [],
            "hallazgos": [],
        }

    conexiones = mapa_codigo.get("conexiones") or []
    conectadas = [c for c in conexiones if c.get("estado") == "conectada"]
    sin_handler = [c for c in conexiones if c.get("estado") == "sin_handler"]
    sin_consumidor = [c for c in conexiones if c.get("estado") == "sin_consumidor"]

    # Excluir comentarios/etiquetas terminadas en ')' o '.' si se colaron en el parseo estatico
    sin_handler_reales = [
        c for c in sin_handler
        if not str(c.get("ruta") or "").endswith((")", "."))
    ]

    hallazgos: list[dict[str, Any]] = []
    if sin_handler_reales:
        rutas_txt = ", ".join(str(c.get("ruta")) for c in sin_handler_reales[:5])
        hallazgos.append({
            "eje": "front_back",
            "severidad": "alta",
            "detalle": f"{len(sin_handler_reales)} llamadas front sin handler directo en el mapa ({rutas_txt}).",
        })

    total_activas = len(conectadas) + len(sin_handler_reales)
    puntaje = 100 if total_activas == 0 else round((len(conectadas) / total_activas) * 100)
    return {
        "puntaje": puntaje,
        "conectadas": len(conectadas),
        "sin_handler": len(sin_handler_reales),
        "sin_consumidor": len(sin_consumidor),
        "sin_handler_rutas": [str(c.get("ruta")) for c in sin_handler_reales],
        "hallazgos": hallazgos,
    }


def _evaluar_cli_y_back(raiz: Path, mapa_codigo: dict[str, Any] | None) -> dict[str, Any]:
    clis = sorted(raiz.glob("cli_*.py"))
    if not clis:
        return {
            "puntaje": 100,
            "cli_presente": False,
            "cli_archivo": "",
            "endpoints_cli": 0,
            "endpoints_back": len((mapa_codigo or {}).get("endpoints_back") or []),
            "skill_sincronizada": True,
            "hallazgos": [],
        }

    cli_path = clis[0]
    cli_txt = cli_path.read_text(encoding="utf-8", errors="ignore")
    endpoints_cli = len(_RE_CLI_ENDPOINTS.findall(cli_txt))
    endpoints_back = len((mapa_codigo or {}).get("endpoints_back") or [])

    slug = cli_path.stem.removeprefix("cli_")
    skill_path = raiz / "skills" / slug / "SKILL.md"
    skill_ok = skill_path.is_file() and skill_path.stat().st_size > 50

    hallazgos: list[dict[str, Any]] = []
    if not skill_ok:
        hallazgos.append({
            "eje": "cli_back",
            "severidad": "media",
            "detalle": f"Falta skill sincronizada en skills/{slug}/SKILL.md para {cli_path.name}.",
        })

    cobertura = 100
    if endpoints_back > 0 and endpoints_cli > 0:
        ratio = min(1.0, endpoints_cli / endpoints_back)
        cobertura = round(ratio * 100)
        if cobertura < 70:
            hallazgos.append({
                "eje": "cli_back",
                "severidad": "media",
                "detalle": f"{cli_path.name} cubre {endpoints_cli}/{endpoints_back} endpoints del backend ({cobertura}%).",
            })

    puntaje = cobertura if skill_ok else max(0, cobertura - 20)
    return {
        "puntaje": puntaje,
        "cli_presente": True,
        "cli_archivo": cli_path.relative_to(raiz).as_posix(),
        "endpoints_cli": endpoints_cli,
        "endpoints_back": endpoints_back,
        "skill_sincronizada": skill_ok,
        "hallazgos": hallazgos,
    }


def evaluar_coherencia(raiz: Path | str | None = None, mapa_codigo: dict[str, Any] | None = None) -> dict[str, Any]:
    """Ejecuta el examen unificado de coherencia triple: Docs <-> Front <-> Back <-> CLI."""
    raiz_real = Path(raiz).resolve() if raiz else rutas.RAIZ.resolve()
    if not raiz_real.exists() or not raiz_real.is_dir():
        raise ValueError(f"La ruta del proyecto no existe: {raiz_real}")

    eje_docs = _evaluar_docs_y_comandos(raiz_real)
    eje_fb = _evaluar_front_back(mapa_codigo)
    eje_cli = _evaluar_cli_y_back(raiz_real, mapa_codigo)

    hallazgos = eje_docs["hallazgos"] + eje_fb["hallazgos"] + eje_cli["hallazgos"]
    puntaje = round((eje_docs["puntaje"] + eje_fb["puntaje"] + eje_cli["puntaje"]) / 3)
    altas = sum(1 for h in hallazgos if h.get("severidad") == "alta")

    return {
        "ok": altas == 0 and puntaje >= 75,
        "ruta_app": str(raiz_real),
        "puntaje_coherencia": puntaje,
        "alineacion_triple": {
            "documentacion": eje_docs["puntaje"],
            "front_back": eje_fb["puntaje"],
            "cli_back": eje_cli["puntaje"],
        },
        "ejes": {
            "documentacion": eje_docs,
            "front_back": eje_fb,
            "cli_back": eje_cli,
        },
        "total_hallazgos": len(hallazgos),
        "hallazgos": hallazgos,
    }
