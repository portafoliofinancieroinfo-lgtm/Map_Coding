"""Catalogo vivo de objetos y pantallas sincronizado con su archivo origen."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

from Backend import base_datos, rutas

_EXTENSIONES_UI = {".tsx", ".jsx", ".vue", ".svelte"}
_CARPETAS_IGNORADAS = {
    "node_modules",
    ".git",
    "dist",
    "build",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".next",
}
_CARPETAS_PANTALLA = {"modulos", "pages", "views", "pantallas", "routes"}
_TIPOS_VALIDOS = {"objeto", "pantalla"}


def _ahora_iso() -> str:
    """Devuelve la marca temporal UTC actual en formato ISO-8601."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _resolver_ruta_app(ruta_app: str | None) -> tuple[Path, str]:
    """Resuelve y valida la carpeta raiz del proyecto."""
    cruda = str(ruta_app or "").strip()
    raiz = Path(cruda) if cruda else rutas.RAIZ
    raiz_resuelta = raiz.resolve()
    if not raiz_resuelta.exists() or not raiz_resuelta.is_dir():
        raise FileNotFoundError(f"Ruta de proyecto no encontrada: {raiz_resuelta}")
    return raiz_resuelta, str(raiz_resuelta)


def _hash_archivo(ruta: Path) -> str:
    """Calcula un SHA-256 corto del contenido de un archivo."""
    contenido = ruta.read_bytes()
    return hashlib.sha256(contenido).hexdigest()[:16]


def _generar_id_pieza(ruta_app_str: str, archivo_origen: str) -> str:
    """Genera un identificador estable por proyecto y ruta relativa."""
    clave = f"{ruta_app_str}::{archivo_origen}".encode("utf-8")
    return hashlib.sha256(clave).hexdigest()[:16]


def _clasificar_componente(rel_parts: tuple[str, ...]) -> tuple[str, str]:
    """Clasifica heuristicamente un componente en pantalla u objeto y detecta su grupo."""
    carpetas_padre = [parte.lower() for parte in rel_parts[:-1]]
    tipo = "pantalla" if any(c in _CARPETAS_PANTALLA for c in carpetas_padre) else "objeto"
    grupo = rel_parts[-2] if len(rel_parts) >= 2 else "raiz"
    return tipo, grupo


def _escanear_componentes_ui(raiz: Path) -> list[dict[str, str]]:
    """Escanea componentes UI del proyecto ignorando carpetas de dependencias y build."""
    componentes: list[dict[str, str]] = []
    pendientes = [raiz]
    while pendientes:
        actual = pendientes.pop()
        try:
            entradas = sorted(actual.iterdir())
        except OSError:
            continue
        for entrada in entradas:
            if entrada.name in _CARPETAS_IGNORADAS:
                continue
            if entrada.is_dir():
                pendientes.append(entrada)
            elif entrada.suffix.lower() in _EXTENSIONES_UI:
                rel = entrada.relative_to(raiz)
                rel_posix = rel.as_posix()
                tipo, grupo = _clasificar_componente(rel.parts)
                componentes.append(
                    {
                        "archivo_origen": rel_posix,
                        "nombre": entrada.stem,
                        "tipo": tipo,
                        "grupo": grupo,
                        "hash_origen": _hash_archivo(entrada),
                    }
                )
    componentes.sort(key=lambda item: item["archivo_origen"])
    return componentes


def _cargar_lista_json(crudo: str | None) -> list[Any]:
    """Deserializa una lista JSON de forma segura."""
    try:
        valor = json.loads(crudo or "[]")
    except json.JSONDecodeError:
        return []
    return valor if isinstance(valor, list) else []


def _serializar_pieza(fila: Any) -> dict[str, Any]:
    """Convierte una fila SQLite de catalogo_piezas_proyecto en diccionario API."""
    item = dict(fila)
    item["variantes"] = _cargar_lista_json(item.get("variantes_json"))
    item["dialogos"] = _cargar_lista_json(item.get("dialogos_json"))
    return item


def _tiene_contenido_catalogado(html_snapshot: str, variantes_json: str) -> bool:
    """Indica si la pieza ya tiene HTML snapshot o variantes guardadas."""
    return bool(str(html_snapshot or "").strip()) or len(_cargar_lista_json(variantes_json)) > 0


def _resumen_piezas(piezas: list[dict[str, Any]]) -> dict[str, int]:
    """Calcula contadores de resumen del catalogo."""
    return {
        "total": len(piezas),
        "objetos": sum(1 for p in piezas if p["tipo"] == "objeto"),
        "pantallas": sum(1 for p in piezas if p["tipo"] == "pantalla"),
        "sincronizados": sum(1 for p in piezas if p["estado"] == "sincronizado"),
        "modificados": sum(1 for p in piezas if p["estado"] == "modificado_en_codigo"),
        "origen_inexistente": sum(1 for p in piezas if p["estado"] == "origen_inexistente"),
        "pendientes": sum(1 for p in piezas if p["estado"] == "pendiente"),
    }


