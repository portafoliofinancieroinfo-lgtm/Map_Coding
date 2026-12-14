"""Calculo puro del Scorecard unificado de proyecto (sin dependencias de Modulos/ ni Api/)."""

from __future__ import annotations

from typing import Any

EJES_VALIDOS: tuple[str, ...] = ("documentacion", "front", "back", "originalidad")
PESOS_EJES: dict[str, float] = {
    "back": 0.30,
    "front": 0.25,
    "documentacion": 0.25,
    "originalidad": 0.20,
}


def normalizar_alcance(alcance: list[str] | None) -> list[str]:
    """Valida y normaliza los ejes solicitados para el scorecard del proyecto."""
    ejes_default = list(EJES_VALIDOS)
    if alcance is None:
        return ejes_default
    normalizados: list[str] = []
    vistos: set[str] = set()
    for item in alcance:
        eje = str(item or "").strip().lower()
        if not eje:
            continue
        if eje not in EJES_VALIDOS:
            raise ValueError(
                f"Eje de alcance no valido: '{item}'. Usa: documentacion, front, back, originalidad."
            )
        if eje not in vistos:
            vistos.add(eje)
            normalizados.append(eje)
    return normalizados or ejes_default


def calcular_eje_back(mapa: dict[str, Any]) -> tuple[int, dict[str, Any], list[dict[str, Any]]]:
    """Calcula puntaje, desglose y mejoras del eje Back a partir de la cartografia."""
    resumen_mapa = mapa.get("resumen") or {}
    total_conex = int(resumen_mapa.get("total_conexiones") or 0)
    conectadas = int(resumen_mapa.get("conectadas") or 0)
    sin_consumidor = int(resumen_mapa.get("sin_consumidor") or 0)
    sin_handler = int(resumen_mapa.get("sin_handler") or 0)
    total_endpoints = int(resumen_mapa.get("total_endpoints_back") or 0)
    total_sql = int(resumen_mapa.get("total_esquemas_sql") or 0)

    if total_conex > 0:
        base_back = (
            round((conectadas / total_conex) * 80)
            + (10 if total_endpoints > 0 else 0)
            + (10 if total_sql > 0 else 0)
        )
    elif total_endpoints > 0:
        base_back = 70 + (15 if total_sql > 0 else 0)
    else:
        base_back = 40
    puntaje_back = max(0, min(100, base_back - min(20, sin_handler * 5)))

    desglose = {
        "puntaje": puntaje_back,
        "total_endpoints_back": total_endpoints,
        "conectadas": conectadas,
        "sin_consumidor": sin_consumidor,
        "sin_handler": sin_handler,
        "total_esquemas_sql": total_sql,
        "cartografia_resumen": resumen_mapa,
    }
    mejoras: list[dict[str, Any]] = []
    if sin_handler > 0:
        mejoras.append({
            "eje": "back",
            "titulo": f"Resolver {sin_handler} llamadas API sin handler backend",
            "detalle": "Conecta o elimina llamadas frontend que apuntan a endpoints inexistentes.",
            "impacto_puntos": min(20, sin_handler * 5),
        })
    if sin_consumidor > 0:
        mejoras.append({
            "eje": "back",
            "titulo": f"Revisar {sin_consumidor} endpoints sin consumidor frontend",
            "detalle": "Documenta o poda endpoints huerfanos detectados por Cartografia.",
            "impacto_puntos": min(12, sin_consumidor * 2),
        })
    if total_sql == 0:
        mejoras.append({
            "eje": "back",
            "titulo": "Agregar esquema SQL versionado",
            "detalle": "No se detectaron archivos .sql en el proyecto.",
            "impacto_puntos": 10,
        })
    return puntaje_back, desglose, mejoras


