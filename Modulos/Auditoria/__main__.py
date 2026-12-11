"""CLI unificado para ejecutar auditoria tecnica + UI y Sello de Originalidad."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Sequence

from Modulos.Auditoria.auditor import ejecutar_auto_auditoria
from Modulos.Auditoria.sello import evaluar_sello


def _crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m Modulos.Auditoria",
        description="Ejecuta la auditoria tecnica/UI y el Sello de Originalidad sobre un proyecto.",
    )
    parser.add_argument(
        "ruta_proyecto",
        nargs="?",
        default=".",
        help="Ruta al proyecto a auditar (por defecto, el directorio actual).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Imprime el resultado completo en formato JSON.",
    )
    parser.add_argument(
        "--sin-ui",
        action="store_true",
        help="Omite los checks y builds de UI en la auto-auditoria.",
    )
    parser.add_argument(
        "--estricto",
        action="store_true",
        help="Devuelve codigo de salida distinto de 0 si falla la auditoria o el sello.",
    )
    return parser


def _imprimir_resumen(ruta: Path, ok_total: bool, auditoria: dict, sello: dict) -> None:
    estado_global = "OK" if ok_total else "FALLO"
    print(f"=== Auditoria Unificada: {ruta} [{estado_global}] ===")
    print(f"Auditoria: {'OK' if auditoria['ok'] else 'FALLO'} (puntaje {auditoria['puntaje']}/100)")
    for chk in auditoria.get("checks", []):
        marca = "OK" if chk.get("ok") else "FALLO"
        primera_linea = str(chk.get("detalle") or "").splitlines()[0] if chk.get("detalle") else ""
        print(f"  [{marca}] {chk.get('nombre')}: {primera_linea[:140]}")

    niveles = sello.get("resumen_niveles") or {}
    print(
        f"Sello: {'OK' if sello['ok'] else 'FALLO'} "
        f"(puntaje {sello['puntaje']}/100, nivel={sello.get('nivel')}, "
        f"piso={niveles.get('piso', 0)}, reflejo={niveles.get('reflejo', 0)}, acabado={niveles.get('acabado', 0)})"
    )
    for h in sello.get("hallazgos", [])[:10]:
        print(f"  - [{h.get('regla_id')}] ({h.get('nivel')}) {h.get('titulo')} [x{h.get('ocurrencias', 1)}]")


def main(argv: Sequence[str] | None = None) -> int:
    parser = _crear_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    ruta = Path(args.ruta_proyecto).expanduser().resolve()

    try:
        auditoria = ejecutar_auto_auditoria(incluir_ui=not args.sin_ui, ruta_app=str(ruta))
        sello = evaluar_sello(ruta)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    ok_total = bool(auditoria.get("ok") and sello.get("ok"))
    if args.json:
        salida = {
            "ruta_proyecto": str(ruta),
            "ok": ok_total,
            "auditoria": auditoria,
            "sello": sello,
        }
        print(json.dumps(salida, ensure_ascii=False, indent=2))
    else:
        _imprimir_resumen(ruta, ok_total, auditoria, sello)

    if ok_total:
        return 0
    return 1 if args.estricto else 0


if __name__ == "__main__":
    raise SystemExit(main())
