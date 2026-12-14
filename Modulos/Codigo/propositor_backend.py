"""Propositor de evolucion Backend a partir de cartografia y medicion estructural."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from Backend import rutas
from Modulos.Codigo import cartografia, medidor_estructura

_MAX_ENDPOINTS_POR_ARCHIVO = 8
_CARPETAS_TESTS = {"tests", "test", "__tests__", "spec", "specs"}


def _resolver_raiz(ruta_proyecto: str | None) -> Path:
    raiz = Path(ruta_proyecto).expanduser() if (ruta_proyecto or "").strip() else rutas.RAIZ
    if not raiz.exists() or not raiz.is_dir():
        raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {raiz}")
    return raiz.resolve()


def _detectar_tests_faltantes(raiz: Path, endpoints_back: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Detecta ausencia de carpeta de tests o archivos backend con endpoints sin cobertura de pruebas."""
    archivos_test: list[Path] = []
    tiene_carpeta_tests = any(
        (raiz / nombre).is_dir() or (raiz / nombre.capitalize()).is_dir()
        for nombre in _CARPETAS_TESTS
    )
    for p in raiz.rglob("*.py"):
        partes_lower = {parte.lower() for parte in p.parts}
        if partes_lower & {".git", ".venv", "venv", "node_modules", "__pycache__"}:
            continue
        if p.name.startswith("test_") or p.name.endswith("_test.py") or (partes_lower & _CARPETAS_TESTS):
            archivos_test.append(p)

    propuestas: list[dict[str, Any]] = []
    if not tiene_carpeta_tests and not archivos_test:
        propuestas.append({
            "categoria": "tests_faltantes",
            "prioridad": "alta",
            "titulo": "Crear suite inicial de tests Backend",
            "descripcion": "No se detecto carpeta de pruebas (`Tests/` o `tests/`) ni archivos `test_*.py` en el proyecto.",
            "archivos_afectados": sorted({ep["archivo"] for ep in endpoints_back[:5]}),
            "accion_sugerida": "Crear `Tests/` y agregar pruebas unitarias/integracion para los endpoints y modulos principales.",
        })
        return propuestas

    textos_tests = ""
    for tp in archivos_test[:80]:
        try:
            textos_tests += "\n" + tp.read_text(encoding="utf-8", errors="replace").lower()
        except OSError:
            continue

    archivos_back = sorted({ep["archivo"] for ep in endpoints_back})
    sin_referencia: list[str] = []
    for rel in archivos_back:
        stem = Path(rel).stem.lower()
        if stem and stem not in {"main", "app", "server", "servidor"} and stem not in textos_tests:
            sin_referencia.append(rel)

    if sin_referencia:
        propuestas.append({
            "categoria": "tests_faltantes",
            "prioridad": "media",
            "titulo": "Agregar tests para modulos con endpoints sin cobertura aparente",
            "descripcion": f"{len(sin_referencia)} archivo(s) con endpoints no aparecen referenciados en los archivos de prueba.",
            "archivos_afectados": sin_referencia[:10],
            "accion_sugerida": "Agregar casos de prueba para validar respuestas HTTP, errores y contratos JSON de estos modulos.",
        })
    return propuestas


