"""Medidor de estructura: peso y cantidad por carpeta, archivos sueltos, carpetas duplicadas y huerfanas."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

IGNORADAS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__", "dist", "build", ".pytest_cache",
    ".ruff_cache", ".mypy_cache", ".next", ".turbo", "coverage", "htmlcov", ".idea", ".vscode",
}
TOPE_ARCHIVOS = 40_000
UMBRAL_CARPETA_NUMEROSA = 500
UMBRAL_CARPETA_PESADA = 50 * 1024 * 1024
UMBRAL_PROFUNDIDAD = 7
UMBRAL_ARCHIVO_PESADO = 5 * 1024 * 1024
UMBRAL_SUELTOS_RAIZ = 6
TOPE_TEXTO_BYTES = 200_000
TOPE_ARCHIVOS_TEXTO = 3_000

# Familias de carpetas equivalentes: tener dos de la misma familia en la raiz es duplicar el lugar de lo mismo.
FAMILIAS = {
    "documentacion": {"docs", "doc", "documentacion", "documentation", "wiki", "manual", "manuales", "guias"},
    "pruebas": {"test", "tests", "__tests__", "spec", "specs"},
    "scripts": {"script", "scripts", "tools", "herramientas", "bin"},
    "configuracion": {"config", "configs", "configuracion", "conf"},
}
# Carpetas habituales que nadie referencia por nombre pero son legitimas.
ESTANDAR = {"src", "app", "lib", "public", "assets", "static", "skills", "github", "docs"} | {
    n for nombres in FAMILIAS.values() for n in nombres
}

_RAIZ_CONFIG = re.compile(
    r"^(readme|license|licence|changelog|contributing|code_of_conduct|security|notice)(\..+)?$"
    r"|^(agents|claude|llms)\.(md|txt)$"
    r"|^(pyproject|setup|tox|pytest|package|package-lock|tsconfig.*|vite\.config.*|go|cargo|pom|build)\.(toml|cfg|ini|json|mod|sum|lock|xml|gradle|ts|js)$"
    r"|^requirements.*\.txt$|^(dockerfile|makefile|procfile|justfile)$|^docker-compose.*\.ya?ml$"
    r"|^\.(gitignore|gitattributes|dockerignore|env\.example|editorconfig|coverage|prettierrc.*|eslintrc.*|npmrc|nvmrc)$"
    r"|^(yarn|pnpm)-lock\.ya?ml$|^\w*\.ya?ml$",
    re.IGNORECASE,
)
_RAIZ_LANZADOR = re.compile(r"\.(bat|cmd|sh|ps1|exe|lnk)$|^abrir[ _].+\.cs$", re.IGNORECASE)
_EXT_TEXTO = {".py", ".ts", ".tsx", ".js", ".jsx", ".md", ".json", ".toml", ".yml", ".yaml", ".bat", ".cs", ".sh", ".txt", ".css", ".html", ".go", ".sql"}


def _humano(n: int) -> str:
    for unidad in ("B", "KB", "MB", "GB"):
        if n < 1024 or unidad == "GB":
            return f"{n:.0f} {unidad}" if unidad == "B" else f"{n:.1f} {unidad}"
        n /= 1024
    return f"{n} B"


def _recorrer(raiz: Path) -> tuple[dict[str, dict[str, Any]], list[tuple[Path, int]], int, bool]:
    """Recorre el proyecto sin entrar en carpetas ignoradas; devuelve metricas por carpeta de 1er nivel."""
    por_carpeta: dict[str, dict[str, Any]] = {}
    pesados: list[tuple[Path, int]] = []
    total = 0
    truncado = False
    for actual, dirs, archivos in os.walk(raiz, followlinks=False):
        dirs[:] = [d for d in dirs if d not in IGNORADAS and not os.path.islink(os.path.join(actual, d))]
        rel = Path(actual).relative_to(raiz)
        if not rel.parts:
            continue
        primera = rel.parts[0]
        if primera.startswith("."):
            dirs[:] = []
            continue
        info = por_carpeta.setdefault(primera, {"archivos": 0, "peso": 0, "profundidad": 1})
        info["profundidad"] = max(info["profundidad"], len(rel.parts))
        for nombre in archivos:
            ruta = Path(actual) / nombre
            if ruta.is_symlink():
                continue
            try:
                tam = ruta.stat().st_size
            except OSError:
                continue
            total += 1
            info["archivos"] += 1
            info["peso"] += tam
            if tam >= UMBRAL_ARCHIVO_PESADO:
                pesados.append((ruta, tam))
        if total >= TOPE_ARCHIVOS:
            truncado = True
            break
    return por_carpeta, pesados, total, truncado


def _huerfanas(raiz: Path, candidatas: list[str]) -> list[str]:
    """Carpetas de 1er nivel cuyo nombre no aparece en ningun texto fuera de ellas."""
    if not candidatas:
        return []
    textos: list[tuple[str, str]] = []
    for actual, dirs, archivos in os.walk(raiz, followlinks=False):
        dirs[:] = [d for d in dirs if d not in IGNORADAS]
        rel = Path(actual).relative_to(raiz)
        propia = rel.parts[0] if rel.parts else ""
        for nombre in archivos:
            ruta = Path(actual) / nombre
            if ruta.suffix.lower() not in _EXT_TEXTO and nombre.lower() not in {"dockerfile", ".gitignore", ".dockerignore"}:
                continue
            try:
                if ruta.stat().st_size > TOPE_TEXTO_BYTES:
                    continue
                textos.append((propia, ruta.read_text(encoding="utf-8", errors="ignore").lower()))
            except OSError:
                continue
        if len(textos) >= TOPE_ARCHIVOS_TEXTO:
            return []  # proyecto demasiado grande para afirmarlo con fiabilidad
    huerfanas = []
    for nombre in candidatas:
        patron = re.compile(rf"(?<![\w-]){re.escape(nombre.lower())}(?![\w])")
        if not any(propia != nombre and patron.search(t) for propia, t in textos):
            huerfanas.append(nombre)
    return huerfanas


def medir_estructura(raiz: Path) -> dict[str, Any]:
    """Mide el proyecto y devuelve hallazgos, sugerencias y la penalizacion (0-100) a restar al puntaje."""
    por_carpeta, pesados, total, truncado = _recorrer(raiz)
    carpetas = []
    for nombre, i in sorted(por_carpeta.items(), key=lambda kv: -kv[1]["peso"]):
        estados = []
        if i["archivos"] > UMBRAL_CARPETA_NUMEROSA:
            estados.append("numerosa")
        if i["peso"] > UMBRAL_CARPETA_PESADA:
            estados.append("pesada")
        if i["profundidad"] > UMBRAL_PROFUNDIDAD:
            estados.append("profunda")
        carpetas.append({
            "carpeta": f"{nombre}/", "archivos": i["archivos"], "peso_bytes": i["peso"],
            "peso": _humano(i["peso"]), "profundidad": i["profundidad"], "estado": ",".join(estados) or "ok",
        })

    raiz_archivos = [p for p in raiz.iterdir() if p.is_file()]
    lanzadores = sorted(p.name for p in raiz_archivos if _RAIZ_LANZADOR.search(p.name))
    sueltos = sorted(
        p.name for p in raiz_archivos
        if not _RAIZ_CONFIG.match(p.name) and not _RAIZ_LANZADOR.search(p.name)
    )

    en_raiz = {p.name.lower(): p.name for p in raiz.iterdir() if p.is_dir() and p.name not in IGNORADAS}
    duplicadas = []
    for familia, nombres in FAMILIAS.items():
        presentes = sorted(real for bajo, real in en_raiz.items() if bajo in nombres)
        if len(presentes) >= 2:
            duplicadas.append({"familia": familia, "carpetas": [f"{n}/" for n in presentes]})

    vacias = sorted(n for n in en_raiz.values() if not n.startswith(".") and por_carpeta.get(n, {"archivos": 0})["archivos"] == 0)
    candidatas = [n for n in en_raiz.values() if not n.startswith(".") and n.lower() not in ESTANDAR and n not in vacias]
    huerfanas = [] if truncado else _huerfanas(raiz, candidatas)

    sugerencias: list[str] = []
    penalizacion = 0
    for d in duplicadas:
        sugerencias.append(f"Unificar carpetas de {d['familia']} duplicadas ({', '.join(d['carpetas'])}) en una sola.")
        penalizacion += 10
    penalizacion = min(penalizacion, 20)
    if len(sueltos) > UMBRAL_SUELTOS_RAIZ:
        sugerencias.append(f"Hay {len(sueltos)} archivos sueltos en la raiz; mueve los de datos o scripts a su carpeta ({', '.join(sueltos[:4])}...).")
        penalizacion += min(15, (len(sueltos) - UMBRAL_SUELTOS_RAIZ) * 3)
    for c in carpetas:
        if c["estado"] != "ok":
            sugerencias.append(f"Revisar {c['carpeta']} ({c['estado']}: {c['archivos']} archivos, {c['peso']}): dividir o excluir del repositorio.")
    penalizacion += min(15, 5 * sum(1 for c in carpetas if c["estado"] != "ok"))
    for h in huerfanas:
        sugerencias.append(f"'{h}/' no se menciona en ningun archivo del proyecto: confirma si es un resto de otro proyecto y retiralo.")
    penalizacion += min(10, 5 * len(huerfanas))
    for v in vacias:
        sugerencias.append(f"'{v}/' esta vacia: eliminala o documenta para que sirve.")
    penalizacion += min(6, 3 * len(vacias))
    archivos_pesados = [
        {"archivo": str(p.relative_to(raiz)).replace("\\", "/"), "peso": _humano(t), "peso_bytes": t}
        for p, t in sorted(pesados, key=lambda x: -x[1])[:5]
    ]
    for a in archivos_pesados:
        sugerencias.append(f"Archivo pesado {a['archivo']} ({a['peso']}): considera Git LFS o sacarlo del repositorio.")

    return {
        "medicion": {"archivos_total": total, "carpetas_medidas": len(carpetas), "truncado": truncado},
        "carpetas_medidas": carpetas,
        "raiz": {"sueltos": sueltos, "lanzadores": lanzadores, "umbral_sueltos": UMBRAL_SUELTOS_RAIZ},
        "carpetas_duplicadas": duplicadas,
        "carpetas_huerfanas": huerfanas,
        "carpetas_vacias": vacias,
        "archivos_pesados": archivos_pesados,
        "sugerencias": sugerencias,
        "penalizacion": min(penalizacion, 60),
    }
