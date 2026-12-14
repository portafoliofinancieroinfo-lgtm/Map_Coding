"""Pruebas de la Fase 4: extraccion UX/interaccion y propuestas modulares por capas."""

from __future__ import annotations

import json
from pathlib import Path

from Api import cli_front
from Modulos.Referentes import analisis_visual, tokens


_HTML_REFERENTE_RICO = """
<!DOCTYPE html>
<html lang="es">
<head>
  <style>
    :root { --color-primario: #206FE3; --fondo: #0D043A; }
    body { background: #0D043A; color: #FFFFFF; font-family: 'Space Grotesk', sans-serif; }
    .topbar { position: sticky; top: 0; display: flex; gap: 8px; padding: 8px; }
    .card { transition: transform 150ms ease; padding: 14px; }
    .card:hover { transform: translateY(-2px); }
    .btn-primary:focus-visible { outline: 2px solid #F9AFED; }
    .btn-primary:focus { opacity: 0.95; }
    @keyframes pulso { from { opacity: 0.6; } to { opacity: 1; } }
  </style>
</head>
<body>
  <nav class="topbar" role="navigation">
    <input type="search" class="search-input" placeholder="Filtrar modulos" />
    <button class="btn-primary">Crear</button>
  </nav>
  <section class="hero"><h1>Panel Creativo</h1></section>
  <div class="tabs" role="tablist">
    <button role="tab" aria-selected="true">Resumen</button>
    <button role="tab" aria-selected="false">Metricas</button>
  </div>
  <main class="grid bento">
    <article class="card"><h2>KPI</h2><button>Ver</button></article>
    <form class="formulario"><input type="text" /><button type="submit">Guardar</button></form>
  </main>
  <dialog class="modal" role="dialog"><p>Confirmar</p></dialog>
  <footer>Pie</footer>
</body>
</html>
"""


def test_extraccion_interaccion_ux_en_directorio_y_archivo(tmp_path: Path) -> None:
    """escanear_directorio_local conserva campos previos y agrega interaccion_ux completa."""
    carpeta = tmp_path / "ref_ux"
    carpeta.mkdir()
    archivo_html = carpeta / "index.html"
    archivo_html.write_text(_HTML_REFERENTE_RICO, encoding="utf-8")

    res_dir = analisis_visual.escanear_directorio_local(carpeta)
    for clave in ("ruta", "archivos_analizados", "colores", "variables_css", "fuentes", "patrones", "secciones"):
        assert clave in res_dir
    assert res_dir["archivos_analizados"] == 1
    assert "#0D043A" in res_dir["colores"]

    ux = res_dir["interaccion_ux"]
    for seccion in ("navegacion", "hero", "cards", "tabs", "formularios", "modales", "cta", "footer"):
        assert seccion in ux["jerarquia_secciones"]
    for estado in ("hover", "focus", "focus-visible", "transiciones", "animaciones"):
        assert estado in ux["estados_detectados"]
    assert ux["densidad_ritmo"]["nivel"] in ("compacta", "equilibrada", "amplia")
    assert ux["densidad_ritmo"]["ritmo_visual"] == "modular_tarjetas"
    assert ux["densidad_ritmo"]["controles_interactivos"] >= 5
    for patron in (
        "navegacion_sticky",
        "busqueda_y_filtros",
        "pestanas_y_vistas",
        "formularios_inline",
        "modales_y_drawers",
        "feedback_microinteraccion",
    ):
        assert patron in ux["patrones_interaccion"]

    # Tambien soporta escaneo directo de un archivo HTML individual
    res_archivo = analisis_visual.escanear_directorio_local(archivo_html)
    assert res_archivo["archivos_analizados"] == 1
    assert res_archivo["interaccion_ux"] == ux


