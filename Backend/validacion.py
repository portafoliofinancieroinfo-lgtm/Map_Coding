"""Validacion ligera de esquemas JSON compartida entre MCP y la API HTTP."""

from __future__ import annotations

import copy
from typing import Any, Callable


class ErrorValidacion(ValueError):
    """Error de validacion de entrada para peticiones y esquemas (mapeable a HTTP 422)."""


def validar_argumentos_esquema(esquema: dict[str, Any], argumentos: Any) -> str | None:
    """Valida argumentos contra un JSON Schema ligero sin dependencias externas."""
    if not isinstance(argumentos, dict):
        return "Los argumentos deben ser un objeto JSON."
    props = esquema.get("properties") or {}
    requeridos = esquema.get("required") or []
    for req in requeridos:
        if req not in argumentos or argumentos[req] is None:
            return f"Falta el parametro obligatorio '{req}'."
    if esquema.get("additionalProperties") is False:
        extras = [k for k in argumentos if k not in props]
        if extras:
            return f"Parametros no permitidos: {', '.join(extras)}."

    tipos_py = {
        "string": str,
        "boolean": bool,
        "array": list,
        "object": dict,
    }
    for clave, valor in argumentos.items():
        if clave not in props or valor is None:
            continue
        regla = props[clave]
        tipo_esperado = regla.get("type")
        if tipo_esperado == "integer":
            if isinstance(valor, bool) or not isinstance(valor, int):
                return f"El parametro '{clave}' debe ser un entero."
        elif tipo_esperado == "number":
            if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                return f"El parametro '{clave}' debe ser un numero."
        elif tipo_esperado in tipos_py:
            if not isinstance(valor, tipos_py[tipo_esperado]):
                return f"El parametro '{clave}' debe ser de tipo {tipo_esperado}."

        if "enum" in regla and valor not in regla["enum"]:
            return f"El parametro '{clave}' debe ser uno de: {', '.join(map(str, regla['enum']))}."

        if isinstance(valor, str):
            if "minLength" in regla and len(valor) < regla["minLength"]:
                return f"El parametro '{clave}' debe tener al menos {regla['minLength']} caracteres."
            if "maxLength" in regla and len(valor) > regla["maxLength"]:
                return f"El parametro '{clave}' debe tener como maximo {regla['maxLength']} caracteres."

        if isinstance(valor, (int, float)) and not isinstance(valor, bool):
            if "minimum" in regla and valor < regla["minimum"]:
                return f"El parametro '{clave}' debe ser mayor o igual a {regla['minimum']}."
            if "maximum" in regla and valor > regla["maximum"]:
                return f"El parametro '{clave}' debe ser menor o igual a {regla['maximum']}."

    return None


def aplicar_esquema(
    esquema: dict[str, Any],
    datos: Any,
    validadores: dict[str, Callable[[Any], Any]] | None = None,
) -> dict[str, Any]:
    """Normaliza defaults, valida contra el esquema y ejecuta validadores por campo."""
    if datos is None:
        resultado: dict[str, Any] = {}
    elif isinstance(datos, dict):
        resultado = dict(datos)
    else:
        error = validar_argumentos_esquema(esquema, datos)
        raise ErrorValidacion(error or "Los argumentos deben ser un objeto JSON.")

    props = esquema.get("properties") or {}
    for clave, regla in props.items():
        if "default" in regla and (clave not in resultado or resultado[clave] is None):
            resultado[clave] = copy.deepcopy(regla["default"])

    error = validar_argumentos_esquema(esquema, resultado)
    if error is not None:
        raise ErrorValidacion(error)

    if validadores:
        for campo, validador in validadores.items():
            if campo in resultado and resultado[campo] is not None:
                try:
                    valor_validado = validador(resultado[campo])
                except ValueError as exc:
                    raise ErrorValidacion(str(exc)) from exc
                if valor_validado is not None:
                    resultado[campo] = valor_validado

    return resultado
