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


def _con_perfil(proyecto: Path, estado: str, cambios) -> dict:
    perfil = perfil_pisa.generar_borrador(proyecto)
    perfil["estado"] = estado
    cambios(perfil)
    (proyecto / perfil_pisa.NOMBRE_ARCHIVO).write_text(
        __import__("json").dumps(perfil), encoding="utf-8"
    )
    return perfil


def _pregunta(proyecto: Path, qid: str, **kw) -> dict | None:
    from Modulos.Auditoria import examen_pisa

    res = examen_pisa.ejecutar_examen_pisa(proyecto, **kw)
    return next((q for q in res["preguntas"] if q["id"] == qid), None)


def _muchos_inline(proyecto: Path, n: int = 20) -> None:
    lineas = "".join(f"  <i style={{{{ top: {i} }}}} />\n" for i in range(n))
    (proyecto / "App.tsx").write_text(f"export const A = () => (\n<div>\n{lineas}</div>\n);\n", encoding="utf-8")


def test_sin_perfil_el_examen_usa_los_valores_por_defecto(proyecto: Path) -> None:
    _muchos_inline(proyecto)
    q = _pregunta(proyecto, "front_sin_inline_excesivo")
    assert q["aprobado"] is False
    from Modulos.Auditoria import examen_pisa

    assert examen_pisa.ejecutar_examen_pisa(proyecto)["perfil_aplicado"] is False


def test_perfil_aprobado_sube_el_umbral_de_inline(proyecto: Path) -> None:
    _muchos_inline(proyecto)

    def subir(p):
        p["variables"]["limite_inline_max"]["valor"] = 500

    _con_perfil(proyecto, "aprobado", subir)
    q = _pregunta(proyecto, "front_sin_inline_excesivo")
    assert q["aprobado"] is True
    assert "500" in q["pregunta"]


def test_perfil_no_aprobado_no_cambia_el_examen(proyecto: Path) -> None:
    _muchos_inline(proyecto)

    def subir(p):
        p["variables"]["limite_inline_max"]["valor"] = 500

    _con_perfil(proyecto, "propuesto", subir)
    assert _pregunta(proyecto, "front_sin_inline_excesivo")["aprobado"] is False


def test_perfil_puede_quitar_una_pregunta_y_cambiar_pesos(proyecto: Path) -> None:
    def ajustar(p):
        p["preguntas"]["front_responsive"]["aplica"] = False
        p["preguntas"]["back_tests"]["peso"] = 9

    _con_perfil(proyecto, "aprobado", ajustar)
    assert _pregunta(proyecto, "front_responsive") is None
    assert _pregunta(proyecto, "back_tests")["peso"] == 9


def test_el_perfil_no_puede_relajar_el_suelo_de_seguridad(proyecto: Path) -> None:
    def relajar(p):
        p["preguntas"]["seg_back_sql_parametrizado"]["aplica"] = False
        p["preguntas"]["seg_back_sql_parametrizado"]["peso"] = 1

    _con_perfil(proyecto, "aprobado", relajar)
    q = _pregunta(proyecto, "seg_back_sql_parametrizado")
    assert q is not None and q["peso"] > 1


def test_perfil_danado_se_ignora(proyecto: Path) -> None:
    (proyecto / perfil_pisa.NOMBRE_ARCHIVO).write_text("{no es json", encoding="utf-8")
    assert _pregunta(proyecto, "front_responsive") is not None


def test_deriva_avisa_cuando_las_fuentes_cambian_despues_de_aprobar(proyecto: Path) -> None:
    from Modulos.Auditoria.deriva_egm import detectar_deriva_egm

    _con_perfil(proyecto, "aprobado", lambda p: None)
    antes = [h for h in detectar_deriva_egm(proyecto)["hallazgos"] if h["tipo"] == "perfil_pisa_desactualizado"]
    assert antes == []

    (proyecto / "AGENTS.md").write_text("# Reglas nuevas\n", encoding="utf-8")
    despues = [h for h in detectar_deriva_egm(proyecto)["hallazgos"] if h["tipo"] == "perfil_pisa_desactualizado"]
    assert [h["archivo"] for h in despues] == ["AGENTS.md"]
    assert despues[0]["severidad"] == "Major"


