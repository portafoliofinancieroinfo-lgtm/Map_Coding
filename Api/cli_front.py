"""CLI de Front de Map_Coding siguiendo el patron CLI-Anything.

Uso:
    .venv\\Scripts\\python.exe -m Api.cli_front [--json] <subcomando> ...
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Callable, Sequence

from Api import rutas_referentes
from Api.enrutador import ErrorHttp
from Backend import base_datos


def _parsear_etiquetas(valor: str | None) -> list[str]:
    if not valor:
        return []
    return [parte.strip() for parte in valor.split(",") if parte.strip()]


def _cmd_referentes_listar(_args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.obtener_referentes()


def _cmd_referentes_crear(args: argparse.Namespace) -> dict[str, Any]:
    datos = {
        "nombre": args.nombre,
        "origen": args.origen,
        "tipo": args.tipo,
        "etiquetas": _parsear_etiquetas(args.etiquetas),
        "contexto_app": args.contexto_app,
        "auto_extraer": args.auto_extraer,
    }
    return rutas_referentes.crear_referente(datos)


def _cmd_referentes_analizar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.ejecutar_analisis_referente(args.referente_id)


def _cmd_referentes_eliminar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.eliminar_referente_endpoint(args.referente_id)


def _cmd_referentes_sembrar(_args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.sembrar_referentes_base_endpoint()


def _cmd_templates_listar(_args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.listar_templates_extraidos_endpoint()


def _cmd_templates_extraer(args: argparse.Namespace) -> dict[str, Any]:
    datos = {
        "origen": args.origen,
        "nombre": args.nombre,
        "licencia": args.licencia,
        "etiquetas": _parsear_etiquetas(args.etiquetas),
    }
    return rutas_referentes.extraer_template_endpoint(datos)


def _cmd_templates_exportar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.exportar_template_framework_endpoint(
        args.template_id,
        {"framework": args.framework},
    )


def _cmd_templates_eliminar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.eliminar_template_extraido_endpoint(args.template_id)


def _cmd_tokens_obtener(_args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.obtener_tokens_frontend()


def _cmd_tokens_contraste(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.verificar_contraste_frontend(
        {"color_a": args.color_a, "color_b": args.color_b}
    )


def _cmd_tokens_exportar(args: argparse.Namespace) -> dict[str, Any]:
    tokens_personalizados = None
    if args.tokens_json:
        try:
            tokens_personalizados = json.loads(args.tokens_json)
        except json.JSONDecodeError as exc:
            raise ValueError(f"JSON invalido en --tokens-json: {exc}") from exc
    datos: dict[str, Any] = {"formato": args.formato}
    if tokens_personalizados is not None:
        datos["tokens"] = tokens_personalizados
    return rutas_referentes.exportar_tokens_frontend(datos)


def _cmd_tokens_diseno_optimo(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.calcular_diseno_optimo_frontend(
        {"contexto_app": args.contexto_app}
    )


def _cmd_catalogo_obtener(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.obtener_catalogo_frontend(ruta_app=args.ruta_app)


def _cmd_catalogo_sincronizar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.sincronizar_catalogo_frontend(
        {"ruta_app": args.ruta_app, "recalcular_hash": args.recalcular_hash}
    )


def _cmd_catalogo_validar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.validar_catalogo_frontend({"ruta_app": args.ruta_app})


def _cmd_proponer(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.proponer_frontends_endpoint(
        {
            "ruta_app": args.ruta_app,
            "contexto_app": args.contexto_app,
            "nombre_app": args.nombre_app,
        }
    )


def _cmd_analizar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_referentes.analizar_aplicacion_frontend(
        {"ruta_app": args.ruta_app, "contexto_app": args.contexto_app}
    )


def _imprimir_humano(resultado: dict[str, Any]) -> None:
    if isinstance(resultado.get("texto_para_ia"), str) and resultado["texto_para_ia"].strip():
        print(resultado["texto_para_ia"])
        return
    if isinstance(resultado.get("codigo"), str) and "formato" in resultado:
        print(resultado["codigo"])
        return
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


def _crear_parser() -> argparse.ArgumentParser:
    padre_json = argparse.ArgumentParser(add_help=False)
    padre_json.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Imprime la salida estructurada en formato JSON.",
    )

    parser = argparse.ArgumentParser(
        prog="python -m Api.cli_front",
        parents=[padre_json],
        description="CLI de Front de Map_Coding: referentes, templates, tokens, catalogo y analisis UI.",
    )
    parser.set_defaults(json=False)
    sub = parser.add_subparsers(dest="comando", required=True)

    # --- referentes ---
    p_ref = sub.add_parser("referentes", parents=[padre_json], help="Gestion de referentes visuales.")
    sub_ref = p_ref.add_subparsers(dest="accion", required=True)

    p_ref_listar = sub_ref.add_parser("listar", parents=[padre_json], help="Lista referentes registrados.")
    p_ref_listar.set_defaults(func=_cmd_referentes_listar)

    p_ref_crear = sub_ref.add_parser("crear", parents=[padre_json], help="Registra un referente nuevo.")
    p_ref_crear.add_argument("--nombre", required=True, help="Nombre del referente.")
    p_ref_crear.add_argument("--origen", required=True, help="Ruta local, URL web o repositorio git.")
    p_ref_crear.add_argument("--tipo", default="local", help="Tipo de referente (local, web, git).")
    p_ref_crear.add_argument("--etiquetas", default="", help="Etiquetas separadas por coma.")
    p_ref_crear.add_argument("--contexto-app", default="general", help="Contexto visual de la app.")
    p_ref_crear.add_argument(
        "--sin-auto-extraer",
        action="store_false",
        dest="auto_extraer",
        default=True,
        help="Evita el analisis y extraccion automatica al crear.",
    )
    p_ref_crear.set_defaults(func=_cmd_referentes_crear)

    p_ref_analizar = sub_ref.add_parser("analizar", parents=[padre_json], help="Analiza un referente por ID.")
    p_ref_analizar.add_argument("referente_id", type=int, help="ID del referente.")
    p_ref_analizar.set_defaults(func=_cmd_referentes_analizar)

    p_ref_eliminar = sub_ref.add_parser("eliminar", parents=[padre_json], help="Elimina un referente por ID.")
    p_ref_eliminar.add_argument("referente_id", type=int, help="ID del referente.")
    p_ref_eliminar.set_defaults(func=_cmd_referentes_eliminar)

    p_ref_sembrar = sub_ref.add_parser("sembrar", parents=[padre_json], help="Siembra referentes base.")
    p_ref_sembrar.set_defaults(func=_cmd_referentes_sembrar)

    # --- templates ---
    p_tpl = sub.add_parser("templates", parents=[padre_json], help="Gestion de templates extraidos.")
    sub_tpl = p_tpl.add_subparsers(dest="accion", required=True)

    p_tpl_listar = sub_tpl.add_parser("listar", parents=[padre_json], help="Lista templates extraidos.")
    p_tpl_listar.set_defaults(func=_cmd_templates_listar)

    p_tpl_extraer = sub_tpl.add_parser("extraer", parents=[padre_json], help="Extrae un template desde URL o ruta.")
    p_tpl_extraer.add_argument("--origen", required=True, help="URL o carpeta local origen.")
    p_tpl_extraer.add_argument("--nombre", default="", help="Nombre opcional del template.")
    p_tpl_extraer.add_argument("--licencia", default="Por verificar", help="Licencia del template.")
    p_tpl_extraer.add_argument("--etiquetas", default="", help="Etiquetas separadas por coma.")
    p_tpl_extraer.set_defaults(func=_cmd_templates_extraer)

    p_tpl_exportar = sub_tpl.add_parser("exportar", parents=[padre_json], help="Exporta un template a un framework.")
    p_tpl_exportar.add_argument("template_id", type=int, help="ID del template extraido.")
    p_tpl_exportar.add_argument("--framework", required=True, help="Framework destino (html, react, vue, svelte).")
    p_tpl_exportar.set_defaults(func=_cmd_templates_exportar)

    p_tpl_eliminar = sub_tpl.add_parser("eliminar", parents=[padre_json], help="Elimina un template por ID.")
    p_tpl_eliminar.add_argument("template_id", type=int, help="ID del template.")
    p_tpl_eliminar.set_defaults(func=_cmd_templates_eliminar)

    # --- tokens ---
    p_tok = sub.add_parser("tokens", parents=[padre_json], help="Design tokens, contraste WCAG y diseno optimo.")
    sub_tok = p_tok.add_subparsers(dest="accion", required=True)

    p_tok_obtener = sub_tok.add_parser("obtener", parents=[padre_json], help="Devuelve los tokens activos.")
    p_tok_obtener.set_defaults(func=_cmd_tokens_obtener)

    p_tok_contraste = sub_tok.add_parser("contraste", parents=[padre_json], help="Verifica contraste WCAG AA/AAA.")
    p_tok_contraste.add_argument("--color-a", required=True, help="Color hex A (ej. #FFFFFF).")
    p_tok_contraste.add_argument("--color-b", required=True, help="Color hex B (ej. #0D043A).")
    p_tok_contraste.set_defaults(func=_cmd_tokens_contraste)

    p_tok_exportar = sub_tok.add_parser("exportar", parents=[padre_json], help="Exporta tokens a CSS o Tailwind.")
    p_tok_exportar.add_argument("--formato", choices=["css", "tailwind"], default="css", help="Formato de salida.")
    p_tok_exportar.add_argument("--tokens-json", default="", help="Objeto JSON opcional con tokens personalizados.")
    p_tok_exportar.set_defaults(func=_cmd_tokens_exportar)

    p_tok_optimo = sub_tok.add_parser("diseno-optimo", parents=[padre_json], help="Calcula diseno optimo interpolado.")
    p_tok_optimo.add_argument("--contexto-app", default="herramienta_dev", help="Contexto visual de la aplicacion.")
    p_tok_optimo.set_defaults(func=_cmd_tokens_diseno_optimo)

    # --- catalogo ---
    p_cat = sub.add_parser("catalogo", parents=[padre_json], help="Catalogo vivo de componentes UI.")
    sub_cat = p_cat.add_subparsers(dest="accion", required=True)

    p_cat_obtener = sub_cat.add_parser("obtener", parents=[padre_json], help="Lista piezas del catalogo vivo.")
    p_cat_obtener.add_argument("--ruta-app", default="", help="Ruta del proyecto (vacio usa el workspace).")
    p_cat_obtener.set_defaults(func=_cmd_catalogo_obtener)

    p_cat_sinc = sub_cat.add_parser("sincronizar", parents=[padre_json], help="Sincroniza el catalogo vivo.")
    p_cat_sinc.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_cat_sinc.add_argument("--recalcular-hash", action="store_true", default=False, help="Recalcula hashes origen.")
    p_cat_sinc.set_defaults(func=_cmd_catalogo_sincronizar)

    p_cat_val = sub_cat.add_parser("validar", parents=[padre_json], help="Valida el catalogo vivo en disco.")
    p_cat_val.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_cat_val.set_defaults(func=_cmd_catalogo_validar)

    # --- proponer ---
    p_prop = sub.add_parser("proponer", parents=[padre_json], help="Genera 3 propuestas de frontend interactivas.")
    p_prop.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_prop.add_argument("--contexto-app", default="herramienta_dev", help="Contexto visual.")
    p_prop.add_argument("--nombre-app", default="", help="Nombre de la aplicacion.")
    p_prop.set_defaults(func=_cmd_proponer)

    # --- analizar ---
    p_ana = sub.add_parser("analizar", parents=[padre_json], help="Analiza una aplicacion frontend local.")
    p_ana.add_argument("--ruta-app", default="", help="Ruta de la aplicacion a analizar.")
    p_ana.add_argument("--contexto-app", default="", help="Contexto visual opcional.")
    p_ana.set_defaults(func=_cmd_analizar)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Punto de entrada de la CLI de Front."""
    parser = _crear_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    usar_json = bool(getattr(args, "json", False))

    try:
        base_datos.inicializar_bd()
        handler: Callable[[argparse.Namespace], dict[str, Any]] = args.func
        resultado = handler(args)
    except (ValueError, LookupError, RuntimeError, OSError, ImportError, ErrorHttp) as exc:
        if usar_json:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 1

    if usar_json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        _imprimir_humano(resultado)
    return 0


if __name__ == "__main__":
    sys.exit(main())