def _obtener_piezas_bd(conn: Any, ruta_app_str: str) -> list[dict[str, Any]]:
    """Lee todas las piezas de un proyecto ordenadas por tipo, grupo y nombre."""
    filas = conn.execute(
        """
        SELECT id, ruta_app, tipo, nombre, grupo, archivo_origen, hash_origen,
               html_snapshot, variantes_json, dialogos_json, estado, actualizado_en
        FROM catalogo_piezas_proyecto
        WHERE ruta_app = ?
        ORDER BY tipo ASC, grupo ASC, nombre ASC, archivo_origen ASC
        """,
        (ruta_app_str,),
    ).fetchall()
    return [_serializar_pieza(fila) for fila in filas]


def sincronizar_catalogo_proyecto(
    ruta_app: str | None = None,
    recalcular_hash: bool = False,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Escanea componentes UI del proyecto y sincroniza el catalogo vivo en SQLite."""
    raiz, ruta_app_str = _resolver_ruta_app(ruta_app)
    componentes = _escanear_componentes_ui(raiz)
    ahora = _ahora_iso()

    with base_datos.obtener_conexion(db_path) as conn:
        existentes = {
            fila["archivo_origen"]: dict(fila)
            for fila in conn.execute(
                """
                SELECT id, ruta_app, tipo, nombre, grupo, archivo_origen, hash_origen,
                       html_snapshot, variantes_json, dialogos_json, estado, actualizado_en
                FROM catalogo_piezas_proyecto
                WHERE ruta_app = ?
                """,
                (ruta_app_str,),
            ).fetchall()
        }

        vistos: set[str] = set()
        for comp in componentes:
            archivo = comp["archivo_origen"]
            vistos.add(archivo)
            previa = existentes.get(archivo)

            if previa is None:
                pieza_id = _generar_id_pieza(ruta_app_str, archivo)
                conn.execute(
                    """
                    INSERT INTO catalogo_piezas_proyecto (
                        id, ruta_app, tipo, nombre, grupo, archivo_origen, hash_origen,
                        html_snapshot, variantes_json, dialogos_json, estado, actualizado_en
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, '', '[]', '[]', 'pendiente', ?)
                    """,
                    (
                        pieza_id,
                        ruta_app_str,
                        comp["tipo"],
                        comp["nombre"],
                        comp["grupo"],
                        archivo,
                        comp["hash_origen"],
                        ahora,
                    ),
                )
                continue

            tiene_contenido = _tiene_contenido_catalogado(
                previa["html_snapshot"],
                previa["variantes_json"],
            )
            estado_base = "sincronizado" if tiene_contenido else "pendiente"
            cambio_hash = comp["hash_origen"] != previa["hash_origen"]

            if cambio_hash and not recalcular_hash:
                nuevo_estado = "modificado_en_codigo"
                nuevo_hash = previa["hash_origen"]
            elif cambio_hash and recalcular_hash:
                nuevo_estado = estado_base
                nuevo_hash = comp["hash_origen"]
            else:
                nuevo_estado = (
                    estado_base
                    if previa["estado"] == "origen_inexistente"
                    else previa["estado"]
                )
                nuevo_hash = previa["hash_origen"]

            conn.execute(
                """
                UPDATE catalogo_piezas_proyecto
                SET tipo = ?, nombre = ?, grupo = ?, hash_origen = ?, estado = ?, actualizado_en = ?
                WHERE id = ?
                """,
                (
                    comp["tipo"],
                    comp["nombre"],
                    comp["grupo"],
                    nuevo_hash,
                    nuevo_estado,
                    ahora,
                    previa["id"],
                ),
            )

        for archivo, previa in existentes.items():
            if archivo not in vistos:
                conn.execute(
                    """
                    UPDATE catalogo_piezas_proyecto
                    SET estado = 'origen_inexistente', actualizado_en = ?
                    WHERE id = ?
                    """,
                    (ahora, previa["id"]),
                )

        piezas = _obtener_piezas_bd(conn, ruta_app_str)

    return {
        "ok": True,
        "ruta_app": ruta_app_str,
        "resumen": _resumen_piezas(piezas),
        "piezas": piezas,
    }


def validar_catalogo_proyecto(
    ruta_app: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Verifica cada pieza guardada contra su archivo_origen en disco (estilo validar + cambios)."""
    raiz, ruta_app_str = _resolver_ruta_app(ruta_app)
    ahora = _ahora_iso()
    errores: list[dict[str, Any]] = []
    avisos: list[dict[str, Any]] = []
    cambios: list[dict[str, Any]] = []

    with base_datos.obtener_conexion(db_path) as conn:
        filas = conn.execute(
            """
            SELECT id, ruta_app, tipo, nombre, grupo, archivo_origen, hash_origen,
                   html_snapshot, variantes_json, dialogos_json, estado, actualizado_en
            FROM catalogo_piezas_proyecto
            WHERE ruta_app = ?
            ORDER BY tipo ASC, grupo ASC, nombre ASC, archivo_origen ASC
            """,
            (ruta_app_str,),
        ).fetchall()

        for fila in filas:
            item = dict(fila)
            ruta_archivo = (raiz / item["archivo_origen"]).resolve()
            if not ruta_archivo.exists() or not ruta_archivo.is_file():
                conn.execute(
                    """
                    UPDATE catalogo_piezas_proyecto
                    SET estado = 'origen_inexistente', actualizado_en = ?
                    WHERE id = ?
                    """,
                    (ahora, item["id"]),
                )
                detalle = {
                    "id": item["id"],
                    "nombre": item["nombre"],
                    "tipo": item["tipo"],
                    "archivo_origen": item["archivo_origen"],
                    "estado": "origen_inexistente",
                    "mensaje": f"Archivo origen inexistente: {item['archivo_origen']}",
                }
                errores.append(detalle)
                cambios.append(detalle)
                continue

            hash_actual = _hash_archivo(ruta_archivo)
            if hash_actual != item["hash_origen"]:
                conn.execute(
                    """
                    UPDATE catalogo_piezas_proyecto
                    SET estado = 'modificado_en_codigo', actualizado_en = ?
                    WHERE id = ?
                    """,
                    (ahora, item["id"]),
                )
                detalle = {
                    "id": item["id"],
                    "nombre": item["nombre"],
                    "tipo": item["tipo"],
                    "archivo_origen": item["archivo_origen"],
                    "estado": "modificado_en_codigo",
                    "hash_guardado": item["hash_origen"],
                    "hash_actual": hash_actual,
                    "mensaje": f"Componente modificado en codigo: {item['archivo_origen']}",
                }
                avisos.append(detalle)
                cambios.append(detalle)
                continue

            tiene_contenido = _tiene_contenido_catalogado(
                item["html_snapshot"],
                item["variantes_json"],
            )
            estado_limpio = "sincronizado" if tiene_contenido else "pendiente"
            if item["estado"] != estado_limpio:
                conn.execute(
                    """
                    UPDATE catalogo_piezas_proyecto
                    SET estado = ?, actualizado_en = ?
                    WHERE id = ?
                    """,
                    (estado_limpio, ahora, item["id"]),
                )

        piezas = _obtener_piezas_bd(conn, ruta_app_str)

    return {
        "ok": len(errores) == 0,
        "ruta_app": ruta_app_str,
        "resumen": _resumen_piezas(piezas),
        "errores": errores,
        "avisos": avisos,
        "cambios": cambios,
        "piezas": piezas,
    }


def listar_catalogo_proyecto(
    ruta_app: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Lista las piezas del catalogo vivo guardadas en SQLite para una ruta_app."""
    _, ruta_app_str = _resolver_ruta_app(ruta_app)
    with base_datos.obtener_conexion(db_path) as conn:
        piezas = _obtener_piezas_bd(conn, ruta_app_str)
    return {
        "ok": True,
        "ruta_app": ruta_app_str,
        "resumen": _resumen_piezas(piezas),
        "piezas": piezas,
    }


def guardar_pieza_catalogo(
    entrada: dict[str, Any],
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Guarda o actualiza snapshot HTML, variantes y dialogos de una pieza y la sincroniza."""
    pieza_id = str(entrada.get("id") or "").strip()
    ruta_app_cruda = entrada.get("ruta_app")
    archivo_origen = str(entrada.get("archivo_origen") or "").strip()
    ahora = _ahora_iso()

    with base_datos.obtener_conexion(db_path) as conn:
        fila_existente = None
        if pieza_id:
            fila_existente = conn.execute(
                "SELECT * FROM catalogo_piezas_proyecto WHERE id = ?",
                (pieza_id,),
            ).fetchone()
        if fila_existente is None and archivo_origen:
            _, ruta_app_str = _resolver_ruta_app(ruta_app_cruda)
            fila_existente = conn.execute(
                """
                SELECT * FROM catalogo_piezas_proyecto
                WHERE ruta_app = ? AND archivo_origen = ?
                """,
                (ruta_app_str, archivo_origen),
            ).fetchone()

        if fila_existente is None:
            if not archivo_origen:
                raise LookupError("Pieza no encontrada y falta archivo_origen para crearla")
            raiz, ruta_app_str = _resolver_ruta_app(ruta_app_cruda)
            pieza_id = pieza_id or _generar_id_pieza(ruta_app_str, archivo_origen)
            ruta_archivo = (raiz / archivo_origen).resolve()
            if not ruta_archivo.exists() or not ruta_archivo.is_file():
                raise FileNotFoundError(f"Archivo origen no encontrado: {archivo_origen}")
            rel = Path(archivo_origen)
            tipo_defecto, grupo_defecto = _clasificar_componente(rel.parts)
            nombre = str(entrada.get("nombre") or rel.stem).strip()
            tipo = str(entrada.get("tipo") or tipo_defecto).strip().lower()
            if tipo not in _TIPOS_VALIDOS:
                raise ValueError("tipo debe ser 'objeto' o 'pantalla'")
            grupo = str(entrada.get("grupo") or grupo_defecto).strip()
            html_snapshot = str(entrada.get("html_snapshot") or "")
            variantes = entrada.get("variantes")
            dialogos = entrada.get("dialogos")
            variantes_json = (
                json.dumps(variantes, ensure_ascii=False)
                if isinstance(variantes, list)
                else str(entrada.get("variantes_json") or "[]")
            )
            dialogos_json = (
                json.dumps(dialogos, ensure_ascii=False)
                if isinstance(dialogos, list)
                else str(entrada.get("dialogos_json") or "[]")
            )
            hash_actual = _hash_archivo(ruta_archivo)
            conn.execute(
                """
                INSERT INTO catalogo_piezas_proyecto (
                    id, ruta_app, tipo, nombre, grupo, archivo_origen, hash_origen,
                    html_snapshot, variantes_json, dialogos_json, estado, actualizado_en
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'sincronizado', ?)
                """,
                (
                    pieza_id,
                    ruta_app_str,
                    tipo,
                    nombre,
                    grupo,
                    archivo_origen,
                    hash_actual,
                    html_snapshot,
                    variantes_json,
                    dialogos_json,
                    ahora,
                ),
            )
        else:
            previa = dict(fila_existente)
            pieza_id = previa["id"]
            raiz, _ = _resolver_ruta_app(previa["ruta_app"])
            archivo_final = archivo_origen or previa["archivo_origen"]
            ruta_archivo = (raiz / archivo_final).resolve()
            if ruta_archivo.exists() and ruta_archivo.is_file():
                hash_actual = _hash_archivo(ruta_archivo)
                nuevo_estado = "sincronizado"
            else:
                hash_actual = previa["hash_origen"]
                nuevo_estado = "origen_inexistente"

            tipo = str(entrada.get("tipo") or previa["tipo"]).strip().lower()
            if tipo not in _TIPOS_VALIDOS:
                raise ValueError("tipo debe ser 'objeto' o 'pantalla'")
            nombre = str(entrada.get("nombre") or previa["nombre"]).strip()
            grupo = str(
                entrada["grupo"] if "grupo" in entrada else previa["grupo"]
            ).strip()
            html_snapshot = str(
                entrada["html_snapshot"]
                if "html_snapshot" in entrada
                else previa["html_snapshot"]
            )
            if "variantes" in entrada and isinstance(entrada["variantes"], list):
                variantes_json = json.dumps(entrada["variantes"], ensure_ascii=False)
            elif "variantes_json" in entrada:
                variantes_json = str(entrada["variantes_json"] or "[]")
            else:
                variantes_json = previa["variantes_json"]

            if "dialogos" in entrada and isinstance(entrada["dialogos"], list):
                dialogos_json = json.dumps(entrada["dialogos"], ensure_ascii=False)
            elif "dialogos_json" in entrada:
                dialogos_json = str(entrada["dialogos_json"] or "[]")
            else:
                dialogos_json = previa["dialogos_json"]

            conn.execute(
                """
                UPDATE catalogo_piezas_proyecto
                SET tipo = ?, nombre = ?, grupo = ?, archivo_origen = ?, hash_origen = ?,
                    html_snapshot = ?, variantes_json = ?, dialogos_json = ?,
                    estado = ?, actualizado_en = ?
                WHERE id = ?
                """,
                (
                    tipo,
                    nombre,
                    grupo,
                    archivo_final,
                    hash_actual,
                    html_snapshot,
                    variantes_json,
                    dialogos_json,
                    nuevo_estado,
                    ahora,
                    pieza_id,
                ),
            )

        fila_actualizada = conn.execute(
            """
            SELECT id, ruta_app, tipo, nombre, grupo, archivo_origen, hash_origen,
                   html_snapshot, variantes_json, dialogos_json, estado, actualizado_en
            FROM catalogo_piezas_proyecto
            WHERE id = ?
            """,
            (pieza_id,),
        ).fetchone()

    return {
        "ok": True,
        "pieza": _serializar_pieza(fila_actualizada),
    }
