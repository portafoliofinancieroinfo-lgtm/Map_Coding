"""Pruebas para la medicion de rendimiento de artefactos en Modulos/Auditoria/auditor.py."""

import sqlite3
from pathlib import Path
from unittest.mock import patch

from Modulos.Auditoria import auditor


def test_check_rendimiento_bundle_dentro_de_limite(tmp_path: Path) -> None:
    dist = tmp_path / "Ui" / "dist" / "assets"
    dist.mkdir(parents=True)
    (dist / "index.js").write_bytes(b"x" * (120 * 1024))
    (dist / "estilos.css").write_bytes(b"y" * (30 * 1024))

    ok, detalle = auditor._check_rendimiento(tmp_path)
    assert ok is True
    assert "150.0 KB total" in detalle
    assert "120.0 KB" in detalle


def test_check_rendimiento_chunk_js_excede_limite(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    dist.mkdir(parents=True)
    (dist / "pesado.js").write_bytes(b"a" * (760 * 1024))

    ok, detalle = auditor._check_rendimiento(tmp_path)
    assert ok is False
    assert "pesado.js" in detalle
    assert "750" in detalle


def test_check_rendimiento_bundle_total_excede_limite(tmp_path: Path) -> None:
    build = tmp_path / "build"
    build.mkdir(parents=True)
    for idx in range(4):
        (build / f"chunk_{idx}.js").write_bytes(b"b" * (600 * 1024))

    ok, detalle = auditor._check_rendimiento(tmp_path)
    assert ok is False
    assert "2048" in detalle


def test_check_rendimiento_bd_sqlite_y_sin_dist_limpio(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text("print('ok')\n", encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "gigante.js").write_bytes(b"z" * (300 * 1024))

    ok_sin_dist, detalle_sin_dist = auditor._check_rendimiento(tmp_path)
    assert ok_sin_dist is True
    assert "1 archivos fuente" in detalle_sin_dist

    datos_dir = tmp_path / "Datos"
    datos_dir.mkdir()
    db_path = datos_dir / "map_coding.db"
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("CREATE TABLE demo (id INTEGER PRIMARY KEY)")
        conn.commit()
    finally:
        conn.close()

    ok_bd, detalle_bd = auditor._check_rendimiento(tmp_path)
    assert ok_bd is True
    assert "map_coding.db" in detalle_bd
    assert "journal_mode=" in detalle_bd


def test_check_rendimiento_integrado_en_auditoria_externa_y_propia(tmp_path: Path) -> None:
    (tmp_path / "modulo.py").write_text("x = 1\n", encoding="utf-8")
    res_ext = auditor.ejecutar_auto_auditoria(incluir_ui=False, ruta_app=str(tmp_path))
    checks_ext = {c["nombre"]: c for c in res_ext["checks"]}
    assert "rendimiento_artefactos" in checks_ext
    assert checks_ext["rendimiento_artefactos"]["ok"] is True

    with (
        patch("Modulos.Auditoria.auditor._check_pytest", return_value=(True, "ok")),
        patch("Modulos.Auditoria.auditor._check_fronteras", return_value=(True, "ok")),
        patch("Modulos.Auditoria.auditor._check_datos", return_value=(True, "ok")),
        patch("Modulos.Auditoria.auditor._check_cohesion_y_poda", return_value=(True, "ok")),
        patch("Modulos.Auditoria.auditor._check_deriva_egm", return_value=(True, "ok")),
    ):
        res_propia = auditor.ejecutar_auto_auditoria(incluir_ui=False)
    checks_propia = {c["nombre"]: c for c in res_propia["checks"]}
    assert "rendimiento_artefactos" in checks_propia
    assert checks_propia["rendimiento_artefactos"]["ok"] is True
