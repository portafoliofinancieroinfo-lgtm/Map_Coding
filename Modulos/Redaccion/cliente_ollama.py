"""Cliente HTTP para Ollama en localhost:11434 con chequeo de salud y generacion."""

from contextlib import nullcontext
import json
import re
from typing import Any
import urllib.error
import urllib.request

from Backend import cola_gpu

_PATRON_EMOJI = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\u2600-\u26FF"
    "\u2700-\u27BF"
    "]+",
    flags=re.UNICODE,
)


class ClienteOllama:
    """Cliente ligero sobre urllib para interactuar con el servidor local Ollama."""

    def __init__(self, url_base: str = "http://localhost:11434", modelo_defecto: str = "qwen2.5:7b") -> None:
        self.url_base = url_base.rstrip("/")
        self.modelo_defecto = modelo_defecto

    def verificar_salud(self, timeout: float = 2.0) -> dict[str, Any]:
        """Comprueba si Ollama responde y lista los modelos disponibles."""
        req = urllib.request.Request(f"{self.url_base}/api/tags", method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                datos = json.loads(resp.read().decode("utf-8"))
                modelos = [m.get("name", "") for m in datos.get("models", [])]
                return {"disponible": True, "modelos": modelos}
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            return {"disponible": False, "modelos": [], "detalle": str(exc)}

    def generar_estructurado(
        self,
        prompt: str,
        modelo: str | None = None,
        esquema_json: dict[str, Any] | None = None,
        keep_alive: str | int = "5m",
        timeout: float = 60.0,
    ) -> dict[str, Any]:
        """Solicita una generacion de texto o JSON estructurado a /api/generate."""
        cuerpo: dict[str, Any] = {
            "model": modelo or self.modelo_defecto,
            "prompt": prompt,
            "stream": False,
            "keep_alive": keep_alive,
        }
        if esquema_json is not None:
            cuerpo["format"] = esquema_json

        req = urllib.request.Request(
            f"{self.url_base}/api/generate",
            data=json.dumps(cuerpo).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            respuesta = json.loads(resp.read().decode("utf-8"))
        return {
            "modelo": respuesta.get("model", cuerpo["model"]),
            "respuesta": respuesta.get("response", ""),
            "terminado": respuesta.get("done", False),
        }


def _obtener_contexto_gpu():
    """Obtiene el context manager de GPU para Ollama si esta disponible."""
    gestor = getattr(cola_gpu, "cola_gpu", None)
    if gestor is None:
        return nullcontext()
    if hasattr(gestor, "activar"):
        resultado = gestor.activar("ollama")
        return resultado if hasattr(resultado, "__enter__") else nullcontext()
    if hasattr(gestor, "turno_gpu"):
        return gestor.turno_gpu("ollama")
    return nullcontext()


def verificar_salud_ollama(url_base: str = "http://127.0.0.1:11434") -> dict[str, Any]:
    """Consulta /api/tags con timeout corto y devuelve disponibilidad y modelos instalados."""
    url = url_base.rstrip("/")
    req = urllib.request.Request(f"{url}/api/tags", method="GET")
    try:
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            datos = json.loads(resp.read().decode("utf-8"))
            modelos = [m.get("name", "") for m in datos.get("models", []) if m.get("name")]
            return {
                "disponible": True,
                "modelos_instalados": modelos,
                "error": None,
            }
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return {
            "disponible": False,
            "modelos_instalados": [],
            "error": str(exc),
        }


def _llamar_generate_json(
    prompt: str,
    modelo: str,
    url_base: str,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Ejecuta una solicitud /api/generate en formato JSON bajo el turno de GPU."""
    url = url_base.rstrip("/")
    cuerpo = {
        "model": modelo,
        "prompt": prompt,
        "format": "json",
        "stream": False,
    }
    req = urllib.request.Request(
        f"{url}/api/generate",
        data=json.dumps(cuerpo).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with _obtener_contexto_gpu():
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                datos_resp = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Ollama no responde en {url}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Respuesta invalida de Ollama: {exc}") from exc

    texto_json = datos_resp.get("response", "")
    if isinstance(texto_json, dict):
        return texto_json
    try:
        parsed = json.loads(texto_json)
    except (TypeError, json.JSONDecodeError) as exc:
        raise RuntimeError("Ollama no devolvio un JSON valido en 'response'.") from exc
    if not isinstance(parsed, dict):
        raise RuntimeError("Ollama devolvio una estructura JSON inesperada.")
    return parsed


def generar_copy_pieza(
    tema: str,
    formato: str = "4:5",
    tono: str = "directo",
    modelo: str = "qwen2.5:7b",
    url_base: str = "http://127.0.0.1:11434",
    correccion: str = "",
) -> dict[str, Any]:
    """Genera copy estructurado para una pieza grafica usando Ollama."""
    if not tema or not tema.strip():
        raise ValueError("El tema no puede estar vacio.")

    bloque_correccion = (
        f"\nCorrecciones obligatorias sobre el intento previo: {correccion.strip()}"
        if correccion and correccion.strip()
        else ""
    )
    prompt = (
        "Eres un redactor creativo de marca. Responde UNICAMENTE con un objeto JSON valido "
        "con las claves exactas: titular, subtitulo, cta, etiqueta, hashtags.\n"
        f"Tema: {tema.strip()}\n"
        f"Formato: {formato}\n"
        f"Tono: {tono}\n"
        "Reglas: sin emojis, titular <= 90 caracteres, hashtags como lista de strings (maximo 5)."
        f"{bloque_correccion}"
    )
    datos = _llamar_generate_json(prompt=prompt, modelo=modelo, url_base=url_base)

    hashtags_raw = datos.get("hashtags", [])
    if isinstance(hashtags_raw, str):
        hashtags = [h.strip() for h in hashtags_raw.split() if h.strip()]
    elif isinstance(hashtags_raw, list):
        hashtags = [str(h).strip() for h in hashtags_raw if str(h).strip()]
    else:
        hashtags = []

    return {
        "titular": str(datos.get("titular", "")).strip(),
        "subtitulo": str(datos.get("subtitulo", "")).strip(),
        "cta": str(datos.get("cta", "")).strip(),
        "etiqueta": str(datos.get("etiqueta", "")).strip(),
        "hashtags": hashtags,
    }


def validar_reglas_marca(
    titular: str,
    subtitulo: str,
    cta: str,
    hashtags: list[str] | None = None,
    max_hashtags: int = 5,
) -> dict[str, Any]:
    """Valida reglas deterministas de marca sobre el copy de una pieza."""
    alertas: list[str] = []
    lista_hashtags = hashtags or []

    campos = {
        "titular": titular,
        "subtitulo": subtitulo,
        "cta": cta,
    }
    for nombre, valor in campos.items():
        if not valor or not valor.strip():
            alertas.append(f"El campo '{nombre}' no puede estar vacio.")
        elif _PATRON_EMOJI.search(valor):
            alertas.append(f"El campo '{nombre}' contiene emojis no permitidos.")

    if len(titular.strip()) > 90:
        alertas.append("El titular supera el maximo de 90 caracteres.")

    for tag in lista_hashtags:
        if _PATRON_EMOJI.search(tag):
            alertas.append("Los hashtags no deben contener emojis.")
            break

    if len(lista_hashtags) > max_hashtags:
        alertas.append(f"Se excedio el maximo de {max_hashtags} hashtags ({len(lista_hashtags)}).")

    return {
        "valido": len(alertas) == 0,
        "alertas": alertas,
    }


def iterar_copy_con_reglas(
    tema: str,
    formato: str = "4:5",
    tono: str = "directo",
    max_intentos: int = 3,
    modelo: str = "qwen2.5:7b",
    url_base: str = "http://127.0.0.1:11434",
) -> dict[str, Any]:
    """Genera y valida copy iterando hasta cumplir reglas de marca o agotar intentos."""
    if not tema or not tema.strip():
        raise ValueError("El tema no puede estar vacio.")
    if max_intentos < 1:
        raise ValueError("max_intentos debe ser al menos 1.")

    correccion = ""
    pieza: dict[str, Any] = {}
    validacion: dict[str, Any] = {"valido": False, "alertas": []}
    intentos_realizados = 0

    for intento in range(1, max_intentos + 1):
        intentos_realizados = intento
        kwargs: dict[str, Any] = {
            "tema": tema,
            "formato": formato,
            "tono": tono,
            "modelo": modelo,
            "url_base": url_base,
        }
        if correccion:
            kwargs["correccion"] = correccion

        pieza = generar_copy_pieza(**kwargs)
        validacion = validar_reglas_marca(
            titular=pieza.get("titular", ""),
            subtitulo=pieza.get("subtitulo", ""),
            cta=pieza.get("cta", ""),
            hashtags=pieza.get("hashtags", []),
        )
        if validacion["valido"]:
            break
        correccion = " | ".join(validacion["alertas"])

    return {
        "pieza": pieza,
        "validacion": validacion,
        "intentos": intentos_realizados,
    }


def sintetizar_plantilla_desde_referente(
    nombre_referente: str,
    resumen: dict[str, Any],
    modelo: str = "qwen2.5:7b",
    url_base: str = "http://127.0.0.1:11434",
) -> dict[str, Any]:
    """Solicita a Ollama sintetizar una plantilla JSON a partir de tokens extraidos."""
    prompt = (
        "Eres un director de arte. Genera UNICAMENTE un objeto JSON valido para una plantilla "
        "de diseno con las claves: nombre, descripcion, formatos (lista), paleta "
        "(objeto con fondo, primario, acento, texto), tipografia (objeto con principal, secundaria), "
        "slots (lista de objetos {id, tipo, valor_defecto}).\n"
        f"Referente: {nombre_referente}\n"
        f"Colores detectados: {resumen.get('colores', [])[:8]}\n"
        f"Fuentes detectadas: {resumen.get('fuentes', [])[:5]}\n"
        f"Patrones detectados: {resumen.get('patrones', [])}\n"
        "Manten los valores limpios y sin emojis."
    )
    return _llamar_generate_json(prompt=prompt, modelo=modelo, url_base=url_base)


def ciclo_auto_mejora_estudio(
    plantillas: list[dict[str, Any]],
    referentes: list[dict[str, Any]],
    modelo: str = "qwen2.5:7b",
    url_base: str = "http://127.0.0.1:11434",
) -> dict[str, Any]:
    """Evalua plantillas frente a referentes y propone mejoras de copy y variantes A/B."""
    resumen_plantillas = [
        {
            "codigo": p.get("codigo", ""),
            "nombre": p.get("nombre", ""),
            "formatos": p.get("formatos", []),
        }
        for p in plantillas[:10]
    ]
    resumen_referentes: list[dict[str, Any]] = []
    for ref in referentes[:10]:
        resumen_raw = ref.get("resumen_json") or ref.get("resumen") or {}
        if isinstance(resumen_raw, str):
            try:
                resumen_raw = json.loads(resumen_raw)
            except json.JSONDecodeError:
                resumen_raw = {}
        resumen_referentes.append(
            {
                "nombre": ref.get("nombre", ""),
                "patrones": resumen_raw.get("patrones", []) if isinstance(resumen_raw, dict) else [],
                "colores": resumen_raw.get("colores", [])[:5] if isinstance(resumen_raw, dict) else [],
            }
        )

    prompt = (
        "Eres el director creativo de Map_Studio. Evalua las plantillas actuales frente "
        "a las tendencias de los referentes y responde UNICAMENTE con un objeto JSON valido "
        "con las claves: diagnostico (string), recomendaciones (lista de strings), "
        "variantes_ab (lista de objetos con plantilla_codigo, variante_a, variante_b, hipotesis).\n"
        f"Plantillas actuales: {json.dumps(resumen_plantillas, ensure_ascii=False)}\n"
        f"Tendencias de referentes: {json.dumps(resumen_referentes, ensure_ascii=False)}\n"
        "Reglas: sin emojis, copy directo y accionable."
    )

    try:
        datos = _llamar_generate_json(prompt=prompt, modelo=modelo, url_base=url_base)
        recomendaciones = datos.get("recomendaciones", [])
        if not isinstance(recomendaciones, list):
            recomendaciones = [str(recomendaciones)]
        variantes = datos.get("variantes_ab", [])
        if not isinstance(variantes, list):
            variantes = []
        return {
            "ok": True,
            "origen_ia": True,
            "estado": "completado",
            "modelo": modelo,
            "diagnostico": str(datos.get("diagnostico", "")).strip(),
            "recomendaciones": [str(r).strip() for r in recomendaciones if str(r).strip()],
            "variantes_ab": variantes,
        }
    except RuntimeError as exc:
        plantilla_ejemplo = resumen_plantillas[0]["codigo"] if resumen_plantillas else "fusion_m13"
        return {
            "ok": False,
            "origen_ia": False,
            "estado": "ollama_offline",
            "modelo": modelo,
            "detalle": str(exc),
            "diagnostico": "Ollama no disponible; se devuelven sugerencias deterministicas base.",
            "recomendaciones": [
                "Priorizar titulares cortos (<= 60 caracteres) con contraste alto sobre #0D043A.",
                "Alinear grillas bento y jerarquia tipografica con los referentes analizados.",
            ],
            "variantes_ab": [
                {
                    "plantilla_codigo": plantilla_ejemplo,
                    "variante_a": "Sistema visual modular para equipos agiles",
                    "variante_b": "Disena y exporta piezas 3x mas rapido",
                    "hipotesis": "El beneficio cuantificable en variante B mejora el CTR.",
                }
            ],
        }
