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
        "Modulos/Mcp",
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
    (tmp_path / "Modulos" / "Mcp" / "servidor_mcp.py").write_text(
        "_CATALOGO_HERRAMIENTAS_MCP = [{'nombre': 'a'}, {'nombre': 'b'}]\n",
        encoding="utf-8",
    )
    (tmp_path / "Ui" / "Src" / "App.tsx").write_text(
        'const ELEMENTOS_NAV = [{ id: "mapa" }, { id: "front" }];\n',
        encoding="utf-8",
    )
    (tmp_path / "Documentacion" / "1_PROGRAMA.md").write_text(
        "## Vision general\n2 herramientas MCP en stdlib.\n"
        "## Inventario detallado de pantallas y botones\n",
        encoding="utf-8",
    )
    (tmp_path / "README.md").write_text(
        "Cuenta con 2 espacios principales y 2 herramientas MCP.\n",
        encoding="utf-8",
    )
    (tmp_path / "AGENTS.md").write_text(
        "Modulos/Auditoria y Modulos/Mcp.\n",
        encoding="utf-8",
    )


def test_deriva_egm_repo_limpio(tmp_path: Path) -> None:
    """Un repositorio consistente reporta ok=True y cero hallazgos."""
    _crear_repo_base(tmp_path)
    resultado = detectar_deriva_egm(tmp_path)
    assert resultado["ok"] is True
    assert resultado["hallazgos"] == []
    assert resultado["resumen"]["herramientas_mcp_reales"] == 2
    assert resultado["resumen"]["stack_http_real"] == "stdlib"


def test_deriva_egm_detecta_contradicciones_y_readme_faltante(tmp_path: Path) -> None:
    """Detecta FastAPI desactualizado, conteo MCP/UI errado y README faltante."""
    _crear_repo_base(tmp_path)
    (tmp_path / "Api" / "README.md").unlink()
    (tmp_path / "Documentacion" / "1_PROGRAMA.md").write_text(
        "## Vision general\nFastAPI con 9 herramientas.\n"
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
    assert "deriva_mcp" in tipos
    assert "deriva_ui" in tipos