def calcular_eje_front(
    ui_res: dict[str, Any],
    contraste_ok: bool,
    fondo_actual: str,
    texto_actual: str,
    diag_front: dict[str, Any],
    diseno_recomendado: dict[str, Any],
) -> tuple[int, dict[str, Any], list[dict[str, Any]]]:
    """Calcula puntaje, desglose y mejoras del eje Front a partir de UI y tokens."""
    checks_ui = ui_res.get("checks") or []
    checks_ok = sum(1 for c in checks_ui if c.get("ok"))
    base_ui = round((checks_ok / max(1, len(checks_ui))) * 85) if checks_ui else 50
    puntaje_front = max(0, min(100, base_ui + (15 if contraste_ok else 0)))

    desglose = {
        "puntaje": puntaje_front,
        "ok_auditoria": bool(ui_res.get("ok")),
        "checks_ok": checks_ok,
        "total_checks": len(checks_ui),
        "contraste_wcag_ok": contraste_ok,
        "componentes_recomendados": diag_front["componentes_recomendados"],
        "diseno_recomendado": diseno_recomendado,
    }
    mejoras: list[dict[str, Any]] = []
    for chk in checks_ui:
        if not chk.get("ok"):
            mejoras.append({
                "eje": "front",
                "titulo": f"Corregir check UI '{chk.get('nombre')}'",
                "detalle": str(chk.get("detalle") or "Revisar auditoria tecnica de UI."),
                "impacto_puntos": 15,
            })
    if not contraste_ok:
        mejoras.append({
            "eje": "front",
            "titulo": "Elevar contraste WCAG AA (>= 4.5) en tokens",
            "detalle": f"El par {fondo_actual} / {texto_actual} no alcanza AA normal.",
            "impacto_puntos": 15,
        })
    return puntaje_front, desglose, mejoras


def calcular_eje_documentacion(diag: dict[str, Any]) -> tuple[int, dict[str, Any], list[dict[str, Any]]]:
    """Calcula puntaje, desglose y mejoras del eje Documentacion y Estructura."""
    puntaje_doc_est = int(diag["puntaje_documentacion_y_estructura"])
    desglose = {
        "puntaje": puntaje_doc_est,
        "puntaje_organizacion": diag["puntaje_organizacion"],
        "puntaje_documentacion": diag["puntaje_documentacion"],
        "patron_objetivo": diag["patron_objetivo"],
        "carpetas_faltantes": diag["carpetas_faltantes"],
        "documentacion_faltante": diag["documentacion_faltante"],
        "movimientos_sugeridos": diag["movimientos_sugeridos"],
    }
    mejoras = [
        {
            "eje": "documentacion_y_estructura",
            "titulo": sug,
            "detalle": f"Patron objetivo: {diag['patron_objetivo']}.",
            "impacto_puntos": 10,
        }
        for sug in diag.get("movimientos_sugeridos", [])[:4]
    ]
    return puntaje_doc_est, desglose, mejoras


def calcular_eje_originalidad(sello_res: dict[str, Any]) -> tuple[int, dict[str, Any], list[dict[str, Any]]]:
    """Calcula puntaje, desglose y mejoras del eje Originalidad (Sello)."""
    puntaje_originalidad = int(sello_res["puntaje"])
    hallazgos_sello = sello_res.get("hallazgos") or []
    desglose = {
        "puntaje": puntaje_originalidad,
        "desglose_niveles": sello_res.get("resumen_niveles") or {},
        "total_hallazgos": len(hallazgos_sello),
        "hallazgos": [
            {
                "id": h["id"],
                "nivel": h["nivel"],
                "descripcion": h["descripcion"],
                "ocurrencias": h.get("ocurrencias", 1),
            }
            for h in hallazgos_sello[:10]
        ],
    }
    mejoras = [
        {
            "eje": "originalidad",
            "titulo": f"[{hallazgo_sello['id']}] {hallazgo_sello['descripcion']}",
            "detalle": str(hallazgo_sello.get("como_arreglar") or ""),
            "impacto_puntos": int(hallazgo_sello.get("peso") or 4),
        }
        for hallazgo_sello in hallazgos_sello[:5]
    ]
    return puntaje_originalidad, desglose, mejoras


