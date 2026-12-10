"""Deteccion y consulta de proveedores de IA para codigo (Ollama, Gemini, Claude)."""

import json
import os
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from typing import Any

from Backend.configuracion import MODELO_REDACCION_DEFECTO, URL_OLLAMA
from Backend.rutas import RAIZ

PROVEEDORES = ("ollama", "gemini", "claude")
MODELO_GEMINI_DEFECTO = "gemini-2.5-flash"
MODELO_GEMINI_CLI_DEFECTO = "gemini-4-hydrogen-medium"
MODELO_CLAUDE_DEFECTO = "claude-sonnet-4-6"
MODELO_CLAUDE_CLI_DEFECTO = "sonnet"
TIMEOUT_HTTP = 120
TIMEOUT_CLI = 180

_PALABRAS_ALTO_RIESGO = (
    "seguridad",
    "auth",
    "autenticacion",
    "autenticación",
    "migracion",
    "migración",
    "arquitectura",
    "produccion",
    "producción",
    "pagos",
)

_LOCK_REGISTRO_CLI = threading.Lock()
_LOCKS_CLI: dict[str, threading.Lock] = {}


def _obtener_lock_cli(ejecutable: str) -> threading.Lock:
    clave = os.path.basename(ejecutable or "").strip().lower() or "cli"
    with _LOCK_REGISTRO_CLI:
        if clave not in _LOCKS_CLI:
            _LOCKS_CLI[clave] = threading.Lock()
        return _LOCKS_CLI[clave]


def _estado(disponible: bool, modo: str, detalle: str) -> dict[str, Any]:
    return {"disponible": disponible, "modo": modo, "detalle": detalle}


def _detectar_ollama() -> dict[str, Any]:
    try:
        with urllib.request.urlopen(f"{URL_OLLAMA}/api/tags", timeout=2) as resp:
            datos = json.loads(resp.read().decode("utf-8"))
        modelos = [m.get("name", "") for m in datos.get("models", []) if isinstance(m, dict)]
        return _estado(True, "local", f"Ollama activo con {len(modelos)} modelo(s).")
    except (OSError, ValueError):
        return _estado(False, "no_configurado", "Ollama no responde en " + URL_OLLAMA)


def _detectar_cli_o_api(cli: str, variable: str, etiqueta: str) -> dict[str, Any]:
    if os.environ.get(variable):
        return _estado(True, "api", f"{etiqueta}: API key en {variable}.")
    ruta = shutil.which(cli)
    if ruta:
        return _estado(True, "cli", f"{etiqueta}: CLI `{cli}` en {ruta}.")
    return _estado(False, "no_configurado", f"{etiqueta}: define {variable} o instala el CLI `{cli}`.")


def _ruta_agy() -> str | None:
    ruta = shutil.which("agy")
    if ruta:
        return ruta
    candidato = os.path.join(os.environ.get("LOCALAPPDATA", ""), "agy", "bin", "agy.exe")
    return candidato if os.path.isfile(candidato) else None


def _detectar_gemini() -> dict[str, Any]:
    if os.environ.get("GEMINI_API_KEY"):
        return _estado(True, "api", "Gemini: API key en GEMINI_API_KEY.")
    ruta_agy = _ruta_agy()
    if ruta_agy:
        return _estado(True, "cli", f"Gemini: Antigravity CLI `agy` en {ruta_agy}.")
    ruta = shutil.which("gemini")
    if ruta:
        return _estado(True, "cli", f"Gemini: CLI `gemini` en {ruta}.")
    return _estado(False, "no_configurado", "Gemini: define GEMINI_API_KEY o instala `agy` (Antigravity CLI).")


def detectar_proveedores() -> dict[str, dict[str, Any]]:
    """Informa disponibilidad, modo y detalle de ollama, gemini y claude."""
    return {
        "ollama": _detectar_ollama(),
        "gemini": _detectar_gemini(),
        "claude": _detectar_cli_o_api("claude", "ANTHROPIC_API_KEY", "Claude"),
    }


