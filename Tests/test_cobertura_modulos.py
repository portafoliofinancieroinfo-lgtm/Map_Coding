"""Pruebas unitarias mockeadas para elevar cobertura de modulos clave y Api/mcp_stdio."""

from __future__ import annotations

import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import types

import pytest

from Backend import base_datos, rutas
from Modulos.Auditoria import auditor, auditor_ui_externa
from Modulos.Codigo import explorador
from Modulos.Mcp import servidor_mcp
from Modulos.Referentes import catalogo_vivo, ingestor

def test_api_mcp_stdio_entrypoint(monkeypatch) -> None:
    """Ejecuta Api.mcp_stdio como __main__ con stdio e inicializar_bd mockeados."""
    llamadas: list[str] = []
    monkeypatch.setattr(base_datos, "inicializar_bd", lambda *a, **kw: llamadas.append("bd") or Path("tmp.db"))
    monkeypatch.setattr(servidor_mcp, "ejecutar_stdio_mcp", lambda: llamadas.append("stdio"))

    runpy.run_module("Api.mcp_stdio", run_name="__main__")
    assert llamadas == ["bd", "stdio"]

def test_explorador_completo(monkeypatch, tmp_path: Path) -> None:
    """Cubre arbol, lectura segura, entorno, validacion de carpeta, diffs y edicion."""
    (tmp_path / "src").mkdir()
    (tmp_path / ".git").mkdir()
    (tmp_path / "src" / "app.py").write_text("print('hola')\n", encoding="utf-8")
    (tmp_path / ".env").write_text("SECRET=1\n", encoding="utf-8")
    (tmp_path / ".env.example").write_text("SECRET=\nOTRA=\n", encoding="utf-8")

    arbol = explorador.listar_arbol_proyecto(str(tmp_path), profundidad=2)
    rutas_arbol = [e["ruta"] for e in arbol["entradas"]]
    assert "src/app.py" in rutas_arbol and ".git" not in rutas_arbol

    leido = explorador.leer_archivo_proyecto(str(tmp_path), "src/app.py")
    assert leido["truncado"] is False and "hola" in leido["contenido"]

    with pytest.raises(ValueError):
        explorador.leer_archivo_proyecto(str(tmp_path), "")
    with pytest.raises(ValueError):
        explorador.leer_archivo_proyecto(str(tmp_path), "../fuera.txt")
    with pytest.raises(ValueError):
        explorador.leer_archivo_proyecto(str(tmp_path), ".env")
    with pytest.raises(FileNotFoundError):
        explorador.leer_archivo_proyecto(str(tmp_path), "no_existe.py")

    # Truncado > 100KB
    (tmp_path / "grande.txt").write_text("x" * (101 * 1024), encoding="utf-8")
    assert explorador.leer_archivo_proyecto(str(tmp_path), "grande.txt")["truncado"] is True

    # Entorno y validacion de carpeta
    monkeypatch.setattr(rutas, "RAIZ", tmp_path)
    entorno = explorador.estado_entorno_tecnico()
    assert any(v["clave"] == "SECRET" and v["configurada"] for v in entorno["variables_env"])

    assert explorador.validar_carpeta_proyecto("")["valida"] is False
    assert explorador.validar_carpeta_proyecto(str(tmp_path / "inexistente"))["valida"] is False
    assert explorador.validar_carpeta_proyecto(str(tmp_path))["valida"] is True

    # Diff y aplicacion de edicion
    assert explorador.generar_diff_archivo(str(tmp_path), "src/app.py")["ok"] is False
    assert explorador.generar_diff_archivo(str(tmp_path), "src/app.py", buscar="")["ok"] is False
    assert explorador.generar_diff_archivo(str(tmp_path), "src/app.py", buscar="no_esta", reemplazar="x")["ok"] is False

    sin_cambios = explorador.aplicar_edicion_archivo(str(tmp_path), "src/app.py", buscar="hola", reemplazar="hola")
    assert sin_cambios["ok"] is True and sin_cambios["aplicado"] is False

    editado = explorador.aplicar_edicion_archivo(str(tmp_path), "src/app.py", buscar="hola", reemplazar="mundo")
    assert editado["ok"] is True and editado["aplicado"] is True
    assert "mundo" in (tmp_path / "src" / "app.py").read_text(encoding="utf-8")

    nuevo = explorador.aplicar_edicion_archivo(str(tmp_path), "nuevo/test.txt", contenido_nuevo="linea 1\n")
    assert nuevo["ok"] is True and (tmp_path / "nuevo" / "test.txt").read_text(encoding="utf-8") == "linea 1\n"

