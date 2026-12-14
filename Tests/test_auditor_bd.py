"""Pruebas del auditor, detector de duplicados, plan de poda/fusion y optimizador de BD."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3

import pytest

from Api import cli, rutas_auditoria
from Api.enrutador import Enrutador, Peticion
from Modulos.Codigo import auditor_bd


def _crear_sqlite(ruta: Path, sentencias: list[str]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(ruta))
    try:
        for sql in sentencias:
            con.execute(sql)
        con.commit()
    finally:
        con.close()


def test_auditar_proyecto_bd_unica_consistente(tmp_path: Path) -> None:
    proyecto = tmp_path / "app_unica"
    (proyecto / "Backend").mkdir(parents=True)
    (proyecto / "Datos").mkdir(parents=True)

    _crear_sqlite(
        proyecto / "Datos" / "principal.db",
        [
            "PRAGMA journal_mode=WAL;",
            "CREATE TABLE usuarios (id INTEGER PRIMARY KEY, email TEXT, nombre TEXT);",
            "CREATE TABLE pedidos (id INTEGER PRIMARY KEY, usuario_id INTEGER, total REAL);",
            "CREATE INDEX idx_pedidos_usuario_id ON pedidos(usuario_id);",
            "INSERT INTO usuarios (email, nombre) VALUES ('a@b.com', 'Ana');",
        ],
    )
    (proyecto / "Backend" / "esquema.sql").write_text(
        "CREATE TABLE usuarios (id INTEGER PRIMARY KEY, email TEXT, nombre TEXT);\n"
        "CREATE TABLE pedidos (id INTEGER PRIMARY KEY, usuario_id INTEGER, total REAL);\n",
        encoding="utf-8",
    )
    (proyecto / "Backend" / "repo.py").write_text(
        'import sqlite3\n'
        'RUTA_BD = "Datos/principal.db"\n'
        'def listar():\n'
        '    con = sqlite3.connect(RUTA_BD)\n'
        '    return con.execute("SELECT * FROM usuarios JOIN pedidos ON pedidos.usuario_id = usuarios.id").fetchall()\n',
        encoding="utf-8",
    )

    res = auditor_bd.auditar_bases_datos(proyecto)
    assert res["ok"] is True
    assert res["usa_bd_unica"] is True
    assert res["resumen"]["total_archivos_bd"] == 1
    assert res["resumen"]["total_duplicados"] == 0
    assert res["resumen"]["total_huerfanas"] == 0
    assert res["resumen"]["total_indices_faltantes"] == 0
    assert len(res["referencias_buenas_practicas"]) >= 5


def test_auditar_multiples_bds_duplicados_huerfanas_y_plan_seguro(tmp_path: Path) -> None:
    proyecto = tmp_path / "app_caotica"
    (proyecto / "Backend").mkdir(parents=True)
    (proyecto / "Datos").mkdir(parents=True)

    _crear_sqlite(
        proyecto / "Datos" / "app_a.db",
        [
            "CREATE TABLE usuarios (id INTEGER PRIMARY KEY, email TEXT, nombre TEXT, rol TEXT);",
            "CREATE TABLE tbl_usuario (id INTEGER PRIMARY KEY, email TEXT, nombre TEXT, rol TEXT);",
            "CREATE TABLE clientes_activos (id INTEGER PRIMARY KEY, rfc TEXT, razon_social TEXT, telefono TEXT);",
            "CREATE TABLE compradores_crm (id INTEGER PRIMARY KEY, rfc TEXT, razon_social TEXT, telefono TEXT);",
            "CREATE TABLE ordenes (id INTEGER PRIMARY KEY, cliente_id INTEGER, monto REAL);",
            "CREATE TABLE tabla_fantasma (id INTEGER PRIMARY KEY, dato TEXT);",
            "INSERT INTO tabla_fantasma (dato) VALUES ('viejo');",
        ],
    )
    _crear_sqlite(
        proyecto / "Datos" / "app_b.sqlite",
        [
            "CREATE TABLE usuarios (id INTEGER PRIMARY KEY, email TEXT);",
        ],
    )
    (proyecto / "Backend" / "servicio.py").write_text(
        'import sqlite3\n'
        'c1 = sqlite3.connect("Datos/app_a.db")\n'
        'c2 = sqlite3.connect("Datos/app_b.sqlite")\n'
        'SQL = "SELECT * FROM usuarios JOIN tbl_usuario JOIN clientes_activos JOIN compradores_crm JOIN ordenes"\n',
        encoding="utf-8",
    )

    res = auditor_bd.auditar_bases_datos(proyecto)
    assert res["ok"] is True
    assert res["usa_bd_unica"] is False
    assert res["resumen"]["total_archivos_bd"] == 2
    assert res["resumen"]["total_duplicados"] >= 3
    assert res["resumen"]["total_huerfanas"] == 1
    assert res["resumen"]["total_indices_faltantes"] >= 1

    tipos_dup = {d["tipo"] for d in res["tablas_duplicadas"]}
    assert "multi_bd" in tipos_dup
    assert "nombre_equivalente" in tipos_dup
    assert "columnas_solapadas" in tipos_dup

    nombres_huerfanas = [h["nombre"] for h in res["tablas_huerfanas"]]
    assert nombres_huerfanas == ["tabla_fantasma"]

    plan = res["plan_poda_fusion"]
    assert any(p["tipo"] == "consolidar_bd" for p in plan)
    assert any(p["tipo"] == "fusionar_tablas" for p in plan)
    assert any(p["tipo"] == "archivar_huerfana" for p in plan)
    assert any(p["tipo"] == "crear_indice" for p in plan)
    # Nunca sugerir DROP TABLE destructivo automatico
    for accion in plan:
        assert accion["segura"] is True
        assert "DROP TABLE" not in accion["sql_sugerido"].upper()


def test_optimizar_base_datos_dry_run_y_aplicar(tmp_path: Path) -> None:
    ruta_bd = tmp_path / "prueba.db"
    _crear_sqlite(
        ruta_bd,
        [
            "PRAGMA journal_mode=DELETE;",
            "CREATE TABLE registros (id INTEGER PRIMARY KEY, cuerpo TEXT);",
        ],
    )
    # Insertar y borrar volumen para generar freelist_count > 0
    con = sqlite3.connect(str(ruta_bd))
    try:
        con.executemany(
            "INSERT INTO registros (cuerpo) VALUES (?);",
            [("x" * 2000,) for _ in range(120)],
        )
        con.commit()
        con.execute("DELETE FROM registros WHERE id > 5;")
        con.commit()
    finally:
        con.close()

    # 1. Dry-run
    dry = auditor_bd.optimizar_base_datos(ruta_bd, aplicar=False)
    assert dry["ok"] is True
    assert dry["modo"] == "dry_run"
    assert dry["aplicado"] is False
    assert dry["respaldo"] is None
    assert dry["estado_actual"]["freelist_count"] > 0
    assert list(tmp_path.glob("*.bak")) == []

    # 2. Aplicar
    aplicado = auditor_bd.optimizar_base_datos(ruta_bd, aplicar=True)
    assert aplicado["ok"] is True
    assert aplicado["modo"] == "aplicado"
    assert aplicado["aplicado"] is True
    assert aplicado["respaldo"] is not None
    assert Path(aplicado["respaldo"]).is_file()
    assert aplicado["estado_despues"]["journal_mode"] == "wal"
    assert aplicado["estado_despues"]["freelist_count"] == 0
    assert aplicado["estado_despues"]["integrity_check"] == "ok"
    assert aplicado["estado_despues"]["tamano_bytes"] < aplicado["estado_antes"]["tamano_bytes"]
    assert aplicado["ahorro_bytes"] > 0


def test_endpoints_http_y_cli_auditor_bd(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    proyecto = tmp_path / "app_http"
    (proyecto / "Datos").mkdir(parents=True)
    ruta_bd = proyecto / "Datos" / "local.db"
    _crear_sqlite(
        ruta_bd,
        [
            "CREATE TABLE tareas (id INTEGER PRIMARY KEY, titulo TEXT);",
            "INSERT INTO tareas (titulo) VALUES ('probar');",
        ],
    )

    enrutador = Enrutador()
    rutas_auditoria.registrar_rutas(enrutador)

    resp_aud = enrutador.despachar(
        Peticion(
            metodo="GET",
            ruta="/api/backend/bd/auditar",
            query={"ruta_app": [str(proyecto)]},
            cabeceras={"Host": "127.0.0.1:8765"},
        )
    )
    assert resp_aud.estado == 200
    assert resp_aud.cuerpo["ok"] is True
    assert resp_aud.cuerpo["usa_bd_unica"] is True
    assert resp_aud.cuerpo["resumen"]["total_archivos_bd"] == 1

    resp_opt = enrutador.despachar(
        Peticion(
            metodo="POST",
            ruta="/api/backend/bd/optimizar",
            cuerpo_json={"ruta_bd": str(ruta_bd), "aplicar": False},
            cabeceras={"Host": "127.0.0.1:8765"},
        )
    )
    assert resp_opt.estado == 200
    assert resp_opt.cuerpo["ok"] is True
    assert resp_opt.cuerpo["modo"] == "dry_run"

    # CLI: codigo bd-auditar
    codigo_aud = cli.main(["codigo", "bd-auditar", "--ruta", str(proyecto), "--json"])
    assert codigo_aud == 0
    salida_aud = json.loads(capsys.readouterr().out)
    assert salida_aud["ok"] is True
    assert salida_aud["usa_bd_unica"] is True

    # CLI: codigo bd-optimizar (dry-run y aplicar)
    codigo_dry = cli.main(["codigo", "bd-optimizar", "--ruta-bd", str(ruta_bd), "--json"])
    assert codigo_dry == 0
    salida_dry = json.loads(capsys.readouterr().out)
    assert salida_dry["modo"] == "dry_run"

    codigo_ap = cli.main(
        ["codigo", "bd-optimizar", "--ruta-bd", str(ruta_bd), "--aplicar", "--json"]
    )
    assert codigo_ap == 0
    salida_ap = json.loads(capsys.readouterr().out)
    assert salida_ap["modo"] == "aplicado"
    assert Path(salida_ap["respaldo"]).is_file()
