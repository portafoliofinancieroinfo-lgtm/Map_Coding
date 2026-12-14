"""Rutas HTTP del modulo Mundo."""

from collections.abc import Callable
from typing import Any

from Api.enrutador import Enrutador, ErrorHttp
from Backend import rutas
from Modulos.Auditoria import sello
from Modulos.Mundo import (
    decisiones,
    documentos,
    hallazgos,
    propuestas,
    referentes,
    resumen,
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
