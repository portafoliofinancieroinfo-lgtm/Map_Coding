"""Generador Auto-CLI propio (100% stdlib + --json + SKILL.md) por proyecto."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from Backend import rutas
from Modulos.Codigo import cartografia

_RE_NO_SLUG = re.compile(r"[^a-z0-9]+")


def _resolver_raiz(ruta_proyecto: str | None) -> Path:
    raiz = Path(ruta_proyecto).expanduser() if (ruta_proyecto or "").strip() else rutas.RAIZ
    if not raiz.exists() or not raiz.is_dir():
        raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {raiz}")
    return raiz.resolve()


def _normalizar_slug(nombre_app: str, nombre_carpeta: str) -> str:
    crudo = (nombre_app or "").strip()
    if crudo and (".." in crudo or "/" in crudo or "\\" in crudo or ":" in crudo):
        raise ValueError(f"Nombre de app invalido por seguridad: {nombre_app}")
    base = crudo or nombre_carpeta
    slug = _RE_NO_SLUG.sub("_", base.lower()).strip("_")
    if not slug:
        slug = "proyecto"
    return slug


def _extraer_recursos(mapa: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    """Extrae endpoints unicos y los agrupa por recurso principal."""
    vistos: set[tuple[str, str]] = set()
    endpoints: list[dict[str, Any]] = []

    for ep in mapa.get("endpoints_back") or []:
        metodo = str(ep.get("metodo") or "GET").upper()
        ruta = str(ep.get("ruta") or "").strip()
        if not ruta or (metodo, ruta) in vistos:
            continue
        vistos.add((metodo, ruta))
        endpoints.append({
            "metodo": metodo,
            "ruta": ruta,
            "archivo": str(ep.get("archivo") or ""),
            "funcion": str(ep.get("funcion") or ""),
        })

    if not endpoints:
        for item in mapa.get("front") or []:
            for llamada in item.get("llamadas_api") or []:
                ruta = str(llamada).strip()
                if not ruta or ("GET", ruta) in vistos:
                    continue
                vistos.add(("GET", ruta))
                endpoints.append({
                    "metodo": "GET",
                    "ruta": ruta,
                    "archivo": str(item.get("archivo") or ""),
                    "funcion": "consumidor_front",
                })

    recursos: dict[str, list[dict[str, Any]]] = {}
    for ep in endpoints:
        partes = [p for p in ep["ruta"].split("/") if p and p != "api" and not p.startswith("{")]
        recurso = _RE_NO_SLUG.sub("_", (partes[0] if partes else "raiz").lower()).strip("_") or "raiz"
        recursos.setdefault(recurso, []).append(ep)

    return endpoints, recursos


def _renderizar_codigo_cli(
    nombre_visible: str,
    slug: str,
    endpoints: list[dict[str, Any]],
    recursos: dict[str, list[dict[str, Any]]],
) -> str:
    """Genera el codigo Python 100% stdlib de la CLI propia del proyecto."""
    endpoints_json = json.dumps(endpoints, ensure_ascii=False, indent=2)
    recursos_json = json.dumps(recursos, ensure_ascii=False, indent=2)

    return f'''"""CLI propia de {nombre_visible} (100% Python stdlib, sin dependencias externas ni telemetria)."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any, Sequence
import urllib.error
import urllib.request

NOMBRE_APP = {nombre_visible!r}
SLUG_APP = {slug!r}
RAIZ_PROYECTO = Path(__file__).resolve().parent
ENDPOINTS_DESCUBIERTOS: list[dict[str, Any]] = {endpoints_json}
RECURSOS_AGRUPADOS: dict[str, list[dict[str, Any]]] = {recursos_json}


def _emitir(payload: dict[str, Any], usar_json: bool, stream: Any = None) -> None:
    destino = stream or sys.stdout
    if usar_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2), file=destino)
        return
    if not payload.get("ok", True):
        print(f"Error: {{payload.get('error', 'Fallo desconocido')}}", file=destino)
        return
    for clave, valor in payload.items():
        if clave == "ok":
            continue
        if isinstance(valor, (dict, list)):
            print(f"{{clave}}: {{json.dumps(valor, ensure_ascii=False)}}", file=destino)
        else:
            print(f"{{clave}}: {{valor}}", file=destino)


def _cmd_doctor(args: argparse.Namespace) -> dict[str, Any]:
    url_base = (args.url_base or os.environ.get("APP_URL_BASE", "")).strip()
    estado_servidor = "no_verificado"
    codigo_http = None
    if url_base:
        try:
            req = urllib.request.Request(url_base, method="GET")
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                codigo_http = resp.status
                estado_servidor = "alcanzable"
        except (urllib.error.URLError, ValueError, OSError):
            estado_servidor = "inalcanzable"

    return {{
        "ok": True,
        "app": NOMBRE_APP,
        "slug": SLUG_APP,
        "raiz": str(RAIZ_PROYECTO),
        "python": sys.version.split()[0],
        "endpoints_detectados": len(ENDPOINTS_DESCUBIERTOS),
        "recursos": sorted(RECURSOS_AGRUPADOS.keys()),
        "servidor": {{"url_base": url_base, "estado": estado_servidor, "codigo_http": codigo_http}},
    }}


