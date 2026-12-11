"""Rutas HTTP del modulo Mundo y registro de herramientas MCP del estudio."""

from collections.abc import Callable
import json
from pathlib import Path
from typing import Any

from Api import validacion
from Api.enrutador import Enrutador, ErrorHttp
from Api.rutas_auditoria import (
    _guardar_hallazgos_sello,
    _obtener_exoneraciones_sello,
    auto_analizar_codigo,
    ejecutar_auditoria,
    generar_app_codigo,
    generar_mapa_codigo,
)
from Backend import rutas
from Modulos.Auditoria import sello
from Modulos.Codigo import (
    explorador,
)
from Modulos.Mcp import servidor_mcp
from Modulos.Mundo import (
    conservacion,
    decisiones,
    documentos,
    hallazgos,
    propuestas,
    referentes,
    resumen,
)
from Modulos.Referentes import (
    ingestor,
)


def _resolver_proyecto_mundo(proyecto: str) -> str:
    return proyecto.strip() or str(rutas.RAIZ.resolve())


def _eliminar_item_mundo(
    eliminador: Callable[[str, int], bool],
    item_id: int,
    proyecto: str,
    nombre_entidad: str,
) -> dict[str, Any]:
    if not eliminador(_resolver_proyecto_mundo(proyecto), item_id):
        raise ErrorHttp(404, f"{nombre_entidad} no encontrado")
    return {"ok": True, "eliminado": True, "id": item_id}


def obtener_resumen_mundo_endpoint(proyecto: str = "") -> dict[str, Any]:
    """Devuelve el resumen agregado del mundo de un proyecto."""
    return resumen.resumen_mundo(_resolver_proyecto_mundo(proyecto))


def listar_referentes_mundo_endpoint(
    proyecto: str = "",
    filtro: str = "",
    limite: int = 50,
) -> dict[str, Any]:
    """Lista los referentes externos del mundo de un proyecto."""
    return {
        "referentes": referentes.listar_referentes(
            _resolver_proyecto_mundo(proyecto),
            filtro=filtro,
            limite=limite,
        )
    }


def listar_documentos_mundo_endpoint(
    proyecto: str = "",
    filtro: str = "",
    limite: int = 50,
) -> dict[str, Any]:
    """Lista los documentos del mundo de un proyecto."""
    return {
        "documentos": documentos.listar_documentos(
            _resolver_proyecto_mundo(proyecto),
            filtro=filtro,
            limite=limite,
        )
    }


def listar_hallazgos_mundo_endpoint(
    proyecto: str = "",
    estado: str = "",
    limite: int = 100,
) -> dict[str, Any]:
    """Lista los hallazgos tecnicos del mundo de un proyecto."""
    return {
        "hallazgos": hallazgos.listar_hallazgos(
            _resolver_proyecto_mundo(proyecto),
            estado=estado,
            limite=limite,
        )
    }


def listar_decisiones_mundo_endpoint(
    proyecto: str = "",
    filtro: str = "",
    limite: int = 50,
) -> dict[str, Any]:
    """Lista las decisiones registradas en el mundo de un proyecto."""
    return {
        "decisiones": decisiones.listar_decisiones(
            _resolver_proyecto_mundo(proyecto),
            filtro=filtro,
            limite=limite,
        )
    }


