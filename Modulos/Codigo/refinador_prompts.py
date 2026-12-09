"""Refinador de prompts, plan a secas, enrutamiento por riesgo y verificacion cruzada."""

import json
import re
from typing import Any, Callable

from Modulos.Codigo import proveedores_ia

FuncionIA = Callable[[str, str, str | None, str | None], dict[str, Any]]

_PALABRAS_ALTO_RIESGO = (
    "seguridad",
    "auth",
    "autenticacion",
    "autenticación",
    "pagos",
    "migracion",
    "migración",
    "base de datos",
    "sqlite",
    "arquitectura",
    "refactor",
    "produccion",
    "producción",
    "permisos",
    "token",
)

_PALABRAS_MEDIO_RIESGO = (
    "codigo",
    "código",
    "api",
    "endpoint",
    "ui",
    "bug",
    "error",
    "test",
    "componente",
    "funcion",
    "función",
    "corregir",
    "corrige",
    "editar",
    "edita",
)


def evaluar_riesgo_y_ruta(
    prompt: str,
    proveedores_estado: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Evalua el nivel de riesgo de la tarea y recomienda nube (Claude/Gemini) o local (Ollama)."""
    bajo = (prompt or "").lower()
    estado = proveedores_estado if proveedores_estado is not None else proveedores_ia.detectar_proveedores()
    disp = {k: bool(isinstance(v, dict) and v.get("disponible")) for k, v in estado.items()}

    if any(p in bajo for p in _PALABRAS_ALTO_RIESGO):
        nivel = "alto"
    elif any(p in bajo for p in _PALABRAS_MEDIO_RIESGO):
        nivel = "medio"
    else:
        nivel = "bajo"

    nube_prioridad = ("claude", "gemini") if nivel == "alto" else ("gemini", "claude")
    nube_disponible = next((p for p in nube_prioridad if disp.get(p)), None)
    local_disponible = disp.get("ollama", False)

    if nivel in ("alto", "medio"):
        if nube_disponible:
            recomendado = nube_disponible
            usar_nube = True
            motivo = f"Riesgo {nivel}: se recomienda {nube_disponible} en la nube para mayor precision."
        else:
            recomendado = "ollama"
            usar_nube = False
            motivo = f"Riesgo {nivel}: sin proveedor nube configurado, se usara ollama local (conviene revisar diff)."
    else:
        if local_disponible:
            recomendado = "ollama"
            usar_nube = False
            motivo = "Riesgo bajo: ollama local es rapido y suficiente para borradores o consultas."
        elif nube_disponible:
            recomendado = nube_disponible
            usar_nube = True
            motivo = f"Ollama local apagado; se recomienda {nube_disponible}."
        else:
            recomendado = "ollama"
            usar_nube = False
            motivo = "Ningun proveedor activo detectado; inicia Ollama o configura Gemini/Claude."

    verificador = next((p for p in ("claude", "gemini") if disp.get(p) and p != recomendado), None)
    if not verificador:
        verificador = next((p for p in ("claude", "gemini") if disp.get(p)), None)

    return {
        "nivel_riesgo": nivel,
        "proveedor_recomendado": recomendado,
        "verificador_recomendado": verificador,
        "usar_nube": usar_nube,
        "motivo": motivo,
    }


def _extraer_json_objeto(texto: str) -> dict[str, Any] | None:
    limpio = (texto or "").strip()
    if not limpio:
        return None
    bloque = re.search(r"\{[\s\S]*\}", limpio)
    if not bloque:
        return None
    try:
        obj = json.loads(bloque.group(0))
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        return None


def _respaldo_determinista(prompt: str, ruta_app: str | None) -> dict[str, Any]:
    lineas = [re.sub(r"\s+", " ", ln).strip() for ln in prompt.splitlines() if ln.strip()]
    unicas: list[str] = []
    vistas: set[str] = set()
    redundancias: list[str] = []
    for ln in lineas:
        clave = ln.lower()
        if clave in vistas:
            redundancias.append(f"Linea repetida eliminada: '{ln[:60]}'")
            continue
        vistas.add(clave)
        unicas.append(ln)

    preguntas: list[str] = []
    if len(" ".join(unicas)) < 35:
        preguntas.append("Que resultado exacto o criterio de verificacion esperas al terminar?")
    if not (ruta_app or "").strip():
        preguntas.append("Se aplica sobre Map_Studio actual o sobre una carpeta externa?")

    prompt_limpio = "\n".join(unicas)
    if ruta_app and ruta_app.strip():
        prompt_limpio += f"\nContexto objetivo: {ruta_app.strip()}"

    plan = [
        "1. Confirmar alcance exacto y archivos afectados (sin editar todavia).",
        "2. Ejecutar el cambio propuesto o consulta sobre el objetivo indicado.",
        "3. Verificar resultado con pruebas o revision antes de cerrar.",
    ]
    return {
        "prompt_refinado": prompt_limpio,
        "preguntas": preguntas[:4],
        "plan_seco": plan,
        "redundancias_detectadas": redundancias,
    }


def refinar_prompt_y_plan(
    prompt: str,
    ruta_app: str | None = None,
    proveedor_preferido: str | None = None,
    funcion_ia: FuncionIA | None = None,
) -> dict[str, Any]:
    """Reescribe el prompt de forma quirurgica, detecta repeticiones, hace preguntas y arma un plan seco."""
    original = (prompt or "").strip()
    if not original:
        raise ValueError("El prompt no puede estar vacio.")

    estado = proveedores_ia.detectar_proveedores()
    enrutamiento = evaluar_riesgo_y_ruta(original, estado)
    elegido = (proveedor_preferido or "").strip().lower() or enrutamiento["proveedor_recomendado"]
    if elegido not in proveedores_ia.PROVEEDORES:
        elegido = enrutamiento["proveedor_recomendado"]

    sistema = (
        "Eres un refinador de prompts tecnicos. Responde UNICAMENTE un JSON valido con estas claves:\n"
        '{"prompt_refinado": "string quirurgico sin repeticiones", '
        '"preguntas": ["maximo 4 preguntas cortas si falta algo critico"], '
        '"plan_seco": ["paso 1", "paso 2", "paso 3"], '
        '"redundancias_detectadas": ["que sobra o se repite"]}'
    )
    instruccion = (
        f"Proyecto objetivo: {ruta_app or 'Map_Studio'}\n"
        f"Nivel de riesgo detectado: {enrutamiento['nivel_riesgo']}\n"
        f"Prompt del usuario:\n{original}"
    )

    origen_ia = False
    datos_ref: dict[str, Any] | None = None
    disponible = bool(isinstance(estado.get(elegido), dict) and estado[elegido].get("disponible"))
    if funcion_ia is not None and disponible:
        res_ia = funcion_ia(elegido, instruccion, None, sistema)
        if res_ia.get("ok"):
            parsed = _extraer_json_objeto(str(res_ia.get("respuesta") or ""))
            if parsed and isinstance(parsed.get("prompt_refinado"), str) and parsed["prompt_refinado"].strip():
                datos_ref = {
                    "prompt_refinado": parsed["prompt_refinado"].strip(),
                    "preguntas": [str(x).strip() for x in (parsed.get("preguntas") or []) if str(x).strip()][:4],
                    "plan_seco": [str(x).strip() for x in (parsed.get("plan_seco") or []) if str(x).strip()][:8],
                    "redundancias_detectadas": [
                        str(x).strip() for x in (parsed.get("redundancias_detectadas") or []) if str(x).strip()
                    ][:6],
                }
                origen_ia = True

    if datos_ref is None:
        datos_ref = _respaldo_determinista(original, ruta_app)

    return {
        "ok": True,
        "origen_ia": origen_ia,
        "proveedor_usado": elegido if origen_ia else "determinista",
        "prompt_original": original,
        "prompt_refinado": datos_ref["prompt_refinado"],
        "preguntas": datos_ref["preguntas"],
        "plan_seco": datos_ref["plan_seco"],
        "redundancias_detectadas": datos_ref["redundancias_detectadas"],
        "enrutamiento": enrutamiento,
    }


def verificar_respuesta_cruzada(
    prompt_original: str,
    respuesta_previa: str,
    proveedor_origen: str = "ollama",
    proveedor_verificador: str | None = None,
    funcion_ia: FuncionIA | None = None,
) -> dict[str, Any]:
    """Verifica una respuesta previa usando preferentemente un proveedor en la nube (Claude o Gemini)."""
    p_orig = (prompt_original or "").strip()
    r_prev = (respuesta_previa or "").strip()
    if not p_orig or not r_prev:
        raise ValueError("Debes indicar prompt_original y respuesta_previa.")

    estado = proveedores_ia.detectar_proveedores()
    disp = {k: bool(isinstance(v, dict) and v.get("disponible")) for k, v in estado.items()}

    verificador = (proveedor_verificador or "").strip().lower()
    if not verificador:
        for cand in ("claude", "gemini"):
            if disp.get(cand) and cand != proveedor_origen:
                verificador = cand
                break
        if not verificador:
            verificador = next((cand for cand in ("claude", "gemini") if disp.get(cand)), "")

    if not verificador or not disp.get(verificador):
        return {
            "ok": False,
            "verificador": verificador or "nube",
            "veredicto": "no_disponible",
            "error": (
                "No hay proveedor de verificacion en la nube configurado "
                "(define GEMINI_API_KEY/ANTHROPIC_API_KEY o instala agy/claude)."
            ),
        }

    fn = funcion_ia or proveedores_ia.consultar_proveedor_ia
    sistema = (
        "Eres un revisor tecnico estricto. Evalua si la respuesta previa resuelve el pedido sin inventar rutas, "
        "APIs ni omitir bordes. Responde en espanol empezando con [APROBADO], [CON OBSERVACIONES] o [RECHAZADO], "
        "seguido de puntos concretos."
    )
    prompt_verif = (
        f"Proveedor que respondio: {proveedor_origen}\n"
        f"Pedido original:\n{p_orig[:2500]}\n\n"
        f"Respuesta a verificar:\n{r_prev[:4000]}"
    )
    res = fn(verificador, prompt_verif, None, sistema)
    if not res.get("ok"):
        return {
            "ok": False,
            "verificador": verificador,
            "veredicto": "error",
            "error": str(res.get("error") or "Error al verificar."),
        }

    texto = str(res.get("respuesta") or "").strip()
    bajo = texto.lower()
    if "[rechazado]" in bajo:
        veredicto = "rechazado"
    elif "[con observaciones]" in bajo:
        veredicto = "con_observaciones"
    else:
        veredicto = "aprobado"

    return {
        "ok": True,
        "verificador": verificador,
        "veredicto": veredicto,
        "analisis": texto,
    }