def _cmd_rutas(_args: argparse.Namespace) -> dict[str, Any]:
    return {{
        "ok": True,
        "app": NOMBRE_APP,
        "total": len(ENDPOINTS_DESCUBIERTOS),
        "endpoints": ENDPOINTS_DESCUBIERTOS,
        "recursos": sorted(RECURSOS_AGRUPADOS.keys()),
    }}


def _cmd_llamar(args: argparse.Namespace) -> dict[str, Any]:
    metodo = str(args.metodo).upper()
    ruta = str(args.ruta).strip()
    if not ruta.startswith("/"):
        ruta = "/" + ruta
    url_base = str(args.url_base).rstrip("/")
    url_destino = f"{{url_base}}{{ruta}}"

    cuerpo_bytes: bytes | None = None
    cabeceras = {{"Accept": "application/json"}}
    if getattr(args, "datos_json", ""):
        try:
            obj = json.loads(args.datos_json)
        except json.JSONDecodeError as exc:
            raise ValueError(f"JSON invalido en --datos-json: {{exc}}") from exc
        cuerpo_bytes = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        cabeceras["Content-Type"] = "application/json"

    if args.dry_run:
        return {{
            "ok": True,
            "dry_run": True,
            "metodo": metodo,
            "url": url_destino,
            "tiene_cuerpo": cuerpo_bytes is not None,
        }}

    req = urllib.request.Request(url_destino, data=cuerpo_bytes, headers=cabeceras, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=10.0) as resp:
            texto = resp.read().decode("utf-8", errors="replace")
            try:
                datos: Any = json.loads(texto)
            except json.JSONDecodeError:
                datos = texto
            return {{"ok": True, "status": resp.status, "metodo": metodo, "url": url_destino, "respuesta": datos}}
    except urllib.error.HTTPError as exc:
        detalle = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {{exc.code}} en {{metodo}} {{url_destino}}: {{detalle}}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"No se pudo conectar a {{url_destino}}: {{exc.reason}}") from exc


def _cmd_recurso(args: argparse.Namespace) -> dict[str, Any]:
    recurso = args.recurso_nombre
    items = RECURSOS_AGRUPADOS.get(recurso, [])
    if args.accion_recurso == "listar":
        return {{"ok": True, "recurso": recurso, "total": len(items), "endpoints": items}}
    if not items:
        raise ValueError(f"No hay endpoints registrados para el recurso '{{recurso}}'.")
    elegido = items[0]
    args_llamar = argparse.Namespace(
        metodo=args.metodo or elegido["metodo"],
        ruta=args.ruta or elegido["ruta"],
        url_base=args.url_base,
        datos_json=args.datos_json,
        dry_run=args.dry_run,
    )
    return _cmd_llamar(args_llamar)


