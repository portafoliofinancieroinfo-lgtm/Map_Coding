"""Motor visual IA separado: fotos/video en nube (Gemini Imagen/Veo), ComfyUI local opcional y ojo Gemma 3."""

import base64
import json
import os
from pathlib import Path
from typing import Any
import urllib.error
import urllib.request
from uuid import uuid4

from Backend import cola_gpu, rutas
from Backend.configuracion import URL_OLLAMA

URL_COMFYUI = "http://127.0.0.1:8188"
ASPECTOS_IMAGEN = ("1:1", "4:5", "9:16", "16:9")
ASPECTOS_VIDEO = ("9:16", "16:9")
_EXTENSIONES_IMAGEN = {".png", ".jpg", ".jpeg", ".webp"}


def _leer_gemini_api_key() -> str:
    clave = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if clave:
        return clave
    archivo_env = rutas.RAIZ / ".env"
    if archivo_env.is_file():
        for linea in archivo_env.read_text(encoding="utf-8", errors="replace").splitlines():
            limpia = linea.strip()
            if not limpia or limpia.startswith("#") or "=" not in limpia:
                continue
            k, v = limpia.split("=", 1)
            if k.strip() == "GEMINI_API_KEY" and v.strip():
                return v.strip().strip("\"'")
    return ""


def _comfyui_activo() -> bool:
    try:
        with urllib.request.urlopen(f"{URL_COMFYUI}/system_stats", timeout=1.5) as resp:
            return 200 <= resp.status < 300
    except (OSError, urllib.error.URLError, ValueError):
        return False


def _gemma_disponible() -> bool:
    try:
        with urllib.request.urlopen(f"{URL_OLLAMA}/api/tags", timeout=2) as resp:
            datos = json.loads(resp.read().decode("utf-8"))
        return any("gemma3" in str(m.get("name") or "").lower() for m in datos.get("models", []))
    except (OSError, urllib.error.URLError, ValueError):
        return False


def estado_motor_visual() -> dict[str, Any]:
    """Devuelve disponibilidad real de Gemini Nube (fotos+video), ComfyUI local (fotos) y Gemma 3 (vision)."""
    tiene_gemini = bool(_leer_gemini_api_key())
    comfy = _comfyui_activo()
    gemma = _gemma_disponible()
    return {
        "gemini_nube": {
            "disponible": tiene_gemini,
            "capacidades": ["fotos", "video"],
            "detalle": "Listo con GEMINI_API_KEY para Imagen y Veo." if tiene_gemini else "Define GEMINI_API_KEY en .env.",
        },
        "comfyui_local": {
            "disponible": comfy,
            "capacidades": ["fotos"],
            "detalle": f"ComfyUI activo en {URL_COMFYUI}." if comfy else f"ComfyUI no responde en {URL_COMFYUI}.",
        },
        "gemma_vision_local": {
            "disponible": gemma,
            "capacidades": ["analisis_imagen"],
            "detalle": "gemma3:4b disponible para analizar capturas y piezas." if gemma else "gemma3 no detectado en Ollama.",
        },
        "nota_vram": "GPU local de 6 GB: video generativo se delega a la nube; analisis visual Gemma 3 coordina cola_gpu.",
    }


def _post_json(url: str, cuerpo: dict[str, Any], cabeceras: dict[str, str], timeout: int = 90) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(cuerpo).encode("utf-8"),
        headers={"Content-Type": "application/json", **cabeceras},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detalle = exc.read().decode("utf-8", errors="replace")[:250]
        raise RuntimeError(f"Error HTTP {exc.code} del motor visual: {detalle}") from exc
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Error de red al consultar motor visual: {exc}") from exc


def generar_imagen_marketing(
    prompt: str,
    aspecto: str = "1:1",
    motor: str = "auto",
) -> dict[str, Any]:
    """Genera una fotografia/imagen de marketing en la nube (Gemini Imagen) o ComfyUI local."""
    limpio = (prompt or "").strip()
    if not limpio:
        raise ValueError("El prompt de imagen no puede estar vacio.")
    if aspecto not in ASPECTOS_IMAGEN:
        raise ValueError(f"Aspecto invalido: {aspecto}. Usa: {', '.join(ASPECTOS_IMAGEN)}.")
    motor_norm = (motor or "auto").strip().lower()
    if motor_norm not in ("auto", "gemini", "comfyui"):
        raise ValueError("Motor invalido: usa auto, gemini o comfyui.")

    clave_gemini = _leer_gemini_api_key()
    if motor_norm in ("auto", "gemini") and clave_gemini:
        url = "https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict"
        datos = _post_json(
            url,
            {
                "instances": [{"prompt": limpio}],
                "parameters": {"sampleCount": 1, "aspectRatio": aspecto},
            },
            {"x-goog-api-key": clave_gemini},
            timeout=120,
        )
        preds = datos.get("predictions") or []
        b64 = str(preds[0].get("bytesBase64Encoded") or "") if preds and isinstance(preds[0], dict) else ""
        if not b64:
            raise RuntimeError("Gemini Imagen no devolvio imagen codificada.")
        rutas.EXPORTACIONES.mkdir(parents=True, exist_ok=True)
        nombre = f"ia_img_{uuid4().hex[:8]}.png"
        destino = rutas.EXPORTACIONES / nombre
        destino.write_bytes(base64.b64decode(b64))
        return {
            "ok": True,
            "motor": "gemini_imagen",
            "aspecto": aspecto,
            "archivo": nombre,
            "url_descarga": f"/api/render/exportaciones/{nombre}",
            "ruta_salida": str(destino),
        }

    if motor_norm in ("auto", "comfyui") and _comfyui_activo():
        with cola_gpu.cola_gpu.turno_gpu("comfyui", modelo_ollama_previo="qwen2.5:7b"):
            raise RuntimeError(
                "ComfyUI detectado, pero requiere workflow JSON en Datos/comfyui_workflow.json para generar."
            )

    raise RuntimeError(
        "Configura GEMINI_API_KEY en .env para generar fotos en la nube, o inicia ComfyUI local en 127.0.0.1:8188."
    )


