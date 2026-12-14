"""Proxy mismo-origen e inspector visual en vivo para aplicaciones locales."""

from __future__ import annotations

import inspect
import ipaddress
import json
import re
import socket
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

_HOSTS_LOCALES = {"localhost", "127.0.0.1"}
_MAX_BYTES_RESPUESTA_PROXY = 10 * 1024 * 1024
_MAX_REDIRECCIONES_PROXY = 5
_METODOS_PERMITIDOS = {"GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"}
_CABECERAS_BLOQUEADAS = {
    "authorization",
    "proxy-authorization",
    "cookie",
    "set-cookie",
    "x-api-key",
    "host",
    "connection",
    "content-length",
    "transfer-encoding",
    "accept-encoding",
}
_SESIONES_POR_PUERTO: dict[int, str] = {}

_SCRIPT_INSPECTOR_JS = r"""
(function () {
  if (window.__mapStudioInspectorActivo) return;
  window.__mapStudioInspectorActivo = true;

  var modoInspeccion = false;
  var ultimoResaltado = null;

  var cajaHover = document.createElement("div");
  cajaHover.id = "__mapstudio_hover_box";
  cajaHover.style.cssText = [
    "position: fixed",
    "pointer-events: none",
    "z-index: 2147483646",
    "border: 2px dashed #38bdf8",
    "background: rgba(56, 189, 248, 0.10)",
    "border-radius: 4px",
    "display: none",
    "box-sizing: border-box"
  ].join(";");

  var cajaSeleccion = document.createElement("div");
  cajaSeleccion.id = "__mapstudio_select_box";
  cajaSeleccion.style.cssText = [
    "position: fixed",
    "pointer-events: none",
    "z-index: 2147483647",
    "border: 2px solid #f59e0b",
    "background: rgba(245, 158, 11, 0.12)",
    "border-radius: 4px",
    "display: none",
    "box-sizing: border-box"
  ].join(";");

  function asegurarCajas() {
    var raiz = document.body || document.documentElement;
    if (!raiz) return;
    if (!cajaHover.parentNode) raiz.appendChild(cajaHover);
    if (!cajaSeleccion.parentNode) raiz.appendChild(cajaSeleccion);
  }

  function posicionarCaja(caja, el) {
    if (!el || !el.getBoundingClientRect) {
      caja.style.display = "none";
      return;
    }
    var r = el.getBoundingClientRect();
    caja.style.top = r.top + "px";
    caja.style.left = r.left + "px";
    caja.style.width = Math.max(r.width, 2) + "px";
    caja.style.height = Math.max(r.height, 2) + "px";
    caja.style.display = "block";
  }

  function escaparIdentificador(valor) {
    if (window.CSS && typeof window.CSS.escape === "function") {
      return window.CSS.escape(valor);
    }
    return String(valor).replace(/[^a-zA-Z0-9_-]/g, "\\$&");
  }

  function calcularSelector(el) {
    if (!el || el.nodeType !== 1) return "";
    if (el.id) {
      var porId = "#" + escaparIdentificador(el.id);
      try {
        if (document.querySelectorAll(porId).length === 1) return porId;
      } catch (_e) {}
    }
    var partes = [];
    var actual = el;
    while (actual && actual.nodeType === 1 && actual.tagName.toLowerCase() !== "html") {
      var tag = actual.tagName.toLowerCase();
      if (actual.id) {
        partes.unshift("#" + escaparIdentificador(actual.id));
        break;
      }
      var parte = tag;
      var clases = [];
      if (actual.classList && actual.classList.length) {
        for (var i = 0; i < actual.classList.length && clases.length < 2; i++) {
          var c = actual.classList[i];
          if (c && c.indexOf("__mapstudio") !== 0) {
            clases.push("." + escaparIdentificador(c));
          }
        }
      }
      if (clases.length) {
        parte += clases.join("");
      }
      var padre = actual.parentElement;
      if (padre) {
        var hermanos = [];
        for (var j = 0; j < padre.children.length; j++) {
          if (padre.children[j].tagName === actual.tagName) {
            hermanos.push(padre.children[j]);
          }
        }
        if (hermanos.length > 1) {
          var idx = hermanos.indexOf(actual) + 1;
          parte += ":nth-of-type(" + idx + ")";
        }
      }
      partes.unshift(parte);
      actual = padre;
      if (partes.length >= 5) break;
    }
    return partes.join(" > ");
  }

  function nombreComponenteFiber(fiber) {
    if (!fiber || !fiber.type) return "";
    if (typeof fiber.type === "string") return "";
    if (typeof fiber.type === "function") {
      return fiber.type.displayName || fiber.type.name || "";
    }
    if (typeof fiber.type === "object") {
      if (fiber.type.displayName) return fiber.type.displayName;
      if (fiber.type.render) return fiber.type.render.displayName || fiber.type.render.name || "";
      if (fiber.type.type) return fiber.type.type.displayName || fiber.type.type.name || "";
    }
    return "";
  }

  function extraerOrigenReact(el) {
    var dataOrigen = el.getAttribute("data-origen") || el.getAttribute("data-source") || el.getAttribute("data-jsx-source") || "";
    var resultado = {
      componente: "",
      archivo: "",
      linea: null,
      columna: null,
      fuente: dataOrigen
    };
    try {
      var claves = Object.keys(el);
      var claveFiber = null;
      var claveProps = null;
      for (var i = 0; i < claves.length; i++) {
        if (!claveFiber && (claves[i].indexOf("__reactFiber$") === 0 || claves[i].indexOf("__reactInternalInstance$") === 0)) {
          claveFiber = claves[i];
        }
        if (!claveProps && claves[i].indexOf("__reactProps$") === 0) {
          claveProps = claves[i];
        }
      }
      if (claveProps && el[claveProps]) {
        var props = el[claveProps];
        if (!resultado.fuente && (props["data-origen"] || props["data-source"])) {
          resultado.fuente = String(props["data-origen"] || props["data-source"]);
        }
      }
      if (claveFiber && el[claveFiber]) {
        var curr = el[claveFiber];
        var pasos = 0;
        while (curr && pasos < 20) {
          if (!resultado.componente) {
            var nombre = nombreComponenteFiber(curr);
            if (nombre) resultado.componente = nombre;
          }
          if (!resultado.archivo && curr._debugSource) {
            resultado.archivo = curr._debugSource.fileName || "";
            resultado.linea = curr._debugSource.lineNumber || null;
            resultado.columna = curr._debugSource.columnNumber || null;
          }
          if (resultado.componente && resultado.archivo) break;
          curr = curr.return;
          pasos++;
        }
      }
    } catch (_e) {}
    if (!resultado.fuente && resultado.archivo) {
      resultado.fuente = resultado.archivo + (resultado.linea ? ":" + resultado.linea : "");
    }
    return resultado;
  }

  function extraerDatosElemento(el) {
    var rect = el.getBoundingClientRect();
    var cs = window.getComputedStyle(el);
    var texto = (el.innerText || el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 240);
    return {
      tipo: "mapstudio:elemento",
      selector: calcularSelector(el),
      etiqueta: el.tagName.toLowerCase(),
      texto: texto,
      dimensiones: {
        ancho: Math.round(rect.width),
        alto: Math.round(rect.height),
        x: Math.round(rect.left),
        y: Math.round(rect.top)
      },
      estilos: {
        color: cs.color,
        backgroundColor: cs.backgroundColor,
        fontSize: cs.fontSize,
        padding: cs.padding,
        margin: cs.margin,
        display: cs.display
      },
      origen: extraerOrigenReact(el)
    };
  }

  document.addEventListener("mousemove", function (ev) {
    if (!modoInspeccion) return;
    asegurarCajas();
    var el = ev.target;
    if (!el || el === cajaHover || el === cajaSeleccion) return;
    posicionarCaja(cajaHover, el);
  }, true);

  document.addEventListener("click", function (ev) {
    if (!modoInspeccion) return;
    var el = ev.target;
    if (!el || el === cajaHover || el === cajaSeleccion) return;
    ev.preventDefault();
    ev.stopPropagation();
    asegurarCajas();
    ultimoResaltado = el;
    posicionarCaja(cajaSeleccion, el);
    var payload = extraerDatosElemento(el);
    if (window.parent && window.parent !== window) {
      window.parent.postMessage(payload, "*");
    }
  }, true);

  window.addEventListener("scroll", function () {
    if (ultimoResaltado && cajaSeleccion.style.display === "block") {
      posicionarCaja(cajaSeleccion, ultimoResaltado);
    }
  }, true);

  window.addEventListener("message", function (ev) {
    var datos = ev.data;
    if (!datos || typeof datos !== "object") return;
    if (datos.tipo === "mapstudio:modo") {
      modoInspeccion = Boolean(datos.activo);
      if (!modoInspeccion) {
        cajaHover.style.display = "none";
      } else {
        asegurarCajas();
      }
      return;
    }
    if (datos.tipo === "mapstudio:preview" && datos.selector) {
      var objetivo = null;
      try {
        objetivo = document.querySelector(String(datos.selector));
      } catch (_e) {
        objetivo = null;
      }
      if (!objetivo) return;
      if (datos.css) {
        if (typeof datos.css === "string") {
          objetivo.style.cssText += ";" + datos.css;
        } else if (typeof datos.css === "object") {
          var clavesCss = Object.keys(datos.css);
          for (var i = 0; i < clavesCss.length; i++) {
            var prop = clavesCss[i];
            objetivo.style[prop] = String(datos.css[prop]);
          }
        }
      }
      if (datos.texto !== undefined && datos.texto !== null) {
        objetivo.textContent = String(datos.texto);
      }
      if (ultimoResaltado === objetivo) {
        posicionarCaja(cajaSeleccion, objetivo);
      }
      return;
    }
    if (datos.tipo === "mapstudio:tema") {
      var idEstilo = "__mapstudio_tema_vivo";
      var existente = document.getElementById(idEstilo);
      if (datos.reset || !datos.css) {
        if (existente && existente.parentNode) {
          existente.parentNode.removeChild(existente);
        }
        return;
      }
      var estilo = existente || document.createElement("style");
      estilo.id = idEstilo;
      estilo.textContent = String(datos.css);
      if (!estilo.parentNode) {
        (document.head || document.documentElement).appendChild(estilo);
      }
      if (window.parent && window.parent !== window) {
        window.parent.postMessage({ tipo: "mapstudio:tema_aplicado", slug: String(datos.slug || "") }, "*");
      }
    }
  });
})();
""".strip()


