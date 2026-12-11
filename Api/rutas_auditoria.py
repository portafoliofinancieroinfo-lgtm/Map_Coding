"""Rutas HTTP de codigo, puntaje de proyecto, auditoria, sello y estado IA/MCP."""

from pathlib import Path
import sqlite3
from typing import Any

from Api import validacion
from Api.enrutador import Enrutador, ErrorHttp
from Api.rutas_referentes import _construir_diagnostico_frontend
from Backend import rutas
from Modulos.Auditoria import (
    auditor,
    auditor_ui_externa,
    examen_pisa,
    perfil_pisa,
    propuestas_perfil,
    sello,
)
from Modulos.Codigo import (
    cartografia,
    explorador,
    generador,
    inspector_app,
    referentes_arquitectura,
)
from Modulos.Mcp import servidor_mcp
from Modulos.Mundo import (
    decisiones,
    hallazgos,
)
from Modulos.Referentes import (
    ingestor,
    tokens,
)

def listar_referentes_arquitectura_endpoint(tipo_proyecto: str | None = None) -> dict[str, Any]:
    """Lista referentes de arquitectura de codigo (sin codigo fuente completo)."""
    return {
        "referentes": referentes_arquitectura.listar_referentes_arquitectura(tipo_proyecto),
        "tipos_proyecto": list(referentes_arquitectura.TIPOS_PROYECTO),
        "escenarios": list(referentes_arquitectura.ESCENARIOS),
    }


def listar_estandares_documentacion_endpoint() -> dict[str, Any]:
    """Lista los estandares de documentacion tecnica soportados."""
    return {"estandares": referentes_arquitectura.listar_estandares_documentacion()}


