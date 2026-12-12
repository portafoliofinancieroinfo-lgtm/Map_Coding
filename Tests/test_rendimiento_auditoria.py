"""Pruebas para la medicion de rendimiento de artefactos en Modulos/Auditoria/auditor.py."""

import sqlite3
from pathlib import Path
from unittest.mock import patch

from Modulos.Auditoria import auditor, auditor_ui_externa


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
    (dist / "pesado.js").write_bytes(b"a" * (560 * 1024))

    ok, detalle = auditor._check_rendimiento(tmp_path)
    assert ok is False
    assert "pesado.js" in detalle
    assert "500" in detalle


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


def test_ui_tiempos_carga_informativo_si_no_ejecutado(tmp_path: Path) -> None:
    (tmp_path / "App.tsx").write_text("export function App() { return <div />; }\n", encoding="utf-8")
    res = auditor_ui_externa.ejecutar_auditoria_ui(
        ruta_app=str(tmp_path),
        url_app=None,
        incluir_proporciones=True,
    )
    checks = {c["nombre"]: c for c in res["checks"]}
    assert "ui_tiempos_carga" in checks
    assert checks["ui_tiempos_carga"]["ok"] is True
    assert "Informativo:" in checks["ui_tiempos_carga"]["detalle"]


def test_ui_tiempos_carga_dentro_de_umbral(tmp_path: Path) -> None:
    (tmp_path / "App.tsx").write_text("export function App() { return <div />; }\n", encoding="utf-8")
    proporciones_mock = {
        "ejecutado": True,
        "disponible": True,
        "motivo": "Auditoria responsive completada.",
        "viewports": [
            {
                "viewport": "1440x900",
                "desborde_horizontal": False,
                "scroll_width": 1440,
                "inner_width": 1440,
                "zonas_recortadas": [],
            }
        ],
        "tiempos_carga": {
            "dom_content_loaded_ms": 420,
            "load_ms": 680,
            "fcp_ms": 310,
            "ttfb_ms": 45,
            "total_recursos": 8,
            "tamano_transferido_kb": 142.5,
        },
    }
    with patch(
        "Modulos.Auditoria.auditor_ui_externa._analizar_proporciones",
        return_value=proporciones_mock,
    ):
        res = auditor_ui_externa.ejecutar_auditoria_ui(
            ruta_app=str(tmp_path),
            url_app="http://127.0.0.1:5173",
            incluir_proporciones=True,
        )
    checks = {c["nombre"]: c for c in res["checks"]}
    assert "ui_tiempos_carga" in checks
    assert checks["ui_tiempos_carga"]["ok"] is True
    assert "DCL=420ms" in checks["ui_tiempos_carga"]["detalle"]
    assert "FCP=310ms" in checks["ui_tiempos_carga"]["detalle"]
    assert "142.5 KB" in checks["ui_tiempos_carga"]["detalle"]


def test_ui_tiempos_carga_lento_excede_umbral() -> None:
    css_muerto = {"archivos_css": 0, "total_definidos": 0, "total_muertos": 0, "clases_muertas": [], "ids_muertos": []}
    duplicados = {"total_duplicados": 0, "nombres_repetidos": [], "similitud_estructural": []}
    paridad = {"ok": True, "asimetrias": [], "fuentes_detectadas": [], "reglas_globales_etiquetas": []}
    usos = {"etiquetas_crudas": {}, "usos_compartidos": 0}
    proporciones_lentas = {
        "ejecutado": True,
        "disponible": True,
        "motivo": "Auditoria responsive completada.",
        "viewports": [],
        "tiempos_carga": {
            "dom_content_loaded_ms": 3450,
            "load_ms": 4100,
            "fcp_ms": 1800,
            "ttfb_ms": 120,
            "total_recursos": 24,
            "tamano_transferido_kb": 980.0,
        },
    }
    checks = {
        c["nombre"]: c
        for c in auditor_ui_externa._construir_checks(
            css_muerto, duplicados, paridad, usos, proporciones_lentas, incluir_proporciones=True
        )
    }
    assert checks["ui_tiempos_carga"]["ok"] is False
    assert "Carga lenta" in checks["ui_tiempos_carga"]["detalle"]
    assert "DCL=3450ms" in checks["ui_tiempos_carga"]["detalle"]



def test_check_rendimiento_chunk_interno_tolera_hasta_750(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    dist.mkdir(parents=True)
    (dist / "medio.js").write_bytes(b"a" * (600 * 1024))
    assert auditor._check_rendimiento(tmp_path)[0] is False
    (tmp_path / "perfil_pisa.json").write_text(
        '{"estado": "aprobado", "contexto": {"valor": "interno"}}', encoding="utf-8"
    )
    assert auditor._check_rendimiento(tmp_path)[0] is True


def test_check_rendimiento_anidado_datos_local_y_dist(tmp_path: Path) -> None:
    dist = tmp_path / "Apps" / "Web" / "dist" / "assets"
    dist.mkdir(parents=True)
    (dist / "app.js").write_bytes(b"x" * (80 * 1024))

    bd = tmp_path / "Apps" / "Datos_local" / "usuarios" / "1" / "app.db"
    bd.parent.mkdir(parents=True)
    conn = sqlite3.connect(str(bd))
    try:
        conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY)")
        conn.execute("INSERT INTO items VALUES (1)")
        conn.commit()
    finally:
        conn.close()

    ok, detalle = auditor._check_rendimiento(tmp_path)
    assert ok is True
    assert "80.0 KB" in detalle
    assert "app.db" in detalle
    assert "1 tablas" in detalle
