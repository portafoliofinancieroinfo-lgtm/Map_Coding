"""Pruebas unitarias de la CLI unificada de Map_Coding (Api/cli.py)."""

from __future__ import annotations

import json
from pathlib import Path

from Api import cli


def test_cli_unificada_json_en_cualquier_posicion_y_front(capsys) -> None:
    """Verifica delegacion a front y --json antes o despues del subcomando."""
    assert cli.main(["--json", "front", "tokens", "obtener"]) == 0
    antes = json.loads(capsys.readouterr().out)
    assert isinstance(antes.get("tokens"), dict)

    assert cli.main(["front", "tokens", "obtener", "--json"]) == 0
    despues = json.loads(capsys.readouterr().out)
    assert antes == despues


def test_cli_unificada_codigo_y_auditoria(capsys, tmp_path: Path) -> None:
    """Cubre subcomandos de codigo (explorar, leer, arquitecturas, bd, entorno) y auditoria."""
    proyecto = tmp_path / "demo_app"
    proyecto.mkdir()
    (proyecto / "main.py").write_text("print('ok')\n", encoding="utf-8")

    assert cli.main(["codigo", "explorar", "--ruta-app", str(proyecto), "--json"]) == 0
    exp = json.loads(capsys.readouterr().out)
    assert any(e["ruta"] == "main.py" for e in exp["entradas"])

    assert cli.main(["codigo", "leer", "--ruta-app", str(proyecto), "--ruta-relativa", "main.py", "--json"]) == 0
    leer = json.loads(capsys.readouterr().out)
    assert "print('ok')" in leer["contenido"]

    assert cli.main(["codigo", "arquitecturas", "listar", "--json"]) == 0
    arqs = json.loads(capsys.readouterr().out)
    assert "referentes" in arqs

    assert cli.main(["codigo", "bd", "--json"]) == 0
    assert "tablas" in json.loads(capsys.readouterr().out)

    assert cli.main(["codigo", "entorno", "--json"]) == 0
    assert "python" in json.loads(capsys.readouterr().out)

    assert cli.main(["auditoria", "pisa", "examen", "--ruta-app", str(proyecto), "--json"]) == 0
    pisa = json.loads(capsys.readouterr().out)
    assert "puntaje_pisa" in pisa


def test_cli_unificada_mapa_y_mundo(capsys, tmp_path: Path) -> None:
    """Cubre mapa (disco) y mundo (guardar-hallazgo, listar, resumen) y codigo 1 en error."""
    proyecto = tmp_path / "proy"
    proyecto.mkdir()
    (proyecto / "app.py").write_text("x = 1\n", encoding="utf-8")

    assert cli.main(["mapa", "disco", "--raiz", str(proyecto), "--json"]) == 0
    disco = json.loads(capsys.readouterr().out)
    assert disco["comando"] == "disco"

    assert (
        cli.main(
            [
                "mundo",
                "guardar-hallazgo",
                "--proyecto-ruta",
                str(proyecto),
                "--titulo",
                "Hallazgo CLI",
                "--archivo",
                "app.py",
                "--json",
            ]
        )
        == 0
    )
    hal = json.loads(capsys.readouterr().out)
    assert hal["ok"] is True and hal["hallazgo"]["titulo"] == "Hallazgo CLI"

    assert cli.main(["mundo", "listar", "--proyecto-ruta", str(proyecto), "--tipo", "hallazgos", "--json"]) == 0
    listado = json.loads(capsys.readouterr().out)
    assert len(listado["items"]) == 1

    # Error controlado devuelve codigo 1 y JSON en stderr
    assert cli.main(["codigo", "leer", "--ruta-app", str(proyecto), "--ruta-relativa", "no_existe.py", "--json"]) == 1
    err = json.loads(capsys.readouterr().err)
    assert err["ok"] is False