def listar_modelos_ollama() -> list[dict[str, Any]]:
    """Lista los modelos locales instalados en Ollama consultando /api/tags."""
    try:
        with urllib.request.urlopen(f"{URL_OLLAMA}/api/tags", timeout=2) as resp:
            datos = json.loads(resp.read().decode("utf-8"))
    except (OSError, ValueError):
        return []
    salida: list[dict[str, Any]] = []
    for item in datos.get("models", []):
        if not isinstance(item, dict):
            continue
        nombre = str(item.get("name") or "").strip()
        if nombre:
            salida.append({
                "nombre": nombre,
                "tamano_bytes": int(item.get("size") or 0),
            })
    return salida


def clasificar_tarea_chat(mensaje: str, modo: str = "auto") -> str:
    """Clasifica la tarea del mensaje en tool_calling, codigo, diseno o redactar."""
    bajo = (mensaje or "").lower()
    if modo == "agente" or any(
        p in bajo
        for p in (
            "corregir",
            "corrige",
            "editar",
            "edita",
            "aplicar cambio",
            "aplica el cambio",
            "arreglar",
            "arregla",
            "refactor",
            "auditar",
            "herramienta",
            "mcp",
        )
    ):
        return "tool_calling"
    if any(
        p in bajo
        for p in (
            "codigo",
            "código",
            "bug",
            "error",
            "funcion",
            "función",
            "endpoint",
            "python",
            "react",
            "typescript",
            "sql",
            "diff",
            "test",
            "api",
        )
    ):
        return "codigo"
    if any(
        p in bajo
        for p in (
            "diseno",
            "diseño",
            "ui",
            "css",
            "paleta",
            "color",
            "tipografia",
            "tipografía",
            "layout",
            "imagen",
            "plantilla",
            "landing",
            "visual",
        )
    ):
        return "diseno"
    return "redactar"


_PRIORIDAD_OLLAMA: dict[str, tuple[str, ...]] = {
    "tool_calling": ("qwen2.5-coder", "qwen2.5", "qwen3", "deepseek-coder", "codellama", "llama3.1", "llama3.2", "mistral"),
    "codigo": ("qwen2.5-coder", "qwen2.5", "qwen3", "deepseek-coder", "codellama", "llama3.1", "llama3.2", "mistral"),
    "diseno": ("gemma3", "llava", "minicpm", "qwen2.5-vl", "qwen2.5"),
    "redactar": ("qwen2.5", "gemma3", "llama3", "mistral"),
}

_RAZON_TAREA: dict[str, str] = {
    "tool_calling": "tool calling y edicion segura",
    "codigo": "analisis y generacion de codigo",
    "diseno": "diseno visual y UI",
    "redactar": "redaccion en espanol",
}


def seleccionar_modelo_ollama(
    mensaje: str,
    modelo_solicitado: str | None = None,
    modo: str = "auto",
    modelos_instalados: list[str] | None = None,
) -> dict[str, Any]:
    """Elige el mejor modelo Ollama local para la tarea o respeta el elegido manualmente."""
    tarea = clasificar_tarea_chat(mensaje, modo)
    disponibles = (
        [m.strip() for m in modelos_instalados if m and m.strip()]
        if modelos_instalados is not None
        else [m["nombre"] for m in listar_modelos_ollama()]
    )

    solicitado = (modelo_solicitado or "").strip()
    if solicitado and solicitado.lower() != "auto":
        return {
            "modelo": solicitado,
            "automatico": False,
            "tarea": tarea,
            "motivo": f"Modelo elegido manualmente ({solicitado}).",
            "disponibles": disponibles,
        }

    elegido: str | None = None
    for prefijo in _PRIORIDAD_OLLAMA.get(tarea, _PRIORIDAD_OLLAMA["redactar"]):
        for nombre in disponibles:
            if prefijo in nombre.lower():
                elegido = nombre
                break
        if elegido:
            break

    if not elegido:
        elegido = disponibles[0] if disponibles else MODELO_REDACCION_DEFECTO

    razon = _RAZON_TAREA.get(tarea, "tarea general")
    if disponibles:
        motivo = f"Automatico eligio {elegido} para {razon} entre {len(disponibles)} modelo(s) local(es)."
    else:
        motivo = f"Automatico uso el modelo por defecto {elegido} para {razon} (sin lista activa de Ollama)."

    return {
        "modelo": elegido,
        "automatico": True,
        "tarea": tarea,
        "motivo": motivo,
        "disponibles": disponibles,
    }


