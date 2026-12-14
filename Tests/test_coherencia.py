from pathlib import Path

from Modulos.Auditoria import coherencia


def test_coherencia_proyecto_alineado(tmp_path: Path):
    (tmp_path / "Documentacion").mkdir()
    (tmp_path / "Apps" / "Back").mkdir(parents=True)
    (tmp_path / "skills" / "demo").mkdir(parents=True)

    (tmp_path / "AGENTS.md").write_text("Push-Location Apps/Back; go test ./...; Pop-Location\n", encoding="utf-8")
    (tmp_path / "Documentacion" / "2_GUIA_DE_USO.md").write_text(
        "Usa `cli_demo.py` y revisa `AGENTS.md`.\n",
        encoding="utf-8",
    )
    (tmp_path / "cli_demo.py").write_text(
        'ENDPOINTS = [{"metodo": "GET", "ruta": "/api/salud"}]\n',
        encoding="utf-8",
    )
    (tmp_path / "skills" / "demo" / "SKILL.md").write_text(
        "# Skill Demo\nComandos de cli_demo.py para operar /api/salud.\n",
        encoding="utf-8",
    )

    mapa = {
        "endpoints_back": [{"metodo": "GET", "ruta": "/api/salud"}],
        "conexiones": [{"ruta": "/api/salud", "estado": "conectada"}],
    }
    res = coherencia.evaluar_coherencia(tmp_path, mapa_codigo=mapa)
    assert res["ok"] is True
    assert res["puntaje_coherencia"] == 100
    assert res["total_hallazgos"] == 0


def test_coherencia_detecta_referencias_rotas_y_sin_handler(tmp_path: Path):
    (tmp_path / "Documentacion").mkdir()
    (tmp_path / "Documentacion" / "2_GUIA_DE_USO.md").write_text(
        "Ejecuta `archivo_inexistente.py`.\n",
        encoding="utf-8",
    )
    mapa = {
        "endpoints_back": [{"metodo": "GET", "ruta": "/api/salud"}],
        "conexiones": [
            {"ruta": "/api/salud", "estado": "conectada"},
            {"ruta": "/api/fantasma", "estado": "sin_handler"},
        ],
    }
    res = coherencia.evaluar_coherencia(tmp_path, mapa_codigo=mapa)
    assert res["ok"] is False
    assert res["ejes"]["documentacion"]["referencias_rotas"] == ["Documentacion/2_GUIA_DE_USO.md:archivo_inexistente.py"]
    assert res["ejes"]["front_back"]["sin_handler"] == 1