def test_catalogo_vivo_ciclo_completo(tmp_path: Path) -> None:
    """Cubre sincronizacion, validacion, listado y guardado en Catalogo Vivo."""
    db_tmp = tmp_path / "catalogo.db"
    base_datos.inicializar_bd(db_tmp)
    app_dir = tmp_path / "app"
    (app_dir / "Modulos").mkdir(parents=True)
    comp = app_dir / "Modulos" / "Panel.tsx"
    comp.write_text("export const Panel = () => <div />;\n", encoding="utf-8")

    sinc1 = catalogo_vivo.sincronizar_catalogo_proyecto(str(app_dir), db_path=db_tmp)
    assert sinc1["resumen"]["total"] == 1 and sinc1["resumen"]["pantallas"] == 1
    pieza_id = sinc1["piezas"][0]["id"]

    # Guardar snapshot y variantes
    guardado = catalogo_vivo.guardar_pieza_catalogo(
        {"id": pieza_id, "html_snapshot": "<div>Panel</div>", "variantes": [{"nombre": "base"}]},
        db_path=db_tmp,
    )
    assert guardado["pieza"]["estado"] == "sincronizado"

    # Validar sin cambios
    val1 = catalogo_vivo.validar_catalogo_proyecto(str(app_dir), db_path=db_tmp)
    assert val1["ok"] is True and val1["cambios"] == []

    # Modificar archivo en disco -> modificado_en_codigo
    comp.write_text("export const Panel = () => <span>Editado</span>;\n", encoding="utf-8")
    val2 = catalogo_vivo.validar_catalogo_proyecto(str(app_dir), db_path=db_tmp)
    assert len(val2["avisos"]) == 1

    # Recalcular hash en sincronizacion
    sinc2 = catalogo_vivo.sincronizar_catalogo_proyecto(str(app_dir), recalcular_hash=True, db_path=db_tmp)
    assert sinc2["piezas"][0]["estado"] == "sincronizado"

    # Eliminar archivo -> origen_inexistente
    comp.unlink()
    val3 = catalogo_vivo.validar_catalogo_proyecto(str(app_dir), db_path=db_tmp)
    assert val3["ok"] is False and len(val3["errores"]) == 1

    listado = catalogo_vivo.listar_catalogo_proyecto(str(app_dir), db_path=db_tmp)
    assert listado["resumen"]["origen_inexistente"] == 1

    with pytest.raises(LookupError):
        catalogo_vivo.guardar_pieza_catalogo({"id": "no-existe"}, db_path=db_tmp)
    with pytest.raises(FileNotFoundError):
        catalogo_vivo.guardar_pieza_catalogo(
            {"ruta_app": str(app_dir), "archivo_origen": "Modulos/Falta.tsx"},
            db_path=db_tmp,
        )

