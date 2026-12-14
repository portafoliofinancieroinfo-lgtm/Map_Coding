"""Pruebas unitarias para Backend/proyecto_local.py."""

from __future__ import annotations

from pathlib import Path
import json

import pytest

from Backend import proyecto_local


def test_inicializar_proyecto_map_crea_estructura_e_idempotencia(tmp_path: Path) -> None:
    res = proyecto_local.inicializar_proyecto_map(
        tmp_path,
        nombre="Proyecto Demo",
        url_local="http://127.0.0.1:5173",
    )

    base_map = tmp_path / ".map"
    assert res["ok"] is True
    assert res["raiz"] == str(tmp_path.resolve())
    assert res["carpeta_map"] == str(base_map.resolve())
    assert (base_map / "propuestas").is_dir()
    assert (base_map / "mundo").is_dir()
    assert (base_map / "cache").is_dir()
    assert (base_map / ".gitignore").read_text(encoding="utf-8") == "cache/\n"

    config = json.loads((base_map / "config.json").read_text(encoding="utf-8"))
    assert config["version"] == 2
    assert config["nombre"] == "Proyecto Demo"
    assert config["url_local"] == "http://127.0.0.1:5173"
    assert config["formato_tokens"] == "css"

    tokens = json.loads((base_map / "tokens.json").read_text(encoding="utf-8"))
    assert tokens == {"activo": None, "actualizado_en": None, "propuesta": None}

    assert (base_map / "mundo" / "decisiones.md").is_file()
    assert (base_map / "mundo" / "hallazgos.md").is_file()
    assert (base_map / "mundo" / "referentes.json").read_text(encoding="utf-8") == "[]\n"
    assert len(res["creados"]) == 6
    assert res["existentes"] == []

    # Modificar archivos existentes y verificar idempotencia
    (base_map / "config.json").write_text('{"custom": true}\n', encoding="utf-8")
    (base_map / "mundo" / "decisiones.md").write_text("# Personalizado\n", encoding="utf-8")

    res2 = proyecto_local.inicializar_proyecto_map(tmp_path, nombre="Otro Nombre")
    assert res2["creados"] == []
    assert len(res2["existentes"]) == 6
    assert json.loads((base_map / "config.json").read_text(encoding="utf-8")) == {"custom": True}
    assert (base_map / "mundo" / "decisiones.md").read_text(encoding="utf-8") == "# Personalizado\n"


def test_encontrar_raiz_proyecto_prioridad_map_git_y_base(tmp_path: Path) -> None:
    # Sin .map ni .git retorna el directorio base resuelto
    sin_marca = tmp_path / "aislado" / "sub"
    sin_marca.mkdir(parents=True)
    assert proyecto_local.encontrar_raiz_proyecto(sin_marca) == sin_marca.resolve()

    # Con .git en raiz, detecta desde subdirectorio
    raiz_git = tmp_path / "repo_git"
    (raiz_git / ".git").mkdir(parents=True)
    sub_git = raiz_git / "src" / "modulo"
    sub_git.mkdir(parents=True)
    assert proyecto_local.encontrar_raiz_proyecto(sub_git) == raiz_git.resolve()

    # .map/ tiene prioridad sobre .git/
    sub_map = raiz_git / "apps" / "web"
    (sub_map / ".map").mkdir(parents=True)
    deep_map = sub_map / "components"
    deep_map.mkdir(parents=True)
    assert proyecto_local.encontrar_raiz_proyecto(deep_map) == sub_map.resolve()