def _extraer_mejoras_seguridad(pisa_res: dict[str, Any], alcance: list[str]) -> list[dict[str, Any]]:
    mejoras: list[dict[str, Any]] = []
    for hallazgo in pisa_res.get("preguntas") or []:
        if hallazgo.get("eje") != "seguridad" or hallazgo.get("aprobado"):
            continue
        pilar = str(hallazgo.get("pilar_asociado") or "back")
        if pilar not in alcance:
            continue
        evidencia = ", ".join(hallazgo.get("evidencia") or [])
        detalle = str(hallazgo.get("que_no") or hallazgo.get("pregunta") or "")
        if evidencia:
            detalle = f"{detalle} Evidencia: {evidencia}."
        mejoras.append({
            "eje": pilar if len(alcance) == 1 else "seguridad",
            "titulo": f"[Seguridad/{pilar}] {hallazgo.get('pregunta')}",
            "detalle": detalle,
            "impacto_puntos": min(25, int(hallazgo.get("peso") or 5) * 3),
        })
    return mejoras


def _construir_texto_para_ia(
    ruta_resuelta: str,
    contexto_app: str,
    alcance: list[str],
    puntaje_global: int,
    puntajes: dict[str, int | None],
    desglose: dict[str, Any],
    pisa_res: dict[str, Any],
    mejoras: list[dict[str, Any]],
) -> str:
    lineas_ia: list[str] = [
        "# Scorecard de Proyecto",
        f"- Ruta: {ruta_resuelta}",
        f"- Alcance: {', '.join(alcance)}",
        f"- Contexto visual: {contexto_app}",
        f"- Puntaje global: {puntaje_global}/100",
    ]
    if "back" in alcance and puntajes["back"] is not None:
        b = desglose["back"]
        lineas_ia.extend([
            "",
            f"## Back ({puntajes['back']}/100)",
            f"- Endpoints: {b['total_endpoints_back']} | Conectadas: {b['conectadas']} | Sin consumidor: {b['sin_consumidor']} | Sin handler: {b['sin_handler']} | SQL: {b['total_esquemas_sql']}",
        ])
    if "front" in alcance and puntajes["front"] is not None:
        f = desglose["front"]
        comp = f["componentes_recomendados"]
        lineas_ia.extend([
            "",
            f"## Front ({puntajes['front']}/100)",
            f"- Checks UI: {f['checks_ok']}/{f['total_checks']} | Contraste WCAG AA: {'OK' if f['contraste_wcag_ok'] else 'Revisar'}",
            f"- Componentes: {comp['usos_compartidos']} compartidos, {comp['total_crudas']} etiquetas crudas, {len(comp['duplicados'])} duplicados.",
        ])
    if "documentacion" in alcance and puntajes["documentacion"] is not None:
        d = desglose["documentacion_y_estructura"]
        lineas_ia.extend([
            "",
            f"## Documentacion y Estructura ({puntajes['documentacion']}/100)",
            f"- Patron objetivo: {d['patron_objetivo']} | Organizacion: {d['puntaje_organizacion']}/100 | Documentacion: {d['puntaje_documentacion']}/100",
            f"- Carpetas faltantes: {', '.join(d['carpetas_faltantes']) or 'ninguna'}",
            f"- Documentacion faltante: {', '.join(d['documentacion_faltante']) or 'ninguna'}",
        ])
    if "originalidad" in alcance and puntajes["originalidad"] is not None:
        orig = desglose["originalidad"]
        niv = orig["desglose_niveles"]
        lineas_ia.extend([
            "",
            f"## Originalidad ({puntajes['originalidad']}/100)",
            f"- Hallazgos: {orig['total_hallazgos']} (piso: {niv.get('piso', 0)}, reflejo: {niv.get('reflejo', 0)}, acabado: {niv.get('acabado', 0)})",
        ])

    seg_pilares = pisa_res["seguridad_por_pilar"]
    lineas_ia.extend([
        "",
        f"## Seguridad ({pisa_res['puntaje_seguridad']}/100) | Examen PISA ({pisa_res['puntaje_pisa']}/100)",
        f"- Pilares OWASP ASVS -> Documentacion: {seg_pilares['documentacion']}/100 | Front: {seg_pilares['front']}/100 | Back: {seg_pilares['back']}/100",
        f"- Criterios PISA aprobados: {pisa_res['aprobadas']}/{pisa_res['total_preguntas']}",
        "",
        "## Mejoras priorizadas",
    ])
    if mejoras:
        for idx, mej in enumerate(mejoras, start=1):
            lineas_ia.append(
                f"{idx}. [{mej['eje']} | +{mej['impacto_puntos']} pts] {mej['titulo']}: {mej['detalle']}"
            )
    else:
        lineas_ia.append("1. Sin hallazgos criticos en los ejes analizados.")
    return "\n".join(lineas_ia)


