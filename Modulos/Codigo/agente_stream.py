"""Bucle de agente con Tool Calling y streaming hacia Ollama /api/chat."""

import json
from typing import Any, AsyncIterator, Awaitable, Callable

import httpx

from Backend.configuracion import URL_OLLAMA

MAX_PASOS = 6

SISTEMA_AGENTE = (
    "Eres el agente tecnico de Map_Studio. Usa UNICAMENTE las herramientas provistas. "
    "Cuando el usuario pida corregir, arreglar o editar codigo, primero inspecciona con explorar_proyecto o "
    "leer_archivo_proyecto y luego propone el cambio llamando a editar_archivo_proyecto con 'buscar' y 'reemplazar' exactos "
    "(el sistema mostrara el diff al usuario para su confirmacion antes de escribir). "
    "No inventes plantillas, rutas ni resultados. Si una herramienta falla o devuelve un error de validacion, "
    "corrige los argumentos e intentalo de nuevo, o explica con claridad que falta."
)


async def chat_stream_ollama(
    modelo: str,
    mensajes: list[dict[str, Any]],
    herramientas: list[dict[str, Any]] | None = None,
    url_base: str = URL_OLLAMA,
    temperatura: float = 0.2,
) -> AsyncIterator[dict[str, Any]]:
    """Consume /api/chat de Ollama en modo streaming linea a linea."""
    cuerpo: dict[str, Any] = {
        "model": modelo,
        "messages": mensajes,
        "stream": True,
        "options": {"temperature": temperatura},
    }
    if herramientas:
        cuerpo["tools"] = herramientas
    base = url_base.rstrip("/")
    async with httpx.AsyncClient(timeout=None) as cliente:
        async with cliente.stream("POST", f"{base}/api/chat", json=cuerpo) as resp:
            resp.raise_for_status()
            async for linea in resp.aiter_lines():
                limpia = linea.strip()
                if limpia:
                    yield json.loads(limpia)


def _normalizar_argumentos(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


async def correr_agente_stream(
    modelo: str,
    historial: list[dict[str, Any]],
    herramientas_ollama: list[dict[str, Any]],
    es_escritura: Callable[[str], bool],
    ejecutar_herramienta: Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]],
    confirmar: Callable[[str, dict[str, Any]], Awaitable[bool]],
    sistema: str | None = None,
    funcion_stream: Callable[..., AsyncIterator[dict[str, Any]]] | None = None,
) -> AsyncIterator[dict[str, Any]]:
    """Ejecuta el bucle modelo -> herramienta -> resultado -> modelo hasta MAX_PASOS."""
    mensajes: list[dict[str, Any]] = [
        {"role": "system", "content": (sistema or "").strip() or SISTEMA_AGENTE},
        *historial,
    ]
    stream_fn = funcion_stream or chat_stream_ollama

    for _ in range(MAX_PASOS):
        texto = ""
        llamadas: list[dict[str, Any]] = []
        async for trozo in stream_fn(modelo, mensajes, herramientas_ollama):
            msg = trozo.get("message") or {}
            contenido = msg.get("content") or ""
            if contenido:
                texto += contenido
                yield {"tipo": "texto", "dato": contenido}
            tcalls = msg.get("tool_calls") or []
            if tcalls:
                llamadas.extend(tcalls)

        mensajes.append({"role": "assistant", "content": texto, "tool_calls": llamadas})
        if not llamadas:
            return

        for ll in llamadas:
            fn = ll.get("function") or {}
            nombre = str(fn.get("name") or "").strip()
            args = _normalizar_argumentos(fn.get("arguments"))

            if es_escritura(nombre):
                aprobacion = await confirmar(nombre, args)
                aprobada = bool(aprobacion.get("aprobada")) if isinstance(aprobacion, dict) else bool(aprobacion)
                if aprobada:
                    res = await ejecutar_herramienta(nombre, args)
                else:
                    motivo = (
                        str(aprobacion.get("error") or "El usuario rechazo la accion.")
                        if isinstance(aprobacion, dict)
                        else "El usuario rechazo la accion."
                    )
                    res = {"ok": False, "error": motivo}
            else:
                res = await ejecutar_herramienta(nombre, args)

            yield {
                "tipo": "herramienta",
                "nombre": nombre,
                "argumentos": args,
                "resultado": res,
            }
            mensajes.append(
                {
                    "role": "tool",
                    "tool_name": nombre,
                    "content": json.dumps(res, ensure_ascii=False)[:4000],
                }
            )

    yield {"tipo": "texto", "dato": "\n[Limite de pasos alcanzado]"}