def registrar_decision_mundo_endpoint(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Registra una decision o exoneracion de regla del Sello en el mundo del proyecto."""
    cuerpo = datos if isinstance(datos, dict) else {}
    proyecto = str(cuerpo.get("proyecto") or cuerpo.get("proyecto_ruta") or "").strip()
    regla_id = str(cuerpo.get("regla_id") or "").strip().upper()
    titulo = str(cuerpo.get("titulo") or "").strip()
    if regla_id and not titulo:
        titulo = f"Exonerar {regla_id}"
    decision_txt = str(cuerpo.get("decision") or cuerpo.get("motivo") or "").strip()
    if not titulo or not decision_txt:
        raise ErrorHttp(400, "Los campos 'titulo' y 'decision' son obligatorios.")
    try:
        sello.validar_motivo_exoneracion_reglas(titulo, decision_txt)
        item = decisiones.registrar_decision(
            proyecto_ruta=_resolver_proyecto_mundo(proyecto),
            titulo=titulo,
            decision=decision_txt,
            contexto=str(cuerpo.get("contexto") or "").strip(),
            alternativas=str(cuerpo.get("alternativas") or "").strip(),
            consecuencias=str(cuerpo.get("consecuencias") or "").strip(),
            estado=str(cuerpo.get("estado") or "aceptada").strip() or "aceptada",
        )
    except ValueError as err:
        raise ErrorHttp(400, str(err)) from err
    return {"ok": True, "decision": item}


def listar_propuestas_mundo_endpoint(
    proyecto: str = "",
    limite: int = 50,
) -> dict[str, Any]:
    """Lista las propuestas HTML saneadas del mundo de un proyecto."""
    return {
        "propuestas": propuestas.listar_propuestas(
            _resolver_proyecto_mundo(proyecto),
            limite=limite,
        )
    }


def eliminar_referente_mundo_endpoint(item_id: int, proyecto: str = "") -> dict[str, Any]:
    """Elimina un referente del mundo del proyecto."""
    return _eliminar_item_mundo(referentes.eliminar_referente, item_id, proyecto, "Referente")


def eliminar_documento_mundo_endpoint(item_id: int, proyecto: str = "") -> dict[str, Any]:
    """Elimina un documento del mundo del proyecto."""
    return _eliminar_item_mundo(documentos.eliminar_documento, item_id, proyecto, "Documento")


def eliminar_hallazgo_mundo_endpoint(item_id: int, proyecto: str = "") -> dict[str, Any]:
    """Elimina un hallazgo del mundo del proyecto."""
    return _eliminar_item_mundo(hallazgos.eliminar_hallazgo, item_id, proyecto, "Hallazgo")


def eliminar_decision_mundo_endpoint(item_id: int, proyecto: str = "") -> dict[str, Any]:
    """Elimina una decision del mundo del proyecto."""
    return _eliminar_item_mundo(decisiones.eliminar_decision, item_id, proyecto, "Decision")


def eliminar_propuesta_mundo_endpoint(item_id: int, proyecto: str = "") -> dict[str, Any]:
    """Elimina una propuesta del mundo del proyecto."""
    return _eliminar_item_mundo(propuestas.eliminar_propuesta, item_id, proyecto, "Propuesta")


def _mcp_mundo_resumen(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "ok": True,
        **resumen.resumen_mundo(str(args["proyecto_ruta"]), envolver_externos=True),
    }


def _mcp_mundo_guardar_referente(args: dict[str, Any]) -> dict[str, Any]:
    partes_notas: list[str] = []
    if args.get("motivo"):
        partes_notas.append(f"Motivo: {args['motivo']}")
    if args.get("resumen"):
        partes_notas.append(str(args["resumen"]))
    if args.get("tokens"):
        partes_notas.append(f"Tokens: {json.dumps(args['tokens'], ensure_ascii=False)}")
    item = referentes.guardar_referente(
        proyecto_ruta=str(args["proyecto_ruta"]),
        url=str(args["url"]),
        titulo=str(args["nombre"]),
        categoria=str(args.get("contexto_app") or "general"),
        notas="\n".join(partes_notas),
        etiquetas=args.get("etiquetas"),
    )
    return {
        "ok": True,
        "agente": str(args.get("agente") or "mcp"),
        "referente": item,
    }


def _mcp_mundo_guardar_documento(args: dict[str, Any]) -> dict[str, Any]:
    etiquetas = [str(args["tipo"])] if args.get("tipo") else None
    referente_id = int(args["referente_id"]) if args.get("referente_id") is not None else None
    item = documentos.guardar_documento(
        proyecto_ruta=str(args["proyecto_ruta"]),
        titulo=str(args["titulo"]),
        contenido_md=str(args["markdown"]),
        fuente_url=str(args.get("fuente_url") or ""),
        referente_id=referente_id,
        etiquetas=etiquetas,
    )
    return {
        "ok": True,
        "agente": str(args.get("agente") or "mcp"),
        "documento": item,
    }


def _mcp_mundo_registrar_decision(args: dict[str, Any]) -> dict[str, Any]:
    item = decisiones.registrar_decision(
        proyecto_ruta=str(args["proyecto_ruta"]),
        titulo=str(args["titulo"]),
        decision=str(args["decision"]),
        contexto=str(args.get("motivo") or ""),
    )
    return {
        "ok": True,
        "agente": str(args.get("agente") or "mcp"),
        "decision": item,
    }


def _mcp_mundo_listar(args: dict[str, Any]) -> dict[str, Any]:
    proyecto_ruta = str(args["proyecto_ruta"])
    tipo_raw = str(args["tipo"]).strip().lower()
    filtro = str(args.get("filtro") or "")
    limite = int(args.get("limite") or 50)
    mapa_tipos = {
        "referente": "referentes",
        "referentes": "referentes",
        "documento": "documentos",
        "documentos": "documentos",
        "hallazgo": "hallazgos",
        "hallazgos": "hallazgos",
        "decision": "decisiones",
        "decisiones": "decisiones",
        "propuesta": "propuestas",
        "propuestas": "propuestas",
    }
    tipo = mapa_tipos.get(tipo_raw)
    if tipo == "referentes":
        items = referentes.listar_referentes(
            proyecto_ruta, filtro=filtro, limite=limite, envolver=True
        )
    elif tipo == "documentos":
        items = documentos.listar_documentos(
            proyecto_ruta, filtro=filtro, limite=limite, envolver=True
        )
    elif tipo == "hallazgos":
        items = hallazgos.listar_hallazgos(proyecto_ruta, estado=filtro, limite=limite)
    elif tipo == "decisiones":
        items = decisiones.listar_decisiones(proyecto_ruta, filtro=filtro, limite=limite)
    elif tipo == "propuestas":
        items = propuestas.listar_propuestas(proyecto_ruta, limite=limite)
    else:
        raise ValueError(f"Tipo de listado no soportado: {args.get('tipo')}")
    return {"ok": True, "tipo": tipo, "items": items}


def _mcp_sello_evaluar(args: dict[str, Any]) -> dict[str, Any]:
    ruta_limpia = str(args.get("ruta_app") or "").strip()
    ruta_obj = (
        str(Path(ruta_limpia).expanduser().resolve())
        if ruta_limpia
        else str(rutas.RAIZ.resolve())
    )
    exoneradas = _obtener_exoneraciones_sello(ruta_obj)
    url_app = str(args.get("url_app") or "").strip()
    if url_app:
        resultado = sello.evaluar_sello_render(url_app, exoneradas=exoneradas)
    else:
        resultado = sello.evaluar_sello(ruta_obj, exoneradas=exoneradas)
    if bool(args.get("guardar_hallazgos")):
        _guardar_hallazgos_sello(ruta_obj, resultado)
    return resultado


def _mcp_sello_comparar_referentes(args: dict[str, Any]) -> dict[str, Any]:
    ruta_limpia = str(args.get("ruta_app") or "").strip()
    ruta_obj = (
        str(Path(ruta_limpia).expanduser().resolve())
        if ruta_limpia
        else str(rutas.RAIZ.resolve())
    )
    refs = referentes.listar_referentes(ruta_obj)
    return sello.comparar_referentes_sello(ruta_obj, refs)


def _mcp_pantalla_proponer(args: dict[str, Any]) -> dict[str, Any]:
    origen = str(args.get("origen_archivo") or "").strip()
    nota = str(args.get("nota") or "").strip()
    partes_resumen: list[str] = []
    if origen:
        partes_resumen.append(f"Origen: {origen}")
    if nota:
        partes_resumen.append(nota)
    item = propuestas.guardar_propuesta(
        proyecto_ruta=str(args["proyecto_ruta"]),
        titulo=str(args["nombre"]),
        html=str(args["html"]),
        resumen="\n".join(partes_resumen),
    )
    return {
        "ok": True,
        "agente": str(args.get("agente") or "mcp"),
        "propuesta": item,
    }


def _mcp_conservar_instantanea(args: dict[str, Any]) -> dict[str, Any]:
    return conservacion.guardar_instantanea(
        proyecto_ruta=str(args["proyecto_ruta"]),
        archivos=args["archivos"],
        etapa=str(args.get("etapa") or "antes"),
        grupo=str(args.get("grupo") or ""),
    )


def _mcp_conservar_verificar(args: dict[str, Any]) -> dict[str, Any]:
    return conservacion.verificar_conservacion(
        proyecto_ruta=str(args["proyecto_ruta"]),
        grupo=str(args["grupo"]),
        retirados=args.get("retirados"),
    )


def _registrar_herramientas_mcp_estudio() -> None:
    """Conecta los ejecutores reales de Map_Coding al registro MCP."""
    servidor_mcp.registrar_ejecutores_mcp(
        {
            "analizar_referente": lambda args: ingestor.analizar_referente(
                int(args["referente_id"])
            ),
            "generar_app_estructurada": lambda args: generar_app_codigo(
                validacion.validar_generar_app_entrada(args)
            ),
            "analizar_app_automatico": lambda args: auto_analizar_codigo(
                validacion.validar_auto_analizar_entrada(args)
            ),
            "generar_mapa_proyecto": lambda args: generar_mapa_codigo(
                validacion.validar_mapa_proyecto_entrada(args)
            ),
            "auditar_estudio": lambda args: ejecutar_auditoria(
                validacion.validar_auditoria_entrada(args)
            ),
            "obtener_config_mcp_clientes": lambda _args: {
                "ok": True,
                **servidor_mcp.obtener_snippets_mcp(),
            },
            "explorar_proyecto": lambda args: {
                "ok": True,
                **explorador.listar_arbol_proyecto(
                    args.get("ruta_app"),
                    int(args.get("profundidad", 3)),
                ),
            },
            "leer_archivo_proyecto": lambda args: {
                "ok": True,
                **explorador.leer_archivo_proyecto(
                    args.get("ruta_app"),
                    str(args.get("ruta_relativa", "")),
                ),
            },
            "editar_archivo_proyecto": lambda args: explorador.aplicar_edicion_archivo(
                ruta_app=args.get("ruta_app"),
                ruta_relativa=str(args.get("ruta_relativa", "")),
                buscar=args.get("buscar"),
                reemplazar=args.get("reemplazar"),
                contenido_nuevo=args.get("contenido_nuevo"),
            ),
            "mundo_resumen": _mcp_mundo_resumen,
            "mundo_guardar_referente": _mcp_mundo_guardar_referente,
            "mundo_guardar_documento": _mcp_mundo_guardar_documento,
            "mundo_registrar_decision": _mcp_mundo_registrar_decision,
            "mundo_listar": _mcp_mundo_listar,
            "sello_evaluar": _mcp_sello_evaluar,
            "sello_comparar_referentes": _mcp_sello_comparar_referentes,
            "pantalla_proponer": _mcp_pantalla_proponer,
            "conservar_instantanea": _mcp_conservar_instantanea,
            "conservar_verificar": _mcp_conservar_verificar,
        }
    )


_registrar_herramientas_mcp_estudio()




def registrar_rutas(enrutador: Enrutador) -> None:
    enrutador.ruta("GET", "/api/mundo/resumen")(obtener_resumen_mundo_endpoint)
    enrutador.ruta("GET", "/api/mundo/referentes")(listar_referentes_mundo_endpoint)
    enrutador.ruta("GET", "/api/mundo/documentos")(listar_documentos_mundo_endpoint)
    enrutador.ruta("GET", "/api/mundo/hallazgos")(listar_hallazgos_mundo_endpoint)
    enrutador.ruta("GET", "/api/mundo/decisiones")(listar_decisiones_mundo_endpoint)
    enrutador.ruta("POST", "/api/mundo/decisiones")(registrar_decision_mundo_endpoint)
    enrutador.ruta("GET", "/api/mundo/propuestas")(listar_propuestas_mundo_endpoint)
    enrutador.ruta("DELETE", "/api/mundo/referentes/{item_id:int}")(eliminar_referente_mundo_endpoint)
    enrutador.ruta("DELETE", "/api/mundo/documentos/{item_id:int}")(eliminar_documento_mundo_endpoint)
    enrutador.ruta("DELETE", "/api/mundo/hallazgos/{item_id:int}")(eliminar_hallazgo_mundo_endpoint)
    enrutador.ruta("DELETE", "/api/mundo/decisiones/{item_id:int}")(eliminar_decision_mundo_endpoint)
    enrutador.ruta("DELETE", "/api/mundo/propuestas/{item_id:int}")(eliminar_propuesta_mundo_endpoint)
