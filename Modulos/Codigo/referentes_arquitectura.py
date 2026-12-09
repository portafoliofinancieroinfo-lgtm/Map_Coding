"""Referentes de arquitectura y organizacion de proyectos (sin codigo fuente completo)."""

import json
from pathlib import Path
from typing import Any

from Backend import base_datos

TIPOS_PROYECTO: tuple[str, ...] = (
    "api_backend",
    "frontend_spa",
    "fullstack_local",
    "automatizacion_cli",
)

ESCENARIOS: tuple[str, ...] = (
    "mvp_rapido",
    "equilibrado",
    "alta_complejidad",
    "equipo_grande",
)

_CATALOGO_BASE: tuple[dict[str, Any], ...] = (
    {
        "nombre": "Monolito Modular (Api -> Modulos -> Backend)",
        "tipo_proyecto": "api_backend",
        "patron": "monolito_modular",
        "estructura": ["Api/servidor.py", "Modulos/<Dominio>/", "Backend/base_datos.py", "Tests/"],
        "capas": ["Transporte HTTP", "Dominio por modulo", "Infraestructura compartida"],
        "patrones": ["Fronteras unidireccionales", "Inyeccion ligera", "SQLite/SQL directo"],
        "ventajas": ["Cero acoplamiento entre modulos", "Despliegue en un solo proceso", "Facil de escalar a microservicios luego"],
        "desventajas": ["Requiere disciplina o test de fronteras para no cruzar imports"],
        "cuando_usar": "Ideal cuando buscas orden a mediano plazo sin pagar la sobrecarga de multiples repos o servicios.",
        "etiquetas": ["python", "fastapi", "modular", "recomendado"],
    },
    {
        "nombre": "Arquitectura Hexagonal (Puertos y Adaptadores)",
        "tipo_proyecto": "api_backend",
        "patron": "hexagonal",
        "estructura": ["domain/entities/", "domain/ports/", "application/use_cases/", "adapters/http/", "adapters/db/"],
        "capas": ["Dominio puro", "Casos de uso", "Puertos", "Adaptadores externos"],
        "patrones": ["Dependency Inversion", "Ports & Adapters", "Repository"],
        "ventajas": ["Dominio 100% aislado de frameworks y BD", "Muy testeable en aislamiento"],
        "desventajas": ["Mas boilerplate e interfaces en proyectos pequeños"],
        "cuando_usar": "Recomendado cuando hay reglas de negocio complejas o multiples integraciones externas cambiantes.",
        "etiquetas": ["ddd", "hexagonal", "enterprise"],
    },
    {
        "nombre": "Capas Clasicas (Router / Service / Repository)",
        "tipo_proyecto": "api_backend",
        "patron": "capas_clasicas",
        "estructura": ["routes/", "services/", "repositories/", "models/"],
        "capas": ["Rutas", "Servicios", "Repositorios", "Modelos"],
        "patrones": ["MVC / N-Tier", "Repository"],
        "ventajas": ["Curva de aprendizaje minima", "Rapido para CRUDs iniciales"],
        "desventajas": ["Tiende a acoplar dominios entre si al crecer"],
        "cuando_usar": "Util para MVPs o APIs pequenas con pocas entidades y equipo reducido.",
        "etiquetas": ["crud", "mvp", "rapido"],
    },
    {
        "nombre": "Modular por Dominio (Base + Modulos)",
        "tipo_proyecto": "frontend_spa",
        "patron": "modular_dominio",
        "estructura": ["Src/App.tsx", "Src/Base/api.ts", "Src/Base/componentes.tsx", "Src/Modulos/<Modulo>/"],
        "capas": ["Shell de aplicacion", "Base compartida", "Modulos funcionales"],
        "patrones": ["Feature-sliced / Modular", "UI desacoplada de red"],
        "ventajas": ["Cada pantalla y su CSS viven juntos", "Escala sin carpetas gigantes"],
        "desventajas": ["Exige evitar imports circulares entre modulos hermanos"],
        "cuando_usar": "Mejor opcion general para apps React/Vue/Svelte con 4+ vistas independientes.",
        "etiquetas": ["react", "vite", "feature-based"],
    },
    {
        "nombre": "Por Tipo Tecnico (components / hooks / pages)",
        "tipo_proyecto": "frontend_spa",
        "patron": "tipo_tecnico",
        "estructura": ["src/pages/", "src/components/", "src/hooks/", "src/services/"],
        "capas": ["Paginas", "Componentes", "Hooks", "Servicios"],
        "patrones": ["Atomic / Technical grouping"],
        "ventajas": ["Muy familiar y directo para apps de 1 a 3 vistas"],
        "desventajas": ["Al crecer, un cambio obliga a saltar entre 4 carpetas distintas"],
        "cuando_usar": "Recomendado solo para landings o prototipos pequenos de vida corta.",
        "etiquetas": ["mvp", "landing", "simple"],
    },
    {
        "nombre": "Monolito Modular + UI Desacoplada",
        "tipo_proyecto": "fullstack_local",
        "patron": "monolito_ui_desacoplada",
        "estructura": ["Api/", "Modulos/", "Backend/", "Ui/Src/", "Datos/", "Tests/"],
        "capas": ["Backend Python/Go", "API REST/SSE", "SPA Vite"],
        "patrones": ["Logica en backend", "UI tonta", "Contratos JSON tipados"],
        "ventajas": ["Un solo servidor local puede servir API + build estatico", "Desarrollo rapido y autocontenido"],
        "desventajas": ["Requiere mantener sincronizados tipos TS y esquemas Pydantic"],
        "cuando_usar": "Optimo para estudios locales, herramientas internas y apps de escritorio web.",
        "etiquetas": ["fastapi", "react", "sqlite", "local"],
    },
    {
        "nombre": "Monorepo con Paquetes Compartidos",
        "tipo_proyecto": "fullstack_local",
        "patron": "monorepo",
        "estructura": ["apps/web/", "apps/api/", "packages/types/", "packages/ui/"],
        "capas": ["Aplicaciones", "Paquetes compartidos"],
        "patrones": ["Workspaces", "Contratos compartidos"],
        "ventajas": ["Reutilizacion estricta entre varios frontends o equipos"],
        "desventajas": ["Mayor complejidad de tooling y CI"],
        "cuando_usar": "Conviene cuando multiples equipos o varias apps comparten UI y contratos.",
        "etiquetas": ["monorepo", "equipos", "escala"],
    },
    {
        "nombre": "Pipeline por Etapas (CLI + Etapas + Adaptadores)",
        "tipo_proyecto": "automatizacion_cli",
        "patron": "pipeline_etapas",
        "estructura": ["cli.py", "etapas/ingesta.py", "etapas/proceso.py", "etapas/salida.py", "tests/"],
        "capas": ["Interfaz CLI", "Etapas puras", "Adaptadores E/S"],
        "patrones": ["Pipes and Filters", "Idempotencia"],
        "ventajas": ["Cada etapa se prueba por separado sin red ni disco real"],
        "desventajas": ["Un poco mas de estructura inicial que un script unico"],
        "cuando_usar": "Recomendado cuando la automatizacion supera 150 lineas o procesa lotes criticos.",
        "etiquetas": ["cli", "etl", "pipeline"],
    },
    {
        "nombre": "Script Unico Estructurado",
        "tipo_proyecto": "automatizacion_cli",
        "patron": "script_unico",
        "estructura": ["run.py", "config.example.json"],
        "capas": ["Entrada CLI", "Funciones auxiliares"],
        "patrones": ["Single-file script"],
        "ventajas": ["Cero friccion de arranque", "Facil de compartir"],
        "desventajas": ["Dificil de mantener y testear si crece"],
        "cuando_usar": "Solo para tareas puntuales o prototipos de menos de 100 lineas.",
        "etiquetas": ["script", "rapido"],
    },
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
    return item


def asegurar_catalogo_base(db_path: Path | None = None) -> None:
    """Siembra el catalogo base de referentes de arquitectura si la tabla esta vacia."""
    with base_datos.obtener_conexion(db_path) as conn:
        total = conn.execute("SELECT COUNT(*) FROM referentes_arquitectura").fetchone()[0]
        if total > 0:
            return
        for ref in _CATALOGO_BASE:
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
                "SELECT * FROM referentes_arquitectura WHERE tipo_proyecto = ? ORDER BY es_base DESC, id DESC",
                (tipo,),
            ).fetchall()
        else:
            filas = conn.execute(
                "SELECT * FROM referentes_arquitectura ORDER BY es_base DESC, id DESC"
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
        cur = conn.execute("DELETE FROM referentes_arquitectura WHERE id = ?", (ref_id,))
    if cur.rowcount == 0:
        raise LookupError(f"Referente de arquitectura {ref_id} no encontrado.")
    return {"eliminada": True, "id": ref_id}


_PREFERENCIA_ESCENARIO: dict[str, tuple[str, ...]] = {
    "mvp_rapido": ("capas_clasicas", "tipo_tecnico", "script_unico", "monolito_ui_desacoplada", "monolito_modular"),
    "equilibrado": ("monolito_modular", "modular_dominio", "monolito_ui_desacoplada", "pipeline_etapas"),
    "alta_complejidad": ("hexagonal", "modular_dominio", "monolito_ui_desacoplada", "pipeline_etapas"),
    "equipo_grande": ("monorepo", "hexagonal", "modular_dominio", "monolito_modular"),
}

_MOTIVOS_ESCENARIO: dict[str, str] = {
    "mvp_rapido": "Minimiza carpetas y ceremonia inicial para validar rapido sin sobre-ingenieria.",
    "equilibrado": "Mantiene fronteras claras entre modulos sin el coste operativo de servicios distribuidos.",
    "alta_complejidad": "Aisla reglas de negocio e integraciones externas para facilitar pruebas y cambios seguros.",
    "equipo_grande": "Separa responsabilidades por dominio/paquete para que varios desarrolladores trabajen en paralelo sin colisiones.",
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
