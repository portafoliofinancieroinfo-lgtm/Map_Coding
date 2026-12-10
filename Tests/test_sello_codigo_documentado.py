from Modulos.Auditoria import sello


def test_p01_ignora_colores_escritos_como_documentacion():
    doc = "<p>Acento <code>#683A9D</code> y <pre>rgb(1 2 3)</pre></p>"
    assert sello._detectar_p01([], [("guia.html", doc)]) == []


def test_p01_sigue_marcando_colores_en_uso_y_conserva_la_linea():
    html = "<p><code>#111111</code></p>\n<div style=\"background:#123456\"></div>"
    assert sello._detectar_p01([], [("pagina.html", html)]) == ["pagina.html:2"]