def seleccionar_proveedor_automatico(
    mensaje: str,
    modo: str = "auto",
    solo_local: bool = False,
    usar_local_complemento: bool = False,
) -> dict[str, Any]:
    """Elige proveedor/modelo estilo /agent-model; IA Local actua como complemento o respaldo."""
    if solo_local:
        sel = seleccionar_modelo_ollama(mensaje, "auto", modo=modo)
        return {
            "proveedor": "ollama",
            "modelo": sel["modelo"],
            "modo_conexion": "local",
            "tarea": sel["tarea"],
            "automatico": True,
            "motivo": f"IA Local activa · {sel['motivo']}",
        }

    texto_limpio = (mensaje or "").strip()
    bajo = texto_limpio.lower()
    tarea = clasificar_tarea_chat(texto_limpio, modo)
    es_compleja = any(p in bajo for p in _PALABRAS_ALTO_RIESGO)
    estado = detectar_proveedores()
    ollama_ok = bool((estado.get("ollama") or {}).get("disponible"))

    if usar_local_complemento and tarea == "redactar" and not es_compleja and ollama_ok:
        sel = seleccionar_modelo_ollama(texto_limpio, "auto", modo=modo)
        return {
            "proveedor": "ollama",
            "modelo": sel["modelo"],
            "modo_conexion": "local",
            "tarea": tarea,
            "automatico": True,
            "motivo": f"Complemento IA Local: Ollama ({sel['modelo']}) para tarea ligera; nube reservada para tareas complejas.",
        }

    orden = ("claude", "gemini") if tarea in ("codigo", "tool_calling") else ("gemini", "claude")
    elegido = next((p for p in orden if bool((estado.get(p) or {}).get("disponible"))), None)
    sin_nube = elegido is None
    if sin_nube and ollama_ok:
        sel = seleccionar_modelo_ollama(texto_limpio, "auto", modo=modo)
        return {
            "proveedor": "ollama",
            "modelo": sel["modelo"],
            "modo_conexion": "local",
            "tarea": tarea,
            "automatico": True,
            "motivo": f"Auto decidio usar IA Local ({sel['modelo']}) porque la nube no esta disponible.",
        }
    if sin_nube:
        elegido = orden[0]

    modo_conexion = str((estado.get(elegido) or {}).get("modo") or "cli")
    if elegido == "claude":
        if modo_conexion == "api":
            modelo_def = "claude-opus-4-6" if es_compleja else MODELO_CLAUDE_DEFECTO
        else:
            modelo_def = "opus" if es_compleja else MODELO_CLAUDE_CLI_DEFECTO
        razon = "alta complejidad/arquitectura" if es_compleja else "codigo/backend/logica"
    else:
        if modo_conexion == "api":
            modelo_def = "gemini-2.5-pro" if (es_compleja or tarea == "diseno") else MODELO_GEMINI_DEFECTO
        elif es_compleja:
            modelo_def = "gemini-4-neon-high"
        elif tarea == "diseno":
            modelo_def = "gemini-4-neon-medium"
        elif tarea == "redactar" and len(texto_limpio) < 180:
            modelo_def = "gemini-4-carbon-medium"
        else:
            modelo_def = MODELO_GEMINI_CLI_DEFECTO
        razon = "alta complejidad" if es_compleja else ("diseno/UI" if tarea == "diseno" else "orquestacion/redaccion")

    etiqueta_via = "API" if modo_conexion == "api" else "CLI"
    motivo = f"Auto eligio {elegido.capitalize()} ({etiqueta_via} · {modelo_def}) para {razon}."
    if not usar_local_complemento and tarea == "redactar" and not es_compleja and len(texto_limpio) < 180:
        motivo += " · Sugerencia: esta tarea ligera tambien puede usar IA Local como complemento."
    if sin_nube:
        motivo += " (Sin clave/CLI en nube activo; configura GEMINI_API_KEY/ANTHROPIC_API_KEY o activa IA Local)."

    return {
        "proveedor": elegido,
        "modelo": modelo_def,
        "modo_conexion": modo_conexion,
        "tarea": tarea,
        "automatico": True,
        "motivo": motivo,
    }