def construir_scorecard(
    ruta_resuelta: str,
    contexto_app: str,
    alcance: list[str],
    pisa_res: dict[str, Any],
    mapa: dict[str, Any] | None = None,
    datos_front: dict[str, Any] | None = None,
    diag_doc: dict[str, Any] | None = None,
    sello_res: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Ensambla el scorecard completo a partir de los resultados crudos de cada modulo."""
    puntajes: dict[str, int | None] = {eje: None for eje in EJES_VALIDOS}
    desglose: dict[str, Any] = {}
    mejoras: list[dict[str, Any]] = []

    if "back" in alcance and mapa is not None:
        puntaje_back, desg_back, mej_back = calcular_eje_back(mapa)
        puntajes["back"] = puntaje_back
        desglose["back"] = desg_back
        mejoras.extend(mej_back)

    if "front" in alcance and datos_front is not None:
        puntaje_front, desg_front, mej_front = calcular_eje_front(
            ui_res=datos_front["ui_res"],
            contraste_ok=bool(datos_front["contraste_ok"]),
            fondo_actual=str(datos_front["fondo_actual"]),
            texto_actual=str(datos_front["texto_actual"]),
            diag_front=datos_front["diag_front"],
            diseno_recomendado=datos_front["diseno_recomendado"],
        )
        puntajes["front"] = puntaje_front
        desglose["front"] = desg_front
        mejoras.extend(mej_front)

    if "documentacion" in alcance and diag_doc is not None:
        puntaje_doc, desg_doc, mej_doc = calcular_eje_documentacion(diag_doc)
        puntajes["documentacion"] = puntaje_doc
        desglose["documentacion_y_estructura"] = desg_doc
        mejoras.extend(mej_doc)

    if "originalidad" in alcance and sello_res is not None:
        puntaje_orig, desg_orig, mej_orig = calcular_eje_originalidad(sello_res)
        puntajes["originalidad"] = puntaje_orig
        desglose["originalidad"] = desg_orig
        mejoras.extend(mej_orig)

    peso_total = sum(PESOS_EJES[e] for e in alcance)
    puntaje_global = round(
        sum(PESOS_EJES[e] * int(puntajes[e] or 0) for e in alcance) / max(0.01, peso_total)
    )

    mejoras.extend(_extraer_mejoras_seguridad(pisa_res, alcance))
    mejoras.sort(key=lambda m: -int(m["impacto_puntos"]))

    texto_para_ia = _construir_texto_para_ia(
        ruta_resuelta=ruta_resuelta,
        contexto_app=contexto_app,
        alcance=alcance,
        puntaje_global=puntaje_global,
        puntajes=puntajes,
        desglose=desglose,
        pisa_res=pisa_res,
        mejoras=mejoras,
    )

    return {
        "ruta_app": ruta_resuelta,
        "contexto_app": contexto_app,
        "alcance": alcance,
        "puntaje_global": puntaje_global,
        "puntaje_back": puntajes["back"],
        "puntaje_front": puntajes["front"],
        "puntaje_documentacion_y_estructura": puntajes["documentacion"],
        "puntaje_originalidad": puntajes["originalidad"],
        "puntaje_seguridad": pisa_res["puntaje_seguridad"],
        "seguridad_por_pilar": pisa_res["seguridad_por_pilar"],
        "examen_pisa": pisa_res,
        "desglose": desglose,
        "mejoras_priorizadas": mejoras,
        "texto_para_ia": texto_para_ia,
    }
