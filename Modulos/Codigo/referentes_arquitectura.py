"""Referentes de arquitectura y organizacion de proyectos (sin codigo fuente completo)."""

import json
from pathlib import Path
from typing import Any

from Backend import base_datos, rutas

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
        "nombre": "Screaming Architecture (Dominios de Negocio)",
        "tipo_proyecto": "api_backend",
        "patron": "screaming",
        "estructura": ["<Dominio>/", "Facturacion/", "Inventario/", "Usuarios/", "SharedKernel/", "Tests/"],
        "capas": ["Capacidades de negocio", "Nucleo compartido"],
        "patrones": ["Ubiquitous Language", "Modularidad por dominio"],
        "ventajas": ["El arbol de carpetas comunica que hace el sistema", "Aisla cambios por capacidad de negocio"],
        "desventajas": ["Exige definir bien limites entre dominios para no duplicar utilidades"],
        "cuando_usar": "Recomendado cuando el dominio de negocio es el centro y se busca claridad inmediata al abrir el repo.",
        "etiquetas": ["ddd", "screaming", "dominio"],
    },
    {
        "nombre": "Vertical Slice Architecture (VSA)",
        "tipo_proyecto": "api_backend",
        "patron": "vertical_slice",
        "estructura": ["Features/<CasoDeUso>/Endpoint.py", "Features/<CasoDeUso>/Handler.py", "Features/<CasoDeUso>/Validador.py", "Shared/", "Tests/"],
        "capas": ["Slices verticales por caso de uso", "Infraestructura compartida"],
        "patrones": ["CQRS ligero", "Mediator / Handler por caso de uso"],
        "ventajas": ["Cada feature cambia sin tocar otras capas globales", "Minimiza regresiones cruzadas"],
        "desventajas": ["Puede repetir consultas simples entre slices si no se extrae lo comun con criterio"],
        "cuando_usar": "Ideal para APIs con muchos casos de uso independientes y entregas frecuentes por feature.",
        "etiquetas": ["vsa", "vertical-slice", "cqrs"],
    },
    {
        "nombre": "Feature-Sliced Design (FSD)",
        "tipo_proyecto": "frontend_spa",
        "patron": "fsd",
        "estructura": ["src/app/", "src/pages/", "src/widgets/", "src/features/", "src/entities/", "src/shared/"],
        "capas": ["App", "Pages", "Widgets", "Features", "Entities", "Shared"],
        "patrones": ["Jerarquia estricta de capas", "Public API por slice"],
        "ventajas": ["Escala frontends grandes con reglas de importacion claras", "Evita dependencias circulares en UI"],
        "desventajas": ["Curva inicial mas alta que una estructura plana"],
        "cuando_usar": "Optimo para SPAs medianas/grandes con multiples equipos o dominios ricos en interfaz.",
        "etiquetas": ["react", "fsd", "frontend", "escalable"],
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


_ESTANDARES_DOCUMENTACION: tuple[dict[str, str], ...] = (
    {
        "id": "agents_md",
        "nombre": "AGENTS.md",
        "ruta_esperada": "AGENTS.md",
        "proposito": "Contrato conciso para agentes de codigo con comandos reales de test/lint/build y reglas de fronteras.",
        "plantilla_base": (
            "# AGENTS.md\n\n"
            "## Comandos de verificacion\n"
            "- Tests: `pytest -q`\n"
            "- Lint: `ruff check .`\n"
            "- Build UI: `npm run build`\n\n"
            "## Reglas de fronteras\n"
            "- Flujo unidireccional: `Api -> Modulos -> Backend`.\n"
        ),
    },
    {
        "id": "diataxis",
        "nombre": "Diataxis",
        "ruta_esperada": "docs/tutorials|how-to|reference|explanation",
        "proposito": "Separa la documentacion en 4 cuadrantes: tutoriales, guias practicas, referencia tecnica y explicacion.",
        "plantilla_base": (
            "# Documentacion (Diataxis)\n\n"
            "- `docs/tutorials/` — Aprendizaje guiado paso a paso.\n"
            "- `docs/how-to/` — Recetas orientadas a resolver una tarea.\n"
            "- `docs/reference/` — Especificaciones, endpoints y CLI.\n"
            "- `docs/explanation/` — Decisiones y contexto arquitectonico.\n"
        ),
    },
    {
        "id": "adr",
        "nombre": "ADR (Architecture Decision Records)",
        "ruta_esperada": "docs/adr/",
        "proposito": "Registra decisiones tecnicas relevantes, su contexto, alternativas descartadas y consecuencias.",
        "plantilla_base": (
            "# ADR-0001: Titulo de la decision\n\n"
            "- **Estado:** Aceptado\n"
            "- **Contexto:** Que problema o restriccion origina la decision.\n"
            "- **Decision:** Que arquitectura o patron se adopta.\n"
            "- **Consecuencias:** Beneficios, trade-offs y reglas derivadas.\n"
        ),
    },
    {
        "id": "arc42",
        "nombre": "arc42",
        "ruta_esperada": "docs/arc42.md",
        "proposito": "Plantilla estandar de 12 secciones para documentar arquitectura de software de principio a fin.",
        "plantilla_base": (
            "# Arquitectura (arc42)\n\n"
            "1. Introduccion y metas\n"
            "2. Restricciones\n"
            "3. Alcance y contexto\n"
            "4. Estrategia de solucion\n"
            "5. Vista de bloques\n"
            "6. Vista en ejecucion\n"
            "7. Vista de despliegue\n"
            "8. Conceptos transversales\n"
            "9. Decisiones arquitectonicas\n"
            "10. Requisitos de calidad\n"
            "11. Riesgos y deuda tecnica\n"
            "12. Glosario\n"
        ),
    },
    {
        "id": "skill_md",
        "nombre": "SKILL.md",
        "ruta_esperada": "skills/<nombre>/SKILL.md",
        "proposito": "Empaqueta instrucciones reutilizables, flujos y restricciones para agentes compatibles con Agent Skills.",
        "plantilla_base": (
            "---\n"
            "name: nombre-skill\n"
            "description: Describe cuando activar esta skill y que resuelve.\n"
            "---\n\n"
            "# Instrucciones\n"
            "1. Pasos concretos.\n"
            "2. Criterios de verificacion.\n"
        ),
    },
    {
        "id": "llms_txt",
        "nombre": "llms.txt",
        "ruta_esperada": "llms.txt",
        "proposito": "Indice plano en Markdown con enlaces canonicos para que LLMs y buscadores lean el proyecto rapido.",
        "plantilla_base": (
            "# Nombre del Proyecto\n\n"
            "> Resumen corto del proposito y arquitectura.\n\n"
            "## Documentacion clave\n"
            "- [README](README.md): Vision general y arranque.\n"
            "- [AGENTS](AGENTS.md): Reglas y comandos para agentes.\n"
        ),
    },
)

_CARPETAS_IGNORADAS_DIAG = {".git", ".venv", "venv", "node_modules", "__pycache__", "dist", "build", ".pytest_cache"}


def listar_estandares_documentacion() -> list[dict[str, Any]]:
    """Devuelve el catalogo de estandares de documentacion soportados."""
    return [dict(item) for item in _ESTANDARES_DOCUMENTACION]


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
        ("docs/adr/", (raiz / "docs" / "adr").is_dir(), 15),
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

    puntaje_organizacion = round((len(piezas_existentes) / max(1, len(estructura_esperada))) * 100)
    if docs_sueltos_raiz:
        puntaje_organizacion = max(0, puntaje_organizacion - min(15, len(docs_sueltos_raiz) * 5))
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
        "puntaje_organizacion": puntaje_organizacion,
        "puntaje_documentacion": puntaje_documentacion,
        "puntaje_documentacion_y_estructura": puntaje_combinado,
    }