class _BloqueadorRedireccionExterna(urllib.request.HTTPRedirectHandler):
    """Impide que el proxy siga redirecciones hacia hosts no locales y limita saltos."""

    max_redirections = _MAX_REDIRECCIONES_PROXY

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        destino = urllib.parse.urljoin(req.full_url, newurl)
        validar_url_local(destino)
        return super().redirect_request(req, fp, code, msg, headers, destino)


def validar_url_local(url: str) -> str:
    """Valida que la URL apunte exclusivamente a http://localhost o http://127.0.0.1."""
    texto = (url or "").strip()
    if not texto:
        raise ValueError("La URL local es obligatoria.")
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in texto):
        raise ValueError("La URL local contiene espacios o caracteres de control no permitidos.")

    partes = urllib.parse.urlsplit(texto)
    esquema = (partes.scheme or "").lower()
    if esquema != "http":
        raise ValueError("Solo se permiten URLs con esquema http:// hacia localhost o 127.0.0.1.")

    if partes.username is not None or partes.password is not None:
        raise ValueError("No se permiten credenciales embebidas en la URL local.")

    host = (partes.hostname or "").lower()
    if host not in _HOSTS_LOCALES:
        # Verificar explicitamente que no sea otra IP privada o dominio externo
        try:
            ipaddress.ip_address(host)
        except ValueError:
            pass
        raise ValueError("Solo se permiten URLs locales (http://localhost o http://127.0.0.1).")

    if host == "localhost":
        try:
            infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
        except OSError as exc:
            raise ValueError("No se pudo resolver localhost a una direccion loopback.") from exc
        for info in infos:
            ip_str = str(info[4][0]).split("%", 1)[0]
            if not ipaddress.ip_address(ip_str).is_loopback:
                raise ValueError("localhost resolvio fuera de loopback.")

    try:
        puerto = partes.port
    except ValueError as exc:
        raise ValueError("Puerto invalido en la URL local.") from exc

    if puerto is not None and not (1 <= puerto <= 65535):
        raise ValueError("Puerto fuera de rango en la URL local.")

    base = f"http://{host}:{puerto}" if puerto is not None else f"http://{host}"
    return base


