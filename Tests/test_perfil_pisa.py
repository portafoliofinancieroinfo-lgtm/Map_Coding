"""Tests del perfil del Examen PISA (Modulos/Auditoria/perfil_pisa.py)."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest

from Modulos.Auditoria import perfil_pisa


@pytest.fixture()
def proyecto(tmp_path: Path) -> Path:
    (tmp_path / "AGENTS.md").write_text("# Reglas\n", encoding="utf-8")
    (tmp_path / "App.tsx").write_text(
        "export const A = () => (\n  <div style={{ margin: 1 }}>\n    <b style={{ top: 2 }} />\n  </div>\n);\n", encoding="utf-8"
    )
    return tmp_path


def test_borrador_trae_valores_por_defecto_lineas_base_y_fuentes(proyecto: Path) -> None:
    borrador = perfil_pisa.generar_borrador(proyecto)
    assert borrador["estado"] == "borrador"
    assert borrador["variables"]["limite_inline_max"]["valor"] == 8
    assert borrador["lineas_base"]["estilos_inline"] == 2
    assert borrador["fuentes"]["AGENTS.md"].startswith("sha256:")
    assert "seg_back_sql_parametrizado" in borrador["suelo"]
    assert all(q["aplica"] and q["peso"] > 0 for q in borrador["preguntas"].values())


def test_borrador_es_valido(proyecto: Path) -> None:
    borrador = perfil_pisa.generar_borrador(proyecto)
    assert perfil_pisa.validar_perfil(borrador, borrador) == []


def test_rechaza_version_variable_y_pregunta_desconocidas(proyecto: Path) -> None:
    base = perfil_pisa.generar_borrador(proyecto)
    perfil = copy.deepcopy(base)
    perfil["version_esquema"] = 99
    perfil["variables"]["inventada"] = {"valor": 1}
    perfil["preguntas"]["no_existe"] = {"aplica": True}
    errores = " ".join(perfil_pisa.validar_perfil(perfil, base))
    assert "version_esquema" in errores and "inventada" in errores and "no_existe" in errores


def test_suelo_de_seguridad_no_se_puede_relajar(proyecto: Path) -> None:
    base = perfil_pisa.generar_borrador(proyecto)
    perfil = copy.deepcopy(base)
    perfil["preguntas"]["seg_back_sql_parametrizado"]["aplica"] = False
    errores = perfil_pisa.validar_perfil(perfil, base)
    assert any("suelo de seguridad" in e for e in errores)


def test_cambio_propuesto_exige_justificacion_y_explicacion_simple(proyecto: Path) -> None:
    base = perfil_pisa.generar_borrador(proyecto)
    perfil = copy.deepcopy(base)
    perfil["estado"] = "propuesto"
    perfil["variables"]["limite_inline_max"]["valor"] = 40
    assert any("explicacion_simple" in e for e in perfil_pisa.validar_perfil(perfil, base))

    perfil["variables"]["limite_inline_max"].update(
        justificacion="Panel interno con maquetacion en linea.",
        explicacion_simple="Hace: sube de 8 a 40. Deberia: no marcar error con la UI actual.",
    )
    assert perfil_pisa.validar_perfil(perfil, base) == []


def test_comparar_perfiles_lista_cambios(proyecto: Path) -> None:
    base = perfil_pisa.generar_borrador(proyecto)
    nuevo = copy.deepcopy(base)
    nuevo["variables"]["limite_inline_max"]["valor"] = 40
    nuevo["preguntas"]["front_responsive"]["peso"] = 1
    claves = {c["clave"]: (c["antes"], c["despues"]) for c in perfil_pisa.comparar_perfiles(base, nuevo)}
    assert claves["variables.limite_inline_max"] == (8, 40)
    assert "preguntas.front_responsive.peso" in claves


def test_guardar_y_cargar_y_rechazar_invalido(proyecto: Path) -> None:
    assert perfil_pisa.cargar_perfil(proyecto) is None
    base = perfil_pisa.generar_borrador(proyecto)
    archivo = perfil_pisa.guardar_perfil(proyecto, base, base)
    assert archivo.name == "perfil_pisa.json"
    assert perfil_pisa.cargar_perfil(proyecto) == base

    malo = copy.deepcopy(base)
    malo["estado"] = "invento"
    with pytest.raises(ValueError):
        perfil_pisa.guardar_perfil(proyecto, malo, base)
