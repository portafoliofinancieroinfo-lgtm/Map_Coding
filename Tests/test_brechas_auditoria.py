"""Tests unitarios para brechas de auditoria en examen_pisa."""

from __future__ import annotations

import json
from pathlib import Path

from Modulos.Auditoria import examen_pisa


def _buscar_pregunta_back(raiz: Path, id_pregunta: str) -> dict:
    pisa = examen_pisa.ejecutar_examen_pisa(raiz, alcance=["back"])
    for item in pisa["preguntas"]:
        if item["id"] == id_pregunta:
            return item
    raise AssertionError(f"No se encontro la pregunta {id_pregunta} en back")


def test_back_dependencias_fijadas_sin_manifiestos(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("print('ok')\n", encoding="utf-8")

    pregunta = _buscar_pregunta_back(tmp_path, "back_dependencias_fijadas")

    assert pregunta["aprobado"] is True
    assert pregunta["peso"] == 3
    assert "Sin manifiestos de dependencias" in pregunta["que_si"]


def test_back_dependencias_fijadas_con_lockfile(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"name": "demo", "dependencies": {"react": "latest"}}),
        encoding="utf-8",
    )
    (tmp_path / "package-lock.json").write_text("{}", encoding="utf-8")

    pregunta = _buscar_pregunta_back(tmp_path, "back_dependencias_fijadas")

    assert pregunta["aprobado"] is True
    assert "lockfile" in pregunta["que_si"].lower()
    assert "package-lock.json" in pregunta["evidencia"]


def test_back_dependencias_fijadas_reprueba_comodines_package_json(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps(
            {
                "name": "demo",
                "dependencies": {"react": "^19.0.0", "lodash": "*"},
                "devDependencies": {"vite": "latest"},
            }
        ),
        encoding="utf-8",
    )

    pregunta = _buscar_pregunta_back(tmp_path, "back_dependencias_fijadas")

    assert pregunta["aprobado"] is False
    assert "lodash@*" in pregunta["que_no"]
    assert "vite@latest" in pregunta["que_no"]


def test_back_dependencias_fijadas_requirements_txt(tmp_path: Path) -> None:
    req = tmp_path / "requirements.txt"
    req.write_text(
        "# comentario inicial\n"
        "-r base.txt\n"
        "--extra-index-url https://pypi.org/simple\n"
        "fastapi==0.115.0  # pin exacto\n"
        "uvicorn\n",
        encoding="utf-8",
    )

    pregunta_fail = _buscar_pregunta_back(tmp_path, "back_dependencias_fijadas")
    assert pregunta_fail["aprobado"] is False
    assert "uvicorn" in pregunta_fail["que_no"]

    req.write_text(
        "# comentario inicial\n"
        "-r base.txt\n"
        "--extra-index-url https://pypi.org/simple\n"
        "fastapi==0.115.0  # pin exacto\n"
        "uvicorn>=0.30.0\n",
        encoding="utf-8",
    )

    pregunta_ok = _buscar_pregunta_back(tmp_path, "back_dependencias_fijadas")
    assert pregunta_ok["aprobado"] is True


def test_back_dependencias_fijadas_en_map_coding() -> None:
    raiz = Path(__file__).resolve().parent.parent
    pregunta = _buscar_pregunta_back(raiz, "back_dependencias_fijadas")

    assert pregunta["aprobado"] is True
