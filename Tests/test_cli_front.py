"""Pruebas unitarias de la CLI de Front (Api/cli_front.py)."""

from __future__ import annotations

import json
from pathlib import Path

from Api import cli_front


def test_cli_front_tokens_obtener_json_antes_y_despues(capsys) -> None:
    """--json funciona tanto antes como despues del subcomando."""
    rc_despues = cli_front.main(["tokens", "obtener", "--json"])
    assert rc_despues == 0
    salida_despues = json.loads(capsys.readouterr().out)
    assert isinstance(salida_despues.get("tokens"), dict)

    rc_antes = cli_front.main(["--json", "tokens", "obtener"])
    assert rc_antes == 0
    salida_antes = json.loads(capsys.readouterr().out)
    assert salida_antes == salida_despues


def test_cli_front_tokens_contraste_exportar_y_diseno_optimo(capsys) -> None:
    """Verifica contraste WCAG, exportacion CSS y diseno optimo en JSON."""
    assert cli_front.main(
        ["tokens", "contraste", "--color-a", "#FFFFFF", "--color-b", "#0D043A", "--json"]
    ) == 0
    contraste = json.loads(capsys.readouterr().out)
    assert contraste["ratio"] >= 4.5
    assert contraste["aa_normal"] is True

    assert cli_front.main(["tokens", "exportar", "--formato", "css", "--json"]) == 0
    exportado = json.loads(capsys.readouterr().out)
    assert exportado["formato"] == "css"
    assert ":root" in exportado["codigo"]

    assert cli_front.main(
        ["tokens", "diseno-optimo", "--contexto-app", "herramienta_dev", "--json"]
    ) == 0
    optimo = json.loads(capsys.readouterr().out)
    assert "paleta_optima" in optimo


def test_cli_front_referentes_crud_y_sembrar(capsys, tmp_path: Path) -> None:
    """Cubre sembrar, listar, crear (--sin-auto-extraer) y eliminar referentes."""
    assert cli_front.main(["referentes", "sembrar", "--json"]) == 0
    sembrado = json.loads(capsys.readouterr().out)
    assert isinstance(sembrado, dict)

    assert cli_front.main(["referentes", "listar", "--json"]) == 0
    listado = json.loads(capsys.readouterr().out)
    assert len(listado["referentes"]) >= 1

    carpeta_ref = tmp_path / "ref_local"
    carpeta_ref.mkdir()
    (carpeta_ref / "index.html").write_text("<h1>Hola</h1>", encoding="utf-8")

    assert cli_front.main(
        [
            "referentes",
            "crear",
            "--nombre",
            "RefPrueba",
            "--origen",
            str(carpeta_ref),
            "--tipo",
            "local",
            "--etiquetas",
            "dark,dev",
            "--sin-auto-extraer",
            "--json",
        ]
    ) == 0
    creado = json.loads(capsys.readouterr().out)
    ref_id = creado["referente"]["id"]
    assert creado["referente"]["nombre"] == "RefPrueba"

    assert cli_front.main(["referentes", "eliminar", str(ref_id), "--json"]) == 0
    eliminado = json.loads(capsys.readouterr().out)
    assert eliminado.get("ok") is True or eliminado.get("eliminado") is True


def test_cli_front_templates_catalogo_proponer_y_analizar(capsys, tmp_path: Path) -> None:
    """Cubre templates listar, catalogo obtener/validar, proponer y analizar."""
    assert cli_front.main(["templates", "listar", "--json"]) == 0
    tpls = json.loads(capsys.readouterr().out)
    assert "templates" in tpls

    app_dir = tmp_path / "mi_app"
    app_dir.mkdir()
    (app_dir / "App.tsx").write_text(
        "export function App() { return <main><h1>Demo</h1></main>; }\n",
        encoding="utf-8",
    )

    assert cli_front.main(["catalogo", "obtener", "--ruta-app", str(app_dir), "--json"]) == 0
    cat = json.loads(capsys.readouterr().out)
    assert "piezas" in cat

    assert cli_front.main(["catalogo", "validar", "--ruta-app", str(app_dir), "--json"]) == 0
    val = json.loads(capsys.readouterr().out)
    assert isinstance(val, dict)

    assert cli_front.main(
        ["proponer", "--ruta-app", str(app_dir), "--nombre-app", "Demo", "--json"]
    ) == 0
    prop = json.loads(capsys.readouterr().out)
    assert "propuestas" in prop

    assert cli_front.main(["analizar", "--ruta-app", str(app_dir), "--json"]) == 0
    ana = json.loads(capsys.readouterr().out)
    assert ana["ok"] is True
    assert "que_debes_hacer" in ana


def test_cli_front_errores_devuelven_codigo_1(capsys) -> None:
    """Errores de dominio o validacion devuelven codigo 1 y JSON de error en stderr."""
    rc = cli_front.main(["tokens", "contraste", "--color-a", "mal", "--color-b", "#000000", "--json"])
    assert rc == 1
    captura = capsys.readouterr()
    assert captura.out == ""
    err_json = json.loads(captura.err)
    assert err_json["ok"] is False
    assert err_json["error"]

    rc_no_existe = cli_front.main(["referentes", "analizar", "999999", "--json"])
    assert rc_no_existe == 1
    err_no_existe = json.loads(capsys.readouterr().err)
    assert err_no_existe["ok"] is False
