"""Tests de rendimiento frontend y backend para el Examen PISA en Modulos.Auditoria.examen_pisa."""

from __future__ import annotations

from pathlib import Path

from Modulos.Auditoria import examen_pisa


def _por_id(raiz: Path) -> dict[str, dict]:
    resultado = examen_pisa.ejecutar_examen_pisa(raiz)
    return {pregunta["id"]: pregunta for pregunta in resultado["preguntas"]}


def test_rendimiento_front_sin_capa_frontend_aprueba(tmp_path: Path) -> None:
    proyecto = tmp_path / "solo_back"
    (proyecto / "Backend").mkdir(parents=True)
    (proyecto / "Backend" / "servicio.py").write_text("def sumar(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")

    preguntas = _por_id(proyecto)
    assert preguntas["front_carga_diferida"]["aprobado"] is True
    assert preguntas["front_optimizacion_assets_y_imports"]["aprobado"] is True


def test_rendimiento_front_con_carga_diferida_y_assets_limpios(tmp_path: Path) -> None:
    proyecto = tmp_path / "front_optimo"
    (proyecto / "Ui" / "Src").mkdir(parents=True)
    (proyecto / "Ui" / "public").mkdir(parents=True)
    (proyecto / "Ui" / "Src" / "App.tsx").write_text(
        "import { Suspense, lazy } from 'react';\n"
        "import debounce from 'lodash/debounce';\n"
        "const Vista = lazy(() => import('./Vista'));\n"
        "export function App() {\n"
        "  void debounce;\n"
        "  return <Suspense fallback={null}><Vista /><img src='/logo.png' loading='lazy' alt='logo' /></Suspense>;\n"
        "}\n",
        encoding="utf-8",
    )
    (proyecto / "Ui" / "public" / "logo.png").write_bytes(b"x" * 1024)

    preguntas = _por_id(proyecto)
    assert preguntas["front_carga_diferida"]["aprobado"] is True
    assert any("App.tsx:" in ev for ev in preguntas["front_carga_diferida"]["evidencia"])
    assert preguntas["front_optimizacion_assets_y_imports"]["aprobado"] is True
    assert preguntas["front_optimizacion_assets_y_imports"]["evidencia"] == []


def test_rendimiento_front_detecta_imports_pesados_y_asset_sobredimensionado(tmp_path: Path) -> None:
    proyecto_imports = tmp_path / "front_imports_pesados"
    (proyecto_imports / "Ui" / "Src").mkdir(parents=True)
    (proyecto_imports / "Ui" / "Src" / "App.tsx").write_text(
        "import _ from 'lodash';\n"
        "import moment from 'moment';\n"
        "export const hoy = () => moment().format(_.trim(' YYYY '));\n",
        encoding="utf-8",
    )

    preguntas_imp = _por_id(proyecto_imports)
    assert preguntas_imp["front_optimizacion_assets_y_imports"]["aprobado"] is False
    assert any("App.tsx:1" in ev for ev in preguntas_imp["front_optimizacion_assets_y_imports"]["evidencia"])
    assert any("App.tsx:2" in ev for ev in preguntas_imp["front_optimizacion_assets_y_imports"]["evidencia"])

    proyecto_asset = tmp_path / "front_asset_pesado"
    (proyecto_asset / "Ui" / "src" / "assets").mkdir(parents=True)
    (proyecto_asset / "Ui" / "src" / "App.tsx").write_text(
        "export function App() { return <main>Hola</main>; }\n",
        encoding="utf-8",
    )
    (proyecto_asset / "Ui" / "src" / "assets" / "hero.png").write_bytes(b"0" * (520 * 1024))

    preguntas_asset = _por_id(proyecto_asset)
    assert preguntas_asset["front_optimizacion_assets_y_imports"]["aprobado"] is False
    assert any("hero.png" in ev for ev in preguntas_asset["front_optimizacion_assets_y_imports"]["evidencia"])