def obtener_snippets_mcp() -> dict[str, Any]:
    """Genera configuraciones MCP listas para copiar en Gemini CLI y Claude."""
    raiz = str(RAIZ)
    python_venv = RAIZ / ".venv" / "Scripts" / "python.exe"
    comando = str(python_venv) if python_venv.exists() else (sys.executable or "python")
    servidor = {"command": comando, "args": ["-m", "Api.mcp_stdio"], "cwd": raiz}
    return {
        "gemini_cli": {
            "archivo": "~/.gemini/antigravity/mcp_config.json (o ~/.gemini/settings.json)",
            "mcpServers": {"map_studio": dict(servidor)},
        },
        "claude_desktop": {
            "archivo": "claude_desktop_config.json (o `claude mcp add`)",
            "mcpServers": {"map_studio": dict(servidor)},
        },
    }


def _post_json(url: str, cuerpo: dict[str, Any], cabeceras: dict[str, str]) -> dict[str, Any]:
    peticion = urllib.request.Request(
        url,
        data=json.dumps(cuerpo).encode("utf-8"),
        headers={"Content-Type": "application/json", **cabeceras},
        method="POST",
    )
    try:
        with urllib.request.urlopen(peticion, timeout=TIMEOUT_HTTP) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code} de {url.split('?')[0]}") from exc
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"No se pudo consultar {url.split('?')[0]}: {exc}") from exc


def _ejecutar_cli(comando: list[str]) -> str:
    ejecutable = shutil.which(comando[0]) or comando[0]
    usar_shell = os.name == "nt" and ejecutable.lower().endswith((".cmd", ".bat"))
    try:
        with _obtener_lock_cli(comando[0]):
            proc = subprocess.run(
                [ejecutable, *comando[1:]],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=TIMEOUT_CLI,
                shell=usar_shell,
            )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"Fallo el CLI {comando[0]}: {exc}") from exc
    if proc.returncode != 0:
        raise RuntimeError(f"CLI {comando[0]} salio con {proc.returncode}: {proc.stderr.strip()[:300]}")
    return proc.stdout.strip()


def _consultar_ollama(prompt: str, modelo: str, sistema: str | None) -> str:
    cuerpo: dict[str, Any] = {"model": modelo, "prompt": prompt, "stream": False}
    if sistema:
        cuerpo["system"] = sistema
    return str(_post_json(f"{URL_OLLAMA}/api/generate", cuerpo, {}).get("response", "")).strip()