def registrar_sesion_puerto(url_app: str) -> tuple[str, int]:
    """Valida y registra la URL base asociada a su puerto local."""
    url_limpia = validar_url_local(url_app)
    puerto = urllib.parse.urlsplit(url_limpia).port or 80
    _SESIONES_POR_PUERTO[puerto] = url_limpia
    return url_limpia, puerto


def resolver_url_por_puerto(puerto: int) -> str:
    """Obtiene la URL local registrada para un puerto o construye http://127.0.0.1:<puerto>."""
    if not (1 <= puerto <= 65535):
        raise ValueError("Puerto invalido para el proxy local.")
    return _SESIONES_POR_PUERTO.get(puerto, f"http://127.0.0.1:{puerto}")


def obtener_script_inspector() -> str:
    """Devuelve el script JS autocontenido para inspeccion visual y preview en vivo."""
    return _SCRIPT_INSPECTOR_JS


def _inyectar_en_html(html: str, prefijo_proxy: str = "") -> str:
    """Inyecta el script del inspector y ajusta base/rutas relativas en documentos HTML."""
    resultado = html
    if prefijo_proxy:
        prefijo = prefijo_proxy.rstrip("/") + "/"
        # Reescribir atributos root-relative (href="/..." o src="/...", evitando "//")
        resultado = re.sub(
            r'((?:href|src|action)\s*=\s*["\'])/(?!/)',
            rf"\1{prefijo}",
            resultado,
            flags=re.IGNORECASE,
        )
        etiqueta_base = f'<base href="{prefijo}">'
        if "<head" in resultado.lower():
            resultado = re.sub(
                r"(<head[^>]*>)",
                rf"\1{etiqueta_base}",
                resultado,
                count=1,
                flags=re.IGNORECASE,
            )
        else:
            resultado = etiqueta_base + resultado

    bloque_script = f"<script>{obtener_script_inspector()}</script>"
    if re.search(r"</body>", resultado, flags=re.IGNORECASE):
        resultado = re.sub(
            r"</body>",
            lambda _m: f"{bloque_script}</body>",
            resultado,
            count=1,
            flags=re.IGNORECASE,
        )
    else:
        resultado = resultado + bloque_script
    return resultado


