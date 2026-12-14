"""Propositor de documentacion viva y reorganizacion de carpetas/archivos."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from Backend import rutas
from Modulos.Codigo import medidor_estructura


def _resolver_raiz(ruta_proyecto: str | None) -> Path:
    raiz = Path(ruta_proyecto).expanduser() if (ruta_proyecto or "").strip() else rutas.RAIZ
    if not raiz.exists() or not raiz.is_dir():
        raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {raiz}")
    return raiz.resolve()


def _plantillas_documentos(nombre_proyecto: str) -> list[dict[str, str]]:
    """Define los documentos clave esperados y su plantilla sugerida."""
    return [
        {
            "objetivo": "README.md",
            "tipo_chequeo": "archivo",
            "prioridad": "alta",
            "titulo": "Crear `README.md` principal",
            "accion_sugerida": "Documentar proposito, instalacion, comandos de ejecucion y pruebas en `README.md`.",
            "plantilla_sugerida": (
                f"# {nombre_proyecto}\n\n"
                "## Proposito\nDescribe brevemente que resuelve el proyecto.\n\n"
                "## Inicio rapido\n```bash\n# Instalar y ejecutar\n```\n\n"
                "## Verificacion\n```bash\n# Comandos de tests y lint\n```\n"
            ),
        },
        {
            "objetivo": "AGENTS.md",
            "tipo_chequeo": "archivo",
            "prioridad": "alta",
            "titulo": "Crear `AGENTS.md` de contrato operativo",
            "accion_sugerida": "Definir reglas de fronteras, comandos de verificacion y convenciones para agentes IA.",
            "plantilla_sugerida": (
                f"# AGENTS.md — {nombre_proyecto}\n\n"
                "## Comandos de verificacion\n- Tests: `...`\n- Lint: `...`\n\n"
                "## Fronteras y convenciones\n- Mantener flujo unidireccional de dependencias.\n"
                "- Registrar pendientes en `Documentacion/planes/PENDIENTES.md`.\n"
            ),
        },
        {
            "objetivo": "Documentacion/1_PROGRAMA.md",
            "tipo_chequeo": "archivo",
            "prioridad": "alta",
            "titulo": "Crear `Documentacion/1_PROGRAMA.md` (documentacion viva)",
            "accion_sugerida": "Centralizar vision general, arquitectura modular e inventario de pantallas/botones.",
            "plantilla_sugerida": (
                f"# 1. Programa y Arquitectura de {nombre_proyecto}\n\n"
                "## Vision general\nResumen de arquitectura, modulos y almacenamiento.\n\n"
                "## Inventario detallado de pantallas y botones\n- Vista principal: ...\n"
            ),
        },
        {
            "objetivo": "Documentacion/adr/",
            "tipo_chequeo": "directorio_con_md",
            "prioridad": "media",
            "titulo": "Crear carpeta `Documentacion/adr/` con primer ADR",
            "accion_sugerida": "Crear `Documentacion/adr/0001-arquitectura-base.md` para registrar decisiones tecnicas.",
            "plantilla_sugerida": (
                "# ADR-0001: Arquitectura base\n\n"
                "- **Estado:** Aceptada\n"
                "- **Contexto:** ...\n"
                "- **Decision:** ...\n"
                "- **Consecuencias:** ...\n"
            ),
        },
        {
            "objetivo": "Documentacion/planes/PENDIENTES.md",
            "tipo_chequeo": "archivo",
            "prioridad": "alta",
            "titulo": "Crear `Documentacion/planes/PENDIENTES.md`",
            "accion_sugerida": "Mantener una unica fuente de verdad para tareas pendientes con estado e id (`P-001`).",
            "plantilla_sugerida": (
                "# Pendientes\n\n"
                "Formato: `P-NNN | estado | fecha | que y por que | hecho cuando`\n\n"
                "P-001 | abierto | 2026-01-01 | Definir backlog inicial | Primer hito verificado\n"
            ),
        },
        {
            "objetivo": "llms.txt",
            "tipo_chequeo": "archivo",
            "prioridad": "media",
            "titulo": "Crear `llms.txt` para navegacion rapida de agentes",
            "accion_sugerida": "Incluir enlaces cortos a la documentacion, arquitectura y CLI del proyecto en `llms.txt`.",
            "plantilla_sugerida": (
                f"# {nombre_proyecto}\n\n"
                f"> Mapa rapido del repositorio {nombre_proyecto} para modelos de lenguaje.\n\n"
                "## Documentacion clave\n"
                "- [README](README.md)\n"
                "- [AGENTS](AGENTS.md)\n"
                "- [Programa](Documentacion/1_PROGRAMA.md)\n"
                "- [Pendientes](Documentacion/planes/PENDIENTES.md)\n"
            ),
        },
    ]


def _falta_documento(raiz: Path, spec: dict[str, str]) -> bool:
    objetivo = spec["objetivo"]
    ruta = raiz / objetivo.rstrip("/")
    if spec["tipo_chequeo"] == "directorio_con_md":
        if not ruta.is_dir():
            return True
        return not any(p.is_file() and p.suffix.lower() == ".md" for p in ruta.iterdir())
    return not ruta.is_file()


def proponer_documentacion_y_organizacion(ruta_proyecto: str | None = None) -> dict[str, Any]:
    """Detecta documentos clave faltantes y oportunidades de reorganizacion en un proyecto."""
    raiz = _resolver_raiz(ruta_proyecto)
    medicion = medidor_estructura.medir_estructura(raiz)

    propuestas: list[dict[str, Any]] = []
    documentos_faltantes: list[str] = []

    for spec in _plantillas_documentos(raiz.name):
        if _falta_documento(raiz, spec):
            documentos_faltantes.append(spec["objetivo"])
            propuestas.append({
                "tipo": "documento_faltante",
                "prioridad": spec["prioridad"],
                "objetivo": spec["objetivo"],
                "titulo": spec["titulo"],
                "accion_sugerida": spec["accion_sugerida"],
                "plantilla_sugerida": spec["plantilla_sugerida"],
            })

    sueltos = (medicion.get("raiz") or {}).get("sueltos") or []
    if sueltos:
        propuestas.append({
            "tipo": "reorganizacion",
            "prioridad": "media" if len(sueltos) > int((medicion.get("raiz") or {}).get("umbral_sueltos") or 6) else "baja",
            "objetivo": ", ".join(sueltos[:6]),
            "titulo": f"Reubicar {len(sueltos)} archivo(s) suelto(s) en la raiz",
            "accion_sugerida": "Mover scripts, notas o datos sueltos en la raiz hacia carpetas dedicadas (`Scripts/`, `Datos/`, `Documentacion/`).",
        })

    for dup in medicion.get("carpetas_duplicadas") or []:
        carpetas = ", ".join(dup["carpetas"])
        propuestas.append({
            "tipo": "reorganizacion",
            "prioridad": "alta",
            "objetivo": carpetas,
            "titulo": f"Consolidar carpetas duplicadas de `{dup['familia']}` ({carpetas})",
            "accion_sugerida": f"Unificar el contenido de {carpetas} en una sola carpeta canonica.",
        })

    for huerfana in medicion.get("carpetas_huerfanas") or []:
        propuestas.append({
            "tipo": "reorganizacion",
            "prioridad": "baja",
            "objetivo": f"{huerfana}/",
            "titulo": f"Revisar carpeta huerfana `{huerfana}/`",
            "accion_sugerida": f"Confirmar si `{huerfana}/` sigue siendo necesaria, referenciarla en `README.md` o retirarla.",
        })

    for vacia in medicion.get("carpetas_vacias") or []:
        propuestas.append({
            "tipo": "reorganizacion",
            "prioridad": "baja",
            "objetivo": f"{vacia}/",
            "titulo": f"Limpiar carpeta vacia `{vacia}/`",
            "accion_sugerida": f"Eliminar `{vacia}/` si no se usa o agregar un `.gitkeep`/README si es intencional.",
        })

    for pesado in medicion.get("archivos_pesados") or []:
        propuestas.append({
            "tipo": "reorganizacion",
            "prioridad": "media",
            "objetivo": pesado["archivo"],
            "titulo": f"Sacar archivo pesado `{pesado['archivo']}` ({pesado['peso']})",
            "accion_sugerida": "Mover artefactos pesados a almacenamiento local ignorado en `.gitignore` o usar Git LFS.",
        })

    for idx, prop in enumerate(propuestas, start=1):
        prop["id"] = f"DOC-{idx:03d}"

    problemas_org = sum(1 for p in propuestas if p["tipo"] == "reorganizacion")

    return {
        "ok": True,
        "ruta_app": str(raiz),
        "documentos_faltantes": documentos_faltantes,
        "organizacion": {
            "sueltos_raiz": sueltos,
            "carpetas_duplicadas": medicion.get("carpetas_duplicadas") or [],
            "carpetas_huerfanas": medicion.get("carpetas_huerfanas") or [],
            "carpetas_vacias": medicion.get("carpetas_vacias") or [],
            "archivos_pesados": medicion.get("archivos_pesados") or [],
            "penalizacion": medicion.get("penalizacion", 0),
        },
        "resumen": {
            "total_propuestas": len(propuestas),
            "docs_faltantes": len(documentos_faltantes),
            "problemas_organizacion": problemas_org,
        },
        "propuestas": propuestas,
    }