def _consultar_gemini(prompt: str, modelo: str, sistema: str | None) -> str:
    clave = os.environ.get("GEMINI_API_KEY")
    if clave:
        cuerpo: dict[str, Any] = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
        if sistema:
            cuerpo["systemInstruction"] = {"parts": [{"text": sistema}]}
        if modelo.startswith("gemini-4-"):  # alias de CLI: la API no lo conoce
            modelo = "gemini-2.5-pro" if modelo.endswith("-high") else MODELO_GEMINI_DEFECTO
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
        datos = _post_json(url, cuerpo, {"x-goog-api-key": clave})
        try:
            return "".join(p.get("text", "") for p in datos["candidates"][0]["content"]["parts"]).strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("Respuesta inesperada de Gemini.") from exc
    ruta_agy = _ruta_agy()
    if ruta_agy:
        texto = f"{sistema}\n\n{prompt}" if sistema else prompt
        modelo_cli = (
            modelo
            if modelo and (modelo.startswith("gemini-4-") or modelo.startswith("claude-"))
            else MODELO_GEMINI_CLI_DEFECTO
        )
        return _ejecutar_cli(
            [
                ruta_agy,
                "-p",
                texto,
                "--model",
                modelo_cli,
                "--disable-slash-commands",
                "--output-format",
                "text",
                "--print-timeout",
                f"{max(30, TIMEOUT_CLI - 10)}s",
            ]
        )
    if shutil.which("gemini"):
        texto = f"{sistema}\n\n{prompt}" if sistema else prompt
        return _ejecutar_cli(["gemini", "-p", json.dumps(texto, ensure_ascii=False)])
    raise RuntimeError("Gemini no configurado: define GEMINI_API_KEY o instala `agy` (Antigravity CLI).")


def _consultar_claude(prompt: str, modelo: str, sistema: str | None) -> str:
    clave = os.environ.get("ANTHROPIC_API_KEY")
    if clave:
        alias_api = {"sonnet": MODELO_CLAUDE_DEFECTO, "opus": "claude-opus-4-6", "haiku": "claude-haiku-4-5"}
        cuerpo: dict[str, Any] = {
            "model": alias_api.get(modelo.lower(), modelo),
            "max_tokens": 2048,
            "messages": [{"role": "user", "content": prompt}],
        }
        if sistema:
            cuerpo["system"] = sistema
        cabeceras = {"x-api-key": clave, "anthropic-version": "2023-06-01"}
        datos = _post_json("https://api.anthropic.com/v1/messages", cuerpo, cabeceras)
        try:
            return "".join(b.get("text", "") for b in datos["content"]).strip()
        except (KeyError, TypeError) as exc:
            raise RuntimeError("Respuesta inesperada de Claude.") from exc
    if shutil.which("claude"):
        texto = f"{sistema}\n\n{prompt}" if sistema else prompt
        bajo_mod = (modelo or "").lower()
        modelo_cli = "opus" if "opus" in bajo_mod else ("haiku" if "haiku" in bajo_mod else MODELO_CLAUDE_CLI_DEFECTO)
        return _ejecutar_cli(["claude", "-p", json.dumps(texto, ensure_ascii=False), "--model", modelo_cli])
    raise RuntimeError("Claude no configurado: define ANTHROPIC_API_KEY o instala el CLI.")


def consultar_proveedor_ia(
    proveedor: str,
    prompt: str,
    modelo: str | None = None,
    sistema: str | None = None,
) -> dict[str, Any]:
    """Consulta un proveedor; nunca lanza: devuelve {ok, proveedor, modelo, respuesta, error?}."""
    proveedor = (proveedor or "").strip().lower()
    defectos = {
        "ollama": MODELO_REDACCION_DEFECTO,
        "gemini": MODELO_GEMINI_DEFECTO,
        "claude": MODELO_CLAUDE_DEFECTO,
    }
    if proveedor not in defectos:
        return {"ok": False, "proveedor": proveedor, "modelo": modelo or "", "respuesta": "",
                "error": f"Proveedor desconocido: {proveedor}"}
    if not (prompt or "").strip():
        return {"ok": False, "proveedor": proveedor, "modelo": modelo or "", "respuesta": "",
                "error": "El prompt esta vacio."}
    modelo_usado = modelo or defectos[proveedor]
    consultar = {"ollama": _consultar_ollama, "gemini": _consultar_gemini, "claude": _consultar_claude}[proveedor]
    try:
        respuesta = consultar(prompt, modelo_usado, sistema)
    except (RuntimeError, OSError, ValueError) as exc:
        return {"ok": False, "proveedor": proveedor, "modelo": modelo_usado, "respuesta": "", "error": str(exc)}
    return {"ok": True, "proveedor": proveedor, "modelo": modelo_usado, "respuesta": respuesta}