def test_leer_y_guardar_config_y_tokens_y_errores(tmp_path: Path) -> None:
    # Lectura por defecto antes de inicializar
    cfg_def = proyecto_local.leer_config_proyecto(tmp_path)
    assert cfg_def["version"] == 2
    assert cfg_def["nombre"] == tmp_path.resolve().name
    tok_def = proyecto_local.leer_tokens_proyecto(tmp_path)
    assert tok_def == {"activo": None, "actualizado_en": None, "propuesta": None}

    # Guardar y leer config y tokens
    proyecto_local.guardar_config_proyecto(tmp_path, {"version": 2, "nombre": "Sanjo"})
    assert proyecto_local.leer_config_proyecto(tmp_path)["nombre"] == "Sanjo"

    proyecto_local.guardar_tokens_proyecto(tmp_path, {"activo": "tema-claro", "actualizado_en": "2026-01-01"})
    assert proyecto_local.leer_tokens_proyecto(tmp_path)["activo"] == "tema-claro"

    # JSON invalido
    (tmp_path / ".map" / "config.json").write_text("{invalido", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON invalido"):
        proyecto_local.leer_config_proyecto(tmp_path)

    (tmp_path / ".map" / "tokens.json").write_text("{no-json", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON invalido"):
        proyecto_local.leer_tokens_proyecto(tmp_path)

    # JSON no-dict
    (tmp_path / ".map" / "config.json").write_text("[1, 2, 3]", encoding="utf-8")
    with pytest.raises(ValueError, match="objeto JSON"):
        proyecto_local.leer_config_proyecto(tmp_path)

    (tmp_path / ".map" / "tokens.json").write_text('"solo-texto"', encoding="utf-8")
    with pytest.raises(ValueError, match="objeto JSON"):
        proyecto_local.leer_tokens_proyecto(tmp_path)


def test_normalizar_slug_valido_e_invalido() -> None:
    assert proyecto_local.normalizar_slug("  Mi Tema_Oscuro 2026! ") == "mi-tema-oscuro-2026"
    assert proyecto_local.normalizar_slug("azul__corporate---v2") == "azul-corporate-v2"

    for invalido in ("", "   ", "---", "___", "!@#$%^&*()"):
        with pytest.raises(ValueError, match="slug"):
            proyecto_local.normalizar_slug(invalido)


def test_propuestas_archivos_crud_y_errores(tmp_path: Path) -> None:
    # Listar sin carpeta .map/propuestas retorna []
    assert proyecto_local.listar_propuestas_archivos(tmp_path) == []

    rutas_b = proyecto_local.guardar_propuesta_archivo(
        tmp_path,
        "Tema Beta",
        {"slug": "tema-beta", "nombre": "Tema Beta"},
        css=":root { --bg: #fff; }\n",
    )
    assert Path(rutas_b["json"]).is_file()
    assert Path(rutas_b["css"]).is_file()

    rutas_a = proyecto_local.guardar_propuesta_archivo(
        tmp_path,
        "tema_alfa",
        {"slug": "tema-alfa", "nombre": "Tema Alfa"},
    )
    assert Path(rutas_a["json"]).is_file()
    assert rutas_a["css"] == ""

    cargada = proyecto_local.cargar_propuesta_archivo(tmp_path, "Tema Beta")
    assert cargada["nombre"] == "Tema Beta"

    with pytest.raises(LookupError, match="No existe la propuesta"):
        proyecto_local.cargar_propuesta_archivo(tmp_path, "inexistente")

    # Archivo invalido y no-dict son ignorados en listar y fallan en cargar
    propuestas_dir = tmp_path / ".map" / "propuestas"
    (propuestas_dir / "corrupta.json").write_text("{roto", encoding="utf-8")
    (propuestas_dir / "lista.json").write_text("[]", encoding="utf-8")

    with pytest.raises(ValueError, match="Propuesta JSON invalida"):
        proyecto_local.cargar_propuesta_archivo(tmp_path, "corrupta")
    with pytest.raises(ValueError, match="objeto JSON"):
        proyecto_local.cargar_propuesta_archivo(tmp_path, "lista")

    listado = proyecto_local.listar_propuestas_archivos(tmp_path)
    assert [item["slug"] for item in listado] == ["tema-alfa", "tema-beta"]


def test_registrar_decision_local_y_validaciones(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="obligatorios"):
        proyecto_local.registrar_decision_local(tmp_path, "", "Usar Inter")
    with pytest.raises(ValueError, match="obligatorios"):
        proyecto_local.registrar_decision_local(tmp_path, "Tipografia", "   ")

    res = proyecto_local.registrar_decision_local(
        tmp_path,
        titulo="Paleta base",
        decision="Adoptar tema claro",
        motivo="Mejor legibilidad en oficina",
    )
    assert res["ok"] is True
    contenido = Path(res["archivo"]).read_text(encoding="utf-8")
    assert "## " in contenido
    assert "Paleta base" in contenido
    assert "**Decision:** Adoptar tema claro" in contenido
    assert "**Motivo:** Mejor legibilidad en oficina" in contenido