def test_deriva_ignora_perfiles_no_aprobados(proyecto: Path) -> None:
    from Modulos.Auditoria.deriva_egm import detectar_deriva_egm

    _con_perfil(proyecto, "propuesto", lambda p: None)
    (proyecto / "AGENTS.md").write_text("# Reglas nuevas\n", encoding="utf-8")
    tipos = {h["tipo"] for h in detectar_deriva_egm(proyecto)["hallazgos"]}
    assert "perfil_pisa_desactualizado" not in tipos


def test_borrador_trae_criterio_de_cada_variable(proyecto: Path) -> None:
    variables = perfil_pisa.generar_borrador(proyecto)["variables"]
    for nombre, entrada in variables.items():
        assert entrada["criterio"]["tipo"] and entrada["criterio"]["razon"], nombre


def test_inline_solo_cuenta_estilos_estaticos(tmp_path: Path) -> None:
    from Modulos.Auditoria import examen_pisa

    (tmp_path / "Ui" / "Src").mkdir(parents=True)
    (tmp_path / "Ui" / "Src" / "A.tsx").write_text(
        'const a = <div style={{ margin: 4 }} />;\n'
        'const b = <div style={{ width: ancho }} />;\n'
        'const c = <div style={{ background: item.muestra }} />;\n'
        'const d = <div style={{\n  margin: 4,\n  gap: 8,\n}} />;\n'
        'const e = <div style={{\n  margin: 4,\n  color: tono,\n}} />;\n',
        encoding="utf-8",
    )
    archivo = tmp_path / "Ui" / "Src" / "A.tsx"
    lineas = examen_pisa._estilos_inline_estaticos([(archivo, "Ui/Src/A.tsx")], {".tsx"})
    assert lineas == ["Ui/Src/A.tsx:1", "Ui/Src/A.tsx:4"]


def _pregunta_back(ruta: Path, qid: str, perfil: dict | None = None) -> dict:
    from Modulos.Auditoria.examen_pisa import ejecutar_examen_pisa

    res = ejecutar_examen_pisa(ruta, alcance=["back"], perfil=perfil if perfil is not None else {})
    return next(q for q in res["preguntas"] if q["id"] == qid)


def test_http_server_falla_en_publico_y_pasa_en_interno(tmp_path: Path) -> None:
    (tmp_path / "servidor.py").write_text(
        "from http.server import HTTPServer\nHTTPServer(('', 80), None)\n", encoding="utf-8"
    )
    assert _pregunta_back(tmp_path, "back_http_server_produccion")["aprobado"] is False
    interno = {"estado": "aprobado", "contexto": {"valor": "interno"}}
    assert _pregunta_back(tmp_path, "back_http_server_produccion", interno)["aprobado"] is True


def test_myisam_falla_y_innodb_pasa(tmp_path: Path) -> None:
    (tmp_path / "esquema.sql").write_text("CREATE TABLE a (id INT) ENGINE=MyISAM;\n", encoding="utf-8")
    assert _pregunta_back(tmp_path, "back_mysql_innodb")["aprobado"] is False
    (tmp_path / "esquema.sql").write_text("CREATE TABLE a (id INT) ENGINE=InnoDB;\n", encoding="utf-8")
    assert _pregunta_back(tmp_path, "back_mysql_innodb")["aprobado"] is True


def test_borrador_detecta_pila_y_contexto(tmp_path: Path) -> None:
    (tmp_path / "Ui").mkdir()
    (tmp_path / "Ui" / "package.json").write_text(
        '{"dependencies": {"react": "19", "vite": "7"}, "devDependencies": {"typescript": "5"}}', encoding="utf-8"
    )
    (tmp_path / "app.py").write_text("import sqlite3\nfrom http.server import HTTPServer\n", encoding="utf-8")
    borrador = perfil_pisa.generar_borrador(tmp_path)
    assert borrador["contexto"]["valor"] == "publico"
    pila = borrador["pila"]
    assert {"react", "vite"} <= set(pila["frameworks"])
    assert "http.server" in pila["servidores"] and "sqlite" in pila["bases_de_datos"]
    assert {"python", "typescript"} <= set(pila["lenguajes"])


