"""Pruebas de Fase 5: simetria Proponer (Backend y Documentacion) + Generador Auto-CLI."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

from Api import cli
from Backend import rutas
from Modulos.Codigo import (
    generador_cli_proyecto,
    propositor_backend,
    propositor_documentacion,
)


def _crear_proyecto_demo(tmp_path: Path) -> Path:
    proyecto = tmp_path / "demo_backend"
    proyecto.mkdir()
    (proyecto / "ui.ts").write_text(
        "fetch('/api/faltante');\nfetch('/api/salud');\n",
        encoding="utf-8",
    )
    endpoints_extra = "\n".join(
        f"@app.get('/api/extra_{i}')\ndef fn_{i}():\n    return {{}}\n"
        for i in range(9)
    )
    (proyecto / "app.py").write_text(
        "from fastapi import FastAPI\n"
        "app = FastAPI()\n\n"
        "@app.get('/api/salud')\n"
        "def salud():\n"
        "    sql = 'SELECT * FROM usuarios'\n"
        "    return {'ok': True}\n\n"
        "@app.post('/api/huerfano')\n"
        "def huerfano():\n"
        "    return {'ok': True}\n\n"
        + endpoints_extra,
        encoding="utf-8",
    )
    (proyecto / "esquema.sql").write_text(
        "CREATE TABLE usuarios (id INTEGER PRIMARY KEY);\n",
        encoding="utf-8",
    )
    return proyecto


def test_proponer_evolucion_backend_detecta_categorias(tmp_path: Path) -> None:
    proyecto = _crear_proyecto_demo(tmp_path)
    res = propositor_backend.proponer_evolucion_backend(str(proyecto))

    assert res["ok"] is True
    assert res["resumen"]["total_propuestas"] >= 4
    categorias = {p["categoria"] for p in res["propuestas"]}
    assert "endpoints_huerfanos" in categorias
    assert "desacoplamiento" in categorias
    assert "tests_faltantes" in categorias
    assert "capas" in categorias
    assert any(p["id"].startswith("BE-") for p in res["propuestas"])


def test_proponer_documentacion_y_organizacion_detecta_faltantes_y_reorg(tmp_path: Path) -> None:
    proyecto = tmp_path / "demo_docs"
    proyecto.mkdir()
    (proyecto / "docs").mkdir()
    (proyecto / "documentacion").mkdir()
    (proyecto / "vacia").mkdir()
    (proyecto / "notas.txt").write_text("hola\n", encoding="utf-8")

    res = propositor_documentacion.proponer_documentacion_y_organizacion(str(proyecto))
    assert res["ok"] is True
    esperados = {
        "README.md",
        "AGENTS.md",
        "Documentacion/1_PROGRAMA.md",
        "Documentacion/adr/",
        "Documentacion/planes/PENDIENTES.md",
        "llms.txt",
    }
    assert esperados <= set(res["documentos_faltantes"])
    docs_props = [p for p in res["propuestas"] if p["tipo"] == "documento_faltante"]
    assert all(p.get("plantilla_sugerida") for p in docs_props)
    reorg_props = [p for p in res["propuestas"] if p["tipo"] == "reorganizacion"]
    assert len(reorg_props) >= 2


def test_generar_cli_proyecto_escribe_y_ejecuta_cli_stdlib(tmp_path: Path) -> None:
    proyecto = _crear_proyecto_demo(tmp_path)

    # Modo preview (escribir=False)
    preview = generador_cli_proyecto.generar_cli_proyecto(
        ruta_proyecto=str(proyecto),
        nombre_app="Mi App Demo",
        escribir=False,
    )
    assert preview["ok"] is True
    assert preview["escrito"] is False
    assert preview["slug"] == "mi_app_demo"
    assert not (proyecto / "cli_mi_app_demo.py").exists()

    # Modo escritura (escribir=True)
    escrito = generador_cli_proyecto.generar_cli_proyecto(
        ruta_proyecto=str(proyecto),
        nombre_app="Mi App Demo",
        escribir=True,
    )
    assert escrito["ok"] is True
    assert escrito["escrito"] is True
    ruta_cli = proyecto / "cli_mi_app_demo.py"
    ruta_skill = proyecto / "skills" / "mi_app_demo" / "SKILL.md"
    assert ruta_cli.is_file()
    assert ruta_skill.is_file()
    assert "name: mi_app_demo" in ruta_skill.read_text(encoding="utf-8")

    # Ejecutar --help del script generado
    proc_help = subprocess.run(
        [sys.executable, str(ruta_cli), "--help"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert proc_help.returncode == 0
    assert "doctor" in proc_help.stdout

    # Ejecutar doctor --json del script generado
    proc_doc = subprocess.run(
        [sys.executable, str(ruta_cli), "doctor", "--json"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert proc_doc.returncode == 0
    datos_doc = json.loads(proc_doc.stdout)
    assert datos_doc["ok"] is True
    assert datos_doc["slug"] == "mi_app_demo"
    assert datos_doc["endpoints_detectados"] >= 2

    # Ejecutar rutas --json del script generado
    proc_rutas = subprocess.run(
        [sys.executable, str(ruta_cli), "rutas", "--json"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert proc_rutas.returncode == 0
    datos_rutas = json.loads(proc_rutas.stdout)
    assert datos_rutas["ok"] is True
    assert any(ep["ruta"] == "/api/salud" for ep in datos_rutas["endpoints"])


def test_generar_cli_proyecto_bloquea_path_traversal(tmp_path: Path) -> None:
    proyecto = tmp_path / "seguro"
    proyecto.mkdir()

    with pytest.raises(ValueError):
        generador_cli_proyecto.generar_cli_proyecto(
            ruta_proyecto=str(proyecto),
            nombre_app="../escape",
            escribir=True,
        )

    with pytest.raises(ValueError):
        rutas.resolver_ruta_segura(proyecto, "../afuera.py")


def test_cli_unificada_codigo_proponer_y_generar_cli(capsys, tmp_path: Path) -> None:
    proyecto = _crear_proyecto_demo(tmp_path)

    assert cli.main(["codigo", "proponer", "--ruta-app", str(proyecto), "--json"]) == 0
    out_be = json.loads(capsys.readouterr().out)
    assert out_be["ok"] is True
    assert out_be["resumen"]["total_propuestas"] >= 1

    assert cli.main(["codigo", "proponer-docs", "--ruta-app", str(proyecto), "--json"]) == 0
    out_doc = json.loads(capsys.readouterr().out)
    assert out_doc["ok"] is True
    assert "README.md" in out_doc["documentos_faltantes"]

    assert (
        cli.main(
            [
                "codigo",
                "generar-cli",
                "--ruta",
                str(proyecto),
                "--nombre",
                "demo_cli",
                "--escribir",
                "--json",
            ]
        )
        == 0
    )
    out_cli = json.loads(capsys.readouterr().out)
    assert out_cli["ok"] is True
    assert out_cli["escrito"] is True
    assert (proyecto / "cli_demo_cli.py").is_file()
    assert (proyecto / "skills" / "demo_cli" / "SKILL.md").is_file()
