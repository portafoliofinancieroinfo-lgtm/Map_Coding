"""Perfil del Examen PISA: borrador automatico, validacion y comparacion de versiones (fase 1)."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

from Modulos.Auditoria import examen_pisa

VERSION_ESQUEMA = 1
ESTADOS = {"borrador", "propuesto", "aprobado"}
FUENTES_DOCUMENTALES = ("AGENTS.md", "README.md", "Documentacion/1_PROGRAMA.md")
VARIABLES_POR_DEFECTO = examen_pisa.VARIABLES_POR_DEFECTO
NOMBRE_ARCHIVO = examen_pisa.NOMBRE_PERFIL
MIN_TEXTO_EXPLICACION = 10
CRITERIO_CONTEXTO = {
    "tipo": "heuristica propia",
    "fuente": "Documentacion/planes/criterios_limites_pisa.md",
    "razon": "publico: usuarios en movil y red lenta, reglas estrictas. interno: localhost, panel o escritorio; los limites de red y http.server dejan de ser errores.",
}


def _hash_fuente(ruta: Path) -> str:
    return "sha256:" + hashlib.sha256(ruta.read_bytes()).hexdigest()


def _contar_estilos_inline(raiz: Path) -> int:
    archivos = examen_pisa._iterar_archivos(raiz)
    front = [(r, rel) for r, rel in archivos if r.suffix.lower() in examen_pisa._EXTENSIONES_FRONT]
    extensiones = {".tsx", ".jsx", ".html", ".htm", ".vue", ".svelte"}
    return len(examen_pisa._buscar_patron(front, examen_pisa._RE_INLINE_STYLE, extensiones, limite=100_000))


def generar_borrador(ruta_proyecto: Path | str) -> dict[str, Any]:
    """Arma el perfil base automaticamente: valores actuales del examen, lineas base medidas y hash de fuentes."""
    raiz = Path(ruta_proyecto).expanduser().resolve()
    examen = examen_pisa.ejecutar_examen_pisa(raiz, perfil={})  # sin perfil: valores por defecto
    preguntas = {
        q["id"]: {"aplica": True, "peso": int(q["peso"]), "eje": q["eje"]} for q in examen["preguntas"]
    }
    suelo = sorted(qid for qid, q in preguntas.items() if q["eje"] == "seguridad")
    fuentes = {rel: _hash_fuente(raiz / rel) for rel in FUENTES_DOCUMENTALES if (raiz / rel).is_file()}
    return {
        "version_esquema": VERSION_ESQUEMA,
        "estado": "borrador",
        "generado_en": date.today().isoformat(),
        "fuentes": fuentes,
        "lineas_base": {"estilos_inline": _contar_estilos_inline(raiz)},
        "pila": examen["pila"],
        "contexto": {"valor": examen_pisa.CONTEXTO_POR_DEFECTO, "criterio": CRITERIO_CONTEXTO},
        "variables": {
            nombre: {"valor": valor, "criterio": examen_pisa.CRITERIOS_VARIABLES.get(nombre, {})}
            for nombre, valor in VARIABLES_POR_DEFECTO.items()
        },
        "preguntas": preguntas,
        "suelo": suelo,
    }


def _cambiada(actual: dict[str, Any], base: dict[str, Any], claves: tuple[str, ...]) -> bool:
    return any(actual.get(c) != base.get(c) for c in claves)


def validar_perfil(perfil: dict[str, Any], base: dict[str, Any]) -> list[str]:
    """Devuelve la lista de errores del perfil (vacia si es valido). `base` es el borrador de referencia."""
    errores: list[str] = []
    if not isinstance(perfil, dict):
        return ["El perfil debe ser un objeto JSON."]
    if perfil.get("version_esquema") != VERSION_ESQUEMA:
        errores.append(f"version_esquema debe ser {VERSION_ESQUEMA}.")
    estado = perfil.get("estado")
    if estado not in ESTADOS:
        errores.append(f"estado debe ser uno de {sorted(ESTADOS)}.")
    exige_explicacion = estado in {"propuesto", "aprobado"}

    def _revisar_explicacion(nombre: str, entrada: dict[str, Any]) -> None:
        for campo in ("justificacion", "explicacion_simple"):
            if len(str(entrada.get(campo) or "").strip()) < MIN_TEXTO_EXPLICACION:
                errores.append(f"{nombre}: cambia el valor por defecto y exige '{campo}' (minimo {MIN_TEXTO_EXPLICACION} caracteres).")

    contexto = perfil.get("contexto")
    if contexto is not None:
        valor_ctx = contexto.get("valor") if isinstance(contexto, dict) else None
        if valor_ctx not in examen_pisa.CONTEXTOS:
            errores.append(f"contexto.valor debe ser uno de {list(examen_pisa.CONTEXTOS)}.")
        elif exige_explicacion and valor_ctx != base["contexto"]["valor"]:
            _revisar_explicacion("contexto", contexto)

    variables = perfil.get("variables")
    if not isinstance(variables, dict):
        errores.append("variables debe ser un objeto.")
        variables = {}
    for nombre, entrada in variables.items():
        if nombre not in base["variables"]:
            errores.append(f"variables.{nombre}: variable desconocida.")
            continue
        valor = entrada.get("valor") if isinstance(entrada, dict) else None
        if not isinstance(valor, int) or isinstance(valor, bool) or valor < 0:
            errores.append(f"variables.{nombre}: 'valor' debe ser un entero >= 0.")
            continue
        if exige_explicacion and valor != base["variables"][nombre]["valor"]:
            _revisar_explicacion(f"variables.{nombre}", entrada)

    preguntas = perfil.get("preguntas")
    if not isinstance(preguntas, dict):
        errores.append("preguntas debe ser un objeto.")
        preguntas = {}
    suelo = set(base["suelo"])
    for qid, entrada in preguntas.items():
        if qid not in base["preguntas"]:
            errores.append(f"preguntas.{qid}: pregunta desconocida.")
            continue
        if not isinstance(entrada, dict) or not isinstance(entrada.get("aplica"), bool):
            errores.append(f"preguntas.{qid}: 'aplica' debe ser true o false.")
            continue
        peso = entrada.get("peso", base["preguntas"][qid]["peso"])
        if not isinstance(peso, int) or isinstance(peso, bool) or peso <= 0:
            errores.append(f"preguntas.{qid}: 'peso' debe ser un entero > 0.")
            continue
        if qid in suelo and (not entrada["aplica"] or peso < base["preguntas"][qid]["peso"]):
            errores.append(f"preguntas.{qid}: es suelo de seguridad y no se puede relajar.")
            continue
        if exige_explicacion and _cambiada({"aplica": entrada["aplica"], "peso": peso}, base["preguntas"][qid], ("aplica", "peso")):
            _revisar_explicacion(f"preguntas.{qid}", entrada)
    return errores


def comparar_perfiles(anterior: dict[str, Any], nuevo: dict[str, Any]) -> list[dict[str, Any]]:
    """Lista los cambios variable por variable y pregunta por pregunta entre dos perfiles."""
    cambios: list[dict[str, Any]] = []
    ctx_antes = (anterior.get("contexto") or {}).get("valor")
    ctx_despues = (nuevo.get("contexto") or {}).get("valor")
    if ctx_despues is not None and ctx_antes != ctx_despues:
        cambios.append({"clave": "contexto", "antes": ctx_antes, "despues": ctx_despues})
    for nombre in sorted(set(anterior.get("variables", {})) | set(nuevo.get("variables", {}))):
        antes = (anterior.get("variables", {}).get(nombre) or {}).get("valor")
        despues = (nuevo.get("variables", {}).get(nombre) or {}).get("valor")
        if antes != despues:
            cambios.append({"clave": f"variables.{nombre}", "antes": antes, "despues": despues})
    for qid in sorted(set(anterior.get("preguntas", {})) | set(nuevo.get("preguntas", {}))):
        ant = anterior.get("preguntas", {}).get(qid) or {}
        nue = nuevo.get("preguntas", {}).get(qid) or {}
        for campo in ("aplica", "peso"):
            if ant.get(campo) != nue.get(campo):
                cambios.append({"clave": f"preguntas.{qid}.{campo}", "antes": ant.get(campo), "despues": nue.get(campo)})
    return cambios


def fuentes_desactualizadas(ruta_proyecto: Path | str, perfil: dict[str, Any]) -> list[str]:
    """Fuentes documentales cuyo contenido cambio (o desaparecio) desde que se aprobo el perfil."""
    raiz = Path(ruta_proyecto).expanduser().resolve()
    cambiadas: list[str] = []
    for rel, huella in (perfil.get("fuentes") or {}).items():
        archivo = raiz / rel
        if not archivo.is_file() or _hash_fuente(archivo) != huella:
            cambiadas.append(rel)
    return sorted(cambiadas)


def cargar_perfil(ruta_proyecto: Path | str) -> dict[str, Any] | None:
    """Lee perfil_pisa.json del proyecto; devuelve None si no existe."""
    archivo = Path(ruta_proyecto).expanduser().resolve() / NOMBRE_ARCHIVO
    if not archivo.is_file():
        return None
    return json.loads(archivo.read_text(encoding="utf-8"))


def cargar_perfil_aprobado(ruta_proyecto: Path | str) -> dict[str, Any]:
    """Perfil con estado 'aprobado' y JSON valido, o {} (la misma regla que aplica el examen)."""
    return examen_pisa._leer_perfil_aprobado(Path(ruta_proyecto).expanduser().resolve())


def guardar_perfil(ruta_proyecto: Path | str, perfil: dict[str, Any], base: dict[str, Any] | None = None) -> Path:
    """Valida y escribe perfil_pisa.json en la raiz del proyecto; rechaza perfiles invalidos."""
    raiz = Path(ruta_proyecto).expanduser().resolve()
    errores = validar_perfil(perfil, base or generar_borrador(raiz))
    if errores:
        raise ValueError("Perfil invalido: " + " | ".join(errores))
    archivo = raiz / NOMBRE_ARCHIVO
    archivo.write_text(json.dumps(perfil, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return archivo
