"""Modo Automatico: inspecciona una app real, detecta stack, faltantes, mejoras y alcance."""

import json
import re
from pathlib import Path
from typing import Any

from Backend.rutas import RAIZ
from Modulos.Codigo import proveedores_ia

IGNORADAS = {".git", ".venv", "node_modules", "__pycache__", "dist", ".pytest_cache", "build"}
PROHIBIDAS = {"utils", "helpers", "common", "misc"}
MAX_ARCHIVOS = 4000
CLAVE = (
    "README.md", "requirements.txt", "package.json", "tsconfig.json", "vite.config.ts",
    "Dockerfile", "docker-compose.yml", ".env.example", "pyproject.toml", ".gitignore",
)


def _escanear(raiz: Path) -> tuple[list[str], list[str]]:
    """Devuelve (archivos relativos, carpetas relativas) ignorando directorios pesados."""
    archivos: list[str] = []
    carpetas: list[str] = []
    pendientes = [raiz]
    while pendientes and len(archivos) < MAX_ARCHIVOS:
        actual = pendientes.pop()
        try:
            entradas = sorted(actual.iterdir())
        except OSError:
            continue
        for entrada in entradas:
            if entrada.name in IGNORADAS:
                continue
            rel = entrada.relative_to(raiz).as_posix()
            if entrada.is_dir():
                carpetas.append(rel)
                pendientes.append(entrada)
            else:
                archivos.append(rel)
    return archivos, carpetas


def _leer(raiz: Path, rel: str) -> str:
    try:
        return (raiz / rel).read_text(encoding="utf-8", errors="replace")[:20000]
    except OSError:
        return ""


def _detectar_stack(raiz: Path, archivos: list[str]) -> list[str]:
    stack: list[str] = []
    py = [a for a in archivos if a.endswith(".py")]
    if py:
        stack.append("Python")
        texto = " ".join(_leer(raiz, a) for a in archivos if a.lower() in {"requirements.txt", "pyproject.toml"})
        texto += " ".join(_leer(raiz, a) for a in py[:40])
        for marca, nombre in (("fastapi", "FastAPI"), ("flask", "Flask"), ("django", "Django")):
            if re.search(rf"\b{marca}\b", texto, re.IGNORECASE):
                stack.append(nombre)
    if "package.json" in archivos or any(a.endswith("/package.json") for a in archivos):
        stack.append("Node")
        pkg = next((a for a in archivos if a.endswith("package.json")), "")
        try:
            datos = json.loads(_leer(raiz, pkg) or "{}")
        except ValueError:
            datos = {}
        deps = {**datos.get("dependencies", {}), **datos.get("devDependencies", {})}
        if "react" in deps:
            stack.append("React")
        if "vite" in deps:
            stack.append("Vite")
        if "typescript" in deps:
            stack.append("TypeScript")
    if any(a.endswith((".ts", ".tsx")) for a in archivos) and "TypeScript" not in stack:
        stack.append("TypeScript")
    if any(a.endswith((".db", ".sqlite", ".sqlite3")) for a in archivos) or any("sqlite3" in _leer(raiz, a) for a in py[:40]):
        stack.append("SQLite")
    if any(a.endswith(".sql") for a in archivos):
        stack.append("SQL")
    if any(Path(a).name.lower().startswith(("dockerfile", "docker-compose")) for a in archivos):
        stack.append("Docker")
    if _tiene_tests(archivos):
        stack.append("Tests")
    return stack


def _tiene_tests(archivos: list[str]) -> bool:
    return any(
        re.search(r"(^|/)(tests?)/", a, re.IGNORECASE) or re.search(r"(^|/)(test_[^/]*\.py|[^/]*\.(test|spec)\.[jt]sx?)$", a)
        for a in archivos
    )


def _detectar_faltantes(archivos: list[str], carpetas: list[str], stack: list[str]) -> list[str]:
    nombres = {Path(a).name for a in archivos}
    faltantes: list[str] = []
    if not _tiene_tests(archivos):
        faltantes.append("Tests/ o archivos de test")
    if "README.md" not in nombres:
        faltantes.append("README.md")
    if ".env.example" not in nombres:
        faltantes.append(".env.example")
    if ".gitignore" not in nombres:
        faltantes.append(".gitignore")
    if "Python" in stack and not ({"requirements.txt", "pyproject.toml"} & nombres):
        faltantes.append("requirements.txt o pyproject.toml")
    if "Node" in stack and "tsconfig.json" not in nombres and "TypeScript" in stack:
        faltantes.append("tsconfig.json")
    if not ({"requirements.txt", "pyproject.toml", "package.json"} & nombres):
        faltantes.append("manifiesto de dependencias (requirements.txt/package.json)")
    for carpeta in carpetas:
        if Path(carpeta).name.lower() in PROHIBIDAS:
            faltantes.append(f"Renombrar carpeta generica prohibida: {carpeta}")
    return list(dict.fromkeys(faltantes))


