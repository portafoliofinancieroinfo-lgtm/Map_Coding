"""Propuestas pendientes de perfil PISA: se guardan, el usuario decide en la app y la IA aplica y borra."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

from Backend import base_datos
from Modulos.Auditoria import perfil_pisa

DECISIONES = {"aprobada", "rechazada"}


def _huella(perfil: dict[str, Any]) -> str:
    texto = json.dumps(perfil, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def _fila_a_dict(fila: Any) -> dict[str, Any]:
    return {
        "id": fila["id"],
        "proyecto_ruta": fila["proyecto_ruta"],
        "perfil": json.loads(fila["perfil_json"]),
        "cambios": json.loads(fila["cambios_json"]),
        "huella": fila["huella"],
        "creado_en": fila["creado_en"],
    }


def proponer(ruta_proyecto: Path | str, perfil: dict[str, Any]) -> dict[str, Any]:
    """Valida y guarda una propuesta pendiente. No cambia el examen ni el archivo del proyecto."""
    raiz = Path(ruta_proyecto).expanduser().resolve()
    if perfil.get("estado") != "propuesto":
        raise ValueError("La propuesta debe tener estado 'propuesto'.")
    base = perfil_pisa.generar_borrador(raiz)
    errores = perfil_pisa.validar_perfil(perfil, base)
    if errores:
        raise ValueError("Propuesta invalida: " + " | ".join(errores))
    cambios = perfil_pisa.comparar_perfiles(base, perfil)
    huella = _huella(perfil)
    with base_datos.obtener_conexion() as conn:
        cur = conn.execute(
            "INSERT INTO pisa_propuestas (proyecto_ruta, perfil_json, cambios_json, huella) VALUES (?, ?, ?, ?)",
            (str(raiz), json.dumps(perfil, ensure_ascii=False), json.dumps(cambios, ensure_ascii=False), huella),
        )
        fila = conn.execute("SELECT * FROM pisa_propuestas WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _fila_a_dict(fila)


def listar(ruta_proyecto: Path | str | None = None) -> list[dict[str, Any]]:
    """Lista las propuestas pendientes (de un proyecto, o de todos si no se indica)."""
    with base_datos.obtener_conexion() as conn:
        if ruta_proyecto:
            raiz = str(Path(ruta_proyecto).expanduser().resolve())
            filas = conn.execute(
                "SELECT id, proyecto_ruta, perfil_json, cambios_json, huella, creado_en FROM pisa_propuestas WHERE proyecto_ruta = ? ORDER BY id DESC LIMIT 200", (raiz,)
            ).fetchall()
        else:
            filas = conn.execute("SELECT id, proyecto_ruta, perfil_json, cambios_json, huella, creado_en FROM pisa_propuestas ORDER BY id DESC LIMIT 200").fetchall()
    return [_fila_a_dict(f) for f in filas]


def aplicar(propuesta_id: int, decision: str, huella: str) -> dict[str, Any]:
    """Aplica la decision del usuario (pegada en el chat) y elimina la propuesta.

    aprobada: escribe perfil_pisa.json con estado 'aprobado'. rechazada: solo la borra.
    La huella debe coincidir con la que vio el usuario; si no, no se toca nada.
    """
    if decision not in DECISIONES:
        raise ValueError(f"La decision debe ser una de {sorted(DECISIONES)}.")
    with base_datos.obtener_conexion() as conn:
        fila = conn.execute("SELECT * FROM pisa_propuestas WHERE id = ?", (int(propuesta_id),)).fetchone()
        if fila is None:
            raise LookupError(f"No existe la propuesta {propuesta_id}.")
        propuesta = _fila_a_dict(fila)
        if propuesta["huella"] != huella:
            raise ValueError("La huella no coincide: la propuesta cambio desde que se mostro al usuario.")
        archivo = None
        if decision == "aprobada":
            perfil = {**propuesta["perfil"], "estado": "aprobado", "aprobado_en": date.today().isoformat()}
            archivo = str(perfil_pisa.guardar_perfil(propuesta["proyecto_ruta"], perfil))
        conn.execute("DELETE FROM pisa_propuestas WHERE id = ?", (int(propuesta_id),))
    return {"id": propuesta["id"], "decision": decision, "archivo": archivo, "proyecto_ruta": propuesta["proyecto_ruta"]}