def _analizar_desacoplamiento(
    endpoints_back: list[dict[str, Any]],
    medicion: dict[str, Any],
) -> list[dict[str, Any]]:
    """Detecta archivos sobrecargados o carpetas desproporcionadas para extraer/desacoplar."""
    propuestas: list[dict[str, Any]] = []
    conteo_por_archivo: dict[str, int] = {}
    for ep in endpoints_back:
        arch = str(ep.get("archivo") or "")
        conteo_por_archivo[arch] = conteo_por_archivo.get(arch, 0) + 1

    sobrecargados = sorted(
        ((arch, total) for arch, total in conteo_por_archivo.items() if total > _MAX_ENDPOINTS_POR_ARCHIVO),
        key=lambda x: -x[1],
    )
    for arch, total in sobrecargados[:5]:
        propuestas.append({
            "categoria": "desacoplamiento",
            "prioridad": "media",
            "titulo": f"Extraer rutas de `{arch}` ({total} endpoints)",
            "descripcion": f"`{arch}` concentra {total} endpoints, superando el umbral recomendado de {_MAX_ENDPOINTS_POR_ARCHIVO}.",
            "archivos_afectados": [arch],
            "accion_sugerida": "Separar handlers por dominio en modulos dedicados y delegar la logica de negocio fuera de la capa HTTP.",
        })

    for carpeta in medicion.get("carpetas_medidas") or []:
        estado = str(carpeta.get("estado") or "ok")
        if estado != "ok":
            propuestas.append({
                "categoria": "desacoplamiento",
                "prioridad": "media",
                "titulo": f"Dividir o aligerar carpeta `{carpeta['carpeta']}` ({estado})",
                "descripcion": (
                    f"La carpeta `{carpeta['carpeta']}` presenta estado `{estado}` "
                    f"({carpeta['archivos']} archivos, {carpeta['peso']}, profundidad {carpeta['profundidad']})."
                ),
                "archivos_afectados": [carpeta["carpeta"]],
                "accion_sugerida": "Extraer submodulos independientes o mover artefactos generados fuera del codigo fuente.",
            })
    return propuestas


