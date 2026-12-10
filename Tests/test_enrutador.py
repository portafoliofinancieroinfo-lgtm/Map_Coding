"""Pruebas unitarias para el enrutador HTTP puro (`Api/enrutador.py`)."""

from pathlib import Path
from typing import Any

from Api.enrutador import Enrutador, ErrorHttp, ErrorValidacion, Peticion, Respuesta


def test_matching_rutas_y_prioridad() -> None:
    enrutador = Enrutador()

    @enrutador.ruta("GET", "/api/inspector-vivo/proxy/{ruta:path}")
    def proxy_ruta(ruta: str) -> dict[str, Any]:
        return {"tipo": "path", "ruta": ruta}

    @enrutador.ruta("GET", "/api/inspector-vivo/proxy/{puerto:int}")
    def proxy_puerto(puerto: int) -> dict[str, Any]:
        return {"tipo": "puerto", "puerto": puerto}

    @enrutador.ruta("GET", "/api/inspector-vivo/proxy/salud")
    def proxy_salud() -> dict[str, Any]:
        return {"tipo": "exacta"}

    @enrutador.ruta("GET", "/api/items/{slug}")
    def item_slug(slug: str) -> dict[str, Any]:
        return {"slug": slug}

    resp_exacta = enrutador.despachar(Peticion("GET", "/api/inspector-vivo/proxy/salud"))
    assert resp_exacta.estado == 200
    assert resp_exacta.cuerpo == {"tipo": "exacta"}
    assert resp_exacta.cabeceras["X-Content-Type-Options"] == "nosniff"

    resp_puerto = enrutador.despachar(Peticion("GET", "/api/inspector-vivo/proxy/5173"))
    assert resp_puerto.estado == 200
    assert resp_puerto.cuerpo == {"tipo": "puerto", "puerto": 5173}

    resp_path = enrutador.despachar(Peticion("GET", "/api/inspector-vivo/proxy/assets/app.js"))
    assert resp_path.estado == 200
    assert resp_path.cuerpo == {"tipo": "path", "ruta": "assets/app.js"}

    resp_slug = enrutador.despachar(Peticion("GET", "/api/items/mi-item"))
    assert resp_slug.estado == 200
    assert resp_slug.cuerpo == {"slug": "mi-item"}


def test_query_params_y_helpers_peticion() -> None:
    enrutador = Enrutador()

    @enrutador.ruta("GET", "/api/buscar")
    def buscar(
        peticion: Peticion,
        q: str,
        limite: int = 10,
        activo: bool = False,
        etiquetas: list[str] | None = None,
    ) -> dict[str, Any]:
        return {
            "q": q,
            "limite": limite,
            "activo": activo,
            "etiquetas": etiquetas or [],
            "cab": peticion.cabecera("X-Prueba"),
            "q_helper": peticion.parametro_query("q"),
            "faltante": peticion.parametro_query("nada", "def"),
        }

    pet = Peticion(
        metodo="get",
        ruta="/api/buscar",
        query={"q": ["hola"], "limite": ["25"], "activo": ["true"], "etiquetas": ["a", "b"]},
        cabeceras={"x-prueba": "valor"},
    )
    resp = enrutador.despachar(pet)
    assert resp.estado == 200
    assert resp.cuerpo == {
        "q": "hola",
        "limite": 25,
        "activo": True,
        "etiquetas": ["a", "b"],
        "cab": "valor",
        "q_helper": "hola",
        "faltante": "def",
    }

    resp_falta = enrutador.despachar(Peticion("GET", "/api/buscar"))
    assert resp_falta.estado == 422

    resp_bad_int = enrutador.despachar(Peticion("GET", "/api/buscar", query={"q": ["x"], "limite": ["abc"]}))
    assert resp_bad_int.estado == 400


def test_cuerpo_json_content_type_y_tamano() -> None:
    enrutador = Enrutador(tamano_maximo_cuerpo=32)

    @enrutador.ruta("POST", "/api/guardar", estado_defecto=201)
    def guardar(datos: dict[str, Any]) -> dict[str, Any]:
        return {"ok": True, "nombre": datos["nombre"]}

    @enrutador.ruta("POST", "/api/inspector-vivo/proxy/5173/echo")
    def proxy_echo(peticion: Peticion) -> Respuesta:
        return Respuesta(estado=200, cuerpo=peticion.cuerpo_bytes, tipo_contenido="text/plain")

    resp_ok = enrutador.despachar(
        Peticion(
            metodo="POST",
            ruta="/api/guardar",
            cabeceras={"Content-Type": "application/json; charset=utf-8"},
            cuerpo_bytes=b'{"nombre": "uno"}',
        )
    )
    assert resp_ok.estado == 201
    assert resp_ok.cuerpo == {"ok": True, "nombre": "uno"}

    resp_415 = enrutador.despachar(
        Peticion(
            metodo="POST",
            ruta="/api/guardar",
            cabeceras={"Content-Type": "text/plain"},
            cuerpo_bytes=b'{"nombre": "uno"}',
        )
    )
    assert resp_415.estado == 415

    resp_400 = enrutador.despachar(
        Peticion(
            metodo="POST",
            ruta="/api/guardar",
            cabeceras={"Content-Type": "application/json"},
            cuerpo_bytes=b"{invalido",
        )
    )
    assert resp_400.estado == 400

    resp_413 = enrutador.despachar(
        Peticion(
            metodo="POST",
            ruta="/api/guardar",
            cabeceras={"Content-Type": "application/json"},
            cuerpo_bytes=b"x" * 64,
        )
    )
    assert resp_413.estado == 413

    resp_proxy = enrutador.despachar(
        Peticion(
            metodo="POST",
            ruta="/api/inspector-vivo/proxy/5173/echo",
            cabeceras={"Content-Type": "text/plain"},
            cuerpo_bytes=b"hola",
        )
    )
    assert resp_proxy.estado == 200
    assert resp_proxy.cuerpo == b"hola"