def construir_parser() -> argparse.ArgumentParser:
    padre_json = argparse.ArgumentParser(add_help=False)
    padre_json.add_argument("--json", action="store_true", default=False, help="Salida en formato JSON.")

    parser = argparse.ArgumentParser(
        prog=f"cli_{{SLUG_APP}}.py",
        parents=[padre_json],
        description=f"CLI autonoma para {{NOMBRE_APP}}.",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    for nombre_diag in ("doctor", "preflight"):
        p_doc = sub.add_parser(nombre_diag, parents=[padre_json], help="Diagnostico del proyecto y entorno local.")
        p_doc.add_argument("--url-base", default="", help="URL base opcional para verificar servidor.")
        p_doc.set_defaults(func=_cmd_doctor)

    p_rutas = sub.add_parser("rutas", parents=[padre_json], help="Lista los endpoints descubiertos.")
    p_rutas.set_defaults(func=_cmd_rutas)

    p_call = sub.add_parser("llamar", parents=[padre_json], help="Invoca un endpoint HTTP del proyecto.")
    p_call.add_argument("--metodo", default="GET", help="Metodo HTTP.")
    p_call.add_argument("--ruta", required=True, help="Ruta del endpoint (ej. /api/salud).")
    p_call.add_argument("--url-base", default="http://127.0.0.1:8765", help="URL base del servidor.")
    p_call.add_argument("--datos-json", default="", help="Cuerpo JSON opcional.")
    p_call.add_argument("--dry-run", action="store_true", default=False, help="Simula la peticion sin enviarla.")
    p_call.set_defaults(func=_cmd_llamar)

    for rec in sorted(RECURSOS_AGRUPADOS.keys()):
        if rec in {{"doctor", "preflight", "rutas", "llamar"}}:
            continue
        p_rec = sub.add_parser(rec, parents=[padre_json], help=f"Operaciones sobre recurso '{{rec}}'.")
        sub_rec = p_rec.add_subparsers(dest="accion_recurso", required=True)
        p_rec_l = sub_rec.add_parser("listar", parents=[padre_json], help=f"Lista endpoints de '{{rec}}'.")
        p_rec_l.set_defaults(func=_cmd_recurso, recurso_nombre=rec)

        p_rec_e = sub_rec.add_parser("ejecutar", parents=[padre_json], help=f"Ejecuta un endpoint de '{{rec}}'.")
        p_rec_e.add_argument("--metodo", default="", help="Metodo HTTP.")
        p_rec_e.add_argument("--ruta", default="", help="Ruta especifica del recurso.")
        p_rec_e.add_argument("--url-base", default="http://127.0.0.1:8765", help="URL base del servidor.")
        p_rec_e.add_argument("--datos-json", default="", help="Cuerpo JSON opcional.")
        p_rec_e.add_argument("--dry-run", action="store_true", default=False, help="Simula la peticion.")
        p_rec_e.set_defaults(func=_cmd_recurso, recurso_nombre=rec)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    usar_json = "--json" in raw
    limpios = [tok for tok in raw if tok != "--json"]
    parser = construir_parser()
    try:
        args = parser.parse_args(limpios)
        resultado = args.func(args)
        _emitir(resultado, usar_json)
        return 0 if resultado.get("ok", True) else 1
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 1
    except Exception as exc:
        _emitir({{"ok": False, "error": str(exc)}}, usar_json, stream=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _renderizar_skill_md(
    nombre_visible: str,
    slug: str,
    endpoints: list[dict[str, Any]],
    recursos: dict[str, list[dict[str, Any]]],
) -> str:
    """Genera el archivo SKILL.md listo para agentes IA."""
    lineas_recursos = []
    for rec in sorted(recursos.keys()):
        eps = recursos[rec]
        rutas_txt = ", ".join(f"`{e['metodo']} {e['ruta']}`" for e in eps[:5])
        lineas_recursos.append(f"- `{rec}` (`listar`, `ejecutar`): {rutas_txt}")
    bloque_recursos = "\n".join(lineas_recursos) if lineas_recursos else "- Sin endpoints HTTP detectados; usar `doctor`, `preflight` y `llamar`."

    return (
        f"---\n"
        f"name: {slug}\n"
        f"description: CLI autonoma de {nombre_visible} (`cli_{slug}.py`) con salida --json para agentes IA.\n"
        f"---\n\n"
        f"# {nombre_visible} CLI (`cli_{slug}.py`)\n\n"
        f"Interfaz de linea de comandos 100% Python stdlib generada para operar `{nombre_visible}` sin dependencias externas.\n\n"
        f"## Reglas de uso\n\n"
        f"- Ejecutar desde la raiz del proyecto:\n"
        f"  `python cli_{slug}.py [--json] <comando> [opciones]`\n"
        f"- `--json` funciona en cualquier posicion.\n"
        f"- Verificar entorno antes de operar: `python cli_{slug}.py doctor --json` (alias `preflight`).\n"
        f"- Listar rutas detectadas: `python cli_{slug}.py rutas --json`.\n\n"
        f"## Recursos detectados ({len(endpoints)} endpoints)\n\n"
        f"{bloque_recursos}\n"
    )


def generar_cli_proyecto(
    ruta_proyecto: str | None = None,
    nombre_app: str = "",
    escribir: bool = False,
) -> dict[str, Any]:
    """Escanea rutas reales de un proyecto y genera su CLI stdlib (`cli_<slug>.py`) y `SKILL.md`."""
    raiz = _resolver_raiz(ruta_proyecto)
    slug = _normalizar_slug(nombre_app, raiz.name)
    nombre_visible = (nombre_app or "").strip() or raiz.name

    mapa = cartografia.generar_mapa_proyecto(ruta_app=str(raiz), forzar=True)
    endpoints, recursos = _extraer_recursos(mapa)

    codigo_cli = _renderizar_codigo_cli(nombre_visible, slug, endpoints, recursos)
    contenido_skill = _renderizar_skill_md(nombre_visible, slug, endpoints, recursos)

    rel_cli = f"cli_{slug}.py"
    rel_skill = f"skills/{slug}/SKILL.md"
    ruta_cli = rutas.resolver_ruta_segura(raiz, rel_cli)
    ruta_skill = rutas.resolver_ruta_segura(raiz, rel_skill)

    archivos_escritos: list[str] = []
    if escribir:
        ruta_cli.parent.mkdir(parents=True, exist_ok=True)
        ruta_cli.write_text(codigo_cli, encoding="utf-8")
        ruta_skill.parent.mkdir(parents=True, exist_ok=True)
        ruta_skill.write_text(contenido_skill, encoding="utf-8")
        archivos_escritos = [rel_cli, rel_skill]

    return {
        "ok": True,
        "ruta_app": str(raiz),
        "nombre_app": nombre_visible,
        "slug": slug,
        "escrito": bool(escribir),
        "archivos_objetivo": {
            "cli": rel_cli,
            "skill": rel_skill,
        },
        "archivos_escritos": archivos_escritos,
        "resumen": {
            "endpoints_detectados": len(endpoints),
            "recursos": sorted(recursos.keys()),
        },
        "codigo_cli": codigo_cli,
        "contenido_skill": contenido_skill,
    }