def test_rendimiento_front_sin_carga_diferida_reprueba(tmp_path: Path) -> None:
    proyecto = tmp_path / "front_sin_lazy"
    (proyecto / "Ui" / "Src").mkdir(parents=True)
    (proyecto / "Ui" / "Src" / "App.tsx").write_text(
        "import { Panel } from './Panel';\n"
        "export function App() { return <Panel />; }\n",
        encoding="utf-8",
    )

    preguntas = _por_id(proyecto)
    assert preguntas["front_carga_diferida"]["aprobado"] is False
    assert preguntas["front_carga_diferida"]["evidencia"] == []


def test_rendimiento_back_sin_bd_aprueba_ambos_checks(tmp_path: Path) -> None:
    proyecto = tmp_path / "back_sin_bd"
    (proyecto / "Backend").mkdir(parents=True)
    (proyecto / "Backend" / "servicio.py").write_text(
        "# SELECT * FROM ignorado_en_comentario\n"
        "def calcular(x: int) -> int:\n"
        "    return x * 2\n",
        encoding="utf-8",
    )

    preguntas = _por_id(proyecto)
    assert preguntas["back_consultas_sin_select_asterisco"]["aprobado"] is True
    assert preguntas["back_consultas_sin_select_asterisco"]["evidencia"] == []
    assert preguntas["back_indices_o_paginacion"]["aprobado"] is True
    assert preguntas["back_indices_o_paginacion"]["evidencia"] == []


def test_rendimiento_back_detecta_select_asterisco_y_excluye_tests(tmp_path: Path) -> None:
    proyecto = tmp_path / "back_select_ast"
    (proyecto / "Backend").mkdir(parents=True)
    (proyecto / "Tests").mkdir(parents=True)
    (proyecto / "Backend" / "repo.py").write_text(
        "SQL = 'SELECT * FROM usuarios WHERE activo = 1'\n",
        encoding="utf-8",
    )
    (proyecto / "Tests" / "test_repo.py").write_text(
        "SQL_TEST = 'SELECT * FROM usuarios'\n",
        encoding="utf-8",
    )

    preguntas = _por_id(proyecto)
    assert preguntas["back_consultas_sin_select_asterisco"]["aprobado"] is False
    assert preguntas["back_consultas_sin_select_asterisco"]["evidencia"] == ["Backend/repo.py:1"]


def test_rendimiento_back_con_indices_y_limit_aprueba(tmp_path: Path) -> None:
    proyecto = tmp_path / "back_con_indices"
    (proyecto / "Backend").mkdir(parents=True)
    (proyecto / "Backend" / "esquema.sql").write_text(
        "CREATE TABLE usuarios (id INTEGER PRIMARY KEY, correo TEXT);\n"
        "CREATE INDEX idx_usuarios_correo ON usuarios(correo);\n",
        encoding="utf-8",
    )
    (proyecto / "Backend" / "repo.py").write_text(
        "Q = 'SELECT id, correo FROM usuarios LIMIT 20'\n",
        encoding="utf-8",
    )

    preguntas = _por_id(proyecto)
    assert preguntas["back_consultas_sin_select_asterisco"]["aprobado"] is True
    assert preguntas["back_indices_o_paginacion"]["aprobado"] is True
    assert any("esquema.sql:2" in ev for ev in preguntas["back_indices_o_paginacion"]["evidencia"])


def test_rendimiento_back_sin_indices_con_create_table_reprueba(tmp_path: Path) -> None:
    proyecto = tmp_path / "back_sin_indices"
    (proyecto / "Backend").mkdir(parents=True)
    (proyecto / "Backend" / "esquema.sql").write_text(
        "CREATE TABLE pedidos (id INTEGER PRIMARY KEY, total REAL);\n",
        encoding="utf-8",
    )

    preguntas = _por_id(proyecto)
    assert preguntas["back_indices_o_paginacion"]["aprobado"] is False
    assert preguntas["back_indices_o_paginacion"]["evidencia"] == []

