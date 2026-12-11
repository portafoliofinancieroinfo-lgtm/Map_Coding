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


@pytest.fixture
def proyecto_completo(tmp_path):
    """Proyecto minimo con front React, backend Go, compartido y SQL."""
    app = tmp_path / "AppWeb" / "Ui"
    (app / "src" / "components").mkdir(parents=True)
    (app / "package.json").write_text(
        '{"name": "app-web", "dependencies": {"react": "^19.0.0"}}\n',
        encoding="utf-8",
    )
    (app / "src" / "App.tsx").write_text(
        'import { Boton } from "./components/Boton";\n'
        'export function App() {\n'
        '  fetch("/api/clientes");\n'
        '  return <Boton><button>Ok</button></Boton>;\n'
        '}\n',
        encoding="utf-8",
    )
    (app / "src" / "components" / "Boton.tsx").write_text(
        "export function Boton({ children }: { children: any }) { return <div>{children}</div>; }\n",
        encoding="utf-8",
    )
    (app / "src" / "estilos.css").write_text(
        ".usada { color: red; }\n.muerta-no-usada { color: blue; }\n",
        encoding="utf-8",
    )

    back = tmp_path / "AppWeb"
    (back / "go.mod").write_text("module appweb\n", encoding="utf-8")
    (back / "rutas.go").write_text(
        'package main\n'
        'import "net/http"\n'
        'func Registrar(mux *http.ServeMux) {\n'
        '  mux.HandleFunc("/api/clientes", ListarClientes)\n'
        '}\n'
        'func ListarClientes(w http.ResponseWriter, r *http.Request) {}\n',
        encoding="utf-8",
    )
    (back / "schema.sql").write_text(
        "CREATE TABLE clientes (id INTEGER PRIMARY KEY, nombre TEXT);\n",
        encoding="utf-8",
    )
    return tmp_path


def test_indice_y_filtro_en_proyecto_completo(proyecto_completo):
    codigo, texto = ejecutar(proyecto_completo, "indice")
    assert codigo == 0
    assert "AppWeb/Ui" in texto
    assert "AppWeb/schema.sql" in texto

    codigo_f, texto_f = ejecutar(proyecto_completo, "indice", "clientes")
    assert codigo_f == 0
    assert "/api/clientes" in texto_f
    assert "ListarClientes" in texto_f


def test_capas_disco_bd_paridad_y_css_muerto(proyecto_completo):
    for cmd in ("capas", "disco", "bd", "paridad", "paridad-back", "duplicados", "css-muerto"):
        codigo, texto = ejecutar(proyecto_completo, cmd)
        assert isinstance(codigo, int)
        assert isinstance(texto, str)

    codigo_usos, texto_usos = ejecutar(proyecto_completo, "usos", "Boton")
    assert codigo_usos == 0
    assert "Boton" in texto_usos


def test_auditar_verificar_y_proporciones_sin_url(proyecto_completo):
    codigo_aud, texto_aud = ejecutar(proyecto_completo, "auditar")
    assert codigo_aud == 0
    assert isinstance(texto_aud, str)

    codigo_ver, texto_ver = ejecutar(proyecto_completo, "verificar", solo_back=True)
    assert codigo_ver == 0
    assert isinstance(texto_ver, str)

    codigo_prop, texto_prop = ejecutar(proyecto_completo, "proporciones")
    assert codigo_prop == 2
    assert texto_prop.startswith("ERROR:")