def test_manejo_errores_http() -> None:
    enrutador = Enrutador()

    @enrutador.ruta("GET", "/api/err/{codigo:int}")
    def lanzar(codigo: int) -> dict[str, Any]:
        if codigo == 400:
            raise ValueError("valor malo")
        if codigo == 404:
            raise LookupError("no existe")
        if codigo == 422:
            raise ErrorValidacion("campo invalido")
        if codigo == 503:
            raise RuntimeError("sin servicio")
        raise ErrorHttp(418, "soy una tetera")

    assert enrutador.despachar(Peticion("GET", "/api/err/400")).estado == 400
    assert enrutador.despachar(Peticion("GET", "/api/err/404")).estado == 404
    assert enrutador.despachar(Peticion("GET", "/api/err/422")).estado == 422
    assert enrutador.despachar(Peticion("GET", "/api/err/503")).estado == 503
    resp_418 = enrutador.despachar(Peticion("GET", "/api/err/418"))
    assert resp_418.estado == 418
    assert resp_418.cuerpo == {"detail": "soy una tetera"}


def test_validacion_host_origin_y_cors() -> None:
    enrutador = Enrutador()

    @enrutador.ruta(["GET", "POST"], "/api/ping")
    def ping() -> dict[str, bool]:
        return {"pong": True}

    assert enrutador.despachar(Peticion("GET", "/api/ping", cabeceras={"Host": "localhost:8765"})).estado == 200
    assert enrutador.despachar(Peticion("GET", "/api/ping", cabeceras={"Host": "[::1]:8765"})).estado == 200
    assert enrutador.despachar(Peticion("GET", "/api/ping", cabeceras={"Host": "evil.example"})).estado == 400

    resp_403 = enrutador.despachar(
        Peticion("POST", "/api/ping", cabeceras={"Origin": "https://atacante.example"})
    )
    assert resp_403.estado == 403

    resp_cors = enrutador.despachar(
        Peticion("POST", "/api/ping", cabeceras={"Origin": "http://localhost:5173"})
    )
    assert resp_cors.estado == 200
    assert resp_cors.cabeceras["Access-Control-Allow-Origin"] == "http://localhost:5173"
    assert resp_cors.cabeceras["Access-Control-Allow-Credentials"] == "true"

    resp_opt = enrutador.despachar(
        Peticion("OPTIONS", "/api/ping", cabeceras={"Origin": "http://127.0.0.1:8765"})
    )
    assert resp_opt.estado == 204
    assert resp_opt.cabeceras["Access-Control-Allow-Origin"] == "http://127.0.0.1:8765"


def test_estaticos_traversal_y_fallback_spa(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<html>SPA</html>", encoding="utf-8")
    (dist / "app.js").write_text("console.log(1);", encoding="utf-8")
    secreto = tmp_path / "secreto.txt"
    secreto.write_text("CONFIDENCIAL", encoding="utf-8")

    enrutador = Enrutador()
    enrutador.incluir_estaticos(dist)

    resp_js = enrutador.despachar(Peticion("GET", "/app.js"))
    assert resp_js.estado == 200
    assert resp_js.cuerpo == b"console.log(1);"
    assert "javascript" in resp_js.tipo_contenido

    resp_spa = enrutador.despachar(Peticion("GET", "/vistas/mapa/12"))
    assert resp_spa.estado == 200
    assert resp_spa.cuerpo == b"<html>SPA</html>"

    resp_api_404 = enrutador.despachar(Peticion("GET", "/api/no-existe"))
    assert resp_api_404.estado == 404

    for ruta_mala in ("/../secreto.txt", "/%2e%2e/secreto.txt", "/..\\secreto.txt"):
        resp_trav = enrutador.despachar(Peticion("GET", ruta_mala))
        assert resp_trav.estado == 403
        assert b"CONFIDENCIAL" not in (resp_trav.cuerpo if isinstance(resp_trav.cuerpo, bytes) else b"")