def test_sqlite_wal_y_concurrencia(tmp_path: Path) -> None:
    """Verifica journal_mode=WAL, busy_timeout=5000 y lectura/escritura simultanea sin bloqueo."""
    db_tmp = tmp_path / "wal_concurrencia.db"
    base_datos.inicializar_bd(db_tmp)

    with base_datos.obtener_conexion(db_tmp) as conn1:
        modo = str(conn1.execute("PRAGMA journal_mode;").fetchone()[0]).lower()
        timeout = int(conn1.execute("PRAGMA busy_timeout;").fetchone()[0])
        assert modo == "wal"
        assert timeout == 5000

        conn1.execute(
            "INSERT INTO referentes_web (nombre, origen, tipo) VALUES (?, ?, ?)",
            ("Ref WAL", "https://ejemplo.local", "web"),
        )
        with base_datos.obtener_conexion(db_tmp) as conn2:
            filas = conn2.execute("SELECT nombre FROM referentes_web").fetchall()
            assert filas == []

    with base_datos.obtener_conexion(db_tmp) as conn_check:
        filas_final = conn_check.execute("SELECT nombre FROM referentes_web").fetchall()
        assert [f["nombre"] for f in filas_final] == ["Ref WAL"]

def test_auditor_ramas_y_errores(monkeypatch, tmp_path: Path) -> None:
    """Cubre _correr, _check_pytest, _check_fronteras, _check_datos, _medir y auditoria externa."""
    monkeypatch.setattr(
        auditor.subprocess,
        "run",
        lambda *a, **kw: subprocess.CompletedProcess(a[0], 0, stdout="ok", stderr=""),
    )
    assert auditor._correr(["echo", "ok"], tmp_path, 5) == (True, "ok")

    monkeypatch.setattr(
        auditor.subprocess,
        "run",
        lambda *a, **kw: (_ for _ in ()).throw(subprocess.TimeoutExpired("cmd", 5)),
    )
    ok_t, msg_t = auditor._correr(["cmd"], tmp_path, 5)
    assert ok_t is False and "Timeout" in msg_t

    monkeypatch.setattr(
        auditor.subprocess,
        "run",
        lambda *a, **kw: (_ for _ in ()).throw(OSError("no existe")),
    )
    ok_os, msg_os = auditor._correr(["cmd"], tmp_path, 5)
    assert ok_os is False and "No se pudo ejecutar" in msg_os

    monkeypatch.setenv("MAP_CODING_AUDITORIA_ANIDADA", "1")
    ok_anid, msg_anid = auditor._check_pytest()
    assert ok_anid is True and "Omitido" in msg_anid

    monkeypatch.delenv("MAP_CODING_AUDITORIA_ANIDADA", raising=False)
    monkeypatch.setattr(auditor, "_correr", lambda *a, **kw: (False, "linea 1\n1 failed"))
    ok_fail, msg_fail = auditor._check_pytest()
    assert ok_fail is False and "1 failed" in msg_fail

    med_err = auditor._medir("falla", lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    assert med_err["ok"] is False and "Error inesperado: boom" in med_err["detalle"]

    # _check_fronteras con violaciones simuladas en tmp_path
    raiz_falsa = tmp_path / "repo_malo"
    (raiz_falsa / "Backend").mkdir(parents=True)
    (raiz_falsa / "Backend" / "malo.py").write_text("import Modulos.X\n", encoding="utf-8")
    (raiz_falsa / "Modulos" / "Uno").mkdir(parents=True)
    (raiz_falsa / "Modulos" / "Uno" / "a.py").write_text(
        "from Modulos.Dos import algo\nimport Api.servidor\n",
        encoding="utf-8",
    )
    (raiz_falsa / "utils").mkdir()
    monkeypatch.setattr(rutas, "RAIZ", raiz_falsa)
    ok_front, msg_front = auditor._check_fronteras()
    assert ok_front is False and "Backend/malo.py" in msg_front and "Carpeta prohibida" in msg_front

    # _check_datos con faltantes y fallo SQLite
    monkeypatch.setattr(rutas, "ESQUEMA_PATH", tmp_path / "falta_esquema.sql")
    monkeypatch.setattr(base_datos, "inicializar_bd", lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("bd rota")))
    ok_datos, msg_datos = auditor._check_datos()
    assert ok_datos is False and "SQLite: bd rota" in msg_datos and "Falta Backend/esquema.sql" in msg_datos

    # ejecutar_auto_auditoria con ruta inexistente
    with pytest.raises(ValueError):
        auditor.ejecutar_auto_auditoria(ruta_app=str(tmp_path / "no_existe"))

    # ejecutar_auto_auditoria sobre proyecto externo
    ext_dir = tmp_path / "externo"
    (ext_dir / "Tests").mkdir(parents=True)
    (ext_dir / "utils").mkdir()
    (ext_dir / "package.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(auditor, "_correr", lambda *a, **kw: (True, "2 passed"))
    monkeypatch.setattr(auditor_ui_externa, "auditar_ui_proyecto", lambda *a, **kw: [])

    res_ext = auditor.ejecutar_auto_auditoria(
        ruta_app=str(ext_dir),
        incluir_ui=True,
    )
    assert res_ext["resumen_ia"] == ""
    assert any(c["nombre"] == "estructura_proyecto" and not c["ok"] for c in res_ext["checks"])

def test_auditor_ui_externa_prefijos_dinamicos_y_css_muerto(tmp_path: Path) -> None:
    """Verifica que prefijos dinamicos en template literals cuenten como usados y CSS muerto real siga fallando."""
    (tmp_path / "estilos.css").write_text(
        ".pieza-c-acento { color: #fff; }\n"
        ".aviso-exito { color: #0f0; }\n"
        ".clase-muerta-real { display: none; }\n"
        "#id-muerto-real { margin: 0; }\n",
        encoding="utf-8",
    )
    (tmp_path / "Vista.tsx").write_text(
        "export function Vista({ k, tipo }: { k: string; tipo: string }) {\n"
        "  return <div className={`pieza-c-${k} aviso-${tipo}`}>ok</div>;\n"
        "}\n",
        encoding="utf-8",
    )
    checks = {c["nombre"]: c for c in auditor_ui_externa.auditar_ui_proyecto(tmp_path)}
    assert checks["ui_css_muerto"]["ok"] is False
    detalle = checks["ui_css_muerto"]["detalle"]
    assert "clase-muerta-real" in detalle
    assert "pieza-c-acento" not in detalle
    assert "aviso-exito" not in detalle


def test_auditor_ui_externa_ignora_route_tanstack_router(tmp_path: Path) -> None:
    """Verifica que export const Route = createFileRoute/createRootRoute no cuente como componente duplicado."""
    (tmp_path / "__root.tsx").write_text(
        "export const Route = createRootRoute({ component: Raiz })\nfunction Raiz() { return <div /> }\n",
        encoding="utf-8",
    )
    (tmp_path / "a.tsx").write_text(
        "export const Route = createFileRoute('/a')({ component: A })\nfunction A() { return <div /> }\n",
        encoding="utf-8",
    )
    (tmp_path / "b.tsx").write_text(
        "export const Route = createFileRoute('/b')({ component: B })\nfunction B() { return <div /> }\n",
        encoding="utf-8",
    )
    checks = {c["nombre"]: c for c in auditor_ui_externa.auditar_ui_proyecto(tmp_path)}
    assert checks["ui_duplicados_jsx"]["ok"] is True

def test_servidor_mcp_despacho_y_stdio(monkeypatch, tmp_path: Path) -> None:
    """Cubre despacho JSON-RPC, ejecutores locales, errores y bucle stdio MCP."""
    db_tmp = tmp_path / "mcp.db"
    base_datos.inicializar_bd(db_tmp)
    monkeypatch.setattr(rutas, "DB_PATH", db_tmp)

    res_p = servidor_mcp._ejecutor_base_local("obtener_config_mcp_clientes", {})
    assert res_p is not None and res_p["ok"] is True
    assert "gemini_cli" in res_p and "claude_desktop" in res_p
    assert servidor_mcp._ejecutor_base_local("otra", {}) is None

    assert servidor_mcp.ejecutar_herramienta_mcp("no_existe")["ok"] is False
    # Motor desactivado
    monkeypatch.setattr(servidor_mcp, "_cargar_estado_motores_mcp", lambda: {"referentes": False})
    assert "desactivado" in servidor_mcp.ejecutar_herramienta_mcp("analizar_referente", {"referente_id": 1})["error"]

    monkeypatch.setattr(servidor_mcp, "_cargar_estado_motores_mcp", lambda: {"referentes": True, "general": True, "codigo": True})
    assert servidor_mcp.ejecutar_herramienta_mcp("obtener_config_mcp_clientes")["ok"] is True
    assert servidor_mcp.ejecutar_herramienta_mcp("explorar_proyecto", {}, ejecutores={"explorar_proyecto": lambda _a: "ok_str"})["resultado"] == "ok_str"
    assert servidor_mcp.ejecutar_herramienta_mcp(
        "explorar_proyecto",
        {},
        ejecutores={"explorar_proyecto": lambda _a: (_ for _ in ()).throw(ValueError("boom"))},
    )["ok"] is False
    assert servidor_mcp.ejecutar_herramienta_mcp("analizar_referente", {"referente_id": 1})["ok"] is False

    # JSON-RPC
    assert servidor_mcp.manejar_mensaje_mcp("invalido")["error"]["code"] == -32600  # type: ignore[arg-type]
    assert servidor_mcp.manejar_mensaje_mcp({"jsonrpc": "2.0", "method": "initialize", "id": 1})["result"]["serverInfo"]["name"] == "map_coding_mcp"
    assert servidor_mcp.manejar_mensaje_mcp({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    assert len(servidor_mcp.manejar_mensaje_mcp({"jsonrpc": "2.0", "method": "tools/list", "id": 2})["result"]["tools"]) > 0
    assert servidor_mcp.manejar_mensaje_mcp({"jsonrpc": "2.0", "method": "tools/call", "id": 3, "params": {}})["error"]["code"] == -32602
    assert servidor_mcp.manejar_mensaje_mcp({"jsonrpc": "2.0", "method": "tools/call", "id": 4, "params": {"name": "obtener_config_mcp_clientes", "arguments": {}}})["result"]["isError"] is False
    assert servidor_mcp.manejar_mensaje_mcp({"jsonrpc": "2.0", "method": "metodo/raro", "id": 5})["error"]["code"] == -32601

    # stdio loop
    entrada = io.StringIO('\n{"jsonrpc":"2.0","method":"notifications/x"}\n{bad_json\n{"jsonrpc":"2.0","method":"initialize","id":9}\n')
    salida = io.StringIO()
    monkeypatch.setattr(sys, "stdin", entrada)
    monkeypatch.setattr(sys, "stdout", salida)
    servidor_mcp.ejecutar_stdio_mcp()
    lineas_out = [json.loads(ln) for ln in salida.getvalue().strip().splitlines()]
    assert len(lineas_out) == 2
    assert lineas_out[0]["error"]["code"] == -32700
    assert lineas_out[1]["id"] == 9

def test_explorador_seguro_y_edicion(monkeypatch, tmp_path: Path) -> None:
    """Cubre validacion de rutas, archivos sensibles, diffs y selector de carpeta mockeado."""
    with pytest.raises(ValueError):
        explorador._resolver_raiz(str(tmp_path / "no_existe"))

    assert explorador._es_archivo_sensible(Path(".env.local")) is True
    assert explorador._es_archivo_sensible(Path("datos.db")) is True
    assert explorador.validar_carpeta_proyecto("")["valida"] is False
    assert explorador.validar_carpeta_proyecto(str(tmp_path / "inexistente"))["valida"] is False
    assert explorador.validar_carpeta_proyecto(str(tmp_path))["valida"] is True

    monkeypatch.setattr(rutas, "RAIZ", tmp_path)
    assert explorador._leer_claves_env_example() == []
    (tmp_path / ".env").write_text("MI_CLAVE=valor\n", encoding="utf-8")
    assert "MI_CLAVE" in explorador._leer_claves_env_presentes()

    # Diffs y edicion
    assert explorador.generar_diff_archivo(str(tmp_path), ".env", contenido_nuevo="x")["ok"] is False
    assert explorador.generar_diff_archivo(str(tmp_path), "no.py", buscar="a", reemplazar="b")["ok"] is False
    grande = tmp_path / "grande.txt"
    grande.write_bytes(b"a" * (explorador._MAX_BYTES_EDICION + 10))
    assert explorador.generar_diff_archivo(str(tmp_path), "grande.txt", buscar="a", reemplazar="b")["ok"] is False

    archivo = tmp_path / "demo.txt"
    archivo.write_text("hola mundo", encoding="utf-8")
    res_sin = explorador.aplicar_edicion_archivo(str(tmp_path), "demo.txt", buscar="hola", reemplazar="hola")
    assert res_sin["ok"] is True and res_sin["aplicado"] is False

    # Selector nativo con tkinter mockeado y fallback powershell
    fake_fd = types.SimpleNamespace(askdirectory=lambda **_kw: str(tmp_path))
    fake_tk = types.SimpleNamespace(
        TclError=RuntimeError,
        Tk=lambda: types.SimpleNamespace(withdraw=lambda: None, attributes=lambda *_a: None, destroy=lambda: None),
        filedialog=fake_fd,
    )
    monkeypatch.setitem(sys.modules, "tkinter", fake_tk)
    monkeypatch.setitem(sys.modules, "tkinter.filedialog", fake_fd)
    assert explorador.elegir_carpeta_nativa(str(tmp_path))["ruta"] == str(tmp_path.resolve())

    def _tk_roto():
        raise RuntimeError("sin display")

    fake_tk.Tk = _tk_roto
    monkeypatch.setattr(explorador.platform, "system", lambda: "Windows")
    monkeypatch.setattr(
        explorador.subprocess,
        "run",
        lambda *a, **kw: subprocess.CompletedProcess(a[0], 0, stdout=str(tmp_path), stderr=""),
    )
    assert explorador.elegir_carpeta_nativa()["existe"] is True

def test_ingestor_referentes_mockeado(monkeypatch, tmp_path: Path) -> None:
    """Cubre serializacion, analisis git/web, templates extraidos y Playwright mockeado."""
    db_tmp = tmp_path / "ref.db"
    base_datos.inicializar_bd(db_tmp)
    monkeypatch.setattr(rutas, "REFERENTES_CACHE", tmp_path / "cache")
    monkeypatch.setattr(rutas, "CAPTURAS_REFERENTES", tmp_path / "capturas")

    ser = ingestor._serializar_referente({"resumen_json": "{bad", "etiquetas_json": "{bad"})
    assert ser["resumen"] == {} and ser["etiquetas"] == []

    with pytest.raises(LookupError):
        ingestor.actualizar_referente(999, guardado=True, db_path=db_tmp)
    with pytest.raises(FileNotFoundError):
        ingestor.escanear_directorio_local(tmp_path / "no_dir")

    assert ingestor._rgb_a_hex("rgba(0, 0, 0, 0)") is None
    assert ingestor._rgb_a_hex("invalido") is None

    # Analizar git con fallo y exito mockeados
    ref_git = ingestor.registrar_referente("Repo", "https://github.com/org/demo.git", tipo="git", db_path=db_tmp)
    monkeypatch.setattr(ingestor.subprocess, "run", lambda *a, **kw: (_ for _ in ()).throw(OSError("no git")))
    res_git_fail = ingestor.analizar_referente(ref_git["id"], db_path=db_tmp)
    assert res_git_fail["estado"] == "pendiente_red"

    def _git_clone_ok(cmd, **_kw):
        destino = Path(cmd[-1])
        destino.mkdir(parents=True, exist_ok=True)
        (destino / "index.html").write_text("<section class='hero'></section>", encoding="utf-8")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(ingestor.subprocess, "run", _git_clone_ok)
    res_git_ok = ingestor.analizar_referente(ref_git["id"], db_path=db_tmp)
    assert res_git_ok["estado"] == "analizado"

    # Analizar origen invalido y web con error
    ref_bad = ingestor.registrar_referente("Bad", "ftp://invalido", tipo="web", db_path=db_tmp)
    assert ingestor.analizar_referente(ref_bad["id"], db_path=db_tmp)["estado"] == "pendiente_red"

    ref_web = ingestor.registrar_referente("Web", "https://ejemplo.com", tipo="web", db_path=db_tmp)
    monkeypatch.setattr(ingestor, "capturar_sitio_web", lambda *_a, **_kw: {"colores": ["#FFFFFF"], "captura_archivo": "c.png"})
    assert ingestor.analizar_referente(ref_web["id"], db_path=db_tmp)["estado"] == "analizado"

    # Playwright mockeado para extraer_template_web
    class _PaginaMock:
        def goto(self, *_a, **_kw):
            return None

        def evaluate(self, js):
            if "getComputedStyle" in js:
                return {"col": {"rgb(255, 255, 255)": 3}, "fue": {"Inter": 2}, "sec": {"header": 1}, "pat": {"grid": 1}, "titulo": "Demo"}
            return {"titulo": "Demo", "html": "<header><button>Go</button></header>", "css": ":root{--a:1}", "js": ""}

        def screenshot(self, path, full_page=False):
            Path(path).write_bytes(b"png")

    class _NavMock:
        def new_page(self, **_kw):
            return _PaginaMock()

        def close(self):
            return None

    class _SyncPwMock:
        def __enter__(self):
            return types.SimpleNamespace(chromium=types.SimpleNamespace(launch=lambda **_kw: _NavMock()))

        def __exit__(self, *_a):
            return None

    monkeypatch.setitem(sys.modules, "playwright.sync_api", types.SimpleNamespace(sync_playwright=lambda: _SyncPwMock()))
    with pytest.raises(ValueError):
        ingestor.extraer_template_web("http://localhost:3000")

    tpl = ingestor.extraer_y_guardar_template("https://ejemplo.com/tpl", db_path=db_tmp)
    assert tpl["titulo"] if "titulo" in tpl else tpl["nombre"] == "Demo"
    assert ingestor.obtener_template_extraido(tpl["id"], db_path=db_tmp)["id"] == tpl["id"]
    assert ingestor.eliminar_template_extraido(tpl["id"], db_path=db_tmp)["eliminado"] is True
    with pytest.raises(LookupError):
        ingestor.obtener_template_extraido(tpl["id"], db_path=db_tmp)
    with pytest.raises(LookupError):
        ingestor.eliminar_template_extraido(tpl["id"], db_path=db_tmp)
    with pytest.raises(ValueError):
        ingestor.extraer_y_guardar_template("", db_path=db_tmp)
    with pytest.raises(ValueError):
        ingestor.extraer_y_guardar_template("ftp://mal.com", db_path=db_tmp)


def test_migrar_bd_legado_con_wal(tmp_path: Path) -> None:
    """Migra map_studio.db (y sus auxiliares WAL/SHM) a map_coding.db si no existe."""
    import sqlite3
    from Backend import base_datos

    legado = tmp_path / "map_studio.db"
    conn = sqlite3.connect(legado)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("CREATE TABLE demo (id INTEGER PRIMARY KEY, valor TEXT);")
    conn.execute("INSERT INTO demo (valor) VALUES ('persistido');")
    conn.commit()
    conn.close()
    (tmp_path / "map_studio.db-wal").write_bytes(b"")
    (tmp_path / "map_studio.db-shm").write_bytes(b"")

    destino = tmp_path / "map_coding.db"
    base_datos.inicializar_bd(destino)

    assert destino.exists()
    assert not legado.exists()
    assert not (tmp_path / "map_studio.db-wal").exists()
    assert not (tmp_path / "map_studio.db-shm").exists()
    with base_datos.obtener_conexion(destino) as conn_nueva:
        fila = conn_nueva.execute("SELECT valor FROM demo").fetchone()
        assert fila is not None and fila["valor"] == "persistido"