def _analizar_capas(
    grafo: dict[str, Any],
    medicion: dict[str, Any],
    esquemas_sql: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Detecta mejoras de separacion de capas entre API, modulos de negocio y acceso SQL."""
    propuestas: list[dict[str, Any]] = []
    nodos_sql = [n for n in grafo.get("nodos") or [] if n.get("tipo") == "sql"]
    aristas = grafo.get("aristas") or []

    # Si un archivo que expone endpoints tambien consulta SQL directamente
    archivos_con_endpoint = {
        a["destino"].removeprefix("modulo:")
        for a in aristas
        if a.get("tipo") == "llama" and str(a.get("destino", "")).startswith("modulo:")
    }
    archivos_con_sql = {
        a["origen"].removeprefix("modulo:")
        for a in aristas
        if a.get("tipo") == "consulta" and str(a.get("origen", "")).startswith("modulo:")
    }
    mezcla_http_sql = sorted(archivos_con_endpoint & archivos_con_sql)
    if mezcla_http_sql:
        propuestas.append({
            "categoria": "capas",
            "prioridad": "alta",
            "titulo": "Desacoplar consultas SQL de los handlers HTTP",
            "descripcion": f"{len(mezcla_http_sql)} archivo(s) mezclan definicion de rutas HTTP con consultas SQL directas.",
            "archivos_afectados": mezcla_http_sql[:8],
            "accion_sugerida": "Mover el acceso a datos a una capa `Backend/` o repositorio dedicado y dejar la capa `Api/` solo para enrutamiento y validacion.",
        })

    if esquemas_sql and not nodos_sql:
        propuestas.append({
            "categoria": "capas",
            "prioridad": "baja",
            "titulo": "Conectar esquemas SQL con capa de acceso a datos",
            "descripcion": "Se detectaron archivos `.sql` sin nodos SQL enlazados en el grafo de dependencias.",
            "archivos_afectados": [sq["archivo"] for sq in esquemas_sql[:5]],
            "accion_sugerida": "Centralizar la inicializacion y consultas sobre esas tablas en un modulo de persistencia.",
        })

    for dup in medicion.get("carpetas_duplicadas") or []:
        propuestas.append({
            "categoria": "capas",
            "prioridad": "media",
            "titulo": f"Unificar carpetas duplicadas de `{dup['familia']}`",
            "descripcion": f"Coexisten carpetas equivalentes en la raiz: {', '.join(dup['carpetas'])}.",
            "archivos_afectados": dup["carpetas"],
            "accion_sugerida": f"Consolidar `{dup['familia']}` en una sola carpeta canonica para evitar deriva.",
        })

    sueltos = (medicion.get("raiz") or {}).get("sueltos") or []
    umbral = int((medicion.get("raiz") or {}).get("umbral_sueltos") or 6)
    if len(sueltos) > umbral:
        propuestas.append({
            "categoria": "capas",
            "prioridad": "baja",
            "titulo": f"Ordenar {len(sueltos)} archivos sueltos en raiz",
            "descripcion": f"La raiz contiene {len(sueltos)} archivos sueltos (umbral recomendado: {umbral}).",
            "archivos_afectados": sueltos[:8],
            "accion_sugerida": "Ubicar scripts, datos o modulos sueltos dentro de sus carpetas de capa correspondientes.",
        })
    return propuestas


def proponer_evolucion_backend(ruta_proyecto: str | None = None) -> dict[str, Any]:
    """Analiza un proyecto real y propone mejoras concretas de evolucion Backend."""
    raiz = _resolver_raiz(ruta_proyecto)
    mapa = cartografia.generar_mapa_proyecto(ruta_app=str(raiz), forzar=True)
    grafo = cartografia.construir_grafo_impacto(ruta_proyecto=str(raiz))
    medicion = medidor_estructura.medir_estructura(raiz)

    conexiones = mapa.get("conexiones") or []
    endpoints_back = mapa.get("endpoints_back") or []
    esquemas_sql = mapa.get("esquemas_sql") or []

    propuestas: list[dict[str, Any]] = []

    sin_handler = [c for c in conexiones if c.get("estado") == "sin_handler"]
    for item in sin_handler[:10]:
        propuestas.append({
            "categoria": "endpoints_huerfanos",
            "prioridad": "alta",
            "titulo": f"Implementar handler Backend para `{item['ruta']}`",
            "descripcion": f"El frontend consume `{item['ruta']}` pero no se detecto endpoint Backend correspondiente.",
            "archivos_afectados": item.get("archivos_front") or [],
            "accion_sugerida": f"Crear el endpoint `{item['ruta']}` en la capa API/Backend o corregir la ruta llamada desde el frontend.",
        })

    sin_consumidor = [c for c in conexiones if c.get("estado") == "sin_consumidor"]
    for item in sin_consumidor[:10]:
        archivos_ep = sorted({ep["archivo"] for ep in item.get("endpoints_back") or []})
        propuestas.append({
            "categoria": "endpoints_huerfanos",
            "prioridad": "baja",
            "titulo": f"Revisar endpoint sin consumidor `{item['ruta']}`",
            "descripcion": f"El endpoint `{item['ruta']}` ({', '.join(item.get('metodos_back') or ['GET'])}) no tiene llamadas detectadas desde el frontend.",
            "archivos_afectados": archivos_ep,
            "accion_sugerida": "Conectarlo desde UI/CLI, documentarlo como endpoint interno o podarlo si es codigo muerto.",
        })

    propuestas.extend(_analizar_desacoplamiento(endpoints_back, medicion))
    propuestas.extend(_detectar_tests_faltantes(raiz, endpoints_back))
    propuestas.extend(_analizar_capas(grafo, medicion, esquemas_sql))

    for idx, prop in enumerate(propuestas, start=1):
        prop["id"] = f"BE-{idx:03d}"

    por_categoria: dict[str, int] = {}
    por_prioridad: dict[str, int] = {}
    for prop in propuestas:
        cat = prop["categoria"]
        pri = prop["prioridad"]
        por_categoria[cat] = por_categoria.get(cat, 0) + 1
        por_prioridad[pri] = por_prioridad.get(pri, 0) + 1

    return {
        "ok": True,
        "ruta_app": str(raiz),
        "resumen": {
            "total_propuestas": len(propuestas),
            "por_categoria": por_categoria,
            "por_prioridad": por_prioridad,
            "endpoints_back": len(endpoints_back),
            "endpoints_huerfanos_back": len(sin_consumidor),
            "llamadas_sin_handler": len(sin_handler),
        },
        "propuestas": propuestas,
    }
