"""Pruebas de endpoints base de Api/servidor.py usando ClienteEnProceso sobre Enrutador."""

import json
from pathlib import Path
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

from Api.enrutador import Enrutador, Peticion
from Api.servidor import enrutador
from Backend import base_datos, rutas


class _RespuestaEnProceso:
    """Adaptador de Respuesta con interfaz compatible con TestClient."""

    def __init__(self, status_code: int, cuerpo: Any, headers: dict[str, str]) -> None:
        self.status_code = status_code
        self._cuerpo = cuerpo
        self.headers = headers
        if isinstance(cuerpo, bytes):
            self.content = cuerpo
            self.text = cuerpo.decode("utf-8", errors="replace")
        elif isinstance(cuerpo, str):
            self.text = cuerpo
            self.content = cuerpo.encode("utf-8")
        elif cuerpo is None:
            self.content = b""
            self.text = ""
        else:
            self.text = json.dumps(cuerpo, ensure_ascii=False)
            self.content = self.text.encode("utf-8")

    def json(self) -> Any:
        """Devuelve el cuerpo decodificado como JSON."""
        if isinstance(self._cuerpo, (bytes, str)):
            return json.loads(self.text)
        return self._cuerpo


class ClienteEnProceso:
    """Cliente HTTP en memoria que despacha peticiones directamente al Enrutador."""

    def __init__(self, router: Enrutador) -> None:
        self._enrutador = router

    def __enter__(self) -> "ClienteEnProceso":
        base_datos.inicializar_bd()
        return self

    def __exit__(self, _exc_type, _exc, _tb) -> None:
        return None

    def request(
        self,
        metodo: str,
        ruta: str,
        *,
        params: dict[str, Any] | None = None,
        json: Any = None,
        headers: dict[str, str] | None = None,
    ) -> _RespuestaEnProceso:
        """Construye una Peticion y la despacha en el enrutador."""
        partes = urllib.parse.urlsplit(ruta)
        query = urllib.parse.parse_qs(partes.query, keep_blank_values=True)
        if params:
            for clave, valor in params.items():
                if isinstance(valor, (list, tuple)):
                    query[str(clave)] = [str(item) for item in valor]
                elif valor is not None:
                    query[str(clave)] = [str(valor)]

        cabeceras = dict(headers or {})
        cuerpo_bytes = b""
        if json is not None:
            cuerpo_bytes = globals()["json"].dumps(json, ensure_ascii=False).encode("utf-8")
            if not any(k.lower() == "content-type" for k in cabeceras):
                cabeceras["Content-Type"] = "application/json"

        peticion = Peticion(
            metodo=metodo,
            ruta=partes.path,
            query=query,
            cabeceras=cabeceras,
            cuerpo_bytes=cuerpo_bytes,
        )
        respuesta = self._enrutador.despachar(peticion)
        cabeceras_resp = {k.lower(): v for k, v in respuesta.cabeceras.items()}
        cabeceras_resp.setdefault("content-type", respuesta.tipo_contenido)
        return _RespuestaEnProceso(respuesta.estado, respuesta.cuerpo, cabeceras_resp)

    def get(self, ruta: str, **kwargs: Any) -> _RespuestaEnProceso:
        """Envia una peticion GET."""
        return self.request("GET", ruta, **kwargs)

    def post(self, ruta: str, **kwargs: Any) -> _RespuestaEnProceso:
        """Envia una peticion POST."""
        return self.request("POST", ruta, **kwargs)

    def put(self, ruta: str, **kwargs: Any) -> _RespuestaEnProceso:
        """Envia una peticion PUT."""
        return self.request("PUT", ruta, **kwargs)

    def patch(self, ruta: str, **kwargs: Any) -> _RespuestaEnProceso:
        """Envia una peticion PATCH."""
        return self.request("PATCH", ruta, **kwargs)

    def delete(self, ruta: str, **kwargs: Any) -> _RespuestaEnProceso:
        """Envia una peticion DELETE."""
        return self.request("DELETE", ruta, **kwargs)

def test_endpoints_base(tmp_path: Path, monkeypatch) -> None:
    """Valida /api/salud, /api/referentes, /api/documentacion/archivos y /api/codigo/*."""
    db_temporal = tmp_path / "test_map_coding.db"
    monkeypatch.setattr(rutas, "DB_PATH", db_temporal)
    base_datos.inicializar_bd(db_temporal)

    with ClienteEnProceso(enrutador) as cliente:
        resp_salud = cliente.get("/api/salud")
        assert resp_salud.status_code == 200
        assert resp_salud.json()["estado"] == "ok"
        assert resp_salud.json()["servicio"] == "Map_Coding"

        resp_doc = cliente.get("/api/documentacion/archivos")
        assert resp_doc.status_code == 200
        assert any(a["nombre"] == "1_PROGRAMA.md" for a in resp_doc.json()["archivos"])

        carpeta_tokens = tmp_path / "referente_tokens"
        carpeta_tokens.mkdir()
        (carpeta_tokens / "tokens.css").write_text(
            ":root { --fondo: #0D043A; --acento: #206FE3; }", encoding="utf-8"
        )
        resp_ref_post = cliente.post(
            "/api/referentes",
            json={"nombre": "Tokens M13", "origen": str(carpeta_tokens), "tipo": "local"},
        )
        assert resp_ref_post.status_code == 201
        ref_id = resp_ref_post.json()["referente"]["id"]

        resp_ref_scan = cliente.post(f"/api/referentes/{ref_id}/analizar")
        assert resp_ref_scan.status_code == 200
        assert resp_ref_scan.json()["estado"] == "analizado"
        assert "#0D043A" in resp_ref_scan.json()["resumen"]["colores"]

        resp_ref_get = cliente.get("/api/referentes")
        assert resp_ref_get.status_code == 200
        assert len(resp_ref_get.json()["referentes"]) == 1

        resp_arq = cliente.get("/api/codigo/arquetipos")
        assert resp_arq.status_code == 200
        assert len(resp_arq.json()["arquetipos"]) >= 3

        resp_gen = cliente.post(
            "/api/codigo/generar",
            json={
                "nombre": "DemoCoding",
                "ruta_destino": str(tmp_path),
                "arquetipo": "api-fastapi-modular",
                "descripcion": "API demo",
            },
        )
        assert resp_gen.status_code == 200
        assert resp_gen.json()["ok"] is True

        resp_auto = cliente.post("/api/codigo/auto-analizar", json={"ruta_app": str(tmp_path / "DemoCoding")})
        assert resp_auto.status_code == 200
        assert resp_auto.json()["ok"] is True



def test_api_metricas_cuenta_peticiones() -> None:
    from Api import servidor

    servidor._registrar_metrica(200, 10.0)
    servidor._registrar_metrica(500, 30.0)
    datos = servidor.obtener_metricas()
    assert datos["peticiones"] >= 2
    assert datos["errores_5xx"] >= 1
    assert datos["tiempo_medio_ms"] > 0


def test_registro_json_de_peticion_sin_query(caplog) -> None:
    import json
    import logging

    from Api import servidor

    formato = servidor._FormatoJson()
    registro = logging.LogRecord("map_coding", logging.INFO, __file__, 1, "peticion", None, None)
    registro.campos = {"metodo": "GET", "ruta": "/api/salud", "estado": 200, "ms": 1.5}
    evento = json.loads(formato.format(registro))
    assert evento["mensaje"] == "peticion" and evento["estado"] == 200 and evento["nivel"] == "INFO"
    assert "token" not in json.dumps(evento)
