"""Pruebas del medidor de estructura: peso, sueltos, duplicados, huerfanas y vacias."""

from __future__ import annotations

from pathlib import Path

from Modulos.Codigo import medidor_estructura as medidor
from Modulos.Codigo.referentes_arquitectura import diagnosticar_estructura_proyecto


def _crear(base: Path, archivos: dict[str, str]) -> Path:
    base = base / "proyecto"  # tmp_path trae archivos propios del fixture de conexion
    base.mkdir(exist_ok=True)
    for rel, texto in archivos.items():
        ruta = base / rel
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(texto, encoding="utf-8")
    return base


def test_mide_peso_y_cantidad_por_carpeta(tmp_path: Path) -> None:
    raiz = _crear(tmp_path, {"Api/a.py": "x" * 2048, "Api/b.py": "y", "Ui/c.ts": "z"})
    r = medidor.medir_estructura(raiz)
    api = next(c for c in r["carpetas_medidas"] if c["carpeta"] == "Api/")
    assert api["archivos"] == 2 and api["peso_bytes"] == 2049 and api["estado"] == "ok"
    assert r["medicion"]["archivos_total"] == 3


def test_ignora_carpetas_generadas(tmp_path: Path) -> None:
    raiz = _crear(tmp_path, {"node_modules/x/a.js": "1", ".venv/b.py": "2", "Api/a.py": "3"})
    r = medidor.medir_estructura(raiz)
    assert [c["carpeta"] for c in r["carpetas_medidas"]] == ["Api/"]


def test_detecta_carpeta_numerosa_y_profunda(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(medidor, "UMBRAL_CARPETA_NUMEROSA", 2)
    monkeypatch.setattr(medidor, "UMBRAL_PROFUNDIDAD", 2)
    raiz = _crear(tmp_path, {"Datos/a/b/c.txt": "1", "Datos/d.txt": "2", "Datos/e.txt": "3"})
    estado = medidor.medir_estructura(raiz)["carpetas_medidas"][0]["estado"]
    assert "numerosa" in estado and "profunda" in estado


def test_archivos_sueltos_y_lanzadores(tmp_path: Path) -> None:
    raiz = _crear(tmp_path, {"README.md": "", "pyproject.toml": "", "Arrancar.bat": "", "notas.csv": "", "datos.json": ""})
    r = medidor.medir_estructura(raiz)["raiz"]
    assert r["sueltos"] == ["datos.json", "notas.csv"]
    assert r["lanzadores"] == ["Arrancar.bat"]


def test_muchos_sueltos_penalizan(tmp_path: Path) -> None:
    raiz = _crear(tmp_path, {f"suelto{i}.csv": "" for i in range(medidor.UMBRAL_SUELTOS_RAIZ + 3)})
    r = medidor.medir_estructura(raiz)
    assert r["penalizacion"] == 9
    assert any("archivos sueltos" in s for s in r["sugerencias"])


def test_carpetas_duplicadas_por_familia(tmp_path: Path) -> None:
    raiz = _crear(tmp_path, {"docs/a.md": "1", "Documentacion/b.md": "2", "tests/t.py": "3", "Api/a.py": "4"})
    dup = medidor.medir_estructura(raiz)["carpetas_duplicadas"]
    assert dup == [{"familia": "documentacion", "carpetas": ["Documentacion/", "docs/"]}]


def test_carpeta_huerfana_y_referenciada(tmp_path: Path) -> None:
    raiz = _crear(tmp_path, {"Api/a.py": "from Plantillas import x", "Plantillas/p.json": "{}", "Restos/r.json": "{}"})
    r = medidor.medir_estructura(raiz)
    assert "Restos" in r["carpetas_huerfanas"]
    assert "Plantillas" not in r["carpetas_huerfanas"]


def test_carpeta_vacia(tmp_path: Path) -> None:
    raiz = _crear(tmp_path, {"Api/a.py": "1"})
    (raiz / "Vacia").mkdir()
    assert medidor.medir_estructura(raiz)["carpetas_vacias"] == ["Vacia"]


def test_archivo_pesado(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(medidor, "UMBRAL_ARCHIVO_PESADO", 10)
    raiz = _crear(tmp_path, {"Datos/grande.bin": "x" * 50})
    assert medidor.medir_estructura(raiz)["archivos_pesados"][0]["archivo"] == "Datos/grande.bin"


def test_diagnostico_integra_medicion_y_penaliza(tmp_path: Path) -> None:
    raiz = _crear(tmp_path, {"docs/a.md": "1", "Documentacion/b.md": "2", "Api/servidor.py": "3"})
    d = diagnosticar_estructura_proyecto(str(raiz))
    assert d["carpetas_duplicadas"][0]["familia"] == "documentacion"
    assert d["penalizacion_medicion"] >= 10
    assert any("documentacion duplicadas" in m for m in d["movimientos_sugeridos"])
    assert {"medicion", "carpetas_medidas", "raiz", "archivos_pesados"} <= set(d)


def test_cartografia_detecta_rutas_del_enrutador_propio():
    from Modulos.Codigo import cartografia

    lineas = ['@enrutador.ruta("GET", "/api/x")', "def listar_x():", "    pass"]
    eps = cartografia._analizar_python_back("Api/s.py", lineas)
    assert [(e["metodo"], e["ruta"], e["funcion"]) for e in eps] == [("GET", "/api/x", "listar_x")]
