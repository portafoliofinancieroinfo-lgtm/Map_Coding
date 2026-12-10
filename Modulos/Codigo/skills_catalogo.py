"""Catalogo de skills locales, funciones del chat y enrutamiento por modulo."""

from pathlib import Path
import re
from typing import Any

from Backend import rutas

_PATRON_FRONTMATTER = re.compile(r"^---\s*\n([\s\S]*?)\n---\s*\n?", re.MULTILINE)


def _directorios_skills() -> list[Path]:
    candidatos = [
        Path.home() / ".gemini" / "config" / "skills",
        rutas.RAIZ / ".skills",
    ]
    return [d for d in candidatos if d.is_dir()]


def _parsear_skill(archivo: Path) -> dict[str, Any]:
    texto = archivo.read_text(encoding="utf-8", errors="replace")
    nombre = archivo.parent.name
    descripcion = ""
    m = _PATRON_FRONTMATTER.match(texto)
    if m:
        for linea in m.group(1).splitlines():
            if ":" not in linea:
                continue
            clave, valor = linea.split(":", 1)
            clave_l = clave.strip().lower()
            val_limpio = valor.strip().strip('"').strip("'")
            if clave_l == "name" and val_limpio:
                nombre = val_limpio
            elif clave_l == "description" and val_limpio:
                descripcion = val_limpio
    if not descripcion:
        cuerpo = _PATRON_FRONTMATTER.sub("", texto).strip().splitlines()
        descripcion = next((linea.strip("# ").strip() for linea in cuerpo if linea.strip()), "Skill local")
    return {
        "id": archivo.parent.name,
        "nombre": nombre[:80],
        "descripcion": descripcion[:220],
        "ruta": str(archivo),
    }


def listar_skills_disponibles() -> list[dict[str, Any]]:
    """Lista las skills con SKILL.md disponibles en el entorno local."""
    vistas: set[str] = set()
    salida: list[dict[str, Any]] = []
    for base in _directorios_skills():
        for sub in sorted(base.iterdir(), key=lambda p: p.name.lower()):
            if not sub.is_dir():
                continue
            archivo = sub / "SKILL.md"
            if not archivo.is_file():
                continue
            sid = sub.name
            if sid in vistas:
                continue
            vistas.add(sid)
            salida.append(_parsear_skill(archivo))
    return salida


def leer_contenido_skill(skill_id: str, limite: int = 6000) -> str:
    """Devuelve el contenido de una skill por su id exacto."""
    objetivo = (skill_id or "").strip()
    if not objetivo:
        return ""
    for item in listar_skills_disponibles():
        if item["id"] == objetivo:
            try:
                return Path(item["ruta"]).read_text(encoding="utf-8", errors="replace")[:limite]
            except OSError:
                return ""
    return ""


_REGLAS_MODULO: tuple[tuple[str, tuple[str, ...], str], ...] = (
    (
        "documentacion",
        ("doc", "documentacion", "documentación", "readme", "manual", "contrato", "auditar", "cohesion", "cohesión", "poda"),
        "Enfoque Modulo DOCUMENTACION: prioriza contratos, inventario de pantallas/botones, cohesion_y_poda y consistencia con el codigo.",
    ),
    (
        "front",
        ("front", "frontend", "ui", "css", "react", "vue", "svelte", "html", "landing", "template", "referente", "token", "wcag", "boton", "pantalla", "diseno", "diseño"),
        "Enfoque Modulo FRONT: prioriza UI/UX, referentes web, templates multi-framework, tokens WCAG, componentes y build Vite.",
    ),
    (
        "back",
        ("back", "backend", "api", "endpoint", "fastapi", "sqlite", "sql", "arquitectura", "codigo", "código", "bug", "test", "pytest", "python", "refactor"),
        "Enfoque Modulo BACK: prioriza fronteras Api -> Modulos -> Backend, SQLite, referentes de arquitectura y pruebas pytest.",
    ),
    (
        "marketing",
        ("marketing", "redes", "campana", "campaña", "anuncio", "tendencia", "video", "imagen", "foto", "clip", "kanban", "publicar", "copy", "lienzo"),
        "Enfoque Modulo MARKETING: prioriza campanas, tendencias, copy, estudio visual IA, lienzo, clips verticales y publicacion en canales.",
    ),
)


