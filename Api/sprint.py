"""Puerta de "hecho" de un sprint (`mapcoding sprint hecho`).

Encadena verificaciones que ya existen en Map_Coding y devuelve un veredicto unico:

- `auto_auditoria`: checks del auditor (tests, fronteras, deriva, build UI...).
- `pisa`: Examen PISA (suelo de seguridad sin fallas y puntaje minimo).
- `coherencia`: coherencia Docs <-> Front <-> Back <-> CLI.
- `ui`: auditoria tecnica de UI, solo si se indica `url_app`.
- `conservacion`: conservar-verificar de cada grupo indicado.
- `experimento`: verificacion del sandbox de un experimento, solo si se indica su slug.

Solo orquesta piezas deterministas (regla 7 de AGENTS.md): no llama a ningun modelo.
La orquestacion entre varios `Modulos/*` vive en `Api/` (regla 3).
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

from Api import rutas_auditoria
from Backend import rutas
from Modulos.Auditoria import examen_pisa
from Modulos.Codigo import experimentos
from Modulos.Mundo import conservacion

AREAS: dict[str, tuple[str, ...]] = {
    "back": ("auto_auditoria", "pisa", "experimento"),
    "front": ("ui", "conservacion"),
    "documentacion": ("coherencia",),
}

CHEQUEOS: tuple[str, ...] = (
    "auto_auditoria",
    "pisa",
    "coherencia",
    "ui",
    "conservacion",
    "experimento",
)
PISA_MINIMO_POR_DEFECTO = 80
EJE_SUELO_PISA = "seguridad"
_MAX_MOTIVOS = 10
_MAX_DETALLE = 240


def _recortar(texto: Any) -> str:
    limpio = " ".join(str(texto or "").split())
    return limpio if len(limpio) <= _MAX_DETALLE else limpio[: _MAX_DETALLE - 3] + "..."


def _resultado(
    chequeo: str,
    estado: str,
    motivos: Iterable[str] = (),
    datos: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "chequeo": chequeo,
        "estado": estado,
        "motivos": list(motivos)[:_MAX_MOTIVOS],
        "datos": datos or {},
    }


def _motivos_de_checks(checks: list[dict[str, Any]]) -> list[str]:
    motivos: list[str] = []
    for check in checks:
        if check.get("ok", True):
            continue
        nombre = check.get("nombre") or check.get("id") or "check"
        motivos.append(f"{nombre}: {_recortar(check.get('detalle'))}".rstrip(": "))
    return motivos


def _chequear_auto_auditoria(ruta: str) -> dict[str, Any]:
    resultado = rutas_auditoria.ejecutar_auditoria({"ruta_app": ruta})
    checks = resultado.get("checks") or []
    motivos = _motivos_de_checks(checks)
    ok = bool(resultado.get("ok")) and not motivos
    if not ok and not motivos:
        motivos = ["La auto-auditoria devolvio ok=false sin detalle."]
    return _resultado(
        "auto_auditoria",
        "aprobado" if ok else "rechazado",
        motivos,
        {
            "puntaje": resultado.get("puntaje"),
            "checks_fallidos": [c.get("nombre") for c in checks if not c.get("ok", True)],
        },
    )


def _chequear_pisa(ruta: str, minimo: int) -> dict[str, Any]:
    resultado = examen_pisa.ejecutar_examen_pisa(ruta)
    puntaje = int(resultado.get("puntaje_pisa") or 0)
    preguntas = resultado.get("preguntas") or []
    suelo_fallido = [
        q for q in preguntas if q.get("eje") == EJE_SUELO_PISA and not q.get("aprobado", False)
    ]
    motivos = [
        f"Seguridad reprobada ({q.get('id')}): {_recortar(q.get('que_no') or q.get('pregunta'))}"
        for q in suelo_fallido
    ]
    if puntaje < minimo:
        reprobadas = [q.get("id") for q in preguntas if not q.get("aprobado", False)]
        motivos.append(
            f"Puntaje PISA {puntaje} por debajo del minimo {minimo} (reprobadas: {', '.join(map(str, reprobadas[:8]))})."
        )
    return _resultado(
        "pisa",
        "rechazado" if motivos else "aprobado",
        motivos,
        {
            "puntaje_pisa": puntaje,
            "puntaje_seguridad": resultado.get("puntaje_seguridad"),
            "minimo": minimo,
            "reprobadas": resultado.get("reprobadas"),
        },
    )


def _chequear_coherencia(ruta: str) -> dict[str, Any]:
    resultado = rutas_auditoria.ejecutar_coherencia_endpoint({"ruta_app": ruta})
    hallazgos = resultado.get("hallazgos") or []
    motivos = [
        f"[{h.get('severidad')}] {h.get('eje')}: {_recortar(h.get('detalle'))}" for h in hallazgos
    ]
    ok = bool(resultado.get("ok"))
    if not ok and not motivos:
        motivos = [f"Puntaje de coherencia {resultado.get('puntaje_coherencia')} por debajo de 75."]
    return _resultado(
        "coherencia",
        "aprobado" if ok else "rechazado",
        motivos if not ok else [],
        {
            "puntaje_coherencia": resultado.get("puntaje_coherencia"),
            "alineacion_triple": resultado.get("alineacion_triple"),
            "avisos": [] if not ok else motivos,
        },
    )


def _chequear_ui(ruta: str, url_app: str) -> dict[str, Any]:
    resultado = rutas_auditoria.ejecutar_auditoria_ui({"ruta_app": ruta, "url_app": url_app})
    checks = resultado.get("checks") or []
    motivos = _motivos_de_checks(checks)
    ok = bool(resultado.get("ok")) and not motivos
    if not ok and not motivos:
        motivos = ["La auditoria UI devolvio ok=false sin detalle."]
    return _resultado("ui", "aprobado" if ok else "rechazado", motivos, {"url_app": url_app})


def _chequear_conservacion(ruta: str, grupos: list[str], retirados: list[str] | None) -> dict[str, Any]:
    motivos: list[str] = []
    detalle: dict[str, Any] = {}
    for grupo in grupos:
        resultado = conservacion.verificar_conservacion(
            proyecto_ruta=ruta, grupo=grupo, retirados=retirados
        )
        detalle[grupo] = resultado.get("total_perdidos", 0)
        for perdido in resultado.get("perdidos") or []:
            motivos.append(
                f"Grupo {grupo}: se perdio {perdido.get('categoria')} '{perdido.get('valor')}' en {perdido.get('archivo')}."
            )
        if not resultado.get("ok") and not resultado.get("perdidos"):
            motivos.append(f"Grupo {grupo}: conservar-verificar devolvio ok=false.")
    return _resultado(
        "conservacion",
        "rechazado" if motivos else "aprobado",
        motivos,
        {"perdidos_por_grupo": detalle},
    )


def _chequear_experimento(ruta: str, slug: str, comandos: list[str] | None) -> dict[str, Any]:
    resultado = experimentos.verificar_experimento(ruta_proyecto=ruta, slug=slug, comandos=comandos)
    checks = (resultado.get("verificacion") or {}).get("checks") or []
    motivos = [
        f"Comando fallido (codigo {c.get('codigo')}): {c.get('comando')}"
        for c in checks
        if not c.get("ok")
    ]
    ok = bool(resultado.get("ok")) and not motivos
    if not ok and not motivos:
        motivos = [f"La verificacion del experimento '{slug}' devolvio ok=false."]
    return _resultado(
        "experimento",
        "aprobado" if ok else "rechazado",
        motivos,
        {"slug": slug, "comandos": [c.get("comando") for c in checks]},
    )


def _ejecutar_seguro(chequeo: str, funcion: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    """Un chequeo que no puede ejecutarse cuenta como error (y rechaza): nunca aprueba por omision."""
    try:
        return funcion()
    except Exception as exc:  # noqa: BLE001 - se informa como motivo, no se oculta
        return _resultado(chequeo, "error", [f"No se pudo ejecutar: {_recortar(exc)}"])


def evaluar_hecho(
    ruta_app: str = "",
    url_app: str = "",
    grupos_conservacion: list[str] | None = None,
    retirados: list[str] | None = None,
    experimento: str = "",
    comandos_experimento: list[str] | None = None,
    pisa_minimo: int = PISA_MINIMO_POR_DEFECTO,
    omitir: list[str] | None = None,
) -> dict[str, Any]:
    """Ejecuta la puerta de "hecho" y devuelve `{ok, veredicto, chequeos, motivos_rechazo, resumen}`.

    `ok` es True solo si ningun chequeo ejecutado quedo `rechazado` o en `error`.
    Los chequeos sin datos para correr (sin URL, sin grupo, sin experimento) o pedidos en
    `omitir` quedan `omitido` y se listan para que el lector sepa que no se verificaron.
    """
    ruta_limpia = (ruta_app or "").strip()
    raiz = Path(ruta_limpia).expanduser().resolve() if ruta_limpia else rutas.RAIZ.resolve()
    if not raiz.is_dir():
        raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {raiz}")
    ruta = str(raiz)

    omitidos_pedidos = {o.strip() for o in (omitir or []) if o.strip()}
    desconocidos = sorted(omitidos_pedidos - set(CHEQUEOS))
    if desconocidos:
        raise ValueError(
            f"Chequeos desconocidos en --omitir: {', '.join(desconocidos)}. Validos: {', '.join(CHEQUEOS)}."
        )
    if pisa_minimo < 0 or pisa_minimo > 100:
        raise ValueError("pisa_minimo debe estar entre 0 y 100.")

    grupos = [g.strip() for g in (grupos_conservacion or []) if g.strip()]
    url_limpia = (url_app or "").strip()
    slug = (experimento or "").strip()

    planes: list[tuple[str, Callable[[], dict[str, Any]] | None, str]] = [
        ("auto_auditoria", lambda: _chequear_auto_auditoria(ruta), ""),
        ("pisa", lambda: _chequear_pisa(ruta, pisa_minimo), ""),
        ("coherencia", lambda: _chequear_coherencia(ruta), ""),
        (
            "ui",
            (lambda: _chequear_ui(ruta, url_limpia)) if url_limpia else None,
            "Sin --url-app: no se audito la UI en vivo.",
        ),
        (
            "conservacion",
            (lambda: _chequear_conservacion(ruta, grupos, retirados)) if grupos else None,
            "Sin --grupo-conservacion: no se verifico conservacion funcional.",
        ),
        (
            "experimento",
            (lambda: _chequear_experimento(ruta, slug, comandos_experimento)) if slug else None,
            "Sin --experimento: no se verifico ningun sandbox.",
        ),
    ]

    chequeos: list[dict[str, Any]] = []
    for nombre, funcion, motivo_omision in planes:
        if nombre in omitidos_pedidos:
            chequeos.append(_resultado(nombre, "omitido", ["Omitido a pedido (--omitir)."]))
        elif funcion is None:
            chequeos.append(_resultado(nombre, "omitido", [motivo_omision]))
        else:
            chequeos.append(_ejecutar_seguro(nombre, funcion))

    conteo = {estado: sum(1 for c in chequeos if c["estado"] == estado) for estado in ("aprobado", "rechazado", "error", "omitido")}
    ok = conteo["rechazado"] == 0 and conteo["error"] == 0 and conteo["aprobado"] > 0
    motivos_rechazo = [
        f"{c['chequeo']}: {motivo}"
        for c in chequeos
        if c["estado"] in ("rechazado", "error")
        for motivo in c["motivos"]
    ]
    if conteo["aprobado"] == 0 and not motivos_rechazo:
        motivos_rechazo.append("No se ejecuto ningun chequeo: todo quedo omitido.")

    return {
        "ok": ok,
        "areas": _resumir_areas(chequeos),
        "veredicto": "aprobado" if ok else "rechazado",
        "ruta_app": ruta,
        "resumen": {
            "aprobados": conteo["aprobado"],
            "rechazados": conteo["rechazado"],
            "errores": conteo["error"],
            "omitidos": conteo["omitido"],
        },
        "motivos_rechazo": motivos_rechazo,
        "chequeos": chequeos,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _resumir_areas(chequeos: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Agrupa los chequeos por area de QA (back, front, documentacion)."""
    por_nombre = {c["chequeo"]: c["estado"] for c in chequeos}
    areas: dict[str, dict[str, Any]] = {}
    for area, nombres in AREAS.items():
        estados = [por_nombre.get(n, "omitido") for n in nombres]
        if "error" in estados:
            estado = "error"
        elif "rechazado" in estados:
            estado = "rechazado"
        elif "aprobado" in estados:
            estado = "aprobado"
        else:
            estado = "omitido"
        areas[area] = {"estado": estado, "chequeos": list(nombres)}
    return areas


def texto_veredicto(resultado: dict[str, Any]) -> str:
    """Resumen legible para la salida humana del CLI."""
    res = resultado["resumen"]
    lineas = [
        f"Veredicto: {resultado['veredicto'].upper()} "
        f"({res['aprobados']} aprobados, {res['rechazados']} rechazados, "
        f"{res['errores']} con error, {res['omitidos']} omitidos)"
    ]
    areas = resultado.get("areas") or {}
    if areas:
        lineas.append("Areas: " + ", ".join(f"{a} {d['estado']}" for a, d in areas.items()))
    for chequeo in resultado["chequeos"]:
        lineas.append(f"- {chequeo['chequeo']}: {chequeo['estado']}")
        for motivo in chequeo["motivos"]:
            lineas.append(f"    * {motivo}")
    return "\n".join(lineas)
