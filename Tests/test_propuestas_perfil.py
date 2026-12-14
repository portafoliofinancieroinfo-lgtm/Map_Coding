"""Tests de las propuestas pendientes del perfil PISA (Modulos/Auditoria/propuestas_perfil.py)."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest

from Backend import base_datos
from Modulos.Auditoria import perfil_pisa, propuestas_perfil


@pytest.fixture(autouse=True)
def bd_temporal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db = base_datos.inicializar_bd(tmp_path / "datos" / "test.db")
    monkeypatch.setattr("Backend.rutas.DB_PATH", db)


@pytest.fixture()
def proyecto(tmp_path: Path) -> Path:
    carpeta = tmp_path / "proyecto"
    carpeta.mkdir()
    (carpeta / "AGENTS.md").write_text("# Reglas\n", encoding="utf-8")
    return carpeta


def _propuesta(proyecto: Path) -> dict:
    perfil = perfil_pisa.generar_borrador(proyecto)
    perfil["estado"] = "propuesto"
    perfil["variables"]["limite_inline_max"].update(
        valor=40,
        justificacion="Panel interno con maquetacion en linea.",
        explicacion_simple="Hace: sube de 8 a 40. Deberia: no marcar error con la UI actual.",
    )
    return perfil


def test_proponer_guarda_pendiente_sin_cambiar_el_examen(proyecto: Path) -> None:
    item = propuestas_perfil.proponer(proyecto, _propuesta(proyecto))
    assert item["cambios"][0]["clave"] == "variables.limite_inline_max"
    assert len(propuestas_perfil.listar(proyecto)) == 1
    assert perfil_pisa.cargar_perfil(proyecto) is None


def test_proponer_rechaza_invalida_o_sin_estado_propuesto(proyecto: Path) -> None:
    sin_explicacion = _propuesta(proyecto)
    sin_explicacion["variables"]["limite_inline_max"]["explicacion_simple"] = ""
    with pytest.raises(ValueError):
        propuestas_perfil.proponer(proyecto, sin_explicacion)

    borrador = perfil_pisa.generar_borrador(proyecto)
    with pytest.raises(ValueError):
        propuestas_perfil.proponer(proyecto, borrador)


def test_aplicar_aprobada_escribe_el_perfil_y_borra_la_propuesta(proyecto: Path) -> None:
    item = propuestas_perfil.proponer(proyecto, _propuesta(proyecto))
    res = propuestas_perfil.aplicar(item["id"], "aprobada", item["huella"])
    assert res["archivo"].endswith("perfil_pisa.json")
    assert perfil_pisa.cargar_perfil(proyecto)["estado"] == "aprobado"
    assert propuestas_perfil.listar(proyecto) == []


def test_aplicar_rechazada_solo_borra(proyecto: Path) -> None:
    item = propuestas_perfil.proponer(proyecto, _propuesta(proyecto))
    res = propuestas_perfil.aplicar(item["id"], "rechazada", item["huella"])
    assert res["archivo"] is None
    assert perfil_pisa.cargar_perfil(proyecto) is None
    assert propuestas_perfil.listar(proyecto) == []


def test_aplicar_con_huella_distinta_o_decision_invalida_no_toca_nada(proyecto: Path) -> None:
    item = propuestas_perfil.proponer(proyecto, _propuesta(proyecto))
    with pytest.raises(ValueError):
        propuestas_perfil.aplicar(item["id"], "aprobada", "huella-falsa")
    with pytest.raises(ValueError):
        propuestas_perfil.aplicar(item["id"], "quizas", item["huella"])
    with pytest.raises(LookupError):
        propuestas_perfil.aplicar(9999, "aprobada", item["huella"])
    assert len(propuestas_perfil.listar(proyecto)) == 1
    assert perfil_pisa.cargar_perfil(proyecto) is None


def test_la_propuesta_no_se_modifica_al_listar(proyecto: Path) -> None:
    original = _propuesta(proyecto)
    propuestas_perfil.proponer(proyecto, copy.deepcopy(original))
    guardado = propuestas_perfil.listar(proyecto)[0]["perfil"]
    assert guardado["variables"]["limite_inline_max"]["valor"] == 40


def test_flujo_cli_pisa_proponer_listar_y_aplicar(proyecto: Path, capsys) -> None:
    import json
    from Api import cli, rutas_auditoria

    assert cli.main(["auditoria", "pisa", "borrador", "--ruta-app", str(proyecto), "--json"]) == 0
    borrador = json.loads(capsys.readouterr().out)
    assert borrador["ok"] is True

    perfil_json = json.dumps(_propuesta(proyecto))
    assert (
        cli.main(
            [
                "auditoria",
                "pisa",
                "proponer",
                "--ruta-app",
                str(proyecto),
                "--perfil-json",
                perfil_json,
                "--json",
            ]
        )
        == 0
    )
    res = json.loads(capsys.readouterr().out)
    assert res["ok"] is True
    assert rutas_auditoria.listar_propuestas_pisa_endpoint(str(proyecto))["propuestas"][0]["id"] == res["id"]

    assert (
        cli.main(
            [
                "auditoria",
                "pisa",
                "aplicar",
                "--id",
                str(res["id"]),
                "--decision",
                "aprobada",
                "--huella",
                "x",
                "--json",
            ]
        )
        == 1
    )
    capsys.readouterr()

    assert (
        cli.main(
            [
                "auditoria",
                "pisa",
                "aplicar",
                "--id",
                str(res["id"]),
                "--decision",
                "aprobada",
                "--huella",
                res["huella"],
                "--json",
            ]
        )
        == 0
    )
    buena = json.loads(capsys.readouterr().out)
    assert buena["ok"] is True
    assert perfil_pisa.cargar_perfil(proyecto)["estado"] == "aprobado"
    assert rutas_auditoria.listar_propuestas_pisa_endpoint(str(proyecto))["propuestas"] == []
