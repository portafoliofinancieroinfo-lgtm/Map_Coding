"""Registro y escaneo de repositorios web locales o URLs para extraer tokens visuales."""

import colorsys
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
from typing import Any
from urllib.parse import urlparse

from Backend import base_datos, rutas
from Backend.colores import luminancia

_PATRON_HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
_PATRON_VAR_CSS = re.compile(r"--[a-zA-Z0-9_-]+")
_PATRON_FUENTE = re.compile(r"font-family\s*:\s*([^;}{\n]+)", re.IGNORECASE)
_PATRON_SECCION = re.compile(r"<(section|header|main|footer|article)\b", re.IGNORECASE)
_PATRON_DISENO = re.compile(r"\b(grid|bento|flex|hero)\b", re.IGNORECASE)
_EXTENSIONES_ESCANEO = {".css", ".html", ".htm", ".tsx", ".jsx"}
_CARPETAS_IGNORADAS = {"node_modules", ".git", "dist", "build", ".next", "__pycache__"}
CONTEXTOS_APP: tuple[str, ...] = (
    "general",
    "saas_dashboard",
    "herramienta_dev",
    "landing_editorial",
    "ecommerce",
    "fintech",
)


def normalizar_contexto_app(contexto_app: str | None) -> str:
    """Valida y normaliza contexto_app contra CONTEXTOS_APP (vacio -> 'general')."""
    limpio = (contexto_app or "").strip().lower()
    if not limpio:
        return "general"
    if limpio not in CONTEXTOS_APP:
        raise ValueError(
            f"Contexto de app no valido: '{contexto_app}'. Usa: {', '.join(CONTEXTOS_APP)}."
        )
    return limpio


def _normalizar_etiquetas(etiquetas: list[str] | None) -> list[str]:
    if not etiquetas:
        return []
    limpias: list[str] = []
    vistas: set[str] = set()
    for item in etiquetas:
        txt = str(item or "").strip()
        clave = txt.lower()
        if txt and clave not in vistas:
            vistas.add(clave)
            limpias.append(txt[:40])
    return limpias[:12]


def _construir_scorecard_referente(
    resumen: dict[str, Any],
    etiquetas: list[str],
    captura: str,
    contexto_app: str,
) -> dict[str, Any]:
    """Calcula un scorecard determinista y sus interconexiones para un referente web."""
    tiene_captura = bool(captura)
    colores = resumen.get("colores") if isinstance(resumen.get("colores"), list) else []
    fuentes = resumen.get("fuentes") if isinstance(resumen.get("fuentes"), list) else []
    secciones = resumen.get("secciones") if isinstance(resumen.get("secciones"), list) else []
    patrones = resumen.get("patrones") if isinstance(resumen.get("patrones"), list) else []
    tiene_colores = len(colores) > 0
    tiene_fuentes = len(fuentes) > 0
    tiene_layout = len(secciones) > 0 or len(patrones) > 0
    tiene_etiquetas = len(etiquetas) > 0
    tiene_contexto = contexto_app != "general"

    reglas: list[tuple[str, bool, int]] = [
        ("Captura visual", tiene_captura, 20),
        ("Colores extraidos", tiene_colores, 25),
        ("Tipografias detectadas", tiene_fuentes, 15),
        ("Secciones o layout", tiene_layout, 20),
        ("Etiquetas asignadas", tiene_etiquetas, 10),
        ("Contexto de app especifico", tiene_contexto, 10),
    ]
    puntaje = sum(peso for _, ok, peso in reglas if ok)
    criterios = [{"nombre": nombre, "ok": ok} for nombre, ok, _ in reglas]

    resumen_tokens = (
        f"Aporta {len(colores)} colores y {len(fuentes)} fuentes para interpolacion en '{contexto_app}'."
        if (tiene_colores or tiene_fuentes)
        else f"Pendiente de extraccion visual para alimentar tokens de '{contexto_app}'."
    )
    return {
        "puntaje": max(0, min(100, int(puntaje))),
        "criterios": criterios,
        "interconexiones": {
            "front": resumen_tokens,
            "back": "Persistido en referentes_web; alimenta /api/frontend/diseno-optimo y /api/codigo/puntaje-proyecto.",
            "documentacion": f"Registrar tokens y referencias de '{contexto_app}' en la guia de estilos del proyecto.",
        },
    }


def _serializar_referente(fila: Any) -> dict[str, Any]:
    item = dict(fila)
    try:
        resumen = json.loads(item.get("resumen_json") or "{}")
    except json.JSONDecodeError:
        resumen = {}
    if not isinstance(resumen, dict):
        resumen = {}
    try:
        etiquetas = json.loads(item.get("etiquetas_json") or "[]")
    except json.JSONDecodeError:
        etiquetas = []
    if not isinstance(etiquetas, list):
        etiquetas = []
    captura = str(item.get("captura_archivo") or "").strip()
    ctx = str(item.get("contexto_app") or "").strip().lower()
    etiquetas_limpias = [str(e) for e in etiquetas if str(e).strip()]
    contexto_normalizado = ctx if ctx in CONTEXTOS_APP else "general"
    item["resumen"] = resumen
    item["etiquetas"] = etiquetas_limpias
    item["guardado"] = bool(item.get("guardado", 0))
    item["contexto_app"] = contexto_normalizado
    item["captura_archivo"] = captura
    item["captura_url"] = f"/api/referentes/capturas/{captura}" if captura else ""
    item["scorecard"] = _construir_scorecard_referente(
        resumen=resumen,
        etiquetas=etiquetas_limpias,
        captura=captura,
        contexto_app=contexto_normalizado,
    )
    return item


