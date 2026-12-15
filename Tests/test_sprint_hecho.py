"""Pruebas de la puerta de "hecho" de un sprint (`mapcoding sprint hecho`, `Api/sprint.py`)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from Api import cli, sprint
from Modulos.Mundo import conservacion


_PANTALLA_COMPLETA = '<a href="/inicio">Inicio</a>\n<a href="/ayuda">Ayuda</a>\n'
_PANTALLA_SIN_AYUDA = '<a href="/inicio">Inicio</a>\n'


def _proyecto(tmp_path: Path) -> Path:
    raiz = tmp_path / "demo_sprint"
    raiz.mkdir()
    (raiz / "app.py").write_text("def saludar():\n    return 'hola'\n", encoding="utf-8")
    (raiz / "pantalla.html").write_text(_PANTALLA_COMPLETA, encoding="utf-8")
    (raiz / "README.md").write_text("# Demo\nApp de prueba.\n", encoding="utf-8")
    return raiz


def _aprobado(nombre: str):
    return lambda *_a, **_kw: sprint._resultado(nombre, "aprobado")


@pytest.fixture
def chequeos_base_aprobados(monkeypatch):
    """Deja en verde los tres chequeos siempre activos para probar el resto aislado."""
    monkeypatch.setattr(sprint, "_chequear_auto_auditoria", _aprobado("auto_auditoria"))
    monkeypatch.setattr(sprint, "_chequear_pisa", _aprobado("pisa"))
    monkeypatch.setattr(sprint, "_chequear_coherencia", _aprobado("coherencia"))


def test_todo_aprobado_y_opcionales_omitidos(tmp_path: Path, chequeos_base_aprobados) -> None:
    resultado = sprint.evaluar_hecho(ruta_app=str(_proyecto(tmp_path)))
    assert resultado["ok"] is True
    assert resultado["veredicto"] == "aprobado"
    estados = {c["chequeo"]: c["estado"] for c in resultado["chequeos"]}
    assert estados == {
        "auto_auditoria": "aprobado",
        "pisa": "aprobado",
        "coherencia": "aprobado",
        "ui": "omitido",
        "conservacion": "omitido",
        "experimento": "omitido",
    }
    assert resultado["resumen"] == {"aprobados": 3, "rechazados": 0, "errores": 0, "omitidos": 3}
    assert resultado["motivos_rechazo"] == []
    assert {a: d["estado"] for a, d in resultado["areas"].items()} == {
        "back": "aprobado",
        "front": "omitido",
        "documentacion": "aprobado",
    }


def test_conservacion_rechaza_con_motivo_concreto(tmp_path: Path, chequeos_base_aprobados) -> None:
    raiz = _proyecto(tmp_path)
    conservacion.guardar_instantanea(proyecto_ruta=str(raiz), archivos=["pantalla.html"], etapa="antes", grupo="g1")
    (raiz / "pantalla.html").write_text(_PANTALLA_SIN_AYUDA, encoding="utf-8")

    resultado = sprint.evaluar_hecho(ruta_app=str(raiz), grupos_conservacion=["g1"])
    assert resultado["ok"] is False
    assert resultado["veredicto"] == "rechazado"
    motivos = " ".join(resultado["motivos_rechazo"])
    assert "/ayuda" in motivos and "pantalla.html" in motivos
    assert resultado["areas"]["front"]["estado"] == "rechazado"
    assert resultado["areas"]["back"]["estado"] == "aprobado"

    # Declarar el simbolo como retirado a proposito vuelve a aprobar.
    aprobado = sprint.evaluar_hecho(ruta_app=str(raiz), grupos_conservacion=["g1"], retirados=["/ayuda"])
    assert aprobado["ok"] is True


def test_chequeo_que_falla_al_ejecutar_cuenta_como_error(tmp_path: Path, chequeos_base_aprobados) -> None:
    resultado = sprint.evaluar_hecho(ruta_app=str(_proyecto(tmp_path)), grupos_conservacion=["no-existe"])
    conserv = next(c for c in resultado["chequeos"] if c["chequeo"] == "conservacion")
    assert conserv["estado"] == "error"
    assert resultado["ok"] is False
    assert resultado["resumen"]["errores"] == 1


def test_omitir_y_validaciones(tmp_path: Path, chequeos_base_aprobados) -> None:
    raiz = str(_proyecto(tmp_path))
    resultado = sprint.evaluar_hecho(ruta_app=raiz, omitir=["pisa"])
    pisa = next(c for c in resultado["chequeos"] if c["chequeo"] == "pisa")
    assert pisa["estado"] == "omitido"
    assert resultado["ok"] is True

    todo = sprint.evaluar_hecho(ruta_app=raiz, omitir=["auto_auditoria", "pisa", "coherencia"])
    assert todo["ok"] is False
    assert "todo quedo omitido" in todo["motivos_rechazo"][0]

    with pytest.raises(ValueError):
        sprint.evaluar_hecho(ruta_app=raiz, omitir=["inventado"])
    with pytest.raises(ValueError):
        sprint.evaluar_hecho(ruta_app=raiz, pisa_minimo=101)
    with pytest.raises(ValueError):
        sprint.evaluar_hecho(ruta_app=str(tmp_path / "no_existe"))


def test_pisa_real_rechaza_suelo_de_seguridad_y_minimo(tmp_path: Path, monkeypatch) -> None:
    """Examen PISA real: sin .gitignore falla el suelo de seguridad y el puntaje queda bajo el minimo."""
    monkeypatch.setattr(sprint, "_chequear_auto_auditoria", _aprobado("auto_auditoria"))
    monkeypatch.setattr(sprint, "_chequear_coherencia", _aprobado("coherencia"))
    resultado = sprint.evaluar_hecho(ruta_app=str(_proyecto(tmp_path)), pisa_minimo=80)
    pisa = next(c for c in resultado["chequeos"] if c["chequeo"] == "pisa")
    assert pisa["estado"] == "rechazado"
    assert any(m.startswith("Seguridad reprobada") for m in pisa["motivos"])
    assert any("por debajo del minimo 80" in m for m in pisa["motivos"])
    assert pisa["datos"]["minimo"] == 80


def test_cli_sprint_hecho_json_y_codigo_de_salida(tmp_path: Path, capsys, chequeos_base_aprobados) -> None:
    raiz = _proyecto(tmp_path)
    assert cli.main(["sprint", "hecho", "--ruta-app", str(raiz), "--json"]) == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["veredicto"] == "aprobado"
    assert "Veredicto: APROBADO" in salida["texto_para_ia"]

    conservacion.guardar_instantanea(proyecto_ruta=str(raiz), archivos=["pantalla.html"], etapa="antes", grupo="g3")
    (raiz / "pantalla.html").write_text(_PANTALLA_SIN_AYUDA, encoding="utf-8")
    codigo = cli.main(["sprint", "hecho", "--ruta-app", str(raiz), "--grupo-conservacion", "g3"])
    assert codigo == 1
    texto = capsys.readouterr().out
    assert "Veredicto: RECHAZADO" in texto
    assert "conservacion: rechazado" in texto
