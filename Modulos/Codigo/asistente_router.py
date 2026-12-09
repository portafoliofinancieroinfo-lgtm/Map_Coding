"""Interpreta la intencion de un mensaje del chat y devuelve {accion, parametros}.

Solo interpreta texto: no ejecuta nada ni importa otros Modulos/.
"""

import re
from typing import Any

_RE_RUTA_WIN = re.compile(r"[A-Za-z]:[\\/][^\s\"'`<>|*?]*")
_RE_RUTA_UNIX = re.compile(r"(?<![\w.])/(?:[\w.\-]+/)+[\w.\-]+|(?<![\w.])/(?:home|usr|opt|var|tmp|srv|mnt)/[\w.\-]*")
_RE_NOMBRE = re.compile(r"(?:llamad[ao]|nombre|named)\s*[:=]?\s*[\"']?([\w][\w.\-]*)", re.IGNORECASE)

SUGERENCIAS_BASE = [
    "/auto  (analizar una app)",
    "/auditar  (auditar el estudio)",
    "/swarm <objetivo>  (dividir en agentes)",
    "Crea una app llamada Demo en C:\\Proyectos\\Demo",
    "Que motores de IA tengo disponibles?",
]


def extraer_ruta(mensaje: str) -> str | None:
    """Devuelve la primera ruta Windows/Unix mencionada, sin puntuacion final."""
    for patron in (_RE_RUTA_WIN, _RE_RUTA_UNIX):
        encontrada = patron.search(mensaje)
        if encontrada:
            return encontrada.group(0).rstrip(".,;:)!?")
    return None


def _contiene(texto: str, palabras: tuple[str, ...]) -> bool:
    return any(p in texto for p in palabras)


def interpretar_intencion(mensaje: str) -> dict[str, Any]:
    """Clasifica el mensaje en una accion con sus parametros."""
    texto = mensaje.strip()
    bajo = texto.lower()
    ruta = extraer_ruta(texto)
    primera = bajo.split()[0] if bajo.split() else ""

    if primera in ("/auto_mejora", "/automejora") or _contiene(bajo, ("auto_mejora", "automejora", "mejorate", "mejórate", "mejora esta app", "mejorar app", "mejorarse a si misma", "mejorarse a sí misma")):
        return {"accion": "auto_mejora", "parametros": {"ruta_app": ruta}}
    if primera == "/auto" or _contiene(bajo, ("analiza", "analizar", "que le falta", "qué le falta", "revisa la app", "revisar la app", "revisar app")):
        return {"accion": "auto_analizar", "parametros": {"ruta_app": ruta}}
    if primera == "/auditar" or _contiene(bajo, ("audita", "auditar", "auditoria", "auditoría", "correr tests", "corre los tests", "ejecuta los tests", "salud del")):
        return {"accion": "auditar", "parametros": {}}
    if primera == "/plan" or _contiene(bajo, ("plan mode", "modo plan", "haz un plan", "hacer un plan")):
        objetivo = re.sub(r"^/plan\s*", "", texto, flags=re.IGNORECASE).strip()
        return {"accion": "plan", "parametros": {"objetivo": objetivo or texto, "ruta_app": ruta}}
    if primera in ("/swarm", "/agent-model") or _contiene(bajo, ("swarm", "agent-model", "dividir en agentes", "divide en agentes", "subagentes")):
        objetivo = re.sub(r"^/(swarm|agent-model)\s*", "", texto, flags=re.IGNORECASE).strip()
        return {"accion": "swarm", "parametros": {"objetivo": objetivo or texto, "ruta_app": ruta}}
    if _contiene(bajo, ("crea", "crear", "genera", "generar", "nueva app", "nuevo proyecto")) and _contiene(bajo, ("app", "aplicacion", "aplicación", "proyecto")):
        nombre_m = _RE_NOMBRE.search(texto)
        nombre = nombre_m.group(1) if nombre_m else None
        if not nombre and ruta:
            nombre = re.split(r"[\\/]", ruta.rstrip("\\/"))[-1] or None
        return {"accion": "generar", "parametros": {"nombre": nombre, "ruta_destino": ruta, "descripcion": texto}}
    if primera in ("/mcp", "/proveedores") or _contiene(bajo, ("ollama", "gemini", "claude", "mcp", "motor", "motores", "proveedor", "proveedores")):
        return {"accion": "proveedores", "parametros": {"incluir_mcp": "/mcp" in bajo or "mcp" in bajo or "herramienta" in bajo}}
    return {"accion": "consulta", "parametros": {"mensaje": texto}}
