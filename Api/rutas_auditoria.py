"""Rutas HTTP de codigo, puntaje de proyecto, auditoria y sello."""

from pathlib import Path
import sqlite3
from typing import Any

from Api import validacion
from Api.enrutador import Enrutador, ErrorHttp
from Api.rutas_referentes import _construir_diagnostico_frontend
from Backend import rutas, scorecard
from Modulos.Auditoria import (
    auditor,
    auditor_ui_externa,
    coherencia,
    examen_pisa,
    propuestas_perfil,
    sello,
)
from Modulos.Codigo import (
    auditor_bd,
    cartografia,
    explorador,
    generador,
    inspector_app,
    limpiador_api,
    propositor_documentacion,
    referentes_arquitectura,
)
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
    try:
        return scorecard.normalizar_alcance(alcance)
    except ValueError as exc:
        raise ErrorHttp(400, str(exc)) from exc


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

    mapa = cartografia.generar_mapa_proyecto(ruta_app=ruta_objetivo) if "back" in alcance else None

    datos_front: dict[str, Any] | None = None
    if "front" in alcance:
        ui_res = auditor_ui_externa.ejecutar_auditoria_ui(ruta_app=ruta_objetivo)
        tokens_actuales = tokens.cargar_tokens_personalizados()
        fondo_actual = str(tokens_actuales.get("paleta_m13", {}).get("fondo_abismo") or "#0D043A")
        texto_actual = str(tokens_actuales.get("contraste_questrade", {}).get("texto_sobre_oscuro") or "#FFFFFF")
        try:
            contraste_ok = bool(tokens.calcular_contraste_wcag(fondo_actual, texto_actual).get("aa_normal"))
        except ValueError:
            contraste_ok = False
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
        datos_front = {
            "ui_res": ui_res,
            "contraste_ok": contraste_ok,
            "fondo_actual": fondo_actual,
            "texto_actual": texto_actual,
            "diag_front": diag_front,
            "diseno_recomendado": diseno_recomendado,
        }

    diag_doc: dict[str, Any] | None = None
    if "documentacion" in alcance:
        diag_doc = referentes_arquitectura.diagnosticar_estructura_proyecto(
            ruta_app=ruta_objetivo,
            patron_objetivo=entrada["patron_objetivo"],
        )
        ruta_resuelta = diag_doc["ruta_app"]

    sello_res: dict[str, Any] | None = None
    if "originalidad" in alcance:
        sello_res = sello.evaluar_sello(
            ruta_resuelta,
            exoneradas=_obtener_exoneraciones_sello(ruta_resuelta),
        )

    pisa_res = examen_pisa.ejecutar_examen_pisa(Path(ruta_resuelta), alcance=alcance)
    return scorecard.construir_scorecard(
        ruta_resuelta=ruta_resuelta,
        contexto_app=entrada["contexto_app"],
        alcance=alcance,
        pisa_res=pisa_res,
        mapa=mapa,
        datos_front=datos_front,
        diag_doc=diag_doc,
        sello_res=sello_res,
    )


def ejecutar_coherencia_endpoint(datos: dict[str, Any]) -> dict[str, Any]:
    """Ejecuta el examen de coherencia triple (Docs <-> Front <-> Back <-> CLI)."""
    ruta_objetivo = str(datos.get("ruta_app") or "").strip() or str(rutas.RAIZ)
    mapa = cartografia.generar_mapa_proyecto(ruta_app=ruta_objetivo)
    return coherencia.evaluar_coherencia(Path(ruta_objetivo), mapa_codigo=mapa)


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


def grafo_impacto_codigo_endpoint(
    ruta_app: str = "",
    archivo_objetivo: str = "",
) -> dict[str, Any]:
    """Construye el grafo de dependencias e impacto para un proyecto y archivo objetivo opcional."""
    return cartografia.construir_grafo_impacto(
        ruta_proyecto=(ruta_app or "").strip() or None,
        archivo_objetivo=(archivo_objetivo or "").strip(),
    )


def grafo_documental_codigo_endpoint(ruta_app: str = "") -> dict[str, Any]:
    """Construye el grafo visual documental y de archivos/carpetas de un proyecto."""
    return propositor_documentacion.construir_grafo_documental_y_archivos(
        ruta_proyecto=(ruta_app or "").strip() or None,
    )


def limpiar_api_codigo_endpoint(ruta_app: str = "") -> dict[str, Any]:
    """Analiza APIs internas, SDKs instalados, variables de entorno y URLs externas."""
    return limpiador_api.analizar_limpieza_api(
        ruta_proyecto=(ruta_app or "").strip() or None,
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


def auditar_bd_backend(ruta_app: str = "") -> dict[str, Any]:
    """Audita BDs, duplicados, tablas huerfanas, salud SQLite y plan de poda/fusion."""
    return auditor_bd.auditar_bases_datos((ruta_app or "").strip() or None)


def optimizar_bd_backend(datos: dict[str, Any]) -> dict[str, Any]:
    """Ejecuta dry-run u optimizacion segura (con respaldo .bak) de una BD SQLite."""
    entrada = validacion.validar_optimizar_bd_entrada(datos)
    return auditor_bd.optimizar_base_datos(
        ruta_bd=entrada["ruta_bd"],
        aplicar=bool(entrada["aplicar"]),
    )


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


def listar_propuestas_pisa_endpoint(ruta_app: str = "") -> dict[str, Any]:
    """Lista las propuestas pendientes de perfil PISA (la pestana de la app las muestra y el usuario decide)."""
    return {"propuestas": propuestas_perfil.listar(ruta_app or None)}


def registrar_rutas(enrutador: Enrutador) -> None:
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
    enrutador.ruta("GET", "/api/codigo/grafo-impacto")(grafo_impacto_codigo_endpoint)
    enrutador.ruta("GET", "/api/codigo/grafo-documental")(grafo_documental_codigo_endpoint)
    enrutador.ruta("GET", "/api/codigo/limpiar-api")(limpiar_api_codigo_endpoint)
    enrutador.ruta("POST", "/api/codigo/explorar")(explorar_proyecto_codigo)
    enrutador.ruta("POST", "/api/codigo/leer-archivo")(leer_archivo_codigo)
    enrutador.ruta("POST", "/api/sistema/elegir-carpeta")(elegir_carpeta_sistema)
    enrutador.ruta("POST", "/api/sistema/validar-carpeta")(validar_carpeta_sistema)
    enrutador.ruta("GET", "/api/backend/bd")(inspeccionar_bd_backend)
    enrutador.ruta("GET", "/api/backend/bd/auditar")(auditar_bd_backend)
    enrutador.ruta("POST", "/api/backend/bd/optimizar")(optimizar_bd_backend)
    enrutador.ruta("GET", "/api/backend/entorno")(estado_entorno_backend)
    enrutador.ruta("POST", "/api/auditoria/ejecutar")(ejecutar_auditoria)
    enrutador.ruta("POST", "/api/auditoria/ui")(ejecutar_auditoria_ui)
    enrutador.ruta("POST", "/api/auditoria/sello")(ejecutar_auditoria_sello)
    enrutador.ruta("POST", "/api/auditoria/sello-render")(ejecutar_auditoria_sello_render)
