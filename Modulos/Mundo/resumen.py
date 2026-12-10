"""Resumen agregado del estado del mundo de un proyecto."""

from __future__ import annotations

from typing import Any

from Backend import base_datos
from Modulos.Mundo.decisiones import listar_decisiones
from Modulos.Mundo.hallazgos import listar_hallazgos
from Modulos.Mundo.referentes import listar_referentes
from Modulos.Mundo.saneado import normalizar_proyecto_ruta


def resumen_mundo(proyecto_ruta: str, envolver_externos: bool = False) -> dict[str, Any]:
    """Devuelve conteos y listas recientes del mundo del proyecto."""
    ruta = normalizar_proyecto_ruta(proyecto_ruta)

    with base_datos.obtener_conexion() as conn:
        referentes_total = conn.execute(
            "SELECT COUNT(*) FROM mundo_referentes WHERE proyecto_ruta = ?",
            (ruta,),
        ).fetchone()[0]
        documentos_total = conn.execute(
            "SELECT COUNT(*) FROM mundo_documentos WHERE proyecto_ruta = ?",
            (ruta,),
        ).fetchone()[0]
        hallazgos_abiertos_total = conn.execute(
            "SELECT COUNT(*) FROM mundo_hallazgos WHERE proyecto_ruta = ? AND estado = 'abierto'",
            (ruta,),
        ).fetchone()[0]
        decisiones_total = conn.execute(
            "SELECT COUNT(*) FROM mundo_decisiones WHERE proyecto_ruta = ?",
            (ruta,),
        ).fetchone()[0]
        propuestas_total = conn.execute(
            "SELECT COUNT(*) FROM mundo_propuestas WHERE proyecto_ruta = ?",
            (ruta,),
        ).fetchone()[0]

    return {
        "proyecto_ruta": ruta,
        "conteos": {
            "referentes": int(referentes_total),
            "documentos": int(documentos_total),
            "hallazgos_abiertos": int(hallazgos_abiertos_total),
            "decisiones": int(decisiones_total),
            "propuestas": int(propuestas_total),
        },
        "ultimos_referentes": listar_referentes(ruta, limite=5, envolver=envolver_externos),
        "hallazgos_abiertos": listar_hallazgos(ruta, estado="abierto", limite=10),
        "ultimas_decisiones": listar_decisiones(ruta, limite=5),
    }
