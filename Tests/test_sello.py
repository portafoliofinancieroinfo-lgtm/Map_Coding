"""Pruebas unitarias del motor del Sello de Originalidad."""

from pathlib import Path

from Api.servidor import enrutador
from Backend import base_datos, rutas
from Backend.colores import calcular_contraste_wcag
from Modulos.Auditoria.sello import (
    REGLAS_SELLO,
    comparar_referentes_sello,
    evaluar_sello,
)
from Modulos.Mcp import servidor_mcp
from Modulos.Mundo import decisiones, hallazgos, referentes
from Modulos.Referentes import tokens as ref_tokens
from Tests.test_api import ClienteEnProceso

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "sello"


def _crear_proyecto(tmp_path: Path, css: str = "", tsx: str = "", css_nombre: str = "estilos.css") -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    if css:
        (tmp_path / css_nombre).write_text(css, encoding="utf-8")
    if tsx:
        (tmp_path / "App.tsx").write_text(tsx, encoding="utf-8")
    return tmp_path


def _ids_hallazgos(res: dict) -> set[str]:
    return {h["id"] for h in res["hallazgos"]}


def test_reexport_contraste_wcag() -> None:
    assert ref_tokens.calcular_contraste_wcag is calcular_contraste_wcag
    res = calcular_contraste_wcag("#0D043A", "#FFFFFF")
    assert res["aa_normal"] is True
    assert res["ratio"] >= 15.0


def test_catalogo_reglas_y_pendientes_ia() -> None:
    ids = {r["id"] for r in REGLAS_SELLO}
    assert {"P01", "P08", "P09", "R01", "R09", "R10", "R11", "A01", "A04"} <= ids
    res = evaluar_sello(FIXTURES / "proyecto_cuidado")
    assert any(r["id"] == "P09" for r in res["pendientes_ia"])


def test_fixtures_reales() -> None:
    malo = evaluar_sello(FIXTURES / "plantilla_generica")
    bueno = evaluar_sello(FIXTURES / "proyecto_cuidado")
    assert malo["puntaje"] < 60, f"Esperado < 60, obtenido {malo['puntaje']}"
    assert bueno["puntaje"] > 85, f"Esperado > 85, obtenido {bueno['puntaje']}"
    assert bueno["ok"] is True


def test_exoneracion_solo_reflejo(tmp_path: Path) -> None:
    _crear_proyecto(
        tmp_path,
        css=".box { color: #ff0000; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); } .b { border-radius: 8px; } .c { border-radius: 8px; }",
        tsx='export function X() { return <div className="box">Todo en un solo lugar</div>; }',
    )
    base = evaluar_sello(tmp_path)
    assert "P01" in _ids_hallazgos(base)
    assert "R06" in _ids_hallazgos(base)

    ex = evaluar_sello(tmp_path, exoneradas={"R06": "Copy aprobado por marca", "P01": "Intento invalido"})
    assert "R06" not in _ids_hallazgos(ex)
    assert "P01" in _ids_hallazgos(ex)
    assert any(e["id"] == "R06" for e in ex["exonerados"])


