"""Gestion del estado local `.map/` por proyecto (config, tokens, propuestas y mundo)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any

from Backend import rutas

CARPETA_MAP = ".map"
GITIGNORE_MAP = "cache/\n"
_PATRON_NO_SLUG = re.compile(r"[^a-z0-9-]+")
_PATRON_GUIONES = re.compile(r"-{2,}")


def encontrar_raiz_proyecto(inicio: Path | None = None) -> Path:
    """Busca hacia arriba `.map/`, luego `.git/`, o retorna el directorio inicial."""
    base = (inicio or Path.cwd()).resolve()
    candidatos = [base, *base.parents]
    for directorio in candidatos:
        if (directorio / CARPETA_MAP).is_dir():
            return directorio
    for directorio in candidatos:
        if (directorio / ".git").exists():
            return directorio
    return base


def carpeta_map(raiz: Path) -> Path:
    """Devuelve la ruta absoluta de `.map/` dentro de `raiz`."""
    return raiz.resolve() / CARPETA_MAP


def normalizar_slug(texto: str) -> str:
    """Convierte un nombre o identificador en un slug seguro (`[a-z0-9-]`)."""
    limpio = (texto or "").strip().lower().replace("_", "-").replace(" ", "-")
    limpio = _PATRON_NO_SLUG.sub("-", limpio)
    limpio = _PATRON_GUIONES.sub("-", limpio).strip("-")
    if not limpio:
        raise ValueError("El slug no puede quedar vacio.")
    return limpio


def _escribir_si_no_existe(ruta: Path, contenido: str, creados: list[str], existentes: list[str]) -> None:
    if ruta.exists():
        existentes.append(str(ruta))
    else:
        ruta.write_text(contenido, encoding="utf-8")
        creados.append(str(ruta))


def inicializar_proyecto_map(raiz: Path, nombre: str | None = None, url_local: str = "") -> dict[str, Any]:
    """Crea la estructura `.map/` de forma idempotente dentro de `raiz`."""
    raiz_resuelta = raiz.resolve()
    base_map = carpeta_map(raiz_resuelta)
    propuestas_dir = base_map / "propuestas"
    mundo_dir = base_map / "mundo"
    cache_dir = base_map / "cache"

    for carpeta in (base_map, propuestas_dir, mundo_dir, cache_dir):
        carpeta.mkdir(parents=True, exist_ok=True)

    creados: list[str] = []
    existentes: list[str] = []

    config_inicial = {
        "version": 2,
        "nombre": (nombre or "").strip() or raiz_resuelta.name,
        "url_local": (url_local or "").strip(),
        "formato_tokens": "css",
    }
    tokens_inicial = {
        "activo": None,
        "actualizado_en": None,
        "propuesta": None,
    }

    _escribir_si_no_existe(base_map / ".gitignore", GITIGNORE_MAP, creados, existentes)
    _escribir_si_no_existe(
        base_map / "config.json",
        json.dumps(config_inicial, indent=2, ensure_ascii=False) + "\n",
        creados,
        existentes,
    )
    _escribir_si_no_existe(
        base_map / "tokens.json",
        json.dumps(tokens_inicial, indent=2, ensure_ascii=False) + "\n",
        creados,
        existentes,
    )
    _escribir_si_no_existe(mundo_dir / "decisiones.md", "# Decisiones del proyecto\n", creados, existentes)
    _escribir_si_no_existe(mundo_dir / "hallazgos.md", "# Hallazgos abiertos\n", creados, existentes)
    _escribir_si_no_existe(mundo_dir / "referentes.json", "[]\n", creados, existentes)

    return {
        "ok": True,
        "raiz": str(raiz_resuelta),
        "carpeta_map": str(base_map),
        "creados": creados,
        "existentes": existentes,
    }


def _leer_json_map(raiz: Path, ruta_relativa: str, defecto: dict[str, Any]) -> dict[str, Any]:
    base_map = carpeta_map(raiz)
    archivo = rutas.resolver_ruta_segura(base_map, ruta_relativa)
    if not archivo.exists():
        return dict(defecto)
    try:
        datos = json.loads(archivo.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Archivo JSON invalido en {archivo}: {exc}") from exc
    if not isinstance(datos, dict):
        raise ValueError(f"Se esperaba un objeto JSON en {archivo}.")
    return datos


def _guardar_json_map(raiz: Path, ruta_relativa: str, datos: dict[str, Any]) -> dict[str, Any]:
    inicializar_proyecto_map(raiz)
    base_map = carpeta_map(raiz)
    archivo = rutas.resolver_ruta_segura(base_map, ruta_relativa)
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text(json.dumps(datos, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return datos


def leer_config_proyecto(raiz: Path) -> dict[str, Any]:
    """Lee `.map/config.json` del proyecto."""
    return _leer_json_map(
        raiz,
        "config.json",
        {"version": 2, "nombre": raiz.resolve().name, "url_local": "", "formato_tokens": "css"},
    )


def guardar_config_proyecto(raiz: Path, datos: dict[str, Any]) -> dict[str, Any]:
    """Persiste `.map/config.json` dentro del proyecto."""
    return _guardar_json_map(raiz, "config.json", datos)


def leer_tokens_proyecto(raiz: Path) -> dict[str, Any]:
    """Lee `.map/tokens.json` del proyecto."""
    return _leer_json_map(raiz, "tokens.json", {"activo": None, "actualizado_en": None, "propuesta": None})


def guardar_tokens_proyecto(raiz: Path, datos: dict[str, Any]) -> dict[str, Any]:
    """Persiste `.map/tokens.json` dentro del proyecto."""
    return _guardar_json_map(raiz, "tokens.json", datos)


def guardar_propuesta_archivo(raiz: Path, slug: str, propuesta: dict[str, Any], css: str = "") -> dict[str, str]:
    """Guarda `<slug>.json` y opcionalmente `<slug>.css` en `.map/propuestas/`."""
    slug_limpio = normalizar_slug(slug)
    inicializar_proyecto_map(raiz)
    base_map = carpeta_map(raiz)
    ruta_json = rutas.resolver_ruta_segura(base_map, f"propuestas/{slug_limpio}.json")
    ruta_json.write_text(json.dumps(propuesta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    ruta_css_str = ""
    if css:
        ruta_css = rutas.resolver_ruta_segura(base_map, f"propuestas/{slug_limpio}.css")
        ruta_css.write_text(css, encoding="utf-8")
        ruta_css_str = str(ruta_css)

    return {"json": str(ruta_json), "css": ruta_css_str}


def cargar_propuesta_archivo(raiz: Path, slug: str) -> dict[str, Any]:
    """Carga `.map/propuestas/<slug>.json`; lanza LookupError si no existe."""
    slug_limpio = normalizar_slug(slug)
    base_map = carpeta_map(raiz)
    ruta_json = rutas.resolver_ruta_segura(base_map, f"propuestas/{slug_limpio}.json")
    if not ruta_json.exists():
        raise LookupError(f"No existe la propuesta '{slug_limpio}' en {ruta_json}.")
    try:
        datos = json.loads(ruta_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Propuesta JSON invalida en {ruta_json}: {exc}") from exc
    if not isinstance(datos, dict):
        raise ValueError(f"Se esperaba un objeto JSON en {ruta_json}.")
    return datos


def listar_propuestas_archivos(raiz: Path) -> list[dict[str, Any]]:
    """Lista todas las propuestas `.json` en `.map/propuestas/` ordenadas por nombre."""
    propuestas_dir = carpeta_map(raiz) / "propuestas"
    if not propuestas_dir.is_dir():
        return []
    resultado: list[dict[str, Any]] = []
    for archivo in sorted(propuestas_dir.glob("*.json"), key=lambda p: p.name):
        try:
            datos = json.loads(archivo.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(datos, dict):
            resultado.append(datos)
    return resultado


def registrar_decision_local(raiz: Path, titulo: str, decision: str, motivo: str = "") -> dict[str, Any]:
    """Agrega una entrada fechada en `.map/mundo/decisiones.md`."""
    titulo_limpio = (titulo or "").strip()
    decision_limpia = (decision or "").strip()
    motivo_limpio = (motivo or "").strip()
    if not titulo_limpio or not decision_limpia:
        raise ValueError("El titulo y la decision son obligatorios.")

    inicializar_proyecto_map(raiz)
    ruta_md = rutas.resolver_ruta_segura(carpeta_map(raiz), "mundo/decisiones.md")
    fecha = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    bloque = f"\n## {fecha} — {titulo_limpio}\n- **Decision:** {decision_limpia}\n"
    if motivo_limpio:
        bloque += f"- **Motivo:** {motivo_limpio}\n"

    contenido_previo = ruta_md.read_text(encoding="utf-8") if ruta_md.exists() else "# Decisiones del proyecto\n"
    if contenido_previo and not contenido_previo.endswith("\n"):
        contenido_previo += "\n"
    ruta_md.write_text(contenido_previo + bloque, encoding="utf-8")

    return {"ok": True, "archivo": str(ruta_md), "titulo": titulo_limpio}