def _mejoras_deterministas(faltantes: list[str], stack: list[str]) -> list[dict[str, str]]:
    mejoras: list[dict[str, str]] = []
    for falta in faltantes:
        impacto = "alto" if falta.startswith(("Tests", "Renombrar")) else "medio"
        mejoras.append({"titulo": f"Resolver: {falta}", "impacto": impacto,
                        "detalle": f"Agregar o corregir `{falta}` para mejorar mantenibilidad y verificabilidad."})
    if "Python" in stack and "FastAPI" not in stack:
        mejoras.append({"titulo": "Exponer API HTTP", "impacto": "bajo",
                        "detalle": "Evaluar una capa Api/ fina sobre la logica de dominio."})
    if "Docker" not in stack:
        mejoras.append({"titulo": "Contenerizar", "impacto": "bajo",
                        "detalle": "Agregar Dockerfile para despliegue reproducible."})
    if not mejoras:
        mejoras.append({"titulo": "Mantener cobertura y CI", "impacto": "bajo",
                        "detalle": "La estructura base esta completa; automatizar lint, tests y build en CI."})
    return mejoras


def _alcance_determinista(faltantes: list[str], stack: list[str]) -> list[dict[str, Any]]:
    alcance: list[dict[str, Any]] = [
        {"fase": "1. Exploracion y documentacion", "objetivo": "Mapear estructura y documentar la app.",
         "entregables": ["README.md actualizado", ".env.example"], "rol_sugerido": "exploracion"},
    ]
    if {"Python", "FastAPI", "Flask", "Django", "SQLite", "SQL"} & set(stack):
        alcance.append({"fase": "2. Backend", "objetivo": "Completar logica, API y datos.",
                        "entregables": ["Endpoints y modulos faltantes", "Manifiesto de dependencias"],
                        "rol_sugerido": "backend"})
    if {"React", "TypeScript", "Vite", "Node"} & set(stack):
        alcance.append({"fase": "3. Frontend", "objetivo": "Completar vistas y consumo de API.",
                        "entregables": ["Vistas pendientes", "tsconfig.json y build limpio"],
                        "rol_sugerido": "frontend"})
    alcance.append({"fase": f"{len(alcance) + 1}. Pruebas y auditoria", "objetivo": "Cubrir con tests y auditar fronteras.",
                    "entregables": ["Suite de tests en verde", "Informe de auditoria"], "rol_sugerido": "tests"})
    return alcance


def _extraer_json(texto: str) -> dict[str, Any] | None:
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio < 0 or fin <= inicio:
        return None
    try:
        datos = json.loads(texto[inicio:fin + 1])
    except ValueError:
        return None
    return datos if isinstance(datos, dict) else None


def _enriquecer_con_ia(proveedor: str, nombre: str, stack: list[str], archivos_clave: list[str],
                       faltantes: list[str]) -> tuple[list[dict], list[dict], str] | None:
    prompt = (
        "Eres arquitecto de software. Analiza esta app y responde SOLO JSON con las claves "
        '"resumen" (str), "mejoras" (lista de {titulo, impacto, detalle}) y "alcance" '
        '(lista de {fase, objetivo, entregables[], rol_sugerido}).\n'
        f"App: {nombre}\nStack: {', '.join(stack)}\nArchivos clave: {', '.join(archivos_clave)}\n"
        f"Faltantes: {', '.join(faltantes) or 'ninguno'}"
    )
    try:
        resp = proveedores_ia.consultar_proveedor_ia(proveedor, prompt)
    except Exception:  # noqa: BLE001 - la IA nunca debe romper el analisis determinista
        return None
    if not isinstance(resp, dict) or not resp.get("ok"):
        return None
    texto = str(resp.get("respuesta", ""))
    datos = _extraer_json(texto)
    if not datos:
        return [], [], texto.strip()[:1500]
    mejoras = [m for m in datos.get("mejoras", []) if isinstance(m, dict) and m.get("titulo")]
    alcance = [a for a in datos.get("alcance", []) if isinstance(a, dict) and a.get("fase")]
    return mejoras, alcance, str(datos.get("resumen", "")).strip() or texto.strip()[:1500]


def analizar_app_automatico(
    ruta_app: str | None = None,
    proveedor: str = "ollama",
    usar_ia: bool = True,
) -> dict[str, Any]:
    """Escanea una app y propone faltantes, mejoras y alcance (IA opcional con respaldo)."""
    raiz = Path(ruta_app).expanduser() if (ruta_app or "").strip() else RAIZ
    if not raiz.is_dir():
        raise FileNotFoundError(f"El directorio de la app no existe: {raiz}")
    raiz = raiz.resolve()
    archivos, carpetas = _escanear(raiz)
    stack = _detectar_stack(raiz, archivos)
    nombres = {Path(a).name: a for a in reversed(archivos)}
    archivos_clave = [nombres[n] for n in CLAVE if n in nombres]
    faltantes = _detectar_faltantes(archivos, carpetas, stack)
    mejoras = _mejoras_deterministas(faltantes, stack)
    alcance = _alcance_determinista(faltantes, stack)
    resumen_ia = ""
    if usar_ia:
        enriquecido = _enriquecer_con_ia(proveedor, raiz.name, stack, archivos_clave, faltantes)
        if enriquecido is not None:
            mejoras_ia, alcance_ia, resumen_ia = enriquecido
            mejoras = mejoras_ia or mejoras
            alcance = alcance_ia or alcance
    return {
        "ok": True,
        "ruta_app": str(raiz),
        "nombre_app": raiz.name,
        "stack": stack,
        "archivos_clave": archivos_clave,
        "faltantes": faltantes,
        "mejoras": mejoras,
        "alcance": alcance,
        "resumen_ia": resumen_ia,
    }
