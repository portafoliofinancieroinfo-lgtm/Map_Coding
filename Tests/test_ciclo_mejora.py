"""Pruebas del ciclo completo de Fase 6: conservacion, edicion segura, propuestas y Sello."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from Api import cli
from Backend import rutas
from Modulos.Codigo import explorador
from Modulos.Mundo import conservacion


def _correr_cli(capsys, argv: list[str]) -> tuple[int, dict]:
    rc = cli.main([*argv, "--json"])
    salida = capsys.readouterr()
    texto = salida.out.strip() or salida.err.strip()
    return rc, json.loads(texto)


def _crear_app_inicial(app_dir: Path) -> None:
    app_dir.mkdir(parents=True, exist_ok=True)
    (app_dir / "estilos.css").write_text(
        ".tarjeta { color: #123456; background: #abcdef; transition: all 0.2s; }\n"
        "button { outline: none; }\n",
        encoding="utf-8",
    )
    (app_dir / "App.tsx").write_text(
        "export function App() {\n"
        "  const enviar = async () => {\n"
        "    await fetch('/api/proyectos/resumen');\n"
        "  };\n"
        "  return (\n"
        "    <main className=\"tarjeta\">\n"
        "      <h1>Panel de Control</h1>\n"
        "      <a href=\"/inicio\">Inicio</a>\n"
        "      <form onSubmit={enviar}>\n"
        "        <input id=\"campo-nombre\" name=\"nombre\" type=\"text\" />\n"
        "        <button type=\"submit\" onClick={enviar}>Guardar</button>\n"
        "      </form>\n"
        "    </main>\n"
        "  );\n"
        "}\n",
        encoding="utf-8",
    )


def test_ciclo_completo_e2e(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    """E2E: instantanea antes -> edicion con diff y copia -> verificar ok -> sello sube."""
    monkeypatch.setattr(rutas, "DATOS", tmp_path / "datos_estudio")
    app_dir = tmp_path / "mi_app"
    _crear_app_inicial(app_dir)

    _, sello_antes = _correr_cli(capsys, ["auditoria", "sello", "--ruta-app", str(app_dir)])
    assert "puntaje" in sello_antes

    rc_snap, snap = _correr_cli(
        capsys,
        [
            "mundo",
            "conservar-instantanea",
            "--proyecto-ruta",
            str(app_dir),
            "--archivos",
            "App.tsx",
            "--etapa",
            "antes",
            "--grupo",
            "rediseno-1",
        ],
    )
    assert rc_snap == 0 and snap["ok"] is True
    huella = snap["archivos"][0]["huella"]
    assert "/inicio" in huella["enlaces"]
    assert "nombre" in huella["campos"]
    assert "onSubmit" in huella["handlers"] and "onClick" in huella["handlers"]
    assert "Panel de Control" in huella["encabezados"]
    assert "/api/proyectos/resumen" in huella["llamadas_api"]

    rc_css, edit_css = _correr_cli(
        capsys,
        [
            "codigo",
            "editar",
            "--ruta-app",
            str(app_dir),
            "--ruta-relativa",
            "estilos.css",
            "--contenido-nuevo",
            (
                ":root { --texto: #123456; --fondo: #abcdef; }\n"
                ".tarjeta { color: var(--texto); background: var(--fondo); transition: opacity 0.2s; }\n"
                "button:focus-visible { outline: 2px solid currentColor; }\n"
                "@media (prefers-reduced-motion: reduce) { .tarjeta { transition: none; } }\n"
            ),
        ],
    )
    assert rc_css == 0 and edit_css["ok"] is True
    assert edit_css["aplicado"] is True
    assert "--- a/estilos.css" in edit_css["diff"]
    assert edit_css["copia_ruta"]
    assert Path(edit_css["copia_ruta"]).is_file()

    rc_tsx, edit_tsx = _correr_cli(
        capsys,
        [
            "codigo",
            "editar",
            "--ruta-app",
            str(app_dir),
            "--ruta-relativa",
            "App.tsx",
            "--buscar",
            '<main className="tarjeta">',
            "--reemplazar",
            '<main className="tarjeta tarjeta-refinada">',
        ],
    )
    assert rc_tsx == 0 and edit_tsx["ok"] is True and edit_tsx["aplicado"] is True
    assert Path(edit_tsx["copia_ruta"]).is_file()

    rc_verif, verif = _correr_cli(
        capsys,
        ["mundo", "conservar-verificar", "--proyecto-ruta", str(app_dir), "--grupo", "rediseno-1"],
    )
    assert rc_verif == 0 and verif["ok"] is True
    assert verif["perdidos"] == []
    assert verif["total_perdidos"] == 0

    _, sello_despues = _correr_cli(capsys, ["auditoria", "sello", "--ruta-app", str(app_dir)])
    assert "puntaje" in sello_despues
    assert sello_despues["puntaje"] > sello_antes["puntaje"]


def test_conservacion_falla_y_exonera_retirados(tmp_path: Path, capsys) -> None:
    """Eliminar un href hace fallar verificar_conservacion salvo que se declare en retirados."""
    app_dir = tmp_path / "app_fallo"
    _crear_app_inicial(app_dir)

    conservacion.guardar_instantanea(
        proyecto_ruta=str(app_dir),
        archivos=["App.tsx"],
        etapa="antes",
        grupo="cambio-enlaces",
    )

    tsx = (app_dir / "App.tsx").read_text(encoding="utf-8")
    (app_dir / "App.tsx").write_text(
        tsx.replace('<a href="/inicio">Inicio</a>\n', ""),
        encoding="utf-8",
    )

    rc_fallo, fallo = _correr_cli(
        capsys,
        ["mundo", "conservar-verificar", "--proyecto-ruta", str(app_dir), "--grupo", "cambio-enlaces"],
    )
    assert rc_fallo == 1 and fallo["ok"] is False
    assert fallo["total_perdidos"] == 1
    assert fallo["perdidos"][0]["categoria"] == "enlaces"
    assert fallo["perdidos"][0]["valor"] == "/inicio"

    rc_exo, exonerado = _correr_cli(
        capsys,
        [
            "mundo",
            "conservar-verificar",
            "--proyecto-ruta",
            str(app_dir),
            "--grupo",
            "cambio-enlaces",
            "--retirados",
            "/inicio",
        ],
    )
    assert rc_exo == 0 and exonerado["ok"] is True
    assert exonerado["perdidos"] == []
    assert exonerado["total_perdidos"] == 0


@pytest.mark.parametrize(
    "ruta_bloqueada",
    [
        ".env",
        ".env.local",
        "Datos/x.txt",
        "datos/sub/archivo.db",
        ".git/config",
        "node_modules/x.js",
        "base.db",
        "../fuera.txt",
    ],
)
def test_seguridad_escritura_rechaza_rutas_prohibidas(
    tmp_path: Path, ruta_bloqueada: str
) -> None:
    """_resolver_archivo_editable y aplicar_edicion_archivo bloquean rutas sensibles y traversal."""
    app_dir = tmp_path / "proyecto_seguro"
    app_dir.mkdir(parents=True, exist_ok=True)

    res = explorador.aplicar_edicion_archivo(
        ruta_app=str(app_dir),
        ruta_relativa=ruta_bloqueada,
        contenido_nuevo="contenido malicioso",
    )
    assert res["ok"] is False
    assert "error" in res


def test_pantalla_proponer_cli_sanea_script(tmp_path: Path, capsys) -> None:
    """pantalla-proponer via CLI guarda propuesta eliminando <script> y eventos inline."""
    app_dir = tmp_path / "app_propuesta"
    app_dir.mkdir(parents=True, exist_ok=True)

    rc, res = _correr_cli(
        capsys,
        [
            "mapa",
            "pantalla-proponer",
            "--proyecto-ruta",
            str(app_dir),
            "--nombre",
            "Rediseno Hero",
            "--html",
            (
                '<section class="hero">'
                '<script>alert("xss")</script>'
                '<button onclick="hack()">Accion</button>'
                "<p>Contenido seguro</p>"
                "</section>"
            ),
            "--origen-archivo",
            "App.tsx",
            "--nota",
            "Propuesta limpia sin JS inline",
        ],
    )
    assert rc == 0 and res["ok"] is True
    propuesta = res["propuesta"]
    assert propuesta["titulo"] == "Rediseno Hero"
    assert "<script" not in propuesta["html_saneado"].lower()
    assert "onclick" not in propuesta["html_saneado"].lower()
    assert "Contenido seguro" in propuesta["html_saneado"]
