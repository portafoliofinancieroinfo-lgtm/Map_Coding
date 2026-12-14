"""Deteccion determinista de deriva documental y cobertura EGM (Peanuts & Hay)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from Backend.rutas import RAIZ
from Modulos.Auditoria import perfil_pisa

DIRECTORIOS_EGM_OBLIGATORIOS: tuple[str, ...] = (
    "Api",
    "Backend",
    "Documentacion",
    "Modulos",
    "Tests",
    "Ui",
    "Ui/Src/Base",
    "Ui/Src/Modulos",
    "skills",
)


def _leer_texto(ruta: Path) -> str:
    """Lee un archivo UTF-8 si existe; si no, retorna cadena vacia."""
    if not ruta.is_file():
        return ""
    return ruta.read_text(encoding="utf-8", errors="replace")


def _contar_espacios_ui(raiz: Path) -> list[str]:
    """Extrae los ids de ELEMENTOS_NAV en Ui/Src/App.tsx."""
    contenido = _leer_texto(raiz / "Ui" / "Src" / "App.tsx")
    bloque = re.search(
        r"const\s+ELEMENTOS_NAV\b.*?=\s*\[(.*?)\];",
        contenido,
        flags=re.DOTALL,
    )
    if not bloque:
        return []
    return re.findall(r'\bid:\s*"([a-z0-9_]+)"', bloque.group(1))


def _contar_rutas_api(raiz: Path) -> int:
    """Cuenta las rutas HTTP registradas en Api/rutas_*.py."""
    carpeta_api = raiz / "Api"
    if not carpeta_api.is_dir():
        return 0
    total = 0
    for ruta in sorted(carpeta_api.glob("rutas_*.py")):
        contenido = _leer_texto(ruta)
        total += len(re.findall(r"\benrutador\.ruta\s*\(", contenido))
    return total


def _listar_submodulos_reales(raiz: Path) -> list[str]:
    """Lista los subpaquetes reales dentro de Modulos/."""
    carpeta_modulos = raiz / "Modulos"
    if not carpeta_modulos.is_dir():
        return []
    return sorted(
        p.name
        for p in carpeta_modulos.iterdir()
        if p.is_dir() and not p.name.startswith(("__", "."))
    )


def _detectar_stack_http(raiz: Path) -> str:
    """Determina si el servidor HTTP usa fastapi o stdlib."""
    reqs = _leer_texto(raiz / "Backend" / "requirements.txt").lower()
    servidor = _leer_texto(raiz / "Api" / "servidor.py")
    if "fastapi" in reqs:
        return "fastapi"
    if "ThreadingHTTPServer" in servidor or "http.server" in servidor:
        return "stdlib"
    return "desconocido"


def detectar_deriva_egm(raiz: Path | None = None) -> dict[str, Any]:
    """Ejecuta controles deterministicos de cobertura README y deriva doc vs codigo."""
    raiz_real = (raiz or RAIZ).resolve()
    hallazgos: list[dict[str, str]] = []

    submodulos = _listar_submodulos_reales(raiz_real)
    espacios_ui = _contar_espacios_ui(raiz_real)
    total_rutas = _contar_rutas_api(raiz_real)
    stack_http = _detectar_stack_http(raiz_real)

    # 1. Cobertura Peanuts & Hay de README.md (solo directorios existentes en el proyecto)
    directorios_objetivo = [
        rel
        for rel in (*DIRECTORIOS_EGM_OBLIGATORIOS, *(f"Modulos/{nombre}" for nombre in submodulos))
        if (raiz_real / rel).is_dir()
    ]
    faltantes_readme: list[str] = []
    for rel in directorios_objetivo:
        ruta_readme = raiz_real / rel / "README.md"
        if not ruta_readme.is_file() or not _leer_texto(ruta_readme).strip():
            faltantes_readme.append(f"{rel}/README.md")
            hallazgos.append(
                {
                    "severidad": "Major",
                    "tipo": "cobertura_readme",
                    "archivo": f"{rel}/README.md",
                    "detalle": "Falta README.md del directorio o esta vacio.",
                }
            )

    # 2. Contrato protegido de Documentacion/1_PROGRAMA.md (solo estructura Map_Coding)
    programa_md = _leer_texto(raiz_real / "Documentacion" / "1_PROGRAMA.md")
    es_estructura_map_coding = (raiz_real / "Api").is_dir() and (raiz_real / "Modulos").is_dir()
    if programa_md and es_estructura_map_coding:
        for encabezado in (
            "## Vision general",
            "## Inventario detallado de pantallas y botones",
        ):
            if encabezado not in programa_md:
                hallazgos.append(
                    {
                        "severidad": "Blocker",
                        "tipo": "contrato_documentacion",
                        "archivo": "Documentacion/1_PROGRAMA.md",
                        "detalle": f"Falta la seccion obligatoria '{encabezado}'.",
                    }
                )

        if stack_http == "stdlib" and "fastapi" in programa_md.lower():
            hallazgos.append(
                {
                    "severidad": "Blocker",
                    "tipo": "deriva_stack",
                    "archivo": "Documentacion/1_PROGRAMA.md",
                    "detalle": "Documenta FastAPI/TrustedHostMiddleware pero el backend usa stdlib.",
                }
            )

    # 3. Deriva en README.md raiz (espacios UI y Modulos/*)
    readme_raiz = _leer_texto(raiz_real / "README.md")
    if readme_raiz and espacios_ui:
        match_esp = re.search(r"\b(\d+)\s+espacios\s+principales\b", readme_raiz)
        if match_esp and int(match_esp.group(1)) != len(espacios_ui):
            hallazgos.append(
                {
                    "severidad": "Blocker",
                    "tipo": "deriva_ui",
                    "archivo": "README.md",
                    "detalle": (
                        f"Declara {match_esp.group(1)} espacios principales; "
                        f"Ui/Src/App.tsx define {len(espacios_ui)} ({', '.join(espacios_ui)})."
                    ),
                }
            )

    # 4. Submodulos omitidos en AGENTS.md
    agents_md = _leer_texto(raiz_real / "AGENTS.md")
    if agents_md:
        for mod in submodulos:
            if f"Modulos/{mod}" not in agents_md:
                hallazgos.append(
                    {
                        "severidad": "Major",
                        "tipo": "deriva_modulos",
                        "archivo": "AGENTS.md",
                        "detalle": f"No menciona el submodulo real 'Modulos/{mod}'.",
                    }
                )

    # 5. Perfil del Examen PISA aprobado frente a la documentacion que lo origino
    perfil = perfil_pisa.cargar_perfil_aprobado(raiz_real)
    if perfil:
        for fuente in perfil_pisa.fuentes_desactualizadas(raiz_real, perfil):
            hallazgos.append(
                {
                    "severidad": "Major",
                    "tipo": "perfil_pisa_desactualizado",
                    "archivo": fuente,
                    "detalle": "Cambio despues de aprobar perfil_pisa.json; revisa si el perfil sigue vigente (skill map-coding-pisa-perfil).",
                }
            )

    blockers = sum(1 for h in hallazgos if h["severidad"] == "Blocker")
    return {
        "ok": blockers == 0,
        "resumen": {
            "directorios_verificados": len(directorios_objetivo),
            "readme_faltantes": len(faltantes_readme),
            "submodulos_reales": submodulos,
            "espacios_ui_reales": espacios_ui,
            "rutas_api_reales": total_rutas,
            "stack_http_real": stack_http,
            "total_hallazgos": len(hallazgos),
            "blockers": blockers,
        },
        "hallazgos": hallazgos,
    }


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada CLI para ejecutar deteccion de deriva EGM."""
    parser = argparse.ArgumentParser(
        description="Verifica cobertura de READMEs y deriva documental vs codigo."
    )
    parser.add_argument("--json", action="store_true", help="Imprime salida JSON.")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Devuelve codigo de salida 1 ante cualquier hallazgo.",
    )
    args = parser.parse_args(argv)

    resultado = detectar_deriva_egm()
    if args.json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        res = resultado["resumen"]
        print(
            f"EGM Drift: {res['directorios_verificados']} dirs, "
            f"{res['readme_faltantes']} README faltantes, "
            f"{len(res['espacios_ui_reales'])} espacios UI, "
            f"{res['rutas_api_reales']} rutas API, "
            f"stack={res['stack_http_real']}, "
            f"hallazgos={res['total_hallazgos']} (blockers={res['blockers']})"
        )
        for h in resultado["hallazgos"]:
            print(f"- [{h['severidad']}] {h['archivo']}: {h['detalle']}")

    if args.strict and resultado["hallazgos"]:
        return 1
    return 0 if resultado["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
