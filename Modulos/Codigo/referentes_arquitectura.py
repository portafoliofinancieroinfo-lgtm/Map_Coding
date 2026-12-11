"""Referentes de arquitectura y organizacion de proyectos (sin codigo fuente completo)."""

import json
from pathlib import Path
from typing import Any

from Backend import base_datos, rutas
from Modulos.Codigo import medidor_estructura

from Modulos.Codigo.catalogo_referentes_arquitectura import (
    ESCENARIOS,
    TIPOS_PROYECTO,
    _CATALOGO_BASE,
    _ESTANDARES_DOCUMENTACION,
    _MOTIVOS_ESCENARIO,
    _PREFERENCIA_ESCENARIO,
)

def _normalizar_lista(valores: list[str] | None, limite: int = 30) -> list[str]:
    if not valores:
        return []
    salida: list[str] = []
    for v in valores:
        txt = str(v or "").strip()
        if txt:
            salida.append(txt[:160])
        if len(salida) >= limite:
            break
    return salida


_METADATOS_CATALOGO_POR_PATRON: dict[str, dict[str, Any]] = {
    str(ref["patron"]): ref for ref in _CATALOGO_BASE
}


def _construir_metadatos_arquitectura(item: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str], dict[str, Any]]:
    """Obtiene o calcula scorecard, interconexiones y seguridad para una arquitectura."""
    patron = str(item.get("patron") or "").strip().lower()
    base = _METADATOS_CATALOGO_POR_PATRON.get(patron)
    if base:
        sc_base = base["scorecard"]
        inter_base = base["interconexiones"]
        seg_base = base.get("seguridad") or {
            "controles": [
                "Validacion de entradas en bordes HTTP",
                "Secretos fuera del repositorio (.gitignore)",
                "Consultas parametrizadas sin interpolacion",
            ],
            "nivel_asvs": "L1",
        }
        return (
            {
                "puntaje_base": int(sc_base["puntaje_base"]),
                "criterios": list(sc_base["criterios"]),
                "ideal_para": str(sc_base["ideal_para"]),
            },
            {
                "front": str(inter_base["front"]),
                "back": str(inter_base["back"]),
                "documentacion": str(inter_base["documentacion"]),
            },
            {
                "controles": list(seg_base["controles"]),
                "nivel_asvs": str(seg_base["nivel_asvs"]),
            },
        )

    estructura = item.get("estructura") or []
    capas = item.get("capas") or []
    patrones = item.get("patrones") or []
    ventajas = item.get("ventajas") or []
    cuando_usar = str(item.get("cuando_usar") or "").strip()
    tipo = str(item.get("tipo_proyecto") or "api_backend").strip()

    puntaje_base = min(
        95,
        55
        + (10 if estructura else 0)
        + (10 if capas else 0)
        + (10 if patrones else 0)
        + (5 if ventajas else 0)
        + (5 if cuando_usar else 0),
    )
    criterios = [
        f"Estructura definida ({len(estructura)} piezas)" if estructura else "Definir arbol de carpetas esperado",
        f"Capas declaradas ({len(capas)})" if capas else "Declarar capas y fronteras",
        f"Patrones clave ({len(patrones)})" if patrones else "Documentar patrones principales",
    ]
    ideal_para = cuando_usar or f"Proyectos {tipo} que adoptan el patron {patron or 'personalizado'}."
    inter_front = (
        "Organiza vistas, componentes compartidos y consumo desacoplado de API."
        if tipo in {"frontend_spa", "fullstack_local"}
        else "Expone contratos HTTP/JSON estables consumibles desde el frontend."
    )
    inter_back = (
        "Separa transporte, logica de dominio y persistencia sin acoplamiento cruzado."
        if tipo in {"api_backend", "fullstack_local"}
        else "Mantiene adaptadores de red/datos aislados de la capa de presentacion."
    )
    inter_doc = f"Registrar fronteras de '{patron or 'arquitectura'}' en AGENTS.md y decisiones en docs/adr/."
    return (
        {
            "puntaje_base": puntaje_base,
            "criterios": criterios,
            "ideal_para": ideal_para,
        },
        {
            "front": inter_front,
            "back": inter_back,
            "documentacion": inter_doc,
        },
        {
            "controles": [
                "Validacion de entradas con esquemas tipados",
                "Proteccion de .env y archivos .db en .gitignore",
                "Sin ejecucion dinamica ni SQL interpolado",
            ],
            "nivel_asvs": "L1",
        },
    )