def enrutar_modulo_chat(mensaje: str, modulo_explicito: str | None = None) -> dict[str, Any]:
    """Detecta a cual de los 4 modulos pertenece la orden o respeta el modulo explicito."""
    explicito = (modulo_explicito or "").strip().lower()
    for mod, _, instruccion in _REGLAS_MODULO:
        if explicito == mod:
            return {"modulo": mod, "instruccion": instruccion}
    bajo = (mensaje or "").lower()
    for mod, palabras, instruccion in _REGLAS_MODULO:
        if any(p in bajo for p in palabras):
            return {"modulo": mod, "instruccion": instruccion}
    return {
        "modulo": "general",
        "instruccion": "Enfoque ORQUESTADOR: conecta segun la necesidad con Documentacion, Front, Back y Marketing.",
    }


def listar_funciones_chat() -> list[dict[str, Any]]:
    """Listado completo de funciones disponibles agrupadas por modulo del estudio."""
    return [
        {
            "id": "auto_mejora",
            "modulo": "orquestacion",
            "nombre": "Auto_Mejora en 3 partes",
            "comando": "/auto_mejora",
            "descripcion": "Audita el proyecto en Documentacion, Backend y Frontend cruzando tus referentes guardados.",
        },
        {
            "id": "auto_analizar",
            "modulo": "orquestacion",
            "nombre": "Analizar proyecto",
            "comando": "/auto",
            "descripcion": "Detecta stack, archivos clave, faltantes, mejoras y alcance por fases.",
        },
        {
            "id": "swarm",
            "modulo": "orquestacion",
            "nombre": "Modo /swarm (/agent-model)",
            "comando": "/swarm",
            "descripcion": "Divide la tarea en workers especializados (Gemini <-> Claude + apoyo local).",
        },
        {
            "id": "proveedores",
            "modulo": "orquestacion",
            "nombre": "Motores IA y MCP",
            "comando": "/proveedores",
            "descripcion": "Muestra estado de Gemini, Claude, Ollama local y herramientas MCP activas.",
        },
        {
            "id": "auditar",
            "modulo": "documentacion",
            "nombre": "Auto-Auditoria y cohesion",
            "comando": "/auditar",
            "descripcion": "Verifica fronteras, tests, cohesion_y_poda y sincronia de 1_PROGRAMA.md.",
        },
        {
            "id": "doc_contrato",
            "modulo": "documentacion",
            "nombre": "Revisar documentacion",
            "comando": "Revisa Documentacion/1_PROGRAMA.md y contrasta pantallas y endpoints reales.",
            "descripcion": "Contrasta el manual vivo contra las rutas de Api/servidor.py y vistas UI.",
        },
        {
            "id": "front_referentes",
            "modulo": "front",
            "nombre": "Explorar referentes y templates",
            "comando": "Recomienda referentes web y templates de Map_Studio para esta interfaz.",
            "descripcion": "Cruza referentes web, templates extraidas y tokens WCAG para mejorar la UI.",
        },
        {
            "id": "front_exportar",
            "modulo": "front",
            "nombre": "Exportar a frameworks",
            "comando": "Explica como exportar la pieza a HTML/CSS, React, Vue y Svelte.",
            "descripcion": "Genera variantes multi-framework listas para ejecutar desde Templates extraidas.",
        },
        {
            "id": "back_editar",
            "modulo": "back",
            "nombre": "Inspeccionar y editar con Diff",
            "comando": "Inspecciona el archivo objetivo y propon una correccion con diff.",
            "descripcion": "Lee archivos del proyecto y propone parches exactos con confirmacion previa.",
        },
        {
            "id": "back_arquitectura",
            "modulo": "back",
            "nombre": "Comparar arquitectura",
            "comando": "Compara opciones de arquitectura backend en Map_Studio para este caso.",
            "descripcion": "Consulta referentes_arquitectura y recomienda estructura de carpetas y capas.",
        },
        {
            "id": "mkt_copy",
            "modulo": "marketing",
            "nombre": "Generar copy y campana",
            "comando": "Genera copy y plan de publicacion por redes para nuestra marca activa.",
            "descripcion": "Crea titular, subtitulo, CTA y plan repurposing conectado al Kanban y canales.",
        },
        {
            "id": "mkt_tendencias",
            "modulo": "marketing",
            "nombre": "Tendencias y visuales IA",
            "comando": "Busca tendencias recientes de marketing y propon piezas visuales.",
            "descripcion": "Conecta tendencias RSS, referencias de redes y Estudio Visual IA.",
        },
    ]
