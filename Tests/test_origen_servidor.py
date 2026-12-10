"""El servidor rechaza peticiones de paginas externas (CSRF) y Host ajeno (DNS rebinding)."""

import http.client
from http.server import ThreadingHTTPServer
import threading
import unittest

from Api import servidor


class TestOrigenServidor(unittest.TestCase):
    def test_funcion_origen_permitido(self) -> None:
        ok = servidor.origen_permitido
        self.assertTrue(ok({"Host": "127.0.0.1:8765"}))
        self.assertTrue(ok({"Host": "localhost:8765", "Origin": "http://localhost:5173"}))
        self.assertTrue(ok({"Host": "[::1]:8765", "Origin": "http://[::1]:5173"}))
        self.assertFalse(ok({"Host": "evil.com"}))
        self.assertFalse(ok({"Host": "127.0.0.1:8765", "Origin": "https://evil.com"}))
        self.assertFalse(ok({"Host": "127.0.0.1:8765", "Origin": "null"}))
        self.assertFalse(ok({}))

    def test_servidor_responde_403_a_origen_externo(self) -> None:
        srv = ThreadingHTTPServer(("127.0.0.1", 0), servidor.ManejadorHttp)
        hilo = threading.Thread(target=srv.serve_forever, daemon=True)
        hilo.start()
        try:
            con = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=5)
            con.request("POST", "/api/nada", body="{}", headers={"Origin": "https://evil.com"})
            self.assertEqual(con.getresponse().status, 403)
            con = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=5)
            con.request("GET", "/api/nada", headers={"Host": "evil.com"})
            self.assertEqual(con.getresponse().status, 403)
            con = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=5)
            con.request("GET", "/api/nada")
            self.assertNotEqual(con.getresponse().status, 403)  # local sin Origin: pasa (404 de ruta)
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
