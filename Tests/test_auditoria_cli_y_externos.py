"""Pruebas unitarias para CLI de Auditoria, exclusion de artefactos, frameworks y normalizacion de Sello."""

import json
import os
from pathlib import Path
from unittest.mock import patch

from Modulos.Auditoria import __main__ as cli_auditoria
from Modulos.Auditoria import auditor, auditor_ui_externa
from Modulos.Auditoria.sello import evaluar_sello

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "sello"


def test_evaluar_sello_normaliza_nivel_regla_id_y_titulo(tmp_path: Path) -> None:
    bueno = evaluar_sello(FIXTURES / "proyecto_cuidado")
    assert bueno["nivel"] is not None
    assert bueno["nivel"] == "aprobado"

    (tmp_path / "estilos.css").write_text(".card { color: #ff0000; }", encoding="utf-8")
    malo = evaluar_sello(tmp_path)
    assert malo["nivel"] == "piso"
    assert malo["hallazgos"]
    for h in malo["hallazgos"]:
        assert h["id"]
        assert h["regla_id"] == h["id"]
        assert h["titulo"]
        assert h["descripcion"] == h["titulo"]


def test_ignora_artefactos_minificados_galeria_y_gitignore(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text("generados/\n*.bundle.css\n", encoding="utf-8")
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "app-a1b2c3d4.css").write_text(".muerta { color: #123456; }", encoding="utf-8")
    (tmp_path / "galeria").mkdir()
    (tmp_path / "galeria" / "vista.css").write_text(".galeria_muerta { color: #123456; }", encoding="utf-8")
    (tmp_path / "generados").mkdir()
    (tmp_path / "generados" / "out.css").write_text(".gen_muerta { color: #123456; }", encoding="utf-8")
    (tmp_path / "vendor.min.css").write_text(".min_muerta { color: #123456; }", encoding="utf-8")
    (tmp_path / "tema.bundle.css").write_text(".bundle_muerta { color: #123456; }", encoding="utf-8")
    (tmp_path / "index-B2x9kL1a.css").write_text(".hash_muerta { color: #123456; }", encoding="utf-8")

    (tmp_path / "base.css").write_text(
        ":root { --ok: #0d043a; }\n.activa { color: var(--ok); }\n",
        encoding="utf-8",
    )
    (tmp_path / "App.tsx").write_text(
        'export function App() { return <div className="activa">Ok</div>; }\n',
        encoding="utf-8",
    )

    ui_res = auditor_ui_externa.ejecutar_auditoria_ui(ruta_app=str(tmp_path))
    assert ui_res["css_muerto"]["archivos_css"] == 1
    assert ui_res["css_muerto"]["total_muertos"] == 0

    sello_res = evaluar_sello(tmp_path)
    ids = {h["regla_id"] for h in sello_res["hallazgos"]}
    assert "P01" not in ids


def test_excluye_exports_convencion_frameworks_en_duplicados(tmp_path: Path) -> None:
    ruta_a = tmp_path / "routes" / "a.tsx"
    ruta_b = tmp_path / "routes" / "b.tsx"
    ruta_a.parent.mkdir(parents=True)

    contenido = """
    export const Route = createFileRoute('/a')({ component: VistaA });
    export async function loader() { return null; }
    export async function action() { return null; }
    export const meta = () => [];
    export const links = () => [];
    export const headers = () => ({});
    export const metadata = {};
    export async function generateMetadata() { return {}; }
    export function ErrorBoundary() { return <div>Error</div>; }
    export function HydrateFallback() { return <div>Cargando</div>; }
    """
    ruta_a.write_text(contenido + "\nexport function VistaA() { return <main>A</main>; }\n", encoding="utf-8")
    ruta_b.write_text(contenido + "\nexport function VistaB() { return <section>B</section>; }\n", encoding="utf-8")

    ui_res = auditor_ui_externa.ejecutar_auditoria_ui(ruta_app=str(tmp_path))
    assert ui_res["duplicados_jsx"]["nombres_repetidos"] == []


def test_ui_build_externo_sin_node_modules_y_pytest_externo(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text('{"name": "demo"}', encoding="utf-8")
    (tmp_path / "tests").mkdir()

    with patch("Modulos.Auditoria.auditor._correr", return_value=(False, "ModuleNotFoundError: No module named 'x'")):
        res = auditor.ejecutar_auto_auditoria(incluir_ui=True, ruta_app=str(tmp_path))

    checks = {c["nombre"]: c for c in res["checks"]}
    assert checks["ui_build_externo"]["ok"] is False
    assert "npm ci" in checks["ui_build_externo"]["detalle"]
    assert checks["pytest_externo"]["ok"] is False
    assert "ModuleNotFoundError" in checks["pytest_externo"]["detalle"]

    # Si existe .venv propio, se usa su Python
    py_venv = (
        tmp_path / ".venv" / "Scripts" / "python.exe"
        if os.name == "nt"
        else tmp_path / ".venv" / "bin" / "python"
    )
    py_venv.parent.mkdir(parents=True)
    py_venv.write_text("", encoding="utf-8")
    llamadas: list[list[str] | str] = []

    def _fake_correr(cmd, cwd, timeout, shell=False):
        llamadas.append(cmd)
        return True, "1 passed"

    with patch("Modulos.Auditoria.auditor._correr", side_effect=_fake_correr):
        auditor.ejecutar_auto_auditoria(incluir_ui=False, ruta_app=str(tmp_path))

    assert any(isinstance(c, list) and str(py_venv) in c[0] for c in llamadas)


def test_cli_auditoria_json_sin_ui_y_estricto(tmp_path: Path, capsys) -> None:
    (tmp_path / "estilos.css").write_text(".card { color: #ff0000; }", encoding="utf-8")

    code_diag = cli_auditoria.main([str(tmp_path), "--json", "--sin-ui"])
    assert code_diag == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["ok"] is False
    assert salida["sello"]["nivel"] == "piso"
    assert "auditoria" in salida

    code_estricto = cli_auditoria.main([str(tmp_path), "--sin-ui", "--estricto"])
    assert code_estricto == 1

    code_invalido = cli_auditoria.main([str(tmp_path / "no_existe")])
    assert code_invalido == 2