def test_proponer_rediseno_por_capas_y_frontends_interactivos() -> None:
    """Devuelve 3 capas (tokens_css, componentes_base, pantalla_html) + mejoras visuales seguras."""
    ux_extraido = analisis_visual.extraer_interaccion_ux(_HTML_REFERENTE_RICO)
    referentes = [
        {
            "id": 1,
            "nombre": "RefUX",
            "contexto_app": "herramienta_dev",
            "resumen": {
                "colores": ["#0D043A", "#141B3A", "#206FE3", "#F9AFED", "#FFFFFF"],
                "fuentes": ["Space Grotesk", "Inter", "JetBrains Mono"],
                "patrones": ["grid", "bento", "hero"],
                "secciones": ["nav", "section", "main", "footer"],
                "interaccion_ux": ux_extraido,
            },
        }
    ]

    prop_capas = tokens.proponer_rediseno_por_capas(
        contexto_app="herramienta_dev",
        referentes=referentes,
        nombre_app="Map<Coding>",
        tema="oscuro",
    )
    assert prop_capas["estado"] == "borrador"
    assert prop_capas["html"] == prop_capas["html_preview"]
    assert "capas" in prop_capas
    capas = prop_capas["capas"]
    assert ":root {" in capas["tokens_css"]
    assert "--color-primario:" in capas["tokens_css"]
    assert isinstance(capas["componentes_base"]["css"], str)
    assert len(capas["componentes_base"]["piezas"]) >= 4
    assert capas["pantalla_html"] == prop_capas["html"]
    assert "<script" not in capas["pantalla_html"].lower()
    assert "onclick=" not in capas["pantalla_html"].lower()
    assert "Map&lt;Coding&gt;" in capas["pantalla_html"]
    assert len(prop_capas["mejoras_visuales"]) >= 3
    assert prop_capas["referentes_ux"]["referentes_con_ux"] == 1

    lote = tokens.proponer_frontends_interactivos(
        contexto_app="herramienta_dev",
        referentes=referentes,
        nombre_app="DemoApp",
    )
    assert len(lote["propuestas"]) == 3
    assert lote["referentes_ux"]["referentes_con_ux"] == 1
    assert len(lote["resumen_mejoras_visuales"]) >= 3
    for prop in lote["propuestas"]:
        assert set(prop["capas"].keys()) == {"tokens_css", "componentes_base", "pantalla_html"}
        assert len(prop["mejoras_visuales"]) >= 3


def test_cli_front_expone_interaccion_ux_y_propuestas_por_capas_en_json(capsys, tmp_path: Path) -> None:
    """referentes analizar --json y proponer --json exponen interaccion_ux y capas."""
    carpeta_ref = tmp_path / "ref_cli_ux"
    carpeta_ref.mkdir()
    (carpeta_ref / "landing.html").write_text(_HTML_REFERENTE_RICO, encoding="utf-8")

    assert cli_front.main(
        [
            "referentes",
            "crear",
            "--nombre",
            "RefCliUX",
            "--origen",
            str(carpeta_ref),
            "--tipo",
            "local",
            "--contexto-app",
            "herramienta_dev",
            "--sin-auto-extraer",
            "--json",
        ]
    ) == 0
    creado = json.loads(capsys.readouterr().out)
    ref_id = creado["referente"]["id"]

    try:
        assert cli_front.main(["referentes", "analizar", str(ref_id), "--json"]) == 0
        analizado = json.loads(capsys.readouterr().out)
        assert analizado["estado"] == "analizado"
        assert "interaccion_ux" in analizado["resumen"]
        assert "hero" in analizado["resumen"]["interaccion_ux"]["jerarquia_secciones"]

        assert cli_front.main(
            ["proponer", "--contexto-app", "herramienta_dev", "--nombre-app", "CliDemo", "--json"]
        ) == 0
        propuesto = json.loads(capsys.readouterr().out)
        assert "referentes_ux" in propuesto
        assert "resumen_mejoras_visuales" in propuesto
        assert len(propuesto["propuestas"]) == 3
        for item in propuesto["propuestas"]:
            assert "capas" in item
            assert "tokens_css" in item["capas"]
            assert "componentes_base" in item["capas"]
            assert "pantalla_html" in item["capas"]
            assert "mejoras_visuales" in item
    finally:
        cli_front.main(["referentes", "eliminar", str(ref_id), "--json"])
        capsys.readouterr()