def test_cambiar_contexto_exige_justificacion(tmp_path: Path) -> None:
    base = perfil_pisa.generar_borrador(tmp_path)
    perfil = copy.deepcopy(base)
    perfil["estado"] = "propuesto"
    perfil["contexto"]["valor"] = "interno"
    assert any("contexto" in e for e in perfil_pisa.validar_perfil(perfil, base))
    perfil["contexto"].update(
        justificacion="Servidor local en 127.0.0.1 documentado en el ADR-0002.",
        explicacion_simple="Hace: marca el proyecto como herramienta local. Deberia: dejar de exigir un servidor de produccion.",
    )
    assert perfil_pisa.validar_perfil(perfil, base) == []
    assert {"clave": "contexto", "antes": "publico", "despues": "interno"} in perfil_pisa.comparar_perfiles(base, perfil)
    perfil["contexto"]["valor"] = "intergalactico"
    assert perfil_pisa.validar_perfil(perfil, base)


def _pregunta_front(ruta: Path, qid: str, perfil: dict) -> dict:
    from Modulos.Auditoria.examen_pisa import ejecutar_examen_pisa

    res = ejecutar_examen_pisa(ruta, alcance=["front"], perfil=perfil)
    return next(q for q in res["preguntas"] if q["id"] == qid)


def test_fastify_sin_logger_falla_y_con_logger_pasa(tmp_path: Path) -> None:
    (tmp_path / "server.js").write_text("const f = require('fastify')();\n", encoding="utf-8")
    assert _pregunta_back(tmp_path, "back_fastify_logger")["aprobado"] is False
    (tmp_path / "server.js").write_text("const f = require('fastify')({ logger: true });\n", encoding="utf-8")
    assert _pregunta_back(tmp_path, "back_fastify_logger")["aprobado"] is True
    (tmp_path / "server.js").write_text("const f = require('fastify')({ logger: false });\n", encoding="utf-8")
    assert _pregunta_back(tmp_path, "back_fastify_logger")["aprobado"] is False


def test_libs_de_dominio_estaticas_fallan_en_publico_y_pasan_en_interno(tmp_path: Path) -> None:
    (tmp_path / "Ui" / "Src").mkdir(parents=True)
    (tmp_path / "Ui" / "Src" / "Grafico.tsx").write_text("import Chart from 'chart.js/auto';\n", encoding="utf-8")
    assert _pregunta_front(tmp_path, "front_libs_dominio_lazy", {})["aprobado"] is False
    interno = {"estado": "aprobado", "contexto": {"valor": "interno"}}
    assert _pregunta_front(tmp_path, "front_libs_dominio_lazy", interno)["aprobado"] is True
    (tmp_path / "Ui" / "Src" / "Grafico.tsx").write_text("const C = lazy(() => import('chart.js/auto'));\n", encoding="utf-8")
    assert _pregunta_front(tmp_path, "front_libs_dominio_lazy", {})["aprobado"] is True


def test_assets_pesados_no_son_error_en_proyecto_interno(tmp_path: Path) -> None:
    (tmp_path / "public").mkdir()
    (tmp_path / "Ui" / "Src").mkdir(parents=True)
    (tmp_path / "Ui" / "Src" / "App.tsx").write_text("export const A = () => null;\n", encoding="utf-8")
    (tmp_path / "public" / "foto.png").write_bytes(b"0" * (600 * 1024))
    pid = "front_optimizacion_assets_y_imports"
    assert _pregunta_front(tmp_path, pid, {})["aprobado"] is False
    assert _pregunta_front(tmp_path, pid, {"estado": "aprobado", "contexto": {"valor": "interno"}})["aprobado"] is True
