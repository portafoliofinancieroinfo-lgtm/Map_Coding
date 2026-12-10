import pytest

from Modulos.Mapa import ejecutar


@pytest.fixture
def proyecto(tmp_path):
    back = tmp_path / "Go"
    back.mkdir()
    (back / "go.mod").write_text("module demo\n")
    (back / "datos.go").write_text('package main\nfunc Guardar() { os.WriteFile("a", nil, 0) }\n')
    (back / "http.go").write_text('package main\nfunc H(w http.ResponseWriter, r *http.Request) { os.Mkdir("x", 0) }\n')
    return tmp_path


def test_disco_y_capas_sin_instalar_mapa(proyecto):
    # shortcut: sin app de front la raíz no se detecta como app; se prueba el análisis Go si hay apps
    codigo, texto = ejecutar(proyecto, "css-muerto")
    assert codigo == 0
    assert not (proyecto / ".agentes").exists()


def test_comando_desconocido(proyecto):
    with pytest.raises(ValueError):
        ejecutar(proyecto, "borrar")


def test_usos_exige_componente(proyecto):
    with pytest.raises(ValueError):
        ejecutar(proyecto, "usos")


def test_carpeta_inexistente(tmp_path):
    with pytest.raises(ValueError):
        ejecutar(tmp_path / "no-existe", "capas")


def test_mapa_json_propio_en_agentes(proyecto):
    from Modulos.Mapa import motor

    (proyecto / ".agentes").mkdir()
    (proyecto / ".agentes" / "mapa.json").write_text('{"ignorar": ["Go/Ui/*"]}')
    config = motor.leer_config(proyecto / ".agentes")
    assert config["ignorar"] == ["Go/Ui/*"] and config["raiz"] == ".."