def _leer_respuesta_acotada(respuesta: Any, limite: int = _MAX_BYTES_RESPUESTA_PROXY) -> bytes:
    """Lee el cuerpo de respuesta HTTP respetando un tope estricto de bytes."""
    firma = inspect.signature(respuesta.read)
    datos = respuesta.read() if len(firma.parameters) == 0 else respuesta.read(limite + 1)
    if len(datos) > limite:
        raise ValueError(f"La respuesta del proxy supera el limite permitido de {limite} bytes.")
    return bytes(datos)


def reenviar_peticion_local(
    url_base: str,
    ruta: str,
    metodo: str = "GET",
    cuerpo: bytes | None = None,
    cabeceras: dict[str, str] | None = None,
    prefijo_proxy: str = "",
) -> tuple[int, str, bytes]:
    """Reenvia una peticion HTTP hacia localhost/127.0.0.1 e inyecta el inspector en HTML."""
    base_limpia = validar_url_local(url_base)
    metodo_limpio = (metodo or "GET").strip().upper()
    if metodo_limpio not in _METODOS_PERMITIDOS:
        raise ValueError(f"Metodo HTTP no permitido en proxy local: {metodo_limpio}")

    ruta_str = (ruta or "").strip()
    if any(ord(c) < 32 or ord(c) == 127 or c.isspace() for c in ruta_str):
        raise ValueError("La ruta del proxy contiene espacios o caracteres de control no permitidos.")
    if ruta_str.startswith(("http://", "https://", "//")):
        raise ValueError("La ruta del proxy debe ser relativa al servidor local.")
    ruta_normalizada = ruta_str if ruta_str.startswith("/") else f"/{ruta_str}"
    url_destino = f"{base_limpia}{ruta_normalizada}"

    cabeceras_limpias: dict[str, str] = {"Accept-Encoding": "identity"}
    if cabeceras:
        for clave, valor in cabeceras.items():
            if clave.lower() not in _CABECERAS_BLOQUEADAS and valor:
                cabeceras_limpias[clave] = valor

    peticion = urllib.request.Request(
        url_destino,
        data=cuerpo if metodo_limpio in {"POST", "PUT", "PATCH"} else None,
        headers=cabeceras_limpias,
        method=metodo_limpio,
    )
    opener = urllib.request.build_opener(_BloqueadorRedireccionExterna())

    try:
        with opener.open(peticion, timeout=15) as respuesta:
            estado = int(getattr(respuesta, "status", 200))
            tipo_contenido = respuesta.headers.get("Content-Type", "application/octet-stream")
            contenido = _leer_respuesta_acotada(respuesta)
    except urllib.error.HTTPError as exc:
        estado = int(exc.code)
        tipo_contenido = exc.headers.get("Content-Type", "text/plain; charset=utf-8") if exc.headers else "text/plain"
        contenido = _leer_respuesta_acotada(exc)
    except urllib.error.URLError as exc:
        raise RuntimeError(f"No se pudo conectar con la app local ({base_limpia}): {exc.reason}") from exc

    if "text/html" in tipo_contenido.lower():
        html = contenido.decode("utf-8", errors="replace")
        html_inyectado = _inyectar_en_html(html, prefijo_proxy=prefijo_proxy)
        contenido = html_inyectado.encode("utf-8")

    return estado, tipo_contenido, contenido


