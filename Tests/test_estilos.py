"""Pruebas para Modulos/Estilos/gestor.py, Api/cli.py (init/estilos) y proxy_vivo._SCRIPT_INSPECTOR_JS."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from Api import cli, rutas_estilos
from Api.enrutador import ErrorHttp
from Backend import base_datos, rutas
from Modulos.Estilos import gestor
from Modulos.Referentes import proxy_vivo


def _propuesta_aa_valida(**sobreescribir: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "nombre": "Aurora Claro",
        "descripcion": "Tema corporativo con alto contraste",
        "modo": "claro",
        "colores": {
            "fondo": "#FFFFFF",
            "superficie": "#F8FAFC",
            "texto": "#0F172A",
            "texto_secundario": "#475569",
            "primario": "#1D4ED8",
            "acento": "#0F766E",
            "borde": "#CBD5E1",
        },
        "tipografia": {
            "titulos": "Plus Jakarta Sans, sans-serif",
            "cuerpo": "Inter, sans-serif",
            "mono": "JetBrains Mono, monospace",
        },
        "radios": {
            "tarjeta_px": 14,
            "boton_px": 8,
        },
        "variables_extra": {
            "--map-shadow-sm": "0 1px 2px rgba(0, 0, 0, 0.08)",
        },
    }
    base.update(sobreescribir)
    return base


def test_validar_propuesta_estilo_aa_bajo_contraste_y_autocorreccion() -> None:
    res_ok = gestor.validar_propuesta_estilo(_propuesta_aa_valida())
    assert res_ok["ok"] is True
    assert res_ok["wcag_ok"] is True
    assert res_ok["auto_corregida"] is False
    assert res_ok["advertencias"] == []

    # Bajo contraste en texto y texto_secundario sobre fondo claro
    prop_baja = _propuesta_aa_valida()
    prop_baja["colores"]["texto"] = "#CBD5E1"
    prop_baja["colores"]["texto_secundario"] = "#E2E8F0"

    res_fail = gestor.validar_propuesta_estilo(prop_baja, auto_corregir=False)
    assert res_fail["wcag_ok"] is False
    assert res_fail["auto_corregida"] is False
    assert len(res_fail["advertencias"]) >= 2

    res_fix = gestor.validar_propuesta_estilo(prop_baja, auto_corregir=True)
    assert res_fix["auto_corregida"] is True
    assert res_fix["wcag_ok"] is True
    assert res_fix["advertencias"] == []
    assert res_fix["propuesta"]["colores"]["texto"] == "#0D043A"
    assert res_fix["propuesta"]["colores"]["texto_secundario"] == "#334155"

    # Bajo contraste en fondo oscuro corrige a colores claros
    prop_oscura = _propuesta_aa_valida(
        modo="oscuro",
        colores={
            "fondo": "#0F172A",
            "superficie": "#1E293B",
            "texto": "#1E293B",
            "texto_secundario": "#334155",
            "primario": "#38BDF8",
            "acento": "#2DD4BF",
            "borde": "#334155",
        },
    )
    res_dark_fix = gestor.validar_propuesta_estilo(prop_oscura, auto_corregir=True)
    assert res_dark_fix["auto_corregida"] is True
    assert res_dark_fix["wcag_ok"] is True
    assert res_dark_fix["propuesta"]["colores"]["texto"] == "#FFFFFF"
    assert res_dark_fix["propuesta"]["colores"]["texto_secundario"] == "#CBD5E1"


@pytest.mark.parametrize(
    ("mutador", "mensaje"),
    [
        (lambda p: p.update({"nombre": "  "}), "nombre"),
        (lambda p: p.update({"modo": "sepia"}), "Modo invalido"),
        (lambda p: p["colores"].pop("acento"), "Falta el color obligatorio"),
        (lambda p: p["colores"].update({"fondo": "no-hex"}), "hexadecimal"),
        (lambda p: p["colores"].update({"fondo": 123}), "cadena hexadecimal"),
        (lambda p: p["radios"].update({"tarjeta_px": -1}), "entre 0 y 64"),
        (lambda p: p["radios"].update({"boton_px": 65}), "entre 0 y 64"),
        (lambda p: p["radios"].update({"boton_px": "abc"}), "entero"),
        (lambda p: p.update({"variables_extra": {"sin-guion": "1px"}}), "variables_extra"),
        (lambda p: p.update({"variables_extra": {"--bad": "1px; color: red"}}), "Caracteres no permitidos"),
        (lambda p: p.update({"variables_extra": ["no-dict"]}), "objeto JSON"),
    ],
)
def test_validar_propuesta_estilo_errores_validacion(mutador: Any, mensaje: str) -> None:
    prop = _propuesta_aa_valida()
    mutador(prop)
    with pytest.raises(ValueError, match=mensaje):
        gestor.validar_propuesta_estilo(prop)


def test_generar_css_y_tailwind_propuesta() -> None:
    prop = _propuesta_aa_valida()
    css = gestor.generar_css_propuesta(prop)
    assert css.startswith(":root {")
    assert "  --map-bg: #FFFFFF;" in css
    assert "  --map-primary: #1D4ED8;" in css
    assert "  --map-on-primary: #FFFFFF;" in css
    assert "  --map-radius-card: 14px;" in css
    assert "  --map-shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.08);" in css

    tw = gestor.generar_tailwind_propuesta(prop)
    assert tw.startswith("module.exports = ")
    assert tw.endswith(";\n")
    cuerpo_json = tw.removeprefix("module.exports = ").removesuffix(";\n")
    datos_tw = json.loads(cuerpo_json)
    assert datos_tw["theme"]["extend"]["colors"]["map-primary"] == "#1D4ED8"
    assert datos_tw["theme"]["extend"]["borderRadius"]["map-card"] == "14px"
    assert datos_tw["theme"]["extend"]["fontFamily"]["heading"][0] == "Plus Jakarta Sans"


def test_flujo_completo_guardar_listar_exportar_y_aplicar(tmp_path: Path) -> None:
    prop = _propuesta_aa_valida()
    guardado = gestor.guardar_propuesta(tmp_path, prop)
    assert guardado["ok"] is True
    assert guardado["slug"] == "aurora-claro"
    assert Path(guardado["archivos"]["json"]).is_file()
    assert Path(guardado["archivos"]["css"]).is_file()

    listado_antes = gestor.listar_propuestas(tmp_path)
    assert listado_antes["total"] == 1
    assert listado_antes["activo"] is None
    assert listado_antes["propuestas"][0]["activa"] is False

    exp_css = gestor.exportar_propuesta(tmp_path, "aurora-claro", formato="css")
    assert exp_css["formato"] == "css"
    assert "--map-bg: #FFFFFF;" in exp_css["codigo"]

    exp_tw = gestor.exportar_propuesta(tmp_path, "aurora-claro", formato="tailwind")
    assert exp_tw["formato"] == "tailwind"
    assert "module.exports =" in exp_tw["codigo"]

    with pytest.raises(ValueError, match="Formato no soportado"):
        gestor.exportar_propuesta(tmp_path, "aurora-claro", formato="scss")

    # Rechazar path traversal al aplicar
    with pytest.raises(ValueError, match="Path traversal"):
        gestor.aplicar_propuesta(tmp_path, "aurora-claro", formato="css", archivo_salida="../escape.css")

    aplicado = gestor.aplicar_propuesta(
        tmp_path,
        "aurora-claro",
        formato="css",
        archivo_salida="src/styles/tokens.css",
    )
    assert aplicado["ok"] is True
    assert aplicado["wcag_ok"] is True
    destino = tmp_path / "src" / "styles" / "tokens.css"
    assert destino.is_file()
    assert "--map-primary: #1D4ED8;" in destino.read_text(encoding="utf-8")
    assert "Aurora Claro" in Path(aplicado["decision_archivo"]).read_text(encoding="utf-8")

    listado_despues = gestor.listar_propuestas(tmp_path)
    assert listado_despues["activo"] == "aurora-claro"
    assert listado_despues["propuestas"][0]["activa"] is True


def test_cli_init_y_estilos_sin_inicializar_bd(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    llamadas_bd: list[Any] = []

    def _no_llamar_bd(*args: Any, **kwargs: Any) -> None:
        llamadas_bd.append((args, kwargs))
        raise AssertionError("base_datos.inicializar_bd no debe llamarse para init o estilos")

    monkeypatch.setattr(base_datos, "inicializar_bd", _no_llamar_bd)

    # 1. init
    rc_init = cli.main(
        ["--json", "init", "--ruta", str(tmp_path), "--nombre", "App CLI", "--url", "http://127.0.0.1:8080"]
    )
    assert rc_init == 0
    out_init = json.loads(capsys.readouterr().out)
    assert out_init["ok"] is True
    assert (tmp_path / ".map" / "config.json").is_file()

    # Archivo de propuesta para pruebas CLI
    archivo_prop = tmp_path / "propuesta.json"
    archivo_prop.write_text(json.dumps(_propuesta_aa_valida()), encoding="utf-8")

    # 2. estilos validar
    rc_val = cli.main(["--json", "estilos", "validar", "--archivo", str(archivo_prop)])
    assert rc_val == 0
    out_val = json.loads(capsys.readouterr().out)
    assert out_val["ok"] is True
    assert out_val["wcag_ok"] is True

    # 3. estilos guardar
    rc_gua = cli.main(["--json", "estilos", "guardar", "--archivo", str(archivo_prop), "--ruta", str(tmp_path)])
    assert rc_gua == 0
    out_gua = json.loads(capsys.readouterr().out)
    assert out_gua["slug"] == "aurora-claro"

    # 4. estilos listar
    rc_lis = cli.main(["--json", "estilos", "listar", "--ruta", str(tmp_path)])
    assert rc_lis == 0
    out_lis = json.loads(capsys.readouterr().out)
    assert out_lis["total"] == 1

    # 5. estilos exportar
    rc_exp = cli.main(
        ["--json", "estilos", "exportar", "--slug", "aurora-claro", "--ruta", str(tmp_path), "--formato", "tailwind"]
    )
    assert rc_exp == 0
    out_exp = json.loads(capsys.readouterr().out)
    assert out_exp["formato"] == "tailwind"
    assert "module.exports =" in out_exp["codigo"]

    # 6. estilos aplicar
    rc_apl = cli.main(
        [
            "--json",
            "estilos",
            "aplicar",
            "--slug",
            "aurora-claro",
            "--ruta",
            str(tmp_path),
            "--formato",
            "css",
            "--salida",
            "dist/tema.css",
        ]
    )
    assert rc_apl == 0
    out_apl = json.loads(capsys.readouterr().out)
    assert out_apl["ok"] is True
    assert (tmp_path / "dist" / "tema.css").is_file()

    assert llamadas_bd == []


def test_proxy_vivo_script_inspector_contiene_eventos_tema() -> None:
    script = proxy_vivo._SCRIPT_INSPECTOR_JS
    assert "mapstudio:tema" in script
    assert "__mapstudio_tema_vivo" in script
    assert "mapstudio:tema_aplicado" in script
    assert proxy_vivo.obtener_script_inspector() == script


def test_rutas_estilos_endpoints(tmp_path: Path) -> None:
    # 1. validar_propuesta_estilo_endpoint: exito y ErrorHttp 400
    res_val = rutas_estilos.validar_propuesta_estilo_endpoint(
        {"propuesta": _propuesta_aa_valida(), "auto_corregir": False}
    )
    assert res_val["ok"] is True
    assert res_val["wcag_ok"] is True

    with pytest.raises(ErrorHttp) as exc_val:
        rutas_estilos.validar_propuesta_estilo_endpoint({})
    assert exc_val.value.estado == 400

    # 2. guardar_propuesta_estilo_endpoint: exito y ErrorHttp 400
    res_gua = rutas_estilos.guardar_propuesta_estilo_endpoint(
        {"propuesta": _propuesta_aa_valida(), "ruta": str(tmp_path)}
    )
    assert res_gua["ok"] is True
    assert res_gua["slug"] == "aurora-claro"

    with pytest.raises(ErrorHttp) as exc_gua:
        rutas_estilos.guardar_propuesta_estilo_endpoint({"ruta": str(tmp_path)})
    assert exc_gua.value.estado == 400

    # 3. listar_propuestas_estilos_endpoint: devuelve propuestas con campo "css"
    res_lis = rutas_estilos.listar_propuestas_estilos_endpoint(ruta=str(tmp_path))
    assert res_lis["total"] == 1
    assert len(res_lis["propuestas"]) == 1
    assert "css" in res_lis["propuestas"][0]
    assert "--map-bg: #FFFFFF;" in res_lis["propuestas"][0]["css"]

    # 4. aplicar_propuesta_estilo_endpoint: exito, ErrorHttp 400 sin slug y ErrorHttp 404 si no existe
    res_apl = rutas_estilos.aplicar_propuesta_estilo_endpoint(
        {
            "slug": "aurora-claro",
            "ruta": str(tmp_path),
            "formato": "css",
            "archivo_salida": "tokens.css",
        }
    )
    assert res_apl["ok"] is True
    assert (tmp_path / "tokens.css").is_file()

    with pytest.raises(ErrorHttp) as exc_sin_slug:
        rutas_estilos.aplicar_propuesta_estilo_endpoint({"ruta": str(tmp_path)})
    assert exc_sin_slug.value.estado == 400

    with pytest.raises(ErrorHttp) as exc_no_existe:
        rutas_estilos.aplicar_propuesta_estilo_endpoint(
            {"slug": "no-existe", "ruta": str(tmp_path)}
        )
    assert exc_no_existe.value.estado == 404


def test_cli_resolver_ruta_detecta_map_y_fallback_raiz(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    proyecto = tmp_path / "mi_proyecto"
    sub = proyecto / "src" / "componentes"
    sub.mkdir(parents=True)
    (proyecto / ".map").mkdir()

    monkeypatch.chdir(sub)
    assert cli._resolver_ruta("") == str(proyecto.resolve())

    sin_map = tmp_path / "sin_map"
    sin_map.mkdir()
    monkeypatch.chdir(sin_map)
    assert cli._resolver_ruta("") == str(rutas.RAIZ.resolve())


def test_cli_mapa_indice_sin_inicializar_bd(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    llamadas_bd: list[Any] = []

    def _no_llamar_bd(*args: Any, **kwargs: Any) -> None:
        llamadas_bd.append((args, kwargs))
        raise AssertionError("base_datos.inicializar_bd no debe llamarse para mapa indice")

    monkeypatch.setattr(base_datos, "inicializar_bd", _no_llamar_bd)
    (tmp_path / "app.py").write_text("def hola():\n    return 1\n", encoding="utf-8")

    rc = cli.main(["mapa", "indice", "--raiz", str(tmp_path), "--json"])
    assert rc == 0
    datos = json.loads(capsys.readouterr().out)
    assert datos["ok"] is True
    assert llamadas_bd == []
