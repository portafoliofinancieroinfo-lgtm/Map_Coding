"""Pruebas unitarias para el detector determinista de deriva EGM."""

from __future__ import annotations

from pathlib import Path

from Modulos.Auditoria.deriva_egm import detectar_deriva_egm


def _crear_repo_base(tmp_path: Path) -> None:
    """Crea un arbol minimo valido sin deriva documental."""
    for rel in (
        "Api",
        "Backend",
        "Documentacion",
        "Modulos",
        "Modulos/Auditoria",
        "Tests",
        "Ui",
        "Ui/Src/Base",
        "Ui/Src/Modulos",
        "skills",
    ):
        carpeta = tmp_path / rel
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "README.md").write_text(f"# {rel}\n", encoding="utf-8")

    (tmp_path / "Backend" / "requirements.txt").write_text("pytest\n", encoding="utf-8")
    (tmp_path / "Api" / "servidor.py").write_text(
        "from http.server import ThreadingHTTPServer\n",
        encoding="utf-8",
    )
    (tmp_path / "Api" / "rutas_demo.py").write_text(
        'enrutador.ruta("GET", "/a")(fn_a)\nenrutador.ruta("POST", "/b")(fn_b)\n',
        encoding="utf-8",
    )
    (tmp_path / "Ui" / "Src" / "App.tsx").write_text(
        'const ELEMENTOS_NAV = [{ id: "mapa" }, { id: "front" }];\n',
        encoding="utf-8",
    )
    (tmp_path / "Documentacion" / "1_PROGRAMA.md").write_text(
        "## Vision general\nServidor stdlib.\n"
        "## Inventario detallado de pantallas y botones\n",
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(
        "Cuenta con 2 espacios principales.\n",
        encoding="utf-8",
    )
    (tmp_path / "AGENTS.md").write_text(
        "Modulos/Auditoria.\n",
        encoding="utf-8",
    )


def test_deriva_egm_repo_limpio(tmp_path: Path) -> None:
    """Un repositorio consistente reporta ok=True y cero hallazgos."""
    _crear_repo_base(tmp_path)
    resultado = detectar_deriva_egm(tmp_path)
    assert resultado["ok"] is True
    assert resultado["hallazgos"] == []
    assert resultado["resumen"]["rutas_api_reales"] == 2
    assert resultado["resumen"]["stack_http_real"] == "stdlib"


def test_deriva_egm_detecta_contradicciones_y_readme_faltante(tmp_path: Path) -> None:
    """Detecta FastAPI desactualizado, conteo UI errado y README faltante."""
    _crear_repo_base(tmp_path)
    (tmp_path / "Api" / "README.md").unlink()
    (tmp_path / "Documentacion" / "1_PROGRAMA.md").write_text(
        "## Vision general\nFastAPI.\n"
        "## Inventario detallado de pantallas y botones\n",
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(
        "Cuenta con 3 espacios principales.\n",
        encoding="utf-8",
    )

    resultado = detectar_deriva_egm(tmp_path)
    tipos = {h["tipo"] for h in resultado["hallazgos"]}
    assert resultado["ok"] is False
    assert "cobertura_readme" in tipos
    assert "deriva_stack" in tipos
    assert "deriva_ui" in tipos


def test_deriva_egm_cubre_ramas_ast_fastapi_y_contratos(tmp_path: Path) -> None:
    """Cubre stack fastapi, contrato 1_PROGRAMA y deriva_modulos."""
    _crear_repo_base(tmp_path)
    (tmp_path / "Backend" / "requirements.txt").write_text("fastapi>=0.110\n", encoding="utf-8")
    (tmp_path / "Documentacion" / "1_PROGRAMA.md").write_text(
        "Solo texto sin secciones obligatorias.\n",
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(
        "Cuenta con 2 espacios principales.\n",
        encoding="utf-8",
    )
    (tmp_path / "AGENTS.md").write_text("Sin mencion de submodulos.\n", encoding="utf-8")

    resultado = detectar_deriva_egm(tmp_path)
    tipos = {h["tipo"] for h in resultado["hallazgos"]}
    assert resultado["resumen"]["rutas_api_reales"] == 2
    assert resultado["resumen"]["stack_http_real"] == "fastapi"
    assert "contrato_documentacion" in tipos
    assert "deriva_modulos" in tipos


def test_deriva_egm_archivos_ausentes_y_cli_main(tmp_path: Path, monkeypatch, capsys) -> None:
    """Cubre ramas de archivos ausentes y ejecucion CLI main (--json, texto y --strict)."""
    from Modulos.Auditoria import deriva_egm

    vacio = tmp_path / "vacio"
    vacio.mkdir()
    res_vacio = detectar_deriva_egm(vacio)
    assert res_vacio["resumen"]["stack_http_real"] == "desconocido"
    assert res_vacio["resumen"]["espacios_ui_reales"] == []
    assert res_vacio["resumen"]["rutas_api_reales"] == 0
    assert res_vacio["resumen"]["submodulos_reales"] == []

    # CLI main con --json y modo texto / --strict
    _crear_repo_base(tmp_path)
    monkeypatch.setattr(deriva_egm, "RAIZ", tmp_path)
    assert deriva_egm.main(["--json"]) == 0
    assert '"ok": true' in capsys.readouterr().out

    (tmp_path / "Api" / "README.md").unlink()
    assert deriva_egm.main([]) == 0
    out_texto = capsys.readouterr().out
    assert "EGM Drift:" in out_texto
    assert "Api/README.md" in out_texto

    assert deriva_egm.main(["--strict"]) == 1
    capsys.readouterr()


def test_deriva_egm_proyecto_externo_sin_falsos_positivos(tmp_path: Path) -> None:
    """Un proyecto externo (sin Api/ ni Modulos/) no dispara falsos positivos de Map_Coding."""
    (tmp_path / "Apps").mkdir()
    (tmp_path / "Documentacion").mkdir()
    (tmp_path / "Documentacion" / "README.md").write_text("# Documentacion\n", encoding="utf-8")
    (tmp_path / "Documentacion" / "1_PROGRAMA.md").write_text("# Programa externo\n", encoding="utf-8")

    resultado = detectar_deriva_egm(tmp_path)
    assert resultado["ok"] is True
    assert resultado["hallazgos"] == []


def test_deriva_egm_detecta_rastros_del_mcp_retirado(tmp_path: Path) -> None:
    """Sin Api/mcp_stdio.py ni Modulos/Mcp, citar el MCP en documentos vivos es deriva; ADR historicos no."""
    _crear_repo_base(tmp_path)
    (tmp_path / "skills" / "demo").mkdir(parents=True)
    (tmp_path / "skills" / "demo" / "SKILL.md").write_text(
        "Paso 1: lanza `python -m Api.mcp_stdio`.\n", encoding="utf-8"
    )
    (tmp_path / "Documentacion" / "adr").mkdir()
    (tmp_path / "Documentacion" / "adr" / "0001.md").write_text(
        "Historico: Modulos/Mcp/servidor_mcp.py.\n", encoding="utf-8"
    )
    resultado = detectar_deriva_egm(tmp_path)
    rastros = [h for h in resultado["hallazgos"] if h["tipo"] == "deriva_mcp_retirado"]
    assert [h["archivo"] for h in rastros] == ["skills/demo/SKILL.md:1"]
    assert resultado["ok"] is True  # Major: avisa sin bloquear

    # Si el servidor MCP existiera, citarlo no seria deriva.
    (tmp_path / "Api" / "mcp_stdio.py").write_text("", encoding="utf-8")
    con_mcp = detectar_deriva_egm(tmp_path)
    assert not [h for h in con_mcp["hallazgos"] if h["tipo"] == "deriva_mcp_retirado"]