def diagnosticar_estructura_endpoint(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Diagnostica carpetas y documentacion del proyecto frente a un patron objetivo."""
    entrada = validacion.validar_diagnosticar_estructura_entrada(datos)
    return referentes_arquitectura.diagnosticar_estructura_proyecto(
        ruta_app=entrada["ruta_app"] or None,
        patron_objetivo=entrada["patron_objetivo"],
    )


def _obtener_exoneraciones_sello(proyecto_ruta: str) -> dict[str, str]:
    """Extrae exoneraciones de reglas del Sello desde las decisiones del proyecto."""
    try:
        items = decisiones.listar_decisiones(proyecto_ruta, limite=200)
    except sqlite3.Error:
        return {}
    return sello.extraer_exoneraciones_desde_decisiones(items)


def _guardar_hallazgos_sello(proyecto_ruta: str, resultado: dict[str, Any]) -> None:
    """Persiste hallazgos del Sello de Originalidad en el mundo del proyecto."""
    mapa_sev = {"piso": "alta", "reflejo": "media", "acabado": "baja"}
    for item in resultado.get("hallazgos") or []:
        nivel = str(item.get("nivel") or "reflejo").lower()
        evidencia = item.get("evidencia") or []
        archivo_rel = str(evidencia[0]).split(":", 1)[0] if evidencia else ""
        detalle = str(item.get("como_arreglar") or "")
        if evidencia:
            detalle = f"{detalle}\n\nEvidencia:\n- " + "\n- ".join(
                str(ev) for ev in evidencia[:5]
            )
        hallazgos.guardar_hallazgo(
            proyecto_ruta=proyecto_ruta,
            titulo=f"[{item.get('id')}] {item.get('descripcion') or item.get('id')}",
            descripcion=detalle.strip(),
            severidad=mapa_sev.get(nivel, "media"),
            archivo_relacionado=archivo_rel,
            etiquetas=["sello", nivel, str(item.get("id") or "")],
        )


def _normalizar_alcance_puntaje(alcance: list[str] | None) -> list[str]:
    """Valida y normaliza los ejes solicitados para el scorecard del proyecto."""
    ejes_default = ["documentacion", "front", "back", "originalidad"]
    if alcance is None:
        return ejes_default
    normalizados: list[str] = []
    vistos: set[str] = set()
    for item in alcance:
        eje = str(item or "").strip().lower()
        if not eje:
            continue
        if eje not in {"documentacion", "front", "back", "originalidad"}:
            raise ErrorHttp(
                400,
                f"Eje de alcance no valido: '{item}'. Usa: documentacion, front, back, originalidad.",
            )
        if eje not in vistos:
            vistos.add(eje)
            normalizados.append(eje)
    return normalizados or ejes_default


def puntaje_proyecto_endpoint(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Calcula el scorecard unificado por alcance (documentacion, front, back) y mejoras priorizadas."""
    entrada = validacion.validar_puntaje_proyecto_entrada(datos)
    alcance = _normalizar_alcance_puntaje(entrada["alcance"])
    ruta_limpia = (entrada["ruta_app"] or "").strip()
    ruta_objetivo = ruta_limpia or None
    ruta_resuelta = (
        str(Path(ruta_limpia).expanduser().resolve())
        if ruta_limpia
        else str(rutas.RAIZ.resolve())
    )

    puntaje_back: int | None = None
    puntaje_front: int | None = None
    puntaje_doc_est: int | None = None
    puntaje_originalidad: int | None = None
    desglose: dict[str, Any] = {}
    mejoras: list[dict[str, Any]] = []
    lineas_ia: list[str] = [
        "# Scorecard de Proyecto",
        f"- Ruta: {ruta_resuelta}",
        f"- Alcance: {', '.join(alcance)}",
        f"- Contexto visual: {entrada['contexto_app']}",
    ]

    if "back" in alcance:
        mapa = cartografia.generar_mapa_proyecto(ruta_app=ruta_objetivo)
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
        desglose["back"] = {
            "puntaje": puntaje_back,
            "total_endpoints_back": total_endpoints,
            "conectadas": conectadas,
            "sin_consumidor": sin_consumidor,
            "sin_handler": sin_handler,
            "total_esquemas_sql": total_sql,
            "cartografia_resumen": resumen_mapa,
        }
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

    if "front" in alcance:
        ui_res = auditor_ui_externa.ejecutar_auditoria_ui(ruta_app=ruta_objetivo)
        checks_ui = ui_res.get("checks") or []
        checks_ok = sum(1 for c in checks_ui if c.get("ok"))
        tokens_actuales = tokens.cargar_tokens_personalizados()
        fondo_actual = str(tokens_actuales.get("paleta_m13", {}).get("fondo_abismo") or "#0D043A")
        texto_actual = str(tokens_actuales.get("contraste_questrade", {}).get("texto_sobre_oscuro") or "#FFFFFF")
        try:
            contraste_ok = bool(tokens.calcular_contraste_wcag(fondo_actual, texto_actual).get("aa_normal"))
        except ValueError:
            contraste_ok = False
        base_ui = round((checks_ok / max(1, len(checks_ui))) * 85) if checks_ui else 50
        puntaje_front = max(0, min(100, base_ui + (15 if contraste_ok else 0)))

        analisis_app = inspector_app.analizar_app_automatico(ruta_limpia)
        stack_app = [str(s) for s in (analisis_app.get("stack") or [])]
        tipo_proyecto_app = inspector_app.clasificar_tipo_proyecto(stack_app)
        contexto_efectivo = (
            ingestor.normalizar_contexto_app(entrada["contexto_app"])
            if entrada["contexto_app"].strip()
            else "herramienta_dev"
        )
        diseno_recomendado = tokens.interpolar_diseno_optimo(
            contexto_efectivo,
            ingestor.listar_referentes(),
            tokens_actuales,
        )
        diag_front = _construir_diagnostico_frontend(
            analisis=analisis_app,
            ui=ui_res,
            diseno=diseno_recomendado,
            tipo_proyecto=tipo_proyecto_app,
            contexto_efectivo=contexto_efectivo,
        )
        desglose["front"] = {
            "puntaje": puntaje_front,
            "ok_auditoria": bool(ui_res.get("ok")),
            "checks_ok": checks_ok,
            "total_checks": len(checks_ui),
            "contraste_wcag_ok": contraste_ok,
            "componentes_recomendados": diag_front["componentes_recomendados"],
            "diseno_recomendado": diseno_recomendado,
        }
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

    if "documentacion" in alcance:
        diag = referentes_arquitectura.diagnosticar_estructura_proyecto(
            ruta_app=ruta_objetivo,
            patron_objetivo=entrada["patron_objetivo"],
        )
        ruta_resuelta = diag["ruta_app"]
        puntaje_doc_est = int(diag["puntaje_documentacion_y_estructura"])
        desglose["documentacion_y_estructura"] = {
            "puntaje": puntaje_doc_est,
            "puntaje_organizacion": diag["puntaje_organizacion"],
            "puntaje_documentacion": diag["puntaje_documentacion"],
            "patron_objetivo": diag["patron_objetivo"],
            "carpetas_faltantes": diag["carpetas_faltantes"],
            "documentacion_faltante": diag["documentacion_faltante"],
            "movimientos_sugeridos": diag["movimientos_sugeridos"],
        }
        for sug in diag.get("movimientos_sugeridos", [])[:4]:
            mejoras.append({
                "eje": "documentacion_y_estructura",
                "titulo": sug,
                "detalle": f"Patron objetivo: {diag['patron_objetivo']}.",
                "impacto_puntos": 10,
            })

    if "originalidad" in alcance:
        sello_res = sello.evaluar_sello(
            ruta_resuelta,
            exoneradas=_obtener_exoneraciones_sello(ruta_resuelta),
        )
        puntaje_originalidad = int(sello_res["puntaje"])
        hallazgos_sello = sello_res.get("hallazgos") or []
        desglose["originalidad"] = {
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
        for hallazgo_sello in hallazgos_sello[:5]:
            mejoras.append({
                "eje": "originalidad",
                "titulo": f"[{hallazgo_sello['id']}] {hallazgo_sello['descripcion']}",
                "detalle": str(hallazgo_sello.get("como_arreglar") or ""),
                "impacto_puntos": int(hallazgo_sello.get("peso") or 4),
            })

    pesos = {
        "back": 0.30,
        "front": 0.25,
        "documentacion": 0.25,
        "originalidad": 0.20,
    }
    puntajes_eje = {
        "back": puntaje_back,
        "front": puntaje_front,
        "documentacion": puntaje_doc_est,
        "originalidad": puntaje_originalidad,
    }
    peso_total = sum(pesos[e] for e in alcance)
    puntaje_global = round(
        sum(pesos[e] * int(puntajes_eje[e] or 0) for e in alcance) / max(0.01, peso_total)
    )

    pisa_res = examen_pisa.ejecutar_examen_pisa(Path(ruta_resuelta), alcance=alcance)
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

    mejoras.sort(key=lambda m: -int(m["impacto_puntos"]))

    lineas_ia[1] = f"- Ruta: {ruta_resuelta}"
    lineas_ia.append(f"- Puntaje global: {puntaje_global}/100")
    if "back" in alcance and puntaje_back is not None:
        b = desglose["back"]
        lineas_ia.extend([
            "",
            f"## Back ({puntaje_back}/100)",
            f"- Endpoints: {b['total_endpoints_back']} | Conectadas: {b['conectadas']} | Sin consumidor: {b['sin_consumidor']} | Sin handler: {b['sin_handler']} | SQL: {b['total_esquemas_sql']}",
        ])
    if "front" in alcance and puntaje_front is not None:
        f = desglose["front"]
        comp = f["componentes_recomendados"]
        lineas_ia.extend([
            "",
            f"## Front ({puntaje_front}/100)",
            f"- Checks UI: {f['checks_ok']}/{f['total_checks']} | Contraste WCAG AA: {'OK' if f['contraste_wcag_ok'] else 'Revisar'}",
            f"- Componentes: {comp['usos_compartidos']} compartidos, {comp['total_crudas']} etiquetas crudas, {len(comp['duplicados'])} duplicados.",
        ])
    if "documentacion" in alcance and puntaje_doc_est is not None:
        d = desglose["documentacion_y_estructura"]
        lineas_ia.extend([
            "",
            f"## Documentacion y Estructura ({puntaje_doc_est}/100)",
            f"- Patron objetivo: {d['patron_objetivo']} | Organizacion: {d['puntaje_organizacion']}/100 | Documentacion: {d['puntaje_documentacion']}/100",
            f"- Carpetas faltantes: {', '.join(d['carpetas_faltantes']) or 'ninguna'}",
            f"- Documentacion faltante: {', '.join(d['documentacion_faltante']) or 'ninguna'}",
        ])
    if "originalidad" in alcance and puntaje_originalidad is not None:
        orig = desglose["originalidad"]
        niv = orig["desglose_niveles"]
        lineas_ia.extend([
            "",
            f"## Originalidad ({puntaje_originalidad}/100)",
            f"- Hallazgos: {orig['total_hallazgos']} (piso: {niv.get('piso', 0)}, reflejo: {niv.get('reflejo', 0)}, acabado: {niv.get('acabado', 0)})",
        ])

    seg_pilares = pisa_res["seguridad_por_pilar"]
    lineas_ia.extend([
        "",
        f"## Seguridad ({pisa_res['puntaje_seguridad']}/100) | Examen PISA ({pisa_res['puntaje_pisa']}/100)",
        f"- Pilares OWASP ASVS -> Documentacion: {seg_pilares['documentacion']}/100 | Front: {seg_pilares['front']}/100 | Back: {seg_pilares['back']}/100",
        f"- Criterios PISA aprobados: {pisa_res['aprobadas']}/{pisa_res['total_preguntas']}",
    ])

    lineas_ia.extend(["", "## Mejoras priorizadas"])
    if mejoras:
        for idx, mej in enumerate(mejoras, start=1):
            lineas_ia.append(
                f"{idx}. [{mej['eje']} | +{mej['impacto_puntos']} pts] {mej['titulo']}: {mej['detalle']}"
            )
    else:
        lineas_ia.append("1. Sin hallazgos criticos en los ejes analizados.")

    return {
        "ruta_app": ruta_resuelta,
        "contexto_app": entrada["contexto_app"],
        "alcance": alcance,
        "puntaje_global": puntaje_global,
        "puntaje_back": puntaje_back,
        "puntaje_front": puntaje_front,
        "puntaje_documentacion_y_estructura": puntaje_doc_est,
        "puntaje_originalidad": puntaje_originalidad,
        "puntaje_seguridad": pisa_res["puntaje_seguridad"],
        "seguridad_por_pilar": pisa_res["seguridad_por_pilar"],
        "examen_pisa": pisa_res,
        "desglose": desglose,
        "mejoras_priorizadas": mejoras,
        "texto_para_ia": "\n".join(lineas_ia),
    }


def comparar_referentes_arquitectura_endpoint(
    tipo_proyecto: str = "api_backend",
    escenario: str = "equilibrado",
) -> dict[str, Any]:
    """Compara opciones arquitectonicas para un tipo de proyecto y recomienda la mejor segun escenario."""
    return referentes_arquitectura.comparar_arquitecturas(tipo_proyecto, escenario)


def crear_referente_arquitectura_endpoint(datos: dict[str, Any]) -> dict[str, Any]:
    """Registra un nuevo referente de arquitectura (solo estructura y criterios)."""
    entrada = validacion.validar_referente_arquitectura_entrada(datos)
    return {
        "referente": referentes_arquitectura.crear_referencia_arquitectura(
            nombre=entrada["nombre"],
            tipo_proyecto=entrada["tipo_proyecto"],
            patron=entrada["patron"],
            estructura=entrada["estructura"],
            capas=entrada["capas"],
            patrones=entrada["patrones"],
            ventajas=entrada["ventajas"],
            desventajas=entrada["desventajas"],
            cuando_usar=entrada["cuando_usar"],
            etiquetas=entrada["etiquetas"],
        )
    }


def eliminar_referente_arquitectura_endpoint(ref_id: int) -> dict[str, Any]:
    """Elimina un referente de arquitectura."""
    return referentes_arquitectura.eliminar_referencia_arquitectura(ref_id)


def obtener_arquetipos_codigo() -> dict[str, Any]:
    """Lista los arquetipos de app generables."""
    return {"arquetipos": generador.listar_arquetipos_app()}


def generar_app_codigo(datos: dict[str, Any]) -> dict[str, Any]:
    """Genera una app estructurada con plantilla determinista."""
    entrada = validacion.validar_generar_app_entrada(datos)
    return generador.generar_estructura_app(
        nombre=entrada["nombre"],
        ruta_destino=entrada["ruta_destino"],
        arquetipo=entrada["arquetipo"],
        descripcion=entrada["descripcion"],
    )


def auto_analizar_codigo(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Modo Automatico: analiza una app y propone faltantes, mejoras y alcance."""
    entrada = validacion.validar_auto_analizar_entrada(datos)
    return inspector_app.analizar_app_automatico(entrada["ruta_app"])


def generar_mapa_codigo(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Genera o recupera de cache la cartografia Front <-> API <-> Back <-> SQL de un proyecto."""
    entrada = validacion.validar_mapa_proyecto_entrada(datos)
    return cartografia.generar_mapa_proyecto(
        ruta_app=entrada["ruta_app"] or None,
        filtro=entrada["filtro"],
        forzar=entrada["forzar"],
    )


def explorar_proyecto_codigo(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Lista carpetas y archivos de un proyecto para inspeccion en solo lectura."""
    entrada = validacion.validar_explorar_proyecto_entrada(datos)
    return explorador.listar_arbol_proyecto(entrada["ruta_app"], entrada["profundidad"])


def leer_archivo_codigo(datos: dict[str, Any]) -> dict[str, Any]:
    """Lee un archivo del proyecto bloqueando rutas sensibles y path traversal."""
    entrada = validacion.validar_leer_archivo_entrada(datos)
    return explorador.leer_archivo_proyecto(entrada["ruta_app"], entrada["ruta_relativa"])


def elegir_carpeta_sistema(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Abre el selector nativo de carpetas del sistema operativo."""
    entrada = validacion.validar_carpeta_entrada(datos) if datos is not None else {}
    ruta_inicial = entrada.get("ruta") if entrada else None
    return explorador.elegir_carpeta_nativa(ruta_inicial)


def validar_carpeta_sistema(datos: dict[str, Any]) -> dict[str, Any]:
    """Valida si una ruta de carpeta existe en el sistema."""
    entrada = validacion.validar_carpeta_entrada(datos)
    return explorador.validar_carpeta_proyecto(entrada["ruta"])


def inspeccionar_bd_backend() -> dict[str, Any]:
    """Devuelve tablas, columnas y conteo de filas de SQLite."""
    return explorador.inspeccionar_bd_estudio()


def estado_entorno_backend() -> dict[str, Any]:
    """Devuelve diagnostico tecnico del entorno local sin exponer secretos."""
    return explorador.estado_entorno_tecnico()


def ejecutar_auditoria(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Ejecuta la auto-auditoria del estudio o de un proyecto externo."""
    entrada = validacion.validar_auditoria_entrada(datos)
    return auditor.ejecutar_auto_auditoria(
        incluir_ui=entrada["incluir_ui"],
        analizar_con_ia=False,
        ruta_app=entrada["ruta_app"],
        incluir_ui_profunda=entrada["incluir_ui_profunda"],
        url_app=entrada["url_app"],
    )


def ejecutar_auditoria_ui(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Ejecuta la auditoria tecnica de UI (CSS muerto, duplicados JSX, paridad, usos y proporciones)."""
    entrada = validacion.validar_auditoria_ui_entrada(datos)
    return auditor_ui_externa.ejecutar_auditoria_ui(
        ruta_app=entrada["ruta_app"],
        url_app=entrada["url_app"],
        incluir_proporciones=entrada["incluir_proporciones"],
    )


def ejecutar_auditoria_sello(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Evalua el Sello de Originalidad estatico aplicando exoneraciones de decisiones."""
    entrada = validacion.validar_sello_entrada(datos)
    ruta_limpia = (entrada["ruta_app"] or "").strip()
    ruta_obj = (
        str(Path(ruta_limpia).expanduser().resolve())
        if ruta_limpia
        else str(rutas.RAIZ.resolve())
    )
    resultado = sello.evaluar_sello(
        ruta_obj,
        exoneradas=_obtener_exoneraciones_sello(ruta_obj),
    )
    if entrada.get("guardar_hallazgos"):
        _guardar_hallazgos_sello(ruta_obj, resultado)
    return resultado


def ejecutar_auditoria_sello_render(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Evalua el Sello de Originalidad sobre un render local en Playwright."""
    entrada = validacion.validar_sello_render_entrada(datos)
    url_app = (entrada.get("url_app") or "").strip()
    if not url_app:
        raise ValueError("url_app es obligatoria para evaluar el sello en render.")
    ruta_limpia = (entrada.get("ruta_app") or "").strip()
    ruta_obj = (
        str(Path(ruta_limpia).expanduser().resolve())
        if ruta_limpia
        else str(rutas.RAIZ.resolve())
    )
    return sello.evaluar_sello_render(
        url_app,
        exoneradas=_obtener_exoneraciones_sello(ruta_obj),
    )


def obtener_herramientas_mcp() -> dict[str, Any]:
    """Lista las herramientas MCP expuestas por Map_Coding."""
    return {"herramientas": servidor_mcp.listar_herramientas_mcp()}


def obtener_auditoria_mcp(limite: int = 50) -> dict[str, Any]:
    """Lista el registro de auditoria de herramientas MCP ejecutadas."""
    return {"auditoria": servidor_mcp.listar_auditoria_herramientas(limite=limite)}


def listar_motores_mcp_endpoint() -> dict[str, Any]:
    """Lista los motores MCP con su estado activo/desactivado y herramientas."""
    return {"motores": servidor_mcp.listar_motores_mcp()}


def actualizar_motor_mcp_endpoint(motor_id: str, datos: dict[str, Any]) -> dict[str, Any]:
    """Activa o desactiva un motor MCP."""
    entrada = validacion.validar_motor_mcp_actualizar_entrada(datos)
    return {"motor": servidor_mcp.actualizar_motor_mcp(motor_id, entrada["activo"])}


def obtener_estado_ia_endpoint() -> dict[str, Any]:
    """Devuelve el estado de conexion de clientes MCP y los snippets de configuracion."""
    return {
        **servidor_mcp.obtener_estado_ia(),
        "config_mcp": servidor_mcp.obtener_snippets_mcp(),
    }




def listar_propuestas_pisa_endpoint(ruta_app: str = "") -> dict[str, Any]:
    """Lista las propuestas pendientes de perfil PISA (la pestana de la app las muestra y el usuario decide)."""
    return {"propuestas": propuestas_perfil.listar(ruta_app or None)}


def _ruta_objetivo_pisa(args: dict[str, Any]) -> str:
    texto = str(args.get("ruta_app") or "").strip()
    return str(Path(texto).expanduser().resolve()) if texto else str(rutas.RAIZ.resolve())


def _mcp_pisa_perfil_borrador(args: dict[str, Any]) -> dict[str, Any]:
    return {"ok": True, "perfil": perfil_pisa.generar_borrador(_ruta_objetivo_pisa(args))}


def _mcp_pisa_perfil_proponer(args: dict[str, Any]) -> dict[str, Any]:
    item = propuestas_perfil.proponer(_ruta_objetivo_pisa(args), args["perfil"])
    return {"ok": True, "id": item["id"], "huella": item["huella"], "cambios": item["cambios"]}


def _mcp_pisa_propuestas_aplicar(args: dict[str, Any]) -> dict[str, Any]:
    """Aplica la decision que el usuario pego en el chat y deja el registro en Mundo (Decisiones)."""
    resultado = propuestas_perfil.aplicar(int(args["id"]), str(args["decision"]), str(args["huella"]))
    try:
        decisiones.registrar_decision(
            resultado["proyecto_ruta"],
            titulo=f"Perfil PISA: propuesta {resultado['id']} {resultado['decision']}",
            decision=f"El usuario marco la propuesta como {resultado['decision']} y se aplico.",
            contexto="Decision tomada por el usuario en la pestana Propuestas PISA y pegada en el chat.",
        )
    except (sqlite3.Error, ValueError):
        pass
    return {"ok": True, **resultado}


def registrar_rutas(enrutador: Enrutador) -> None:
    servidor_mcp.registrar_ejecutores_mcp(
        {
            "pisa_perfil_borrador": _mcp_pisa_perfil_borrador,
            "pisa_perfil_proponer": _mcp_pisa_perfil_proponer,
            "pisa_propuestas_aplicar": _mcp_pisa_propuestas_aplicar,
        }
    )
    enrutador.ruta("GET", "/api/pisa/propuestas")(listar_propuestas_pisa_endpoint)
    enrutador.ruta("GET", "/api/codigo/referentes-arquitectura")(listar_referentes_arquitectura_endpoint)
    enrutador.ruta("GET", "/api/codigo/estandares-documentacion")(listar_estandares_documentacion_endpoint)
    enrutador.ruta("POST", "/api/codigo/diagnosticar-estructura")(diagnosticar_estructura_endpoint)
    enrutador.ruta("POST", "/api/codigo/puntaje-proyecto")(puntaje_proyecto_endpoint)
    enrutador.ruta("GET", "/api/codigo/referentes-arquitectura/comparar")(comparar_referentes_arquitectura_endpoint)
    enrutador.ruta("POST", "/api/codigo/referentes-arquitectura", estado_defecto=201)(crear_referente_arquitectura_endpoint)
    enrutador.ruta("DELETE", "/api/codigo/referentes-arquitectura/{ref_id:int}")(eliminar_referente_arquitectura_endpoint)
    enrutador.ruta("GET", "/api/codigo/arquetipos")(obtener_arquetipos_codigo)
    enrutador.ruta("POST", "/api/codigo/generar")(generar_app_codigo)
    enrutador.ruta("POST", "/api/codigo/auto-analizar")(auto_analizar_codigo)
    enrutador.ruta("POST", "/api/codigo/mapa")(generar_mapa_codigo)
    enrutador.ruta("POST", "/api/codigo/explorar")(explorar_proyecto_codigo)
    enrutador.ruta("POST", "/api/codigo/leer-archivo")(leer_archivo_codigo)
    enrutador.ruta("POST", "/api/sistema/elegir-carpeta")(elegir_carpeta_sistema)
    enrutador.ruta("POST", "/api/sistema/validar-carpeta")(validar_carpeta_sistema)
    enrutador.ruta("GET", "/api/backend/bd")(inspeccionar_bd_backend)
    enrutador.ruta("GET", "/api/backend/entorno")(estado_entorno_backend)
    enrutador.ruta("POST", "/api/auditoria/ejecutar")(ejecutar_auditoria)
    enrutador.ruta("POST", "/api/auditoria/ui")(ejecutar_auditoria_ui)
    enrutador.ruta("POST", "/api/auditoria/sello")(ejecutar_auditoria_sello)
    enrutador.ruta("POST", "/api/auditoria/sello-render")(ejecutar_auditoria_sello_render)
    enrutador.ruta("GET", "/api/mcp/herramientas")(obtener_herramientas_mcp)
    enrutador.ruta("GET", "/api/mcp/auditoria")(obtener_auditoria_mcp)
    enrutador.ruta("GET", "/api/mcp/motores")(listar_motores_mcp_endpoint)
    enrutador.ruta("PATCH", "/api/mcp/motores/{motor_id}")(actualizar_motor_mcp_endpoint)
    enrutador.ruta("GET", "/api/ia/estado")(obtener_estado_ia_endpoint)