def test_p01_colores_literales(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", css=".card { color: #123456; }")
    neg = _crear_proyecto(tmp_path / "neg", css=":root { --c: #123456; } .card { color: var(--c); }")
    assert "P01" in _ids_hallazgos(evaluar_sello(pos))
    assert "P01" not in _ids_hallazgos(evaluar_sello(neg))


def test_p01_exime_paletas_y_mezclas_con_token(tmp_path: Path) -> None:
    mezcla = _crear_proyecto(tmp_path / "mezcla", css=".a { background: color-mix(in srgb, var(--c) 80%, #ffffff); }")
    assert "P01" not in _ids_hallazgos(evaluar_sello(mezcla))
    literal = _crear_proyecto(tmp_path / "literal", css=".a { background: color-mix(in srgb, #123456 80%, #ffffff); }")
    assert "P01" in _ids_hallazgos(evaluar_sello(literal))
    for nombre in ("paletas.ts", "colores.ts"):
        base = _crear_proyecto(tmp_path / nombre.split(".")[0], css=".a { color: var(--c); }")
        (base / "Src").mkdir(exist_ok=True)
        (base / "Src" / nombre).write_text('export const P = { fondo: "#123456" };', encoding="utf-8")
        assert "P01" not in _ids_hallazgos(evaluar_sello(base))


def test_r04_ignora_partes_internas_de_tarjeta(tmp_path: Path) -> None:
    interna = _crear_proyecto(
        tmp_path / "interna",
        tsx='export const A = () => (<article className="tarjeta-x"><div className="tarjeta-x-cabecera">t</div></article>);',
    )
    assert "R04" not in _ids_hallazgos(evaluar_sello(interna))
    anidada = _crear_proyecto(
        tmp_path / "anidada",
        tsx='export const A = () => (<article className="tarjeta-x"><div className="tarjeta-y">t</div></article>);',
    )
    assert "R04" in _ids_hallazgos(evaluar_sello(anidada))


def test_p02_transition_all_y_layout(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", css=".a { transition: all 0.2s; }")
    neg = _crear_proyecto(tmp_path / "neg", css=".a { transition: transform 0.2s, opacity 0.2s; }")
    assert "P02" in _ids_hallazgos(evaluar_sello(pos))
    assert "P02" not in _ids_hallazgos(evaluar_sello(neg))


def test_p03_focus_visible(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", css="button { outline: none; }")
    neg = _crear_proyecto(tmp_path / "neg", css="button:focus-visible { outline: 2px solid currentColor; }")
    assert "P03" in _ids_hallazgos(evaluar_sello(pos))
    assert "P03" not in _ids_hallazgos(evaluar_sello(neg))


def test_p04_prefers_reduced_motion(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", css=".a { transition: opacity 0.2s; }")
    neg = _crear_proyecto(
        tmp_path / "neg",
        css=".a { transition: opacity 0.2s; } @media (prefers-reduced-motion: reduce) { .a { transition: none; } }",
    )
    assert "P04" in _ids_hallazgos(evaluar_sello(pos))
    assert "P04" not in _ids_hallazgos(evaluar_sello(neg))


def test_p05_100vw_y_overflow_x(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", css="body { width: 100vw; }")
    neg = _crear_proyecto(tmp_path / "neg", css="html, body { overflow-x: clip; width: 100%; }")
    assert "P05" in _ids_hallazgos(evaluar_sello(pos))
    assert "P05" not in _ids_hallazgos(evaluar_sello(neg))


def test_p06_contraste_tokens_wcag(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", css=":root { --fondo-a: #FFFFFF; --texto-a: #CCCCCC; }")
    neg = _crear_proyecto(tmp_path / "neg", css=":root { --fondo-a: #0D043A; --texto-a: #FFFFFF; }")
    assert "P06" in _ids_hallazgos(evaluar_sello(pos))
    assert "P06" not in _ids_hallazgos(evaluar_sello(neg))


def test_p07_emoji_como_icono(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", tsx="export function A() { return <span>🚀</span>; }")
    neg = _crear_proyecto(tmp_path / "neg", tsx="export function A() { return <svg><path d='M0 0' /></svg>; }")
    assert "P07" in _ids_hallazgos(evaluar_sello(pos))
    assert "P07" not in _ids_hallazgos(evaluar_sello(neg))


def test_p08_degradado_morado_azul(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", css=".h { background: linear-gradient(135deg, #6366f1, #3b82f6); }")
    neg = _crear_proyecto(tmp_path / "neg", css=".h { background: linear-gradient(135deg, #0D043A, #032787); }")
    assert "P08" in _ids_hallazgos(evaluar_sello(pos))
    assert "P08" not in _ids_hallazgos(evaluar_sello(neg))


def test_r01_eyebrow(tmp_path: Path) -> None:
    pos = _crear_proyecto(
        tmp_path / "pos",
        css=".eyebrow { text-transform: uppercase; letter-spacing: 0.1em; }",
        tsx='export function A() { return <><span className="eyebrow">TAG</span><h1>Titulo</h1></>; }',
    )
    neg = _crear_proyecto(tmp_path / "neg", tsx="export function A() { return <h1>Titulo directo</h1>; }")
    assert "R01" in _ids_hallazgos(evaluar_sello(pos))
    assert "R01" not in _ids_hallazgos(evaluar_sello(neg))


def test_r02_abuso_uppercase_letter_spacing(tmp_path: Path) -> None:
    pos = _crear_proyecto(
        tmp_path / "pos",
        css=".a { text-transform: uppercase; letter-spacing: 1px; } .b { text-transform: uppercase; letter-spacing: 2px; } .c { text-transform: uppercase; letter-spacing: 3px; }",
    )
    neg = _crear_proyecto(tmp_path / "neg", css=".a { text-transform: uppercase; letter-spacing: 1px; }")
    assert "R02" in _ids_hallazgos(evaluar_sello(pos))
    assert "R02" not in _ids_hallazgos(evaluar_sello(neg))


def test_r03_titular_con_span_estilizado(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", tsx='export function A() { return <h1>Hola <span className="gradient">mundo</span></h1>; }')
    neg = _crear_proyecto(tmp_path / "neg", tsx="export function A() { return <h1>Hola mundo</h1>; }")
    assert "R03" in _ids_hallazgos(evaluar_sello(pos))
    assert "R03" not in _ids_hallazgos(evaluar_sello(neg))


def test_r04_tarjeta_anidada(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", tsx='<div className="card"><div className="card">x</div></div>')
    neg = _crear_proyecto(tmp_path / "neg", tsx='<div className="card"><p>x</p></div>')
    assert "R04" in _ids_hallazgos(evaluar_sello(pos))
    assert "R04" not in _ids_hallazgos(evaluar_sello(neg))


def test_r05_rejilla_tres_tarjetas(tmp_path: Path) -> None:
    bloque = '<div className="item"><svg /><h3>T</h3><p>D</p></div>'
    pos = _crear_proyecto(tmp_path / "pos", tsx=f"<section>{bloque * 3}</section>")
    neg = _crear_proyecto(tmp_path / "neg", tsx=f"<section>{bloque}</section>")
    assert "R05" in _ids_hallazgos(evaluar_sello(pos))
    assert "R05" not in _ids_hallazgos(evaluar_sello(neg))


def test_r06_frases_genericas(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", tsx="<p>All-in-one platform for teams</p>")
    neg = _crear_proyecto(tmp_path / "neg", tsx="<p>Panel de control de inventario por bodega.</p>")
    assert "R06" in _ids_hallazgos(evaluar_sello(pos))
    assert "R06" not in _ids_hallazgos(evaluar_sello(neg))


def test_r07_paleta_y_fuente_generica(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", css="body { font-family: Inter, system-ui, sans-serif; }", tsx='<div className="bg-indigo-500" />')
    neg = _crear_proyecto(tmp_path / "neg", css='body { font-family: "Space Grotesk", sans-serif; }', tsx='<div className="panel" />')
    assert "R07" in _ids_hallazgos(evaluar_sello(pos))
    assert "R07" not in _ids_hallazgos(evaluar_sello(neg))


def test_r08_formulario_simulado(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", tsx='<form onSubmit={(e) => { e.preventDefault(); setSent(true); }}><p>Gracias</p></form>')
    neg = _crear_proyecto(tmp_path / "neg", tsx='<form onSubmit={async (e) => { e.preventDefault(); await fetch("/api"); }}><p>Gracias</p></form>')
    assert "R08" in _ids_hallazgos(evaluar_sello(pos))
    assert "R08" not in _ids_hallazgos(evaluar_sello(neg))


def test_r11_monotonia_radio_y_sombra(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", css=".a { border-radius: 8px; box-shadow: 0 2px 4px #000; } .b { border-radius: 8px; }")
    neg = _crear_proyecto(tmp_path / "neg", css=".a { border-radius: 8px; box-shadow: 0 2px 4px #000; } .b { border-radius: 14px; box-shadow: 0 8px 16px #000; }")
    assert "R11" in _ids_hallazgos(evaluar_sello(pos))
    assert "R11" not in _ids_hallazgos(evaluar_sello(neg))


def test_a01_escala_tipografica(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", css=".a { font-size: 14px; } .b { font-size: 16px; }")
    neg = _crear_proyecto(tmp_path / "neg", css=".a { font-size: 14px; } .b { font-size: 16px; } .c { font-size: 24px; }")
    assert "A01" in _ids_hallazgos(evaluar_sello(pos))
    assert "A01" not in _ids_hallazgos(evaluar_sello(neg))


def test_a02_estados_error_carga_vacio(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", tsx="export function A() { return <main>Hola</main>; }")
    neg = _crear_proyecto(tmp_path / "neg", tsx='export function A({ error, cargando }: any) { return <div>{cargando && "Cargando"}{error && <p role="alert">{error}</p>}</div>; }')
    assert "A02" in _ids_hallazgos(evaluar_sello(pos))
    assert "A02" not in _ids_hallazgos(evaluar_sello(neg))


def test_a03_img_sin_alt_y_placeholder(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", tsx='<img src="/a.png" /><p>Lorem ipsum dolor</p>')
    neg = _crear_proyecto(tmp_path / "neg", tsx='<img src="/a.png" alt="Grafica" /><p>Datos reales</p>')
    assert "A03" in _ids_hallazgos(evaluar_sello(pos))
    assert "A03" not in _ids_hallazgos(evaluar_sello(neg))


def test_a04_espaciado_fuera_escala_x4(tmp_path: Path) -> None:
    pos = _crear_proyecto(tmp_path / "pos", css=".a { padding: 13px; gap: 17px; }")
    neg = _crear_proyecto(tmp_path / "neg", css=".a { padding: 12px; gap: 16px; margin: 24px; }")
    assert "A04" in _ids_hallazgos(evaluar_sello(pos))
    assert "A04" not in _ids_hallazgos(evaluar_sello(neg))


def test_comparar_referentes_sello() -> None:
    referentes_lista = [
        {"nombre": "M13", "tokens": {"colores": ["#0D043A", "#FFFFFF", "#206FE3"], "tipografia": "Space Grotesk", "radios": [8, 12]}},
    ]
    res = comparar_referentes_sello(FIXTURES / "proyecto_cuidado", referentes_lista)
    assert res["informativo"] is True
    assert res["afinidad_global"] >= 70


def test_endpoints_sello_y_scorecard_originalidad(tmp_path: Path, monkeypatch) -> None:
    db_temporal = tmp_path / "test_sello_api.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "DATOS", tmp_path / "Datos")
    base_datos.inicializar_bd(db_temporal)

    proyecto = _crear_proyecto(
        tmp_path / "app_sello",
        css=".box { color: #ff0000; }",
        tsx='export function App() { return <div className="box">Todo en un solo lugar</div>; }',
    )
    decisiones.registrar_decision(
        str(proyecto.resolve()),
        titulo="Exonerar R06 por copy oficial",
        decision="Copy aprobado por marca",
    )

    with ClienteEnProceso(enrutador) as cliente:
        r_sello = cliente.post("/api/auditoria/sello", json={"ruta_app": str(proyecto)})
        assert r_sello.status_code == 200
        sello_data = r_sello.json()
        assert 0 <= sello_data["puntaje"] <= 100
        assert any(e["id"] == "R06" for e in sello_data["exonerados"])
        assert all(h["id"] != "R06" for h in sello_data["hallazgos"])

        r_render_vacio = cliente.post("/api/auditoria/sello-render", json={"url_app": ""})
        assert r_render_vacio.status_code == 400

        r_render_externo = cliente.post(
            "/api/auditoria/sello-render",
            json={"url_app": "https://example.com"},
        )
        assert r_render_externo.status_code == 422

        r_score = cliente.post(
            "/api/codigo/puntaje-proyecto",
            json={"ruta_app": str(proyecto), "alcance": ["originalidad"]},
        )
        assert r_score.status_code == 200
        score = r_score.json()
        assert score["alcance"] == ["originalidad"]
        assert 0 <= score["puntaje_originalidad"] <= 100
        assert score["puntaje_global"] == score["puntaje_originalidad"]
        assert "originalidad" in score["desglose"]
        orig = score["desglose"]["originalidad"]
        assert orig["puntaje"] == score["puntaje_originalidad"]
        assert "desglose_niveles" in orig
        assert "total_hallazgos" in orig
        assert isinstance(orig["hallazgos"], list)


def test_mcp_sello_evaluar_y_comparar_referentes(tmp_path: Path, monkeypatch) -> None:
    db_temporal = tmp_path / "test_sello_mcp.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "DATOS", tmp_path / "Datos")
    base_datos.inicializar_bd(db_temporal)

    proyecto = _crear_proyecto(
        tmp_path / "app_mcp",
        css=".card { color: #123456; }",
        tsx="export function A() { return <div>Hola</div>; }",
    )
    referentes.guardar_referente(
        str(proyecto.resolve()),
        url="https://referente.example/sistema",
        titulo="Sistema Base",
        categoria="design-system",
    )

    res_eval = servidor_mcp.ejecutar_herramienta_mcp(
        "sello_evaluar",
        {"ruta_app": str(proyecto), "guardar_hallazgos": True},
    )
    assert res_eval["ok"] is False
    assert res_eval["hallazgos"]
    assert any(h["id"] == "P01" for h in res_eval["hallazgos"])
    guardados = hallazgos.listar_hallazgos(str(proyecto.resolve()))
    assert len(guardados) >= 1

    res_comp = servidor_mcp.ejecutar_herramienta_mcp(
        "sello_comparar_referentes",
        {"ruta_app": str(proyecto)},
    )
    assert res_comp["ok"] is True
    assert res_comp["informativo"] is True
    assert len(res_comp["comparaciones"]) == 1


def test_exoneracion_de_piso_exige_motivo_explicito(tmp_path: Path) -> None:
    _crear_proyecto(
        tmp_path,
        css=".box { color: #ff0000; } .c { padding: 5px; }",
        tsx='export function X() { return <div className="box">Hola</div>; }',
    )
    base = evaluar_sello(tmp_path)
    assert "P01" in _ids_hallazgos(base) and "A04" in _ids_hallazgos(base)
    assert base["ok"] is False

    corto = evaluar_sello(tmp_path, exoneradas={"P01": "porque si"})
    assert "P01" in _ids_hallazgos(corto)

    motivo = "Colores de marca de un tercero que no podemos cambiar"
    largo = evaluar_sello(tmp_path, exoneradas={"P01": motivo, "A04": "x"})
    assert "P01" not in _ids_hallazgos(largo)
    assert "A04" not in _ids_hallazgos(largo)
    assert {e["id"]: e["motivo_exoneracion"] for e in largo["exonerados"]}["P01"] == motivo
    assert largo["puntaje"] > base["puntaje"]


def test_papel_a4_no_se_interpreta_como_regla_sello() -> None:
    from Modulos.Auditoria.sello import extraer_exoneraciones_desde_decisiones, extraer_reglas_sello_texto

    assert extraer_reglas_sello_texto("Impresion en Papel A4 para reportes") == []
    assert extraer_reglas_sello_texto("Exonerar P99 por regla inexistente") == []
    assert extraer_reglas_sello_texto("Exonerar A04 y P01 en Papel A4") == ["A04", "P01"]

    mapa = extraer_exoneraciones_desde_decisiones(
        [
            {"titulo": "Soporte de Papel A4", "decision": "Usar formato A4"},
            {"titulo": "Exonerar A04 en tabla densa", "decision": "Tabla compacta"},
        ]
    )
    assert list(mapa.keys()) == ["A04"]


def test_post_decision_mundo_valida_motivo_piso(tmp_path: Path, monkeypatch) -> None:
    import pytest

    from Api import servidor
    from Api.enrutador import ErrorHttp

    db_temporal = tmp_path / "test_decisiones.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "DATOS", tmp_path / "Datos")
    base_datos.inicializar_bd(db_temporal)

    with pytest.raises(ErrorHttp) as exc:
        servidor.registrar_decision_mundo_endpoint(
            {
                "proyecto": str(tmp_path),
                "regla_id": "P01",
                "decision": "Corto",
            }
        )
    assert exc.value.estado == 400

    res = servidor.registrar_decision_mundo_endpoint(
        {
            "proyecto": str(tmp_path),
            "regla_id": "P01",
            "decision": "Paleta heredada de cliente corporativo sin cambios posibles",
        }
    )
    assert res["ok"] is True
    assert res["decision"]["titulo"] == "Exonerar P01"

    sello_res = servidor.ejecutar_auditoria_sello({"ruta_app": str(tmp_path)})
    assert "exonerados" in sello_res


def test_catalogo_incluye_catalogo_docs_y_app_ligera(tmp_path: Path, monkeypatch) -> None:
    from Modulos.Codigo import referentes_arquitectura

    db_temporal = tmp_path / "test_cat.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    monkeypatch.setattr(rutas, "DATOS", tmp_path / "Datos")
    base_datos.inicializar_bd(db_temporal)

    lista = referentes_arquitectura.listar_referentes_arquitectura()
    patrones = {item["patron"] for item in lista}
    assert "catalogo_docs" in patrones
    assert "app_ligera" in patrones

    diag_docs = referentes_arquitectura.diagnosticar_estructura_proyecto(
        str(tmp_path), patron_objetivo="catalogo_docs"
    )
    assert diag_docs["patron_objetivo"] == "catalogo_docs"
    diag_ligera = referentes_arquitectura.diagnosticar_estructura_proyecto(
        str(tmp_path), patron_objetivo="app_ligera"
    )
    assert diag_ligera["patron_objetivo"] == "app_ligera"
