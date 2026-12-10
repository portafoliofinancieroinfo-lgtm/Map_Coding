from Modulos.Codigo import cartografia


def test_rutas_go_en_tabla_y_llamadas_por_nombre():
    go = ['var rutas = map[string]Ruta{', '    "cuentas": {"GET", Fn: listarCuentas},', '    "guardar": {"POST", guardar},', '}']
    eps = cartografia._analizar_go_back("Go/Ui/api.go", go)
    assert [(e["metodo"], e["ruta"], e["funcion"]) for e in eps] == [
        ("GET", "/api/cuentas", "listarCuentas"),
        ("POST", "/api/guardar", "guardar"),
    ]
    front = cartografia._analizar_front("Src/a.tsx", 'api<Cuenta[]>("cuentas"); api("guardar", {}); fetch("/api/x/${id}")')
    assert front["llamadas_api"] == ["/api/cuentas", "/api/guardar", "/api/x/{param}"]
    conexiones = cartografia._construir_conexiones([front], eps)
    assert {c["ruta"]: c["estado"] for c in conexiones}["/api/cuentas"] == "conectada"


def test_datos_local_no_se_escanea(tmp_path):
    (tmp_path / "Datos_local" / "Navegador").mkdir(parents=True)
    (tmp_path / "Datos_local" / "Navegador" / "extension.html").write_text("<html></html>")
    (tmp_path / "App.tsx").write_text("export const A = 1")
    nombres = [rel for rel, _, _ in cartografia._escanear_archivos_relevantes(tmp_path)]
    assert nombres == ["App.tsx"]