def registrar_referente(
    nombre: str,
    origen: str,
    tipo: str = "local",
    etiquetas: list[str] | None = None,
    contexto_app: str = "general",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Registra un repositorio o URL de referencia en SQLite."""
    etiquetas_limpias = _normalizar_etiquetas(etiquetas)
    ctx_limpio = normalizar_contexto_app(contexto_app)
    with base_datos.obtener_conexion(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO referentes_web (nombre, origen, tipo, estado, etiquetas_json, contexto_app)
            VALUES (?, ?, ?, 'pendiente', ?, ?)
            """,
            (nombre, origen, tipo, json.dumps(etiquetas_limpias, ensure_ascii=False), ctx_limpio),
        )
        referente_id = cursor.lastrowid
        fila = conn.execute(
            "SELECT * FROM referentes_web WHERE id = ?",
            (referente_id,),
        ).fetchone()
    return _serializar_referente(fila) if fila else {}


def listar_referentes(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Devuelve todos los referentes registrados ordenados por fecha."""
    with base_datos.obtener_conexion(db_path) as conn:
        filas = conn.execute(
            "SELECT * FROM referentes_web ORDER BY id DESC"
        ).fetchall()
    return [_serializar_referente(fila) for fila in filas]


def actualizar_referente(
    referente_id: int,
    guardado: bool | None = None,
    etiquetas: list[str] | None = None,
    contexto_app: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Actualiza estado guardado, etiquetas y/o contexto_app de un referente web."""
    with base_datos.obtener_conexion(db_path) as conn:
        fila = conn.execute("SELECT * FROM referentes_web WHERE id = ?", (referente_id,)).fetchone()
        if not fila:
            raise LookupError(f"Referente {referente_id} no encontrado.")
        val_guardado = (1 if guardado else 0) if guardado is not None else None
        val_etiquetas = (
            json.dumps(_normalizar_etiquetas(etiquetas), ensure_ascii=False)
            if etiquetas is not None
            else None
        )
        val_contexto = normalizar_contexto_app(contexto_app) if contexto_app is not None else None
        conn.execute(
            """
            UPDATE referentes_web
            SET guardado = COALESCE(?, guardado),
                etiquetas_json = COALESCE(?, etiquetas_json),
                contexto_app = COALESCE(?, contexto_app),
                actualizado_en = datetime('now')
            WHERE id = ?
            """,
            (val_guardado, val_etiquetas, val_contexto, referente_id),
        )
        actualizada = conn.execute("SELECT * FROM referentes_web WHERE id = ?", (referente_id,)).fetchone()
    return _serializar_referente(actualizada) if actualizada else {}


def nombre_referente(referente_id: int, db_path: Path | None = None) -> str | None:
    """Nombre de un referente por id, o None si no existe."""
    with base_datos.obtener_conexion(db_path) as conn:
        fila = conn.execute(
            "SELECT nombre FROM referentes_web WHERE id = ?",
            (referente_id,),
        ).fetchone()
    return fila["nombre"] if fila else None


def eliminar_referente(referente_id: int, db_path: Path | None = None) -> dict[str, Any]:
    """Elimina un referente web por id y su captura local si existe."""
    with base_datos.obtener_conexion(db_path) as conn:
        fila = conn.execute(
            "SELECT id, captura_archivo FROM referentes_web WHERE id = ?",
            (referente_id,),
        ).fetchone()
        if not fila:
            raise LookupError(f"Referente {referente_id} no encontrado.")
        captura = str(fila["captura_archivo"] or "").strip()
        conn.execute("DELETE FROM referentes_web WHERE id = ?", (referente_id,))
    if captura:
        carpeta = rutas.CAPTURAS_REFERENTES.resolve()
        archivo = (carpeta / Path(captura).name).resolve()
        if archivo.parent == carpeta and archivo.is_file():
            try:
                archivo.unlink()
            except OSError:
                pass
    return {"ok": True, "eliminado_id": referente_id}


def _errores_playwright() -> tuple[type[Exception], ...]:
    """Excepcion base de Playwright (timeouts, red, navegador ausente), si el paquete esta instalado."""
    try:
        from playwright.sync_api import Error  # type: ignore
    except ImportError:
        return ()
    return (Error,)


def _recorrer_sin_ignoradas(raiz: Path):
    """Itera archivos en orden estable sin entrar en carpetas ignoradas (node_modules, .git...)."""
    for carpeta, subcarpetas, archivos in os.walk(raiz):
        subcarpetas[:] = sorted(d for d in subcarpetas if d not in _CARPETAS_IGNORADAS)
        for nombre in sorted(archivos):
            yield Path(carpeta) / nombre


def escanear_directorio_local(ruta_repo: str | Path, max_archivos: int = 40) -> dict[str, Any]:
    """Escanea archivos CSS, HTML, TSX y JSX locales para extraer tokens y patrones."""
    raiz = Path(ruta_repo)
    if not raiz.exists():
        raise FileNotFoundError(f"No existe la ruta de referente: {raiz}")

    colores: list[str] = []
    variables_css: list[str] = []
    fuentes: list[str] = []
    secciones: list[str] = []
    patrones: list[str] = []
    archivos_analizados = 0

    for archivo in _recorrer_sin_ignoradas(raiz):
        if archivos_analizados >= max_archivos:
            break
        if archivo.suffix.lower() not in _EXTENSIONES_ESCANEO:
            continue
        try:
            texto = archivo.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        archivos_analizados += 1
        colores.extend(_PATRON_HEX.findall(texto))
        variables_css.extend(_PATRON_VAR_CSS.findall(texto))
        fuentes.extend(m.strip().strip("\"'") for m in _PATRON_FUENTE.findall(texto))
        secciones.extend(m.lower() for m in _PATRON_SECCION.findall(texto))
        patrones.extend(m.lower() for m in _PATRON_DISENO.findall(texto))

    return {
        "ruta": str(raiz),
        "archivos_analizados": archivos_analizados,
        "colores": sorted(set(c.upper() for c in colores))[:30],
        "variables_css": sorted(set(variables_css))[:40],
        "fuentes": sorted(set(f for f in fuentes if f))[:15],
        "patrones": sorted(set(patrones)),
        "secciones": sorted(set(secciones)),
    }


_HOSTS_INTERNOS_BLOQUEADOS = frozenset(
    {"localhost", "metadata", "metadata.google.internal", "instance-data"}
)
_SUFIJOS_INTERNOS_BLOQUEADOS = (".localhost", ".local", ".internal", ".arpa")
_RED_NAT64 = ipaddress.IPv6Network("64:ff9b::/96")
_MAX_REDIRECCIONES_WEB = 5


def _es_ip_publica_segura(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """Devuelve True solo si la IP es global y no encapsula destinos privados o locales."""
    if (
        not ip_obj.is_global
        or ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    ):
        return False
    if isinstance(ip_obj, ipaddress.IPv6Address):
        if ip_obj.ipv4_mapped is not None:
            return _es_ip_publica_segura(ip_obj.ipv4_mapped)
        if ip_obj.sixtofour is not None:
            return _es_ip_publica_segura(ip_obj.sixtofour)
        if ip_obj.teredo is not None:
            return _es_ip_publica_segura(ip_obj.teredo[0]) and _es_ip_publica_segura(ip_obj.teredo[1])
        if ip_obj in _RED_NAT64:
            ipv4_embebida = ipaddress.IPv4Address(int(ip_obj) & 0xFFFFFFFF)
            return _es_ip_publica_segura(ipv4_embebida)
    return True


def _parsear_ip_flexible(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    """Parsea IPs estandar y variantes IPv4 enteras, octales, hexadecimales o cortas."""
    limpio = host.strip("[]")
    try:
        return ipaddress.ip_address(limpio)
    except ValueError:
        pass
    try:
        crudo = socket.inet_aton(limpio)
        return ipaddress.IPv4Address(crudo)
    except OSError:
        return None


def _resolver_y_validar_host_publico(host: str) -> bool:
    """Resuelve DNS y valida que todas las IPs resultantes sean publicas (anti-SSRF/rebinding)."""
    host_limpio = host.strip().rstrip(".").lower()
    if not host_limpio:
        return False
    if host_limpio in _HOSTS_INTERNOS_BLOQUEADOS or host_limpio.endswith(_SUFIJOS_INTERNOS_BLOQUEADOS):
        return False

    ip_literal = _parsear_ip_flexible(host_limpio)
    if ip_literal is not None:
        return _es_ip_publica_segura(ip_literal)

    try:
        infos = socket.getaddrinfo(host_limpio, None, type=socket.SOCK_STREAM)
    except OSError:
        return False
    if not infos:
        return False
    for info in infos:
        ip_str = str(info[4][0]).split("%", 1)[0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
        except ValueError:
            return False
        if not _es_ip_publica_segura(ip_obj):
            return False
    return True


def _validar_estructura_url(origen: str, esquemas_permitidos: tuple[str, ...]) -> tuple[bool, Any]:
    limpio = (origen or "").strip()
    if not limpio or "\\" in limpio:
        return False, None
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in limpio):
        return False, None
    partes = urlparse(limpio)
    if partes.scheme.lower() not in esquemas_permitidos or not partes.hostname:
        return False, None
    if partes.username is not None or partes.password is not None:
        return False, None
    try:
        puerto = partes.port
    except ValueError:
        return False, None
    if puerto is not None and not (1 <= puerto <= 65535):
        return False, None
    return True, partes


def _es_url_git(origen: str) -> bool:
    """Determina si el origen corresponde a un repositorio Git remoto https publico."""
    ok, partes = _validar_estructura_url(origen, ("https",))
    if not ok or partes is None:
        return False
    limpio = origen.strip().lower()
    if not (limpio.endswith(".git") or limpio.startswith("https://github.com/")):
        return False
    return _resolver_y_validar_host_publico(partes.hostname or "")


def _es_url_web(origen: str) -> bool:
    """Indica si el origen es una URL http(s) publica que resuelve exclusivamente a IPs publicas."""
    ok, partes = _validar_estructura_url(origen, ("http", "https"))
    if not ok or partes is None:
        return False
    return _resolver_y_validar_host_publico(partes.hostname or "")


def _instalar_bloqueador_ssrf_playwright(pagina: Any, url_data_permitida: str | None = None) -> None:
    """Bloquea redirecciones y sub-peticiones hacia destinos privados o locales en Playwright."""
    if not hasattr(pagina, "route"):
        return
    navegaciones = {"conteo": 0}

    def _interceptar(route: Any, request: Any | None = None) -> None:
        req = request if request is not None else route.request
        req_url = str(getattr(req, "url", "") or "")
        if url_data_permitida and req_url == url_data_permitida:
            route.continue_()
            return
        if callable(getattr(req, "is_navigation_request", None)) and req.is_navigation_request():
            navegaciones["conteo"] += 1
            if navegaciones["conteo"] > _MAX_REDIRECCIONES_WEB + 1:
                route.abort("blockedbyclient")
                return
        if not _es_url_web(req_url):
            route.abort("blockedbyclient")
            return
        route.continue_()

    pagina.route("**/*", _interceptar)


_TITULOS_BLOQUEO = ("attention required", "just a moment", "access denied", "are you a robot")
_PATRON_RGB = re.compile(r"rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)(?:[,/\s]+([\d.]+%?))?\s*\)")

_JS_CAPTURA_WEB = """() => {
  const sumar = (m, k) => { if (k) m[k] = (m[k] || 0) + 1; };
  const col = {}, fue = {}, sec = {}, pat = {};
  const etiquetas = ['header', 'nav', 'section', 'footer', 'main', 'article'];
  for (const e of [...document.querySelectorAll('body, body *')].slice(0, 1500)) {
    const s = getComputedStyle(e);
    if (s.display === 'none') continue;
    sumar(col, s.color);
    sumar(col, s.backgroundColor);
    if (parseFloat(s.borderTopWidth) > 0) sumar(col, s.borderTopColor);
    sumar(fue, (s.fontFamily.split(',')[0] || '').trim().replace(/["']/g, ''));
    if (s.display.includes('grid')) sumar(pat, 'grid');
    if (s.display.includes('flex')) sumar(pat, 'flex');
    const t = e.tagName.toLowerCase();
    if (etiquetas.includes(t)) sumar(sec, t);
    const clase = typeof e.className === 'string' ? e.className.toLowerCase() : '';
    for (const p of ['hero', 'bento']) if (clase.includes(p)) sumar(pat, p);
  }
  return { col, fue, sec, pat, titulo: document.title };
}"""


def _rgb_a_hex(valor: str) -> str | None:
    """Convierte 'rgb(...)' o 'rgba(...)' a '#RRGGBB'; None si es transparente o invalido."""
    m = _PATRON_RGB.fullmatch(valor.strip())
    if not m:
        return None
    alfa = m.group(4)
    if alfa is not None:
        a = float(alfa[:-1]) / 100 if alfa.endswith("%") else float(alfa)
        if a == 0:
            return None
    r, g, b = (min(255, int(m.group(i))) for i in (1, 2, 3))
    return f"#{r:02X}{g:02X}{b:02X}"


def _top_por_frecuencia(conteo: dict[str, int], limite: int) -> list[str]:
    return [k for k, _ in sorted(conteo.items(), key=lambda kv: -kv[1])[:limite]]


def capturar_sitio_web(
    url: str,
    timeout_ms: int = 20000,
    guardar_captura_id: int | None = None,
) -> dict[str, Any]:
    """Abre la URL con Playwright, toma captura opcional y extrae colores, fuentes y patrones."""
    es_data_html = url.strip().lower().startswith("data:text/html,")
    if not es_data_html and not _es_url_web(url):
        raise ValueError("URL no permitida: usa una URL http(s) publica (sin localhost ni IPs privadas).")
    from playwright.sync_api import sync_playwright  # type: ignore

    captura_nombre = ""
    with sync_playwright() as p:
        navegador = p.chromium.launch(headless=True)
        try:
            pagina = navegador.new_page(viewport={"width": 1440, "height": 900})
            _instalar_bloqueador_ssrf_playwright(
                pagina,
                url_data_permitida=url if es_data_html else None,
            )
            pagina.goto(url, wait_until="load", timeout=timeout_ms)
            datos = pagina.evaluate(_JS_CAPTURA_WEB)
            if guardar_captura_id is not None:
                rutas.CAPTURAS_REFERENTES.mkdir(parents=True, exist_ok=True)
                captura_nombre = f"ref_{guardar_captura_id}.png"
                pagina.screenshot(path=str(rutas.CAPTURAS_REFERENTES / captura_nombre), full_page=False)
        finally:
            navegador.close()

    titulo = str(datos.get("titulo", ""))
    if any(m in titulo.lower() for m in _TITULOS_BLOQUEO):
        raise RuntimeError(f"El sitio bloquea navegadores automatizados ({titulo.strip()!r}); usa un repositorio o carpeta local.")

    colores: dict[str, int] = {}
    for valor, veces in datos["col"].items():
        hexa = _rgb_a_hex(valor)
        if hexa:
            colores[hexa] = colores.get(hexa, 0) + veces
    return {
        "url": url,
        "titulo": datos.get("titulo", ""),
        "archivos_analizados": 1,
        # Ordenados por frecuencia de uso en la pagina, no alfabeticamente.
        "colores": _top_por_frecuencia(colores, 12),
        "variables_css": [],
        "fuentes": _top_por_frecuencia(datos["fue"], 8),
        "patrones": sorted(datos["pat"]),
        "secciones": sorted(datos["sec"]),
        "captura_archivo": captura_nombre,
    }


_PALETA_DEFECTO = {"fondo": "#0D043A", "primario": "#206FE3", "acento": "#F9AFED", "texto": "#FFFFFF"}
_FUENTES_GENERICAS = {"serif", "sans-serif", "monospace", "system-ui", "cursive", "fantasy", "ui-sans-serif"}


def _parsear_hex(valor: str) -> tuple[int, int, int] | None:
    h = valor.strip().lstrip("#")
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h[:3])
    elif len(h) in (6, 8):
        h = h[:6]
    else:
        return None
    try:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except ValueError:
        return None


def _contraste(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _saturacion(rgb: tuple[int, int, int]) -> float:
    return colorsys.rgb_to_hsv(*(c / 255 for c in rgb))[1]


def _a_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def asignar_paleta(colores: list[str]) -> dict[str, str]:
    """Asigna fondo, texto, primario y acento segun luminancia y saturacion, no por orden de aparicion."""
    unicos: list[tuple[int, int, int]] = []
    for valor in colores:
        rgb = _parsear_hex(valor)
        if rgb and rgb not in unicos:
            unicos.append(rgb)
    if not unicos:
        return dict(_PALETA_DEFECTO)

    fondo = min(unicos, key=luminancia)
    texto = max(unicos, key=luminancia)
    if _contraste(fondo, texto) < 4.5:
        texto = (255, 255, 255) if luminancia(fondo) < 0.4 else (13, 4, 58)
    if _contraste(fondo, texto) < 4.5:
        fondo = _parsear_hex(_PALETA_DEFECTO["fondo"]) or fondo

    vivos = sorted(
        (c for c in unicos if c not in (fondo, texto) and _saturacion(c) >= 0.15 and _contraste(fondo, c) >= 3),
        key=lambda c: -_saturacion(c),
    )
    primario = vivos[0] if vivos else _parsear_hex(_PALETA_DEFECTO["primario"])
    distinto = [c for c in vivos[1:] if sum(abs(x - y) for x, y in zip(c, primario)) > 120]
    acento = distinto[0] if distinto else _parsear_hex(_PALETA_DEFECTO["acento"])
    return {"fondo": _a_hex(fondo), "primario": _a_hex(primario), "acento": _a_hex(acento), "texto": _a_hex(texto)}


def elegir_fuentes(fuentes: list[str]) -> dict[str, str]:
    """Elige tipografia principal y secundaria descartando variables CSS y familias genericas."""
    reales = [f for f in fuentes if f and not f.startswith("var(") and f.lower() not in _FUENTES_GENERICAS]
    return {
        "principal": reales[0] if reales else "Inter, sans-serif",
        "secundaria": reales[1] if len(reales) > 1 else "Space Grotesk, sans-serif",
    }


def _slug_repositorio(origen: str) -> str:
    """Construye un nombre de carpeta seguro para cachear un repositorio remoto."""
    segmento = origen.rstrip("/").split("/")[-1]
    if segmento.endswith(".git"):
        segmento = segmento[:-4]
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", segmento).strip("_").lower() or "referente_git"
    return f"{slug}_{hashlib.sha1(origen.encode('utf-8')).hexdigest()[:8]}"  # repos homonimos no comparten cache


def _clonar_si_necesario(origen: str) -> Path:
    """Clona superficialmente un repositorio Git en REFERENTES_CACHE si aun no existe."""
    if not _es_url_git(origen):
        raise ValueError("URL Git no permitida: debe ser https:// hacia un host publico.")
    rutas.REFERENTES_CACHE.mkdir(parents=True, exist_ok=True)
    destino = rutas.REFERENTES_CACHE / _slug_repositorio(origen)
    if destino.exists() and any(destino.iterdir()):
        return destino
    parcial = destino.with_name(destino.name + ".parcial")
    shutil.rmtree(parcial, ignore_errors=True)
    entorno_git = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        subprocess.run(
            [
                "git",
                "-c",
                "protocol.file.allow=never",
                "-c",
                "protocol.ext.allow=never",
                "-c",
                "http.followRedirects=false",
                "clone",
                "--depth",
                "1",
                "--",
                origen,
                str(parcial),
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
            env=entorno_git,
        )
    except (subprocess.SubprocessError, OSError):
        shutil.rmtree(parcial, ignore_errors=True)  # un clon a medias no debe reutilizarse
        raise
    parcial.rename(destino)
    return destino


def _guardar_tendencias(
    conn: Any,
    referente_id: int,
    resumen: dict[str, Any],
) -> None:
    """Registra el resumen de tokens extraidos en la tabla tendencias_extraidas."""
    conn.execute("DELETE FROM tendencias_extraidas WHERE referente_id = ?", (referente_id,))
    conn.execute(
        """
        INSERT INTO tendencias_extraidas (referente_id, categoria, tokens_json, notas)
        VALUES (?, ?, ?, ?)
        """,
        (
            referente_id,
            "tokens_visuales",
            json.dumps(resumen, ensure_ascii=False),
            f"Escaneo de {resumen.get('archivos_analizados', 0)} archivos.",
        ),
    )


def analizar_referente(referente_id: int, db_path: Path | None = None) -> dict[str, Any]:
    """Escanea un referente local o Git y guarda el resumen en SQLite."""
    with base_datos.obtener_conexion(db_path) as conn:
        fila = conn.execute(
            "SELECT * FROM referentes_web WHERE id = ?",
            (referente_id,),
        ).fetchone()
        if not fila:
            raise LookupError(f"Referente {referente_id} no encontrado.")
        ref = dict(fila)

    origen = str(ref["origen"]).strip()
    ruta_local = Path(origen)

    if ruta_local.exists() and ruta_local.is_dir():
        resumen = escanear_directorio_local(ruta_local)
        estado = "analizado"
    elif _es_url_git(origen):
        try:
            destino_cache = _clonar_si_necesario(origen)
            resumen = escanear_directorio_local(destino_cache)
            resumen["origen"] = origen
            estado = "analizado"
        except (subprocess.SubprocessError, OSError, FileNotFoundError) as exc:
            resumen = {
                "origen": origen,
                "nota": "No se pudo clonar el repositorio remoto.",
                "error": str(exc),
                "colores": [],
                "variables_css": [],
                "fuentes": [],
                "patrones": [],
                "secciones": [],
            }
            estado = "pendiente_red"
    elif _es_url_web(origen):
        try:
            resumen = capturar_sitio_web(origen, guardar_captura_id=referente_id)
            estado = "analizado"
        except (ImportError, OSError, ValueError, *_errores_playwright()) as exc:
            resumen = {
                "origen": origen,
                "nota": "No se pudo capturar el sitio web.",
                "error": str(exc)[:300],
                "colores": [],
                "variables_css": [],
                "fuentes": [],
                "patrones": [],
                "secciones": [],
            }
            estado = "pendiente_red"
    else:
        resumen = {
            "origen": origen,
            "nota": "Origen no valido: usa una carpeta local, un repositorio https o una URL http(s) publica.",
            "colores": [],
            "variables_css": [],
            "fuentes": [],
            "patrones": [],
            "secciones": [],
        }
        estado = "pendiente_red"

    captura_archivo = str(resumen.get("captura_archivo") or ref.get("captura_archivo") or "").strip()
    with base_datos.obtener_conexion(db_path) as conn:
        conn.execute(
            """
            UPDATE referentes_web
            SET estado = ?, resumen_json = ?, captura_archivo = ?, actualizado_en = datetime('now')
            WHERE id = ?
            """,
            (estado, json.dumps(resumen, ensure_ascii=False), captura_archivo, referente_id),
        )
        if estado == "analizado":
            _guardar_tendencias(conn, referente_id, resumen)
        fila_act = conn.execute("SELECT * FROM referentes_web WHERE id = ?", (referente_id,)).fetchone()

    return {
        "id": referente_id,
        "estado": estado,
        "resumen": resumen,
        "referente": _serializar_referente(fila_act) if fila_act else None,
    }


_PATRON_IMG_SRC = re.compile(r"<img\b[^>]*\bsrc=[\"']([^\"']+)[\"']", re.IGNORECASE)
_PATRON_LINK_HREF = re.compile(r"<link\b[^>]*\bhref=[\"']([^\"']+)[\"']", re.IGNORECASE)
_PATRON_SCRIPT_SRC = re.compile(r"<script\b[^>]*\bsrc=[\"']([^\"']+)[\"']", re.IGNORECASE)
_PATRON_TAG_COMP = re.compile(r"<(header|nav|main|section|article|aside|footer|form)\b([^>]*)>", re.IGNORECASE)


def _extraer_estructura_componentes(html: str) -> list[dict[str, Any]]:
    """Identifica secciones y componentes estructurales dentro de HTML."""
    componentes: list[dict[str, Any]] = []
    conteo: dict[str, int] = {}
    for tag_raw, attrs in _PATRON_TAG_COMP.findall(html or ""):
        tag = tag_raw.lower()
        conteo[tag] = conteo.get(tag, 0) + 1
        clase_m = re.search(r'\bclass=["\']([^"\']+)["\']', attrs, re.IGNORECASE)
        id_m = re.search(r'\bid=["\']([^"\']+)["\']', attrs, re.IGNORECASE)
        if len(componentes) < 25:
            componentes.append({
                "etiqueta": tag,
                "id": id_m.group(1) if id_m else "",
                "clases": clase_m.group(1).split()[:4] if clase_m else [],
            })
    if not componentes and conteo:
        return [{"etiqueta": k, "id": "", "clases": [], "cantidad": v} for k, v in conteo.items()]
    return componentes


def _extraer_assets_html(html: str) -> list[dict[str, str]]:
    """Extrae referencias a imagenes, hojas de estilo, scripts y SVG inline."""
    assets: list[dict[str, str]] = []
    vistos: set[tuple[str, str]] = set()
    for tipo, patron in (
        ("imagen", _PATRON_IMG_SRC),
        ("hoja_estilo", _PATRON_LINK_HREF),
        ("script", _PATRON_SCRIPT_SRC),
    ):
        for ref in patron.findall(html or ""):
            clave = (tipo, ref.strip())
            if ref.strip() and clave not in vistos:
                vistos.add(clave)
                assets.append({"tipo": tipo, "ruta": ref.strip()})
    svg_count = len(re.findall(r"<svg\b", html or "", re.IGNORECASE))
    if svg_count:
        assets.append({"tipo": "svg_inline", "ruta": f"{svg_count} icono(s)/ilustracion(es) SVG"})
    return assets[:60]


def extraer_template_local(ruta_carpeta: str | Path) -> dict[str, Any]:
    """Extrae HTML, CSS, JS, assets, tokens y estructura de componentes de una carpeta local."""
    raiz = Path(ruta_carpeta)
    if not raiz.is_dir():
        raise FileNotFoundError(f"No existe la carpeta del template: {raiz}")

    html_partes: list[str] = []
    css_partes: list[str] = []
    js_partes: list[str] = []
    archivos_assets: list[dict[str, str]] = []
    ext_assets = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".woff2", ".woff"}

    for archivo in _recorrer_sin_ignoradas(raiz):
        ext = archivo.suffix.lower()
        rel = str(archivo.relative_to(raiz)).replace("\\", "/")
        if ext in (".html", ".htm") and len(html_partes) < 5:
            html_partes.append(archivo.read_text(encoding="utf-8", errors="ignore")[:60000])
        elif ext == ".css" and len(css_partes) < 10:
            css_partes.append(f"/* {rel} */\n" + archivo.read_text(encoding="utf-8", errors="ignore")[:30000])
        elif ext in (".js", ".mjs") and len(js_partes) < 10:
            js_partes.append(f"// {rel}\n" + archivo.read_text(encoding="utf-8", errors="ignore")[:30000])
        elif ext in ext_assets and len(archivos_assets) < 40:
            archivos_assets.append({"tipo": "archivo_asset", "ruta": rel})

    html_total = "\n".join(html_partes)[:120000]
    css_total = "\n\n".join(css_partes)[:80000]
    js_total = "\n\n".join(js_partes)[:80000]
    escan = escanear_directorio_local(raiz)
    assets = _extraer_assets_html(html_total) + archivos_assets
    tokens = {
        "colores": escan.get("colores", []),
        "variables_css": escan.get("variables_css", []),
        "fuentes": escan.get("fuentes", []),
        "patrones": escan.get("patrones", []),
        "paleta_sugerida": asignar_paleta(escan.get("colores", [])),
        "tipografia_sugerida": elegir_fuentes(escan.get("fuentes", [])),
    }
    return {
        "html": html_total,
        "css": css_total,
        "js": js_total,
        "assets": assets[:60],
        "tokens": tokens,
        "componentes": _extraer_estructura_componentes(html_total),
        "captura_archivo": "",
    }


def extraer_template_web(url: str, timeout_ms: int = 20000) -> dict[str, Any]:
    """Extrae HTML, CSS, JS, assets, tokens, componentes y captura PNG desde una URL publica."""
    if not _es_url_web(url):
        raise ValueError("URL no permitida: usa una URL http(s) publica (sin localhost ni IPs privadas).")
    from playwright.sync_api import sync_playwright  # type: ignore

    slug = hashlib.sha1(url.encode("utf-8")).hexdigest()[:10]
    captura_nombre = f"tpl_{slug}.png"
    rutas.CAPTURAS_REFERENTES.mkdir(parents=True, exist_ok=True)

    js_extraccion = """() => {
      const estilosInline = [...document.querySelectorAll('style')].map(s => s.textContent || '').join('\\n');
      const scriptsInline = [...document.querySelectorAll('script:not([src])')].map(s => s.textContent || '').join('\\n// ---\\n');
      return {
        titulo: document.title || '',
        html: document.body ? document.body.innerHTML.slice(0, 120000) : '',
        css: estilosInline.slice(0, 80000),
        js: scriptsInline.slice(0, 60000)
      };
    }"""

    with sync_playwright() as p:
        navegador = p.chromium.launch(headless=True)
        try:
            pagina = navegador.new_page(viewport={"width": 1440, "height": 900})
            _instalar_bloqueador_ssrf_playwright(pagina)
            pagina.goto(url, wait_until="load", timeout=timeout_ms)
            vis = pagina.evaluate(_JS_CAPTURA_WEB)
            extra = pagina.evaluate(js_extraccion)
            pagina.screenshot(path=str(rutas.CAPTURAS_REFERENTES / captura_nombre), full_page=False)
        finally:
            navegador.close()

    colores_freq: dict[str, int] = {}
    for valor, veces in vis["col"].items():
        hexa = _rgb_a_hex(valor)
        if hexa:
            colores_freq[hexa] = colores_freq.get(hexa, 0) + veces
    colores_top = _top_por_frecuencia(colores_freq, 12)
    fuentes_top = _top_por_frecuencia(vis["fue"], 8)
    html_limpio = str(extra.get("html") or "")
    return {
        "titulo": str(extra.get("titulo") or ""),
        "html": html_limpio,
        "css": str(extra.get("css") or ""),
        "js": str(extra.get("js") or ""),
        "assets": _extraer_assets_html(html_limpio),
        "tokens": {
            "colores": colores_top,
            "variables_css": _PATRON_VAR_CSS.findall(str(extra.get("css") or ""))[:40],
            "fuentes": fuentes_top,
            "patrones": sorted(vis["pat"]),
            "paleta_sugerida": asignar_paleta(colores_top),
            "tipografia_sugerida": elegir_fuentes(fuentes_top),
        },
        "componentes": _extraer_estructura_componentes(html_limpio),
        "captura_archivo": captura_nombre,
    }


def _serializar_template(fila: Any) -> dict[str, Any]:
    item = dict(fila)
    for col, destino, defecto in (
        ("etiquetas_json", "etiquetas", []),
        ("assets_json", "assets", []),
        ("tokens_json", "tokens", {}),
        ("componentes_json", "componentes", []),
    ):
        try:
            valor = json.loads(item.pop(col, "") or json.dumps(defecto))
        except json.JSONDecodeError:
            valor = defecto
        item[destino] = valor
    captura = str(item.get("captura_archivo") or "").strip()
    item["captura_url"] = f"/api/referentes/capturas/{captura}" if captura else ""
    return item


def crear_template_extraido(
    nombre: str,
    fuente_url: str = "",
    licencia: str = "Por verificar",
    etiquetas: list[str] | None = None,
    html: str = "",
    css: str = "",
    js: str = "",
    assets: list[dict[str, str]] | None = None,
    tokens: dict[str, Any] | None = None,
    componentes: list[dict[str, Any]] | None = None,
    captura_archivo: str = "",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Guarda un template extraido completo en SQLite."""
    etiquetas_limpias = _normalizar_etiquetas(etiquetas)
    with base_datos.obtener_conexion(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO templates_extraidos
            (nombre, fuente_url, licencia, etiquetas_json, html, css, js, assets_json, tokens_json, componentes_json, captura_archivo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                nombre.strip() or "Template sin titulo",
                fuente_url.strip(),
                (licencia or "Por verificar").strip(),
                json.dumps(etiquetas_limpias, ensure_ascii=False),
                html,
                css,
                js,
                json.dumps(assets or [], ensure_ascii=False),
                json.dumps(tokens or {}, ensure_ascii=False),
                json.dumps(componentes or [], ensure_ascii=False),
                captura_archivo,
            ),
        )
        fila = conn.execute("SELECT * FROM templates_extraidos WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _serializar_template(fila) if fila else {}


def listar_templates_extraidos(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Lista todos los templates extraidos ordenados por id descendente."""
    with base_datos.obtener_conexion(db_path) as conn:
        filas = conn.execute("SELECT * FROM templates_extraidos ORDER BY id DESC").fetchall()
    return [_serializar_template(f) for f in filas]


def obtener_template_extraido(template_id: int, db_path: Path | None = None) -> dict[str, Any]:
    """Obtiene un template extraido por id o lanza LookupError."""
    with base_datos.obtener_conexion(db_path) as conn:
        fila = conn.execute("SELECT * FROM templates_extraidos WHERE id = ?", (template_id,)).fetchone()
    if not fila:
        raise LookupError(f"Template extraido {template_id} no encontrado.")
    return _serializar_template(fila)


def eliminar_template_extraido(template_id: int, db_path: Path | None = None) -> dict[str, Any]:
    """Elimina un template extraido por id."""
    with base_datos.obtener_conexion(db_path) as conn:
        cur = conn.execute("DELETE FROM templates_extraidos WHERE id = ?", (template_id,))
    if cur.rowcount == 0:
        raise LookupError(f"Template extraido {template_id} no encontrado.")
    return {"eliminado": True, "id": template_id}


def extraer_y_guardar_template(
    origen: str,
    nombre: str = "",
    licencia: str = "Por verificar",
    etiquetas: list[str] | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Extrae un template completo desde carpeta local o URL publica y lo guarda en SQLite."""
    limpio = (origen or "").strip()
    if not limpio:
        raise ValueError("Debes indicar una URL o carpeta local de origen.")
    ruta_local = Path(limpio)
    if ruta_local.exists() and ruta_local.is_dir():
        extra = extraer_template_local(ruta_local)
        nombre_final = nombre.strip() or ruta_local.name
    elif _es_url_web(limpio):
        extra = extraer_template_web(limpio)
        nombre_final = nombre.strip() or extra.get("titulo") or (urlparse(limpio).hostname or "Template web")
    else:
        raise ValueError("Origen no valido: indica una URL http(s) publica o una carpeta local existente.")

    return crear_template_extraido(
        nombre=nombre_final,
        fuente_url=limpio,
        licencia=licencia,
        etiquetas=etiquetas,
        html=extra["html"],
        css=extra["css"],
        js=extra["js"],
        assets=extra["assets"],
        tokens=extra["tokens"],
        componentes=extra["componentes"],
        captura_archivo=extra.get("captura_archivo", ""),
        db_path=db_path,
    )


_REFERENTES_BASE_CURADOS: tuple[dict[str, Any], ...] = (
    {
        "nombre": "Linear Dev Dark",
        "origen": "https://linear.app",
        "tipo": "web",
        "contexto_app": "herramienta_dev",
        "etiquetas": ["dark", "minimal", "dev-tool", "atajos"],
        "resumen": {
            "colores": ["#0B0C10", "#14161D", "#5E6AD2", "#8A94A6", "#F7F8F8"],
            "fuentes": ["Inter", "JetBrains Mono"],
            "patrones": ["grid", "flex", "bento"],
            "secciones": ["header", "main", "section"],
        },
    },
    {
        "nombre": "Stripe Fintech Editorial",
        "origen": "https://stripe.com",
        "tipo": "web",
        "contexto_app": "fintech",
        "etiquetas": ["fintech", "editorial", "gradiente", "bento"],
        "resumen": {
            "colores": ["#0A2540", "#FFFFFF", "#F6F9FC", "#635BFF", "#00D4FF"],
            "fuentes": ["Plus Jakarta Sans", "Inter", "JetBrains Mono"],
            "patrones": ["bento", "grid", "hero"],
            "secciones": ["header", "main", "section", "footer"],
        },
    },
    {
        "nombre": "Vercel Minimal Mono",
        "origen": "https://vercel.com",
        "tipo": "web",
        "contexto_app": "herramienta_dev",
        "etiquetas": ["mono", "alto-contraste", "dev-tool", "grid"],
        "resumen": {
            "colores": ["#000000", "#111111", "#FFFFFF", "#0070F3", "#888888"],
            "fuentes": ["Geist", "Inter", "Geist Mono"],
            "patrones": ["grid", "hero", "flex"],
            "secciones": ["header", "main", "section", "footer"],
        },
    },
    {
        "nombre": "Notion Clean Workspace",
        "origen": "https://notion.so",
        "tipo": "web",
        "contexto_app": "saas_dashboard",
        "etiquetas": ["workspace", "claro", "saas", "editorial"],
        "resumen": {
            "colores": ["#FFFFFF", "#F7F6F3", "#191919", "#2383E2", "#EB5757"],
            "fuentes": ["Inter", "Georgia", "JetBrains Mono"],
            "patrones": ["flex", "grid", "bento"],
            "secciones": ["header", "main", "article", "section"],
        },
    },
    {
        "nombre": "Shopify Polaris Commerce",
        "origen": "https://polaris.shopify.com",
        "tipo": "web",
        "contexto_app": "ecommerce",
        "etiquetas": ["ecommerce", "design-system", "accesible", "claro"],
        "resumen": {
            "colores": ["#F1F2F4", "#FFFFFF", "#1A1C1D", "#008060", "#005BD3"],
            "fuentes": ["Inter", "JetBrains Mono"],
            "patrones": ["grid", "flex"],
            "secciones": ["header", "main", "section"],
        },
    },
    {
        "nombre": "Raycast Command UI",
        "origen": "https://raycast.com",
        "tipo": "web",
        "contexto_app": "herramienta_dev",
        "etiquetas": ["command-palette", "dark", "productividad", "dev-tool"],
        "resumen": {
            "colores": ["#0D0D10", "#18181D", "#FFFFFF", "#FF6363", "#6C5CE7"],
            "fuentes": ["Inter", "JetBrains Mono"],
            "patrones": ["bento", "grid", "flex"],
            "secciones": ["header", "main", "section", "footer"],
        },
    },
)


def sembrar_referentes_base(db_path: Path | None = None) -> dict[str, Any]:
    """Siembra 6 referentes visuales de alta gama de forma idempotente (por origen)."""
    insertados = 0
    existentes = 0
    with base_datos.obtener_conexion(db_path) as conn:
        origenes_actuales = {
            str(fila[0]).strip().lower()
            for fila in conn.execute("SELECT origen FROM referentes_web").fetchall()
        }
        for ref in _REFERENTES_BASE_CURADOS:
            origen_norm = ref["origen"].strip().lower()
            if origen_norm in origenes_actuales:
                existentes += 1
                continue
            conn.execute(
                """
                INSERT INTO referentes_web
                (nombre, origen, tipo, estado, resumen_json, etiquetas_json, guardado, contexto_app)
                VALUES (?, ?, ?, 'analizado', ?, ?, 1, ?)
                """,
                (
                    ref["nombre"],
                    ref["origen"],
                    ref["tipo"],
                    json.dumps(ref["resumen"], ensure_ascii=False),
                    json.dumps(_normalizar_etiquetas(ref["etiquetas"]), ensure_ascii=False),
                    normalizar_contexto_app(ref["contexto_app"]),
                ),
            )
            origenes_actuales.add(origen_norm)
            insertados += 1

    referentes = listar_referentes(db_path=db_path)
    return {
        "ok": True,
        "insertados": insertados,
        "existentes": existentes,
        "total": len(referentes),
        "referentes": referentes,
    }
