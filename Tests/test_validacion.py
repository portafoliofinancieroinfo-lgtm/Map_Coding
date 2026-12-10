"""Tests unitarios para Backend.validacion."""

from __future__ import annotations

import pytest

from Backend.validacion import ErrorValidacion, aplicar_esquema, validar_argumentos_esquema
from Modulos.Mcp import servidor_mcp


def test_mcp_usa_validador_compartido() -> None:
    assert servidor_mcp.validar_argumentos_esquema is validar_argumentos_esquema


def test_argumentos_no_dict_devuelve_error() -> None:
    esquema = {"type": "object", "properties": {"a": {"type": "string"}}}
    assert validar_argumentos_esquema(esquema, ["no", "dict"]) is not None
    assert validar_argumentos_esquema(esquema, "texto") is not None


@pytest.mark.parametrize(
    ("tipo", "valido", "invalidos"),
    [
        ("integer", 5, [True, False, 5.5, "5", [], {}]),
        ("number", 3.5, [True, False, "3.5", [], {}]),
        ("number", 4, [True, False]),
        ("string", "hola", [123, True, [], {}]),
        ("boolean", True, [1, 0, "true", []]),
        ("array", [1, 2], [{"a": 1}, "lista", 123]),
        ("object", {"a": 1}, [[1, 2], "obj", 123]),
    ],
)
def test_validacion_tipos(tipo: str, valido: object, invalidos: list[object]) -> None:
    esquema = {"type": "object", "properties": {"campo": {"type": tipo}}}
    assert validar_argumentos_esquema(esquema, {"campo": valido}) is None
    for invalido in invalidos:
        err = validar_argumentos_esquema(esquema, {"campo": invalido})
        assert isinstance(err, str) and "campo" in err


def test_required_y_additional_properties() -> None:
    esquema = {
        "type": "object",
        "properties": {"nombre": {"type": "string"}, "edad": {"type": "integer"}},
        "required": ["nombre"],
        "additionalProperties": False,
    }
    assert validar_argumentos_esquema(esquema, {}) == "Falta el parametro obligatorio 'nombre'."
    assert validar_argumentos_esquema(esquema, {"nombre": None}) == "Falta el parametro obligatorio 'nombre'."
    assert validar_argumentos_esquema(esquema, {"nombre": "Ana", "extra": 1}) == "Parametros no permitidos: extra."
    assert validar_argumentos_esquema(esquema, {"nombre": "Ana", "edad": 30}) is None


def test_enum() -> None:
    esquema = {
        "type": "object",
        "properties": {"modo": {"type": "string", "enum": ["rapido", "completo"]}},
    }
    assert validar_argumentos_esquema(esquema, {"modo": "rapido"}) is None
    err = validar_argumentos_esquema(esquema, {"modo": "lento"})
    assert err is not None and "modo" in err


def test_min_length_y_max_length() -> None:
    esquema = {
        "type": "object",
        "properties": {"alias": {"type": "string", "minLength": 2, "maxLength": 5}},
    }
    assert validar_argumentos_esquema(esquema, {"alias": "ab"}) is None
    assert validar_argumentos_esquema(esquema, {"alias": "abcde"}) is None
    assert validar_argumentos_esquema(esquema, {"alias": "a"}) is not None
    assert validar_argumentos_esquema(esquema, {"alias": "abcdef"}) is not None


def test_minimum_y_maximum() -> None:
    esquema = {
        "type": "object",
        "properties": {
            "puerto": {"type": "integer", "minimum": 1024, "maximum": 65535},
            "escala": {"type": "number", "minimum": 0.5, "maximum": 2.0},
        },
    }
    assert validar_argumentos_esquema(esquema, {"puerto": 1024, "escala": 0.5}) is None
    assert validar_argumentos_esquema(esquema, {"puerto": 65535, "escala": 2.0}) is None
    assert validar_argumentos_esquema(esquema, {"puerto": 80}) is not None
    assert validar_argumentos_esquema(esquema, {"puerto": 70000}) is not None
    assert validar_argumentos_esquema(esquema, {"escala": 0.1}) is not None
    assert validar_argumentos_esquema(esquema, {"escala": 2.5}) is not None


def test_aplicar_esquema_defaults_e_independencia_mutables() -> None:
    esquema = {
        "type": "object",
        "properties": {
            "etiquetas": {"type": "array", "default": ["base"]},
            "opciones": {"type": "object", "default": {"activo": True}},
            "modo": {"type": "string", "default": "auto"},
        },
    }
    res1 = aplicar_esquema(esquema, None)
    res2 = aplicar_esquema(esquema, {"etiquetas": None, "opciones": None})

    assert res1 == {"etiquetas": ["base"], "opciones": {"activo": True}, "modo": "auto"}
    assert res2 == {"etiquetas": ["base"], "opciones": {"activo": True}, "modo": "auto"}

    res1["etiquetas"].append("extra")
    res1["opciones"]["activo"] = False
    assert res2["etiquetas"] == ["base"]
    assert res2["opciones"] == {"activo": True}


def test_aplicar_esquema_validadores_y_errores() -> None:
    esquema = {
        "type": "object",
        "properties": {
            "url_app": {"type": "string"},
            "opcional": {"type": "string"},
        },
        "required": ["url_app"],
        "additionalProperties": False,
    }

    def validar_url_local(valor: str) -> str:
        limpio = valor.strip()
        if not limpio.startswith("http://127.0.0.1"):
            raise ValueError("Solo se permite localhost.")
        return limpio

    ok = aplicar_esquema(
        esquema,
        {"url_app": "  http://127.0.0.1:8765  "},
        validadores={"url_app": validar_url_local, "opcional": validar_url_local},
    )
    assert ok == {"url_app": "http://127.0.0.1:8765"}

    with pytest.raises(ErrorValidacion, match="Solo se permite localhost"):
        aplicar_esquema(
            esquema,
            {"url_app": "https://ejemplo.com"},
            validadores={"url_app": validar_url_local},
        )

    with pytest.raises(ErrorValidacion, match="obligatorio"):
        aplicar_esquema(esquema, {})

    with pytest.raises(ErrorValidacion, match="objeto JSON"):
        aplicar_esquema(esquema, "invalido")
