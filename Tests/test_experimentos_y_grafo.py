"""Pruebas para Backend/scorecard.py, grafo de impacto y sandbox de experimentos."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

from Api import cli, rutas_auditoria
from Backend import rutas, scorecard
from Modulos.Codigo import cartografia, experimentos


def test_scorecard_puro_calcula_ejes_y_global() -> None:
    alcance = scorecard.normalizar_alcance(["back", "documentacion"])
    assert alcance == ["back", "documentacion"]

    with pytest.raises(ValueError):
        scorecard.normalizar_alcance(["invalido"])

    mapa_demo = {
        "resumen": {
            "total_conexiones": 4,
            "conectadas": 3,
            "sin_consumidor": 1,
            "sin_handler": 0,
            "total_endpoints_back": 4,
            "total_esquemas_sql": 1,
        }
    }
    diag_doc = {
        "puntaje_documentacion_y_estructura": 88,
        "puntaje_organizacion": 90,
        "puntaje_documentacion": 86,
        "patron_objetivo": "capas",
        "carpetas_faltantes": [],
        "documentacion_faltante": [],
        "movimientos_sugeridos": [],
    }
    pisa_res = {
        "puntaje_seguridad": 95,
        "puntaje_pisa": 92,
        "aprobadas": 11,
        "total_preguntas": 12,
        "seguridad_por_pilar": {"documentacion": 90, "front": 95, "back": 100},
        "preguntas": [],
    }

    res = scorecard.construir_scorecard(
        ruta_resuelta="c:/demo",
        contexto_app="herramienta_dev",
        alcance=alcance,
        pisa_res=pisa_res,
        mapa=mapa_demo,
        diag_doc=diag_doc,
    )
    assert res["puntaje_back"] == 80
    assert res["puntaje_documentacion_y_estructura"] == 88
    assert res["puntaje_front"] is None
    assert res["puntaje_global"] == 84
    assert "## Back (80/100)" in res["texto_para_ia"]


def test_grafo_impacto_y_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "Ui" / "src").mkdir(parents=True)
    (tmp_path / "Backend").mkdir()
    (tmp_path / "Api").mkdir()

    (tmp_path / "Backend" / "datos.py").write_text(
        "def leer_clientes():\n    return 'SELECT * FROM clientes'\n",
        encoding="utf-8",
    )
    (tmp_path / "Api" / "rutas.py").write_text(
        "from Backend import datos\n\n"
        "@enrutador.ruta('get', '/api/clientes')\n"
        "def listar():\n"
        "    return datos.leer_clientes()\n",
        encoding="utf-8",
    )
    (tmp_path / "Backend" / "esquema.sql").write_text(
        "CREATE TABLE clientes (id INTEGER PRIMARY KEY, nombre TEXT);\n",
        encoding="utf-8",
    )
    (tmp_path / "Ui" / "src" / "helper.ts").write_text(
        "export const URL_CLIENTES = '/api/clientes';\n",
        encoding="utf-8",
    )
    (tmp_path / "Ui" / "src" / "App.tsx").write_text(
        "import { URL_CLIENTES } from './helper';\n"
        "export function App() {\n"
        "  fetch('/api/clientes');\n"
        "  return URL_CLIENTES;\n"
        "}\n",
        encoding="utf-8",
    )

    grafo = cartografia.construir_grafo_impacto(
        ruta_proyecto=str(tmp_path),
        archivo_objetivo="Backend/datos.py",
    )
    assert grafo["ok"] is True
    tipos_nodos = {n["tipo"] for n in grafo["nodos"]}
    tipos_aristas = {a["tipo"] for a in grafo["aristas"]}
    assert {"front", "api", "modulo", "sql"} <= tipos_nodos
    assert {"llama", "importa", "consulta"} <= tipos_aristas
    assert "Api/rutas.py" in grafo["impactados"]
    assert "Ui/src/App.tsx" in grafo["impactados"]
    assert "/api/clientes" in grafo["rutas_impactadas"]

    res_ep = rutas_auditoria.grafo_impacto_codigo_endpoint(
        ruta_app=str(tmp_path),
        archivo_objetivo="Backend/datos.py",
    )
    assert res_ep["resumen"]["total_impactados"] >= 2

    rc = cli.main(["--json", "codigo", "impacto", "--ruta-app", str(tmp_path), "--archivo", "Backend/datos.py"])
    assert rc == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["archivo_objetivo"] == "Backend/datos.py"


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True)


def test_experimentos_ciclo_git_y_snapshot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    datos_tmp = tmp_path / "_datos_estudio"
    monkeypatch.setattr(rutas, "DATOS", datos_tmp)

    # 1. Ciclo completo en repositorio Git temporal (crear -> verificar -> revertir)
    repo = tmp_path / "repo_git"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@mapcoding.local")
    _git(repo, "config", "user.name", "MapCoding Test")

    (repo / "app.py").write_text("def suma(a, b):\n    return a + b\n", encoding="utf-8")
    (repo / "test_app.py").write_text(
        "from app import suma\n\ndef test_suma():\n    assert suma(2, 3) == 5\n",
        encoding="utf-8",
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "Commit inicial")

    creado = experimentos.crear_experimento(str(repo), "Mejora Suma", "Prueba worktree")
    assert creado["ok"] is True
    exp = creado["experimento"]
    assert exp["modo"] == "git"
    assert exp["rama"] == "exp/mejora-suma"
    sandbox = Path(exp["ruta_sandbox"])
    assert sandbox.is_dir()

    listado = experimentos.listar_experimentos(str(repo))
    assert listado["total"] == 1

    # Editar dentro del sandbox y verificar
    (sandbox / "app.py").write_text("def suma(a, b):\n    return int(a) + int(b)\n", encoding="utf-8")
    verif = experimentos.verificar_experimento(
        str(repo),
        "mejora-suma",
        comandos=[f'"{sys.executable}" -m pytest -q'],
    )
    assert verif["ok"] is True
    assert verif["experimento"]["estado"] == "verificado"

    # Revertir y comprobar limpieza de worktree y rama
    rev = experimentos.revertir_experimento(str(repo), "mejora-suma")
    assert rev["ok"] is True
    assert not sandbox.exists()
    assert experimentos.listar_experimentos(str(repo))["total"] == 0

    ramas = subprocess.run(["git", "branch"], cwd=str(repo), capture_output=True, text=True, check=True)
    assert "exp/mejora-suma" not in ramas.stdout

    # 2. Ciclo en carpeta sin Git (snapshot + promover)
    carpeta = tmp_path / "sin_git"
    carpeta.mkdir()
    (carpeta / "nota.txt").write_text("v1", encoding="utf-8")
    creado_snap = experimentos.crear_experimento(str(carpeta), "Snap Uno")
    assert creado_snap["experimento"]["modo"] == "snapshot"
    sandbox_snap = Path(creado_snap["experimento"]["ruta_sandbox"])
    (sandbox_snap / "nota.txt").write_text("v2", encoding="utf-8")

    prom = experimentos.promover_experimento(str(carpeta), "snap-uno", forzar=True)
    assert prom["ok"] is True
    assert (carpeta / "nota.txt").read_text(encoding="utf-8") == "v2"
