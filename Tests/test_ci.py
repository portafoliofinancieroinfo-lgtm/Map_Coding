"""Contrato de CI: workflow, pyproject y scripts de la UI."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]


def _comandos(trabajo: dict) -> str:
    return "\n".join(str(paso.get("run", "")) for paso in trabajo["steps"])


def test_workflow_define_trabajos_backend_y_frontend() -> None:
    ruta = RAIZ / ".github" / "workflows" / "ci.yml"
    assert ruta.is_file()
    flujo = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    assert flujo.get("permissions", {}).get("contents") == "read"
    assert "concurrency" in flujo and flujo["concurrency"].get("cancel-in-progress") is True
    trabajos = flujo["jobs"]
    assert {"backend", "frontend"} <= set(trabajos)
    assert trabajos["backend"].get("timeout-minutes") == 15
    assert trabajos["frontend"].get("timeout-minutes") == 10
    backend = _comandos(trabajos["backend"])
    assert "ruff check" in backend
    assert "python -m compileall" in backend
    assert "pytest --cov" in backend
    subida_cov = [
        paso for paso in trabajos["backend"]["steps"]
        if str(paso.get("uses", "")).startswith("actions/upload-artifact")
    ]
    assert subida_cov and subida_cov[0].get("with", {}).get("path") == "coverage.xml"
    frontend = _comandos(trabajos["frontend"])
    assert "npm ci" in frontend
    assert "npm run lint" in frontend
    assert "npm run typecheck" in frontend
    assert "npm run build" in frontend
    assert "dist/index.html" in frontend


def test_pyproject_configura_ruff_pytest_y_cobertura() -> None:
    datos = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
    herramientas = datos["tool"]
    assert "ruff" in herramientas
    assert "pytest" in herramientas
    assert herramientas["coverage"]["report"]["fail_under"] >= 85


def test_ui_define_scripts_lint_y_build() -> None:
    paquete = json.loads((RAIZ / "Ui" / "package.json").read_text(encoding="utf-8"))
    assert {"lint", "typecheck", "build"} <= set(paquete["scripts"])


def test_requirements_dev_declara_herramientas_ci() -> None:
    reqs = (RAIZ / "Backend" / "requirements-dev.txt").read_text(encoding="utf-8").lower()
    for paquete in ("ruff", "pytest-cov", "pyyaml"):
        assert paquete in reqs
