"""Pruebas de endpoints de inspector vivo y proxy local."""

from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

from Api.servidor import enrutador
from Backend import base_datos, rutas
from Tests.test_api import ClienteEnProceso


def test_inspector_vivo_sesion_proxy_y_cambios(tmp_path: Path, monkeypatch) -> None:
    """Valida seguridad URL local, proxy HTML con inyeccion JS y generacion CAMBIOS MAPA."""
    db_temporal = tmp_path / "test_inspector_vivo.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    cabeceras_recibidas: list[dict[str, str]] = []

    class _RespuestaFalsa:
        def __init__(self, status: int, content_type: str, body: bytes) -> None:
            self.status = status
            self.headers = {"Content-Type": content_type}
            self._body = body

        def read(self) -> bytes:
            return self._body

        def __enter__(self):
            return self

        def __exit__(self, _exc_type, _exc, _tb):
            return False

    class _OpenerFalso:
        def open(self, req: urllib.request.Request, timeout: int = 15):
            assert timeout > 0
            cabeceras_recibidas.append(dict(req.header_items()))
            if req.full_url.endswith("/src/main.tsx"):
                return _RespuestaFalsa(
                    200,
                    "application/javascript; charset=utf-8",
                    b"console.log('app local');",
                )
            html = (
                "<!doctype html><html><head><title>App Local</title></head>"
                '<body><div id="root">Hola</div>'
                '<script type="module" src="/src/main.tsx"></script></body></html>'
            ).encode("utf-8")
            return _RespuestaFalsa(200, "text/html; charset=utf-8", html)

    monkeypatch.setattr(urllib.request, "build_opener", lambda *_args: _OpenerFalso())

    with ClienteEnProceso(enrutador) as cliente:
        # 1) Rechazo de URLs no locales con HTTP 400
        for url_invalida in (
            "https://evil.com",
            "http://192.168.1.1:3000",
            "ftp://localhost:3000",
            "http://user:pass@localhost:3000",
        ):
            resp_bad = cliente.post("/api/inspector-vivo/sesion", json={"url_app": url_invalida})
            assert resp_bad.status_code == 400

            resp_proxy_bad = cliente.get(
                "/api/inspector-vivo/proxy/",
                params={"target": url_invalida},
            )
            assert resp_proxy_bad.status_code == 400

        # 2) Inicio de sesion valido
        resp_sesion = cliente.post(
            "/api/inspector-vivo/sesion",
            json={"url_app": "http://localhost:5173/"},
        )
        assert resp_sesion.status_code == 200
        datos_sesion = resp_sesion.json()
        assert datos_sesion["ok"] is True
        assert datos_sesion["url_app"] == "http://localhost:5173"
        assert datos_sesion["puerto"] == 5173
        assert datos_sesion["url_proxy"] == "/api/inspector-vivo/proxy/5173/"

        # 3) Proxy HTML por puerto inyecta script inspector, base y reescribe /src/main.tsx
        resp_html = cliente.get(
            datos_sesion["url_proxy"],
            headers={"Authorization": "Bearer secreto", "Cookie": "session=abc"},
        )
        assert resp_html.status_code == 200
        assert "text/html" in resp_html.headers["content-type"]
        cuerpo_html = resp_html.text
        assert "mapstudio:modo" in cuerpo_html
        assert "mapstudio:elemento" in cuerpo_html
        assert "mapstudio:preview" in cuerpo_html
        assert "__reactFiber$" in cuerpo_html
        assert '<base href="/api/inspector-vivo/proxy/5173/">' in cuerpo_html
        assert 'src="/api/inspector-vivo/proxy/5173/src/main.tsx"' in cuerpo_html

        # Verificar que no se reenviaron cabeceras sensibles
        assert cabeceras_recibidas
        claves_enviadas = {k.lower() for k in cabeceras_recibidas[-1]}
        assert "authorization" not in claves_enviadas
        assert "cookie" not in claves_enviadas

        # 4) Proxy de asset JS relativo al puerto y proxy via ?target=
        resp_js = cliente.get("/api/inspector-vivo/proxy/5173/src/main.tsx")
        assert resp_js.status_code == 200
        assert "console.log('app local');" in resp_js.text

        resp_target = cliente.get(
            "/api/inspector-vivo/proxy/",
            params={"target": "http://127.0.0.1:5173"},
        )
        assert resp_target.status_code == 200
        assert "mapstudio:elemento" in resp_target.text

        # 5) Generacion de bloque CAMBIOS MAPA
        resp_cambios = cliente.post(
            "/api/inspector-vivo/cambios",
            json={
                "url_app": "http://localhost:5173",
                "marcadores": [
                    {
                        "numero": 1,
                        "selector": "#hero-cta",
                        "texto": "Empezar",
                        "origen": {
                            "componente": "BotonHero",
                            "archivo": "src/Componentes/Hero.tsx",
                            "linea": 42,
                        },
                        "estilos_antes": {"color": "rgb(255, 255, 255)", "fontSize": "14px"},
                        "estilos_despues": {"color": "#0ea5e9", "fontSize": "16px"},
                        "nota": "Aumentar contraste y tamano de fuente",
                    }
                ],
            },
        )
        assert resp_cambios.status_code == 200
        datos_cambios = resp_cambios.json()
        assert datos_cambios["ok"] is True
        assert datos_cambios["total"] == 1
        bloque = datos_cambios["cambios_mapa"]
        assert "CAMBIOS MAPA" in bloque
        assert "URL: http://localhost:5173" in bloque
        assert "#1" in bloque
        assert "#hero-cta" in bloque
        assert "BotonHero (src/Componentes/Hero.tsx:42)" in bloque
        assert "PIDE: Aumentar contraste y tamano de fuente" in bloque