def _formatear_diccionario_estilos(valor: Any) -> str:
    """Convierte un diccionario o cadena de estilos a una representacion legible."""
    if not valor:
        return "(sin cambios)"
    if isinstance(valor, str):
        return valor.strip() or "(sin cambios)"
    if isinstance(valor, dict):
        pares = [f"{k}: {v}" for k, v in valor.items() if v is not None and str(v) != ""]
        return "; ".join(pares) if pares else "(sin cambios)"
    return json.dumps(valor, ensure_ascii=False)


def _formatear_origen_jsx(marcador: dict[str, Any]) -> str:
    """Extrae una linea legible de componente/origen JSX del marcador."""
    origen = marcador.get("origen")
    componente = str(marcador.get("componente") or "").strip()
    if isinstance(origen, dict):
        comp = str(origen.get("componente") or componente).strip()
        archivo = str(origen.get("archivo") or "").strip()
        linea = origen.get("linea")
        fuente = str(origen.get("fuente") or "").strip()
        ubicacion = f"{archivo}:{linea}" if archivo and linea else (archivo or fuente)
        if comp and ubicacion:
            return f"{comp} ({ubicacion})"
        return comp or ubicacion or "No detectado"
    if isinstance(origen, str) and origen.strip():
        return origen.strip()
    return componente or "No detectado"


def formatear_cambios_mapa(url_app: str, marcadores: list[dict[str, Any]]) -> str:
    """Genera el bloque estructurado CAMBIOS MAPA a partir de marcadores del inspector."""
    url_limpia = validar_url_local(url_app)
    lineas = [
        "CAMBIOS MAPA",
        f"URL: {url_limpia}",
        f"Total marcadores: {len(marcadores)}",
        "",
    ]
    for indice, marcador in enumerate(marcadores, start=1):
        numero = marcador.get("numero") or indice
        selector = str(marcador.get("selector") or "(sin selector)").strip()
        texto = str(marcador.get("texto") or marcador.get("texto_visible") or "").strip()
        texto_despues = str(marcador.get("texto_despues") or "").strip()
        origen_txt = _formatear_origen_jsx(marcador)
        estilos_antes = _formatear_diccionario_estilos(
            marcador.get("estilos_antes") or marcador.get("estilos")
        )
        estilos_despues = _formatear_diccionario_estilos(marcador.get("estilos_despues"))
        nota = str(
            marcador.get("nota")
            or marcador.get("pide")
            or marcador.get("comentario")
            or ""
        ).strip()

        lineas.append(f"#{numero}")
        lineas.append(f"- Selector: {selector}")
        if texto:
            lineas.append(f"- Texto visible: {texto}")
        if texto_despues and texto_despues != texto:
            lineas.append(f"- Texto nuevo: {texto_despues}")
        lineas.append(f"- Origen JSX: {origen_txt}")
        lineas.append(f"- Estilos antes: {estilos_antes}")
        lineas.append(f"- Estilos despues: {estilos_despues}")
        lineas.append(f"- PIDE: {nota or '(sin nota)'}")
        lineas.append("")

    return "\n".join(lineas).rstrip() + "\n"