def _serializar(fila: Any) -> dict[str, Any]:
    item = dict(fila)
    for col, dest in (
        ("estructura_json", "estructura"),
        ("capas_json", "capas"),
        ("patrones_json", "patrones"),
        ("ventajas_json", "ventajas"),
        ("desventajas_json", "desventajas"),
        ("etiquetas_json", "etiquetas"),
    ):
        try:
            valor = json.loads(item.pop(col, "[]") or "[]")
        except json.JSONDecodeError:
            valor = []
        item[dest] = valor if isinstance(valor, list) else []
    item["es_base"] = bool(item.get("es_base", 0))
    scorecard, interconexiones, seguridad = _construir_metadatos_arquitectura(item)
    item["scorecard"] = scorecard
    item["interconexiones"] = interconexiones
    item["seguridad"] = seguridad
    return item


def asegurar_catalogo_base(db_path: Path | None = None) -> None:
    """Siembra el catalogo base de referentes de arquitectura si faltan entradas base."""
    with base_datos.obtener_conexion(db_path) as conn:
        existentes = {
            fila[0]
            for fila in conn.execute(
                "SELECT patron FROM referentes_arquitectura WHERE es_base = 1"
            ).fetchall()
        }
        for ref in _CATALOGO_BASE:
            if ref["patron"] in existentes:
                continue
            conn.execute(
                """
                INSERT INTO referentes_arquitectura
                (nombre, tipo_proyecto, patron, estructura_json, capas_json, patrones_json,
                 ventajas_json, desventajas_json, cuando_usar, etiquetas_json, es_base)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    ref["nombre"],
                    ref["tipo_proyecto"],
                    ref["patron"],
                    json.dumps(ref["estructura"], ensure_ascii=False),
                    json.dumps(ref["capas"], ensure_ascii=False),
                    json.dumps(ref["patrones"], ensure_ascii=False),
                    json.dumps(ref["ventajas"], ensure_ascii=False),
                    json.dumps(ref["desventajas"], ensure_ascii=False),
                    ref["cuando_usar"],
                    json.dumps(ref["etiquetas"], ensure_ascii=False),
                ),
            )


def listar_referentes_arquitectura(
    tipo_proyecto: str | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Lista referentes de arquitectura (sembrando catalogo base si hace falta)."""
    asegurar_catalogo_base(db_path)
    tipo = (tipo_proyecto or "").strip().lower()
    if tipo and tipo not in TIPOS_PROYECTO:
        raise ValueError(f"Tipo de proyecto no valido: {tipo_proyecto}. Usa: {', '.join(TIPOS_PROYECTO)}.")
    with base_datos.obtener_conexion(db_path) as conn:
        if tipo:
            filas = conn.execute(
                "SELECT id, nombre, tipo_proyecto, patron, estructura_json, capas_json, patrones_json, ventajas_json, desventajas_json, cuando_usar, etiquetas_json, es_base, creado_en FROM referentes_arquitectura WHERE tipo_proyecto = ? ORDER BY es_base DESC, id DESC",
                (tipo,),
            ).fetchall()
        else:
            filas = conn.execute(
                "SELECT id, nombre, tipo_proyecto, patron, estructura_json, capas_json, patrones_json, ventajas_json, desventajas_json, cuando_usar, etiquetas_json, es_base, creado_en FROM referentes_arquitectura ORDER BY es_base DESC, id DESC"
            ).fetchall()
    return [_serializar(f) for f in filas]


def crear_referencia_arquitectura(
    nombre: str,
    tipo_proyecto: str,
    patron: str,
    estructura: list[str] | None = None,
    capas: list[str] | None = None,
    patrones: list[str] | None = None,
    ventajas: list[str] | None = None,
    desventajas: list[str] | None = None,
    cuando_usar: str = "",
    etiquetas: list[str] | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Crea un referente de arquitectura (solo estructura y criterios, sin codigo fuente)."""
    asegurar_catalogo_base(db_path)
    tipo = (tipo_proyecto or "").strip().lower()
    if tipo not in TIPOS_PROYECTO:
        raise ValueError(f"Tipo de proyecto no valido: {tipo_proyecto}. Usa: {', '.join(TIPOS_PROYECTO)}.")
    nombre_limpio = (nombre or "").strip()
    patron_limpio = (patron or "").strip()
    if not nombre_limpio or not patron_limpio:
        raise ValueError("Debes indicar nombre y patron arquitectonico.")

    with base_datos.obtener_conexion(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO referentes_arquitectura
            (nombre, tipo_proyecto, patron, estructura_json, capas_json, patrones_json,
             ventajas_json, desventajas_json, cuando_usar, etiquetas_json, es_base)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                nombre_limpio[:120],
                tipo,
                patron_limpio[:60],
                json.dumps(_normalizar_lista(estructura, 40), ensure_ascii=False),
                json.dumps(_normalizar_lista(capas, 15), ensure_ascii=False),
                json.dumps(_normalizar_lista(patrones, 15), ensure_ascii=False),
                json.dumps(_normalizar_lista(ventajas, 12), ensure_ascii=False),
                json.dumps(_normalizar_lista(desventajas, 12), ensure_ascii=False),
                (cuando_usar or "").strip()[:500],
                json.dumps(_normalizar_lista(etiquetas, 12), ensure_ascii=False),
            ),
        )
        fila = conn.execute("SELECT * FROM referentes_arquitectura WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _serializar(fila) if fila else {}


def eliminar_referencia_arquitectura(ref_id: int, db_path: Path | None = None) -> dict[str, Any]:
    """Elimina un referente de arquitectura por id."""
    with base_datos.obtener_conexion(db_path) as conn:
        fila = conn.execute("SELECT * FROM referentes_arquitectura WHERE id = ?", (ref_id,)).fetchone()
        if not fila:
            raise LookupError(f"Referente de arquitectura {ref_id} no encontrado.")
        serializada = _serializar(fila)
        conn.execute("DELETE FROM referentes_arquitectura WHERE id = ?", (ref_id,))
    return {
        "eliminada": True,
        "id": ref_id,
        "scorecard": serializada["scorecard"],
        "interconexiones": serializada["interconexiones"],
    }



def comparar_arquitecturas(
    tipo_proyecto: str,
    escenario: str = "equilibrado",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Compara las opciones de un tipo de proyecto y recomienda la mejor segun el escenario."""
    tipo = (tipo_proyecto or "").strip().lower()
    if tipo not in TIPOS_PROYECTO:
        raise ValueError(f"Tipo de proyecto no valido: {tipo_proyecto}. Usa: {', '.join(TIPOS_PROYECTO)}.")
    esc = (escenario or "equilibrado").strip().lower()
    if esc not in ESCENARIOS:
        raise ValueError(f"Escenario no valido: {escenario}. Usa: {', '.join(ESCENARIOS)}.")

    opciones = listar_referentes_arquitectura(tipo_proyecto=tipo, db_path=db_path)
    prioridad = _PREFERENCIA_ESCENARIO[esc]

    def _puntaje(op: dict[str, Any]) -> tuple[int, int]:
        patron = str(op.get("patron") or "").lower()
        idx = prioridad.index(patron) if patron in prioridad else len(prioridad)
        score = (len(prioridad) - idx) * 10 + (2 if op.get("es_base") else 0)
        return (-score, int(op.get("id") or 0))

    ordenadas = sorted(opciones, key=_puntaje)
    recomendada = ordenadas[0] if ordenadas else None
    motivo = (
        f"{recomendada['nombre']}: {_MOTIVOS_ESCENARIO[esc]}"
        if recomendada
        else "No hay opciones registradas para este tipo de proyecto."
    )
    return {
        "tipo_proyecto": tipo,
        "escenario": esc,
        "recomendada": recomendada,
        "motivo_recomendacion": motivo,
        "opciones": ordenadas,
    }


_CARPETAS_IGNORADAS_DIAG = {".git", ".venv", "venv", "node_modules", "__pycache__", "dist", "build", ".pytest_cache"}


def listar_estandares_documentacion() -> list[dict[str, Any]]:
    """Devuelve el catalogo de estandares de documentacion soportados."""
    salida: list[dict[str, Any]] = []
    for item in _ESTANDARES_DOCUMENTACION:
        copia = dict(item)
        copia["scorecard"] = {
            "puntaje_referencia": int(item["scorecard"]["puntaje_referencia"]),
            "criterios": list(item["scorecard"]["criterios"]),
            "impacto_si_falta": str(item["scorecard"]["impacto_si_falta"]),
        }
        copia["interconexiones"] = dict(item["interconexiones"])
        copia["seguridad"] = dict(
            item.get("seguridad")
            or {
                "nivel": "Estandar base",
                "pilares": ["documentacion"],
            }
        )
        salida.append(copia)
    return salida


def _existe_pieza_estructura(raiz: Path, pieza: str) -> bool:
    """Evalua si una pieza de estructura (con posibles placeholders <...>) existe en el proyecto."""
    limpia = pieza.strip().replace("\\", "/")
    if not limpia:
        return False
    partes = [p for p in limpia.split("/") if p]
    prefijo: list[str] = []
    tiene_placeholder = False
    for parte in partes:
        if "<" in parte and ">" in parte:
            tiene_placeholder = True
            break
        prefijo.append(parte)
    if not prefijo:
        return any(p.is_dir() and p.name not in _CARPETAS_IGNORADAS_DIAG for p in raiz.iterdir())
    objetivo = raiz.joinpath(*prefijo)
    if not objetivo.exists():
        return False
    if tiene_placeholder and objetivo.is_dir():
        return any(p.name not in _CARPETAS_IGNORADAS_DIAG for p in objetivo.iterdir())
    return True


def diagnosticar_estructura_proyecto(
    ruta_app: str | None = None,
    patron_objetivo: str = "monolito_modular",
) -> dict[str, Any]:
    """Diagnostica carpetas de 1er/2do nivel y documentacion frente a un patron objetivo."""
    ruta_limpia = (ruta_app or "").strip()
    raiz = Path(ruta_limpia).expanduser().resolve() if ruta_limpia else rutas.RAIZ.resolve()
    if not raiz.exists() or not raiz.is_dir():
        raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {raiz}")

    patron_limpio = (patron_objetivo or "monolito_modular").strip().lower()
    por_patron = {ref["patron"]: ref for ref in _CATALOGO_BASE}
    if patron_limpio not in por_patron:
        validos = ", ".join(sorted(por_patron))
        raise ValueError(f"Patron objetivo no valido: {patron_objetivo}. Usa: {validos}.")

    carpetas_detectadas: list[str] = []
    for nivel1 in sorted(raiz.iterdir(), key=lambda p: p.name.lower()):
        if not nivel1.is_dir() or nivel1.name in _CARPETAS_IGNORADAS_DIAG or nivel1.name.startswith("."):
            continue
        carpetas_detectadas.append(f"{nivel1.name}/")
        for nivel2 in sorted(nivel1.iterdir(), key=lambda p: p.name.lower()):
            if nivel2.is_dir() and nivel2.name not in _CARPETAS_IGNORADAS_DIAG and not nivel2.name.startswith("."):
                carpetas_detectadas.append(f"{nivel1.name}/{nivel2.name}/")

    estructura_esperada: list[str] = list(por_patron[patron_limpio]["estructura"])
    if patron_limpio == "monolito_modular" and not (raiz / "Api").is_dir():
        if (raiz / "skills").is_dir() and (raiz / "rules").is_dir() and not (raiz / "App").is_dir():
            patron_limpio = "catalogo_docs"
            estructura_esperada = ["skills/", "rules/"]
        elif (raiz / "App").is_dir() and not (raiz / "Backend").is_dir():
            patron_limpio = "app_ligera"
            estructura_esperada = ["App/"]
    piezas_existentes: list[str] = []
    carpetas_faltantes: list[str] = []
    for pieza in estructura_esperada:
        if _existe_pieza_estructura(raiz, pieza):
            piezas_existentes.append(pieza)
        else:
            carpetas_faltantes.append(pieza)

    docs_chequeo: list[tuple[str, bool, int]] = [
        ("README.md", (raiz / "README.md").is_file(), 20),
        ("AGENTS.md", (raiz / "AGENTS.md").is_file(), 25),
        ("docs/ o Documentacion/", (raiz / "docs").is_dir() or (raiz / "Documentacion").is_dir(), 25),
        ("docs/adr/ o Documentacion/adr/", (raiz / "docs" / "adr").is_dir() or (raiz / "Documentacion" / "adr").is_dir(), 15),
        ("llms.txt", (raiz / "llms.txt").is_file(), 10),
        ("skills/", (raiz / "skills").is_dir(), 5),
    ]
    documentacion_presente = [nombre for nombre, ok, _ in docs_chequeo if ok]
    documentacion_faltante = [nombre for nombre, ok, _ in docs_chequeo if not ok]

    movimientos_sugeridos: list[str] = []
    for faltante in carpetas_faltantes[:5]:
        movimientos_sugeridos.append(f"Crear estructura '{faltante}' alineada con {patron_limpio}.")
    for doc_faltante in documentacion_faltante[:4]:
        movimientos_sugeridos.append(f"Agregar '{doc_faltante}' para elevar trazabilidad y contexto IA.")

    docs_sueltos_raiz = [
        p.name
        for p in raiz.iterdir()
        if p.is_file()
        and p.suffix.lower() == ".md"
        and p.name.lower() not in {"readme.md", "agents.md", "changelog.md", "license.md"}
    ]
    if docs_sueltos_raiz:
        movimientos_sugeridos.append(
            f"Mover archivos Markdown sueltos de la raiz ({', '.join(sorted(docs_sueltos_raiz)[:4])}) a Documentacion/ o docs/."
        )

    medicion = medidor_estructura.medir_estructura(raiz)
    movimientos_sugeridos.extend(medicion["sugerencias"])

    puntaje_organizacion = round((len(piezas_existentes) / max(1, len(estructura_esperada))) * 100)
    if docs_sueltos_raiz:
        puntaje_organizacion = max(0, puntaje_organizacion - min(15, len(docs_sueltos_raiz) * 5))
    puntaje_organizacion = max(0, puntaje_organizacion - medicion["penalizacion"])
    puntaje_documentacion = sum(peso for _, ok, peso in docs_chequeo if ok)
    puntaje_combinado = round(0.5 * puntaje_organizacion + 0.5 * puntaje_documentacion)

    return {
        "ruta_app": str(raiz),
        "patron_objetivo": patron_limpio,
        "carpetas_detectadas": carpetas_detectadas,
        "piezas_existentes": piezas_existentes,
        "carpetas_faltantes": carpetas_faltantes,
        "documentacion_presente": documentacion_presente,
        "documentacion_faltante": documentacion_faltante,
        "movimientos_sugeridos": movimientos_sugeridos,
        "medicion": medicion["medicion"],
        "carpetas_medidas": medicion["carpetas_medidas"],
        "raiz": medicion["raiz"],
        "carpetas_duplicadas": medicion["carpetas_duplicadas"],
        "carpetas_huerfanas": medicion["carpetas_huerfanas"],
        "carpetas_vacias": medicion["carpetas_vacias"],
        "archivos_pesados": medicion["archivos_pesados"],
        "penalizacion_medicion": medicion["penalizacion"],
        "puntaje_organizacion": puntaje_organizacion,
        "puntaje_documentacion": puntaje_documentacion,
        "puntaje_documentacion_y_estructura": puntaje_combinado,
    }