def generar_video_marketing(
    prompt: str,
    aspecto: str = "9:16",
    duracion_segundos: int = 5,
) -> dict[str, Any]:
    """Solicita generacion de video de marketing en la nube (Gemini Veo)."""
    limpio = (prompt or "").strip()
    if not limpio:
        raise ValueError("El prompt de video no puede estar vacio.")
    if aspecto not in ASPECTOS_VIDEO:
        raise ValueError(f"Aspecto de video invalido: {aspecto}. Usa: {', '.join(ASPECTOS_VIDEO)}.")
    if duracion_segundos < 5 or duracion_segundos > 8:
        raise ValueError("La duracion del video debe estar entre 5 y 8 segundos.")

    clave_gemini = _leer_gemini_api_key()
    if not clave_gemini:
        raise RuntimeError(
            "La generacion de video requiere GEMINI_API_KEY en .env (nube Gemini Veo; 6 GB VRAM no soporta video local)."
        )

    url = "https://generativelanguage.googleapis.com/v1beta/models/veo-2.0-generate-001:predictLongRunning"
    datos = _post_json(
        url,
        {
            "instances": [{"prompt": limpio}],
            "parameters": {"aspectRatio": aspecto, "durationSeconds": duracion_segundos},
        },
        {"x-goog-api-key": clave_gemini},
        timeout=120,
    )
    return {
        "ok": True,
        "motor": "gemini_veo",
        "estado": "en_proceso",
        "aspecto": aspecto,
        "duracion_segundos": duracion_segundos,
        "operacion": str(datos.get("name") or ""),
        "detalle": "Solicitud enviada a Gemini Veo en la nube.",
    }


def analizar_imagen_con_gemma(
    nombre_archivo: str,
    origen: str = "exportaciones",
    pregunta: str = "",
) -> dict[str, Any]:
    """Usa gemma3:4b en Ollama local como ojo visual para analizar una captura o pieza exportada."""
    nombre = (nombre_archivo or "").strip()
    if not nombre or Path(nombre).name != nombre:
        raise ValueError("Nombre de archivo invalido.")
    origen_norm = (origen or "exportaciones").strip().lower()
    if origen_norm not in ("exportaciones", "capturas"):
        raise ValueError("Origen invalido: usa exportaciones o capturas.")

    carpeta = (rutas.EXPORTACIONES if origen_norm == "exportaciones" else rutas.CAPTURAS_REFERENTES).resolve()
    objetivo = (carpeta / nombre).resolve()
    if objetivo.parent != carpeta:
        raise ValueError("Ruta de archivo no permitida.")
    if objetivo.suffix.lower() not in _EXTENSIONES_IMAGEN:
        raise ValueError("El archivo debe ser una imagen (.png, .jpg, .jpeg o .webp).")
    if not objetivo.is_file():
        raise FileNotFoundError(f"Imagen no encontrada: {nombre}")

    b64 = base64.b64encode(objetivo.read_bytes()).decode("ascii")
    consulta = (pregunta or "").strip() or (
        "Analiza composicion, jerarquia visual, contraste, legibilidad y 3 mejoras concretas para marketing."
    )
    with cola_gpu.cola_gpu.turno_gpu("ollama", modelo_ollama_previo="qwen2.5:7b"):
        datos = _post_json(
            f"{URL_OLLAMA}/api/generate",
            {
                "model": "gemma3:4b",
                "prompt": consulta,
                "images": [b64],
                "stream": False,
            },
            {},
            timeout=120,
        )
    return {
        "ok": True,
        "modelo": "gemma3:4b",
        "archivo": nombre,
        "origen": origen_norm,
        "analisis": str(datos.get("response") or "").strip(),
    }
