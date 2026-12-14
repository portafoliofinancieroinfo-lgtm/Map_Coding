"""Propositor de documentacion viva y reorganizacion de carpetas/archivos."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from Backend import rutas
from Backend.recorrido import leer_texto_seguro
from Modulos.Codigo import medidor_estructura


def _resolver_raiz(ruta_proyecto: str | None) -> Path:
    raiz = Path(ruta_proyecto).expanduser() if (ruta_proyecto or "").strip() else rutas.RAIZ
    if not raiz.exists() or not raiz.is_dir():
        raise ValueError(f"La ruta del proyecto no existe o no es un directorio: {raiz}")
    return raiz.resolve()


def _plantillas_documentos(nombre_proyecto: str) -> list[dict[str, str]]:
    """Define los documentos clave esperados y su plantilla sugerida."""
    return [
        {
            "objetivo": "README.md",
            "tipo_chequeo": "archivo",
            "prioridad": "alta",
            "titulo": "Crear `README.md` principal",
            "accion_sugerida": "Documentar proposito, instalacion, comandos de ejecucion y pruebas en `README.md`.",
            "plantilla_sugerida": (
                f"# {nombre_proyecto}\n\n"
                "## Proposito\nDescribe brevemente que resuelve el proyecto.\n\n"
                "## Inicio rapido\n```bash\n# Instalar y ejecutar\n```\n\n"
                "## Verificacion\n```bash\n# Comandos de tests y lint\n```\n"
            ),
        },
        {
            "objetivo": "AGENTS.md",
            "tipo_chequeo": "archivo",
            "prioridad": "alta",
            "titulo": "Crear `AGENTS.md` de contrato operativo",
            "accion_sugerida": "Definir reglas de fronteras, comandos de verificacion y convenciones para agentes IA.",
            "plantilla_sugerida": (
                f"# AGENTS.md — {nombre_proyecto}\n\n"
                "## Comandos de verificacion\n- Tests: `...`\n- Lint: `...`\n\n"
                "## Fronteras y convenciones\n- Mantener flujo unidireccional de dependencias.\n"
                "- Registrar pendientes en `Documentacion/planes/PENDIENTES.md`.\n"
            ),
        },
        {
            "objetivo": "Documentacion/1_PROGRAMA.md",
            "tipo_chequeo": "archivo",
            "prioridad": "alta",
            "titulo": "Crear `Documentacion/1_PROGRAMA.md` (documentacion viva)",
            "accion_sugerida": "Centralizar vision general, arquitectura modular e inventario de pantallas/botones.",
            "plantilla_sugerida": (
                f"# 1. Programa y Arquitectura de {nombre_proyecto}\n\n"
                "## Vision general\nResumen de arquitectura, modulos y almacenamiento.\n\n"
                "## Inventario detallado de pantallas y botones\n- Vista principal: ...\n"
            ),
        },
        {
            "objetivo": "Documentacion/adr/",
            "tipo_chequeo": "directorio_con_md",
            "prioridad": "media",
            "titulo": "Crear carpeta `Documentacion/adr/` con primer ADR",
            "accion_sugerida": "Crear `Documentacion/adr/0001-arquitectura-base.md` para registrar decisiones tecnicas.",
            "plantilla_sugerida": (
                "# ADR-0001: Arquitectura base\n\n"
                "- **Estado:** Aceptada\n"
                "- **Contexto:** ...\n"
                "- **Decision:** ...\n"
                "- **Consecuencias:** ...\n"
            ),
        },
        {
            "objetivo": "Documentacion/planes/PENDIENTES.md",
            "tipo_chequeo": "archivo",
            "prioridad": "alta",
            "titulo": "Crear `Documentacion/planes/PENDIENTES.md`",
            "accion_sugerida": "Mantener una unica fuente de verdad para tareas pendientes con estado e id (`P-001`).",
            "plantilla_sugerida": (
                "# Pendientes\n\n"
                "Formato: `P-NNN | estado | fecha | que y por que | hecho cuando`\n\n"
                "P-001 | abierto | 2026-01-01 | Definir backlog inicial | Primer hito verificado\n"
            ),
        },
        {
            "objetivo": "llms.txt",
            "tipo_chequeo": "archivo",
            "prioridad": "media",
            "titulo": "Crear `llms.txt` para navegacion rapida de agentes",
            "accion_sugerida": "Incluir enlaces cortos a la documentacion, arquitectura y CLI del proyecto en `llms.txt`.",
            "plantilla_sugerida": (
                f"# {nombre_proyecto}\n\n"
                f"> Mapa rapido del repositorio {nombre_proyecto} para modelos de lenguaje.\n\n"
                "## Documentacion clave\n"
                "- [README](README.md)\n"
                "- [AGENTS](AGENTS.md)\n"
                "- [Programa](Documentacion/1_PROGRAMA.md)\n"
                "- [Pendientes](Documentacion/planes/PENDIENTES.md)\n"
            ),
        },
    ]


def _falta_documento(raiz: Path, spec: dict[str, str]) -> bool:
    objetivo = spec["objetivo"]
    ruta = raiz / objetivo.rstrip("/")
    if spec["tipo_chequeo"] == "directorio_con_md":
        if not ruta.is_dir():
            return True
        return not any(p.is_file() and p.suffix.lower() == ".md" for p in ruta.iterdir())
    return not ruta.is_file()


def proponer_documentacion_y_organizacion(ruta_proyecto: str | None = None) -> dict[str, Any]:
    """Detecta documentos clave faltantes y oportunidades de reorganizacion en un proyecto."""
    raiz = _resolver_raiz(ruta_proyecto)
    medicion = medidor_estructura.medir_estructura(raiz)

    propuestas: list[dict[str, Any]] = []
    documentos_faltantes: list[str] = []

    for spec in _plantillas_documentos(raiz.name):
        if _falta_documento(raiz, spec):
            documentos_faltantes.append(spec["objetivo"])
            propuestas.append({
                "tipo": "documento_faltante",
                "prioridad": spec["prioridad"],
                "objetivo": spec["objetivo"],
                "titulo": spec["titulo"],
                "accion_sugerida": spec["accion_sugerida"],
                "plantilla_sugerida": spec["plantilla_sugerida"],
            })

    sueltos = (medicion.get("raiz") or {}).get("sueltos") or []
    if sueltos:
        propuestas.append({
            "tipo": "reorganizacion",
            "prioridad": "media" if len(sueltos) > int((medicion.get("raiz") or {}).get("umbral_sueltos") or 6) else "baja",
            "objetivo": ", ".join(sueltos[:6]),
            "titulo": f"Reubicar {len(sueltos)} archivo(s) suelto(s) en la raiz",
            "accion_sugerida": "Mover scripts, notas o datos sueltos en la raiz hacia carpetas dedicadas (`Scripts/`, `Datos/`, `Documentacion/`).",
        })

    for dup in medicion.get("carpetas_duplicadas") or []:
        carpetas = ", ".join(dup["carpetas"])
        propuestas.append({
            "tipo": "reorganizacion",
            "prioridad": "alta",
            "objetivo": carpetas,
            "titulo": f"Consolidar carpetas duplicadas de `{dup['familia']}` ({carpetas})",
            "accion_sugerida": f"Unificar el contenido de {carpetas} en una sola carpeta canonica.",
        })

    for huerfana in medicion.get("carpetas_huerfanas") or []:
        propuestas.append({
            "tipo": "reorganizacion",
            "prioridad": "baja",
            "objetivo": f"{huerfana}/",
            "titulo": f"Revisar carpeta huerfana `{huerfana}/`",
            "accion_sugerida": f"Confirmar si `{huerfana}/` sigue siendo necesaria, referenciarla en `README.md` o retirarla.",
        })

    for vacia in medicion.get("carpetas_vacias") or []:
        propuestas.append({
            "tipo": "reorganizacion",
            "prioridad": "baja",
            "objetivo": f"{vacia}/",
            "titulo": f"Limpiar carpeta vacia `{vacia}/`",
            "accion_sugerida": f"Eliminar `{vacia}/` si no se usa o agregar un `.gitkeep`/README si es intencional.",
        })

    for pesado in medicion.get("archivos_pesados") or []:
        propuestas.append({
            "tipo": "reorganizacion",
            "prioridad": "media",
            "objetivo": pesado["archivo"],
            "titulo": f"Sacar archivo pesado `{pesado['archivo']}` ({pesado['peso']})",
            "accion_sugerida": "Mover artefactos pesados a almacenamiento local ignorado en `.gitignore` o usar Git LFS.",
        })

    for idx, prop in enumerate(propuestas, start=1):
        prop["id"] = f"DOC-{idx:03d}"

    problemas_org = sum(1 for p in propuestas if p["tipo"] == "reorganizacion")

    return {
        "ok": True,
        "ruta_app": str(raiz),
        "documentos_faltantes": documentos_faltantes,
        "organizacion": {
            "sueltos_raiz": sueltos,
            "carpetas_duplicadas": medicion.get("carpetas_duplicadas") or [],
            "carpetas_huerfanas": medicion.get("carpetas_huerfanas") or [],
            "carpetas_vacias": medicion.get("carpetas_vacias") or [],
            "archivos_pesados": medicion.get("archivos_pesados") or [],
            "penalizacion": medicion.get("penalizacion", 0),
        },
        "resumen": {
            "total_propuestas": len(propuestas),
            "docs_faltantes": len(documentos_faltantes),
            "problemas_organizacion": problemas_org,
        },
        "propuestas": propuestas,
    }


_CARPETAS_CODIGO_CLAVE = ("Api", "Backend", "Modulos", "Ui", "Tests", "Documentacion")
_PATRON_ENLACE_MD = re.compile(r"\[[^\]]*\]\(([^)#\s]+)")
_PATRON_REF_ARCHIVO = re.compile(r"(?<![\w/.-])((?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.(?:md|txt))(?![\w.-])")


def _recolectar_documentos_existentes(raiz: Path) -> list[dict[str, Any]]:
    """Detecta los documentos clave del repositorio y clasifica su categoria."""
    encontrados: list[tuple[str, str, Path]] = []
    vistos: set[str] = set()

    def _agregar(rel: str, categoria: str, ruta: Path) -> None:
        clave = rel.replace("\\", "/")
        if clave in vistos or not ruta.is_file():
            return
        vistos.add(clave)
        encontrados.append((clave, categoria, ruta))

    for nombre in ("README.md", "AGENTS.md", "llms.txt"):
        _agregar(nombre, "raiz_doc", raiz / nombre)

    dir_doc = raiz / "Documentacion"
    if dir_doc.is_dir():
        for archivo in sorted(dir_doc.glob("*.md")):
            _agregar(f"Documentacion/{archivo.name}", "manual", archivo)
        dir_adr = dir_doc / "adr"
        if dir_adr.is_dir():
            for archivo in sorted(dir_adr.glob("*.md")):
                _agregar(f"Documentacion/adr/{archivo.name}", "adr", archivo)
        dir_planes = dir_doc / "planes"
        if dir_planes.is_dir():
            for archivo in sorted(dir_planes.glob("*.md")):
                _agregar(f"Documentacion/planes/{archivo.name}", "plan", archivo)

    dir_skills = raiz / "skills"
    if dir_skills.is_dir():
        for skill_md in sorted(dir_skills.glob("*/SKILL.md")):
            rel = str(skill_md.relative_to(raiz)).replace("\\", "/")
            _agregar(rel, "skill", skill_md)

    docs: list[dict[str, Any]] = []
    for rel, categoria, ruta in encontrados:
        try:
            tam = ruta.stat().st_size
        except OSError:
            tam = 0
        texto = leer_texto_seguro(ruta)
        lineas = len(texto.splitlines()) if texto else 0
        docs.append({
            "id": f"doc:{rel}",
            "etiqueta": rel,
            "ruta": rel,
            "categoria": categoria,
            "estado": "ok",
            "tamano_bytes": tam,
            "tamano_texto": medidor_estructura._humano(tam),
            "lineas": lineas,
            "_texto": texto,
        })
    return docs


def _extraer_referencias_markdown(
    origen_id: str,
    origen_ruta: str,
    texto: str,
    indice_docs: dict[str, str],
    indice_basenames: dict[str, list[str]],
    carpetas_codigo: dict[str, str],
) -> list[dict[str, str]]:
    """Extrae aristas reales desde un archivo Markdown hacia otros documentos o carpetas de codigo."""
    if not texto:
        return []

    aristas: list[dict[str, str]] = []
    vistas: set[tuple[str, str, str]] = set()
    dir_origen = str(Path(origen_ruta).parent).replace("\\", "/")
    if dir_origen == ".":
        dir_origen = ""

    def _emitir(destino: str, tipo: str) -> None:
        if not destino or destino == origen_id:
            return
        clave = (origen_id, destino, tipo)
        if clave not in vistas:
            vistas.add(clave)
            aristas.append({"origen": origen_id, "destino": destino, "tipo": tipo})

    candidatos_ref: set[str] = set()
    for match in _PATRON_ENLACE_MD.finditer(texto):
        objetivo = match.group(1).strip().strip("<>\"'")
        if objetivo and not objetivo.startswith(("http://", "https://", "mailto:")):
            candidatos_ref.add(objetivo)
    for match in _PATRON_REF_ARCHIVO.finditer(texto):
        candidatos_ref.add(match.group(1).strip())

    for cand in sorted(candidatos_ref):
        limpio = cand.replace("\\", "/").lstrip("./")
        clave_baja = limpio.lower()
        destino = indice_docs.get(clave_baja)
        if not destino and dir_origen:
            rel_resuelto = str((Path(dir_origen) / cand).as_posix())
            destino = indice_docs.get(rel_resuelto.lower())
        if not destino:
            base = Path(limpio).name.lower()
            coincidencias = indice_basenames.get(base, [])
            if len(coincidencias) == 1:
                destino = coincidencias[0]
        if destino:
            _emitir(destino, "referencia_doc")

    for carpeta_nombre, nodo_dir_id in carpetas_codigo.items():
        patron_carpeta = re.compile(
            rf"(?<![\w.-]){re.escape(carpeta_nombre)}(?:/|`)",
            re.IGNORECASE,
        )
        if patron_carpeta.search(texto):
            _emitir(nodo_dir_id, "referencia_codigo")

    return aristas


def construir_grafo_documental_y_archivos(ruta_proyecto: str | None = None) -> dict[str, Any]:
    """Construye los grafos visuales documental (docs <-> codigo) y de archivos/carpetas."""
    raiz = _resolver_raiz(ruta_proyecto)
    medicion = medidor_estructura.medir_estructura(raiz)
    propuesta_doc = proponer_documentacion_y_organizacion(str(raiz))

    # 1. Grafo documental
    docs_raw = _recolectar_documentos_existentes(raiz)
    nodos_doc: list[dict[str, Any]] = []
    indice_docs: dict[str, str] = {}
    indice_basenames: dict[str, list[str]] = {}

    for doc in docs_raw:
        nodo_id = doc["id"]
        ruta_rel = doc["ruta"]
        indice_docs[ruta_rel.lower()] = nodo_id
        base = Path(ruta_rel).name.lower()
        indice_basenames.setdefault(base, []).append(nodo_id)
        nodos_doc.append({k: v for k, v in doc.items() if not k.startswith("_")})

    docs_faltantes = list(propuesta_doc.get("documentos_faltantes") or [])
    for faltante in docs_faltantes:
        nodo_id = f"doc:{faltante}"
        if faltante.lower() not in indice_docs:
            indice_docs[faltante.lower()] = nodo_id
            nodos_doc.append({
                "id": nodo_id,
                "etiqueta": faltante,
                "ruta": faltante,
                "categoria": "faltante",
                "estado": "faltante",
                "tamano_bytes": 0,
                "tamano_texto": "0 B",
                "lineas": 0,
            })

    # Carpetas de codigo detectadas para enlazar referencias documentales
    carpetas_reales = {
        p.name.lower(): p.name
        for p in raiz.iterdir()
        if p.is_dir() and not p.name.startswith(".") and p.name not in medidor_estructura.IGNORADAS
    }
    carpetas_codigo_mapa: dict[str, str] = {}
    for nombre_clave in _CARPETAS_CODIGO_CLAVE:
        nombre_real = carpetas_reales.get(nombre_clave.lower())
        if nombre_real:
            carpetas_codigo_mapa[nombre_real] = f"dir:{nombre_real}"

    aristas_doc: list[dict[str, str]] = []
    carpetas_referenciadas: set[str] = set()
    for doc in docs_raw:
        aristas = _extraer_referencias_markdown(
            origen_id=doc["id"],
            origen_ruta=doc["ruta"],
            texto=doc.get("_texto", ""),
            indice_docs=indice_docs,
            indice_basenames=indice_basenames,
            carpetas_codigo=carpetas_codigo_mapa,
        )
        for arista in aristas:
            aristas_doc.append(arista)
            if arista["tipo"] == "referencia_codigo":
                carpetas_referenciadas.add(arista["destino"])

    for nombre_real, nodo_dir_id in sorted(carpetas_codigo_mapa.items()):
        if nodo_dir_id in carpetas_referenciadas or nombre_real in _CARPETAS_CODIGO_CLAVE:
            nodos_doc.append({
                "id": nodo_dir_id,
                "etiqueta": f"{nombre_real}/",
                "ruta": f"{nombre_real}/",
                "categoria": "codigo",
                "estado": "ok",
                "tamano_bytes": 0,
                "tamano_texto": "",
                "lineas": 0,
            })

    # 2. Grafo de archivos y carpetas
    duplicadas_set = {
        c.rstrip("/")
        for grupo in (medicion.get("carpetas_duplicadas") or [])
        for c in (grupo.get("carpetas") or [])
    }
    huerfanas_set = set(medicion.get("carpetas_huerfanas") or [])
    vacias_set = set(medicion.get("carpetas_vacias") or [])
    sueltos_raiz = list((medicion.get("raiz") or {}).get("sueltos") or [])
    sueltos_set = set(sueltos_raiz)

    carpetas_medidas = list(medicion.get("carpetas_medidas") or [])
    medidas_por_nombre = {c["carpeta"].rstrip("/"): c for c in carpetas_medidas}
    for vacia in sorted(vacias_set):
        if vacia not in medidas_por_nombre:
            medidas_por_nombre[vacia] = {
                "carpeta": f"{vacia}/",
                "archivos": 0,
                "peso_bytes": 0,
                "peso": "0 B",
                "profundidad": 1,
                "estado": "vacia",
            }

    archivos_raiz_paths = sorted(
        (p for p in raiz.iterdir() if p.is_file()),
        key=lambda p: p.name.lower(),
    )
    peso_archivos_raiz = 0
    for p in archivos_raiz_paths:
        try:
            peso_archivos_raiz += p.stat().st_size
        except OSError:
            pass

    peso_total_bytes = sum(int(c.get("peso_bytes") or 0) for c in medidas_por_nombre.values()) + peso_archivos_raiz
    archivos_total = int((medicion.get("medicion") or {}).get("archivos_total") or 0) + len(archivos_raiz_paths)

    nodos_archivos: list[dict[str, Any]] = [
        {
            "id": "raiz",
            "etiqueta": raiz.name,
            "ruta": ".",
            "tipo": "raiz",
            "archivos": archivos_total,
            "peso": peso_total_bytes,
            "peso_texto": medidor_estructura._humano(peso_total_bytes),
            "profundidad": 0,
            "estado": "alerta" if sueltos_raiz else "ok",
            "detalle_estado": f"{len(sueltos_raiz)} suelto(s) en raiz" if sueltos_raiz else "ok",
        }
    ]
    aristas_archivos: list[dict[str, str]] = []

    carpetas_con_alerta = 0
    for nombre, info in sorted(medidas_por_nombre.items(), key=lambda kv: (-int(kv[1].get("peso_bytes") or 0), kv[0].lower())):
        estado_raw = str(info.get("estado") or "ok")
        if nombre in duplicadas_set:
            estado = "duplicada"
            detalle_estado = "duplicada"
        elif nombre in huerfanas_set:
            estado = "huerfana"
            detalle_estado = "huerfana"
        elif nombre in vacias_set:
            estado = "alerta"
            detalle_estado = "vacia"
        elif estado_raw != "ok":
            estado = "alerta"
            detalle_estado = estado_raw
        else:
            estado = "ok"
            detalle_estado = "ok"

        if estado != "ok":
            carpetas_con_alerta += 1

        nodo_id = f"carpeta:{nombre}"
        peso_b = int(info.get("peso_bytes") or 0)
        nodos_archivos.append({
            "id": nodo_id,
            "etiqueta": f"{nombre}/",
            "ruta": f"{nombre}/",
            "tipo": "carpeta",
            "archivos": int(info.get("archivos") or 0),
            "peso": peso_b,
            "peso_texto": str(info.get("peso") or medidor_estructura._humano(peso_b)),
            "profundidad": int(info.get("profundidad") or 1),
            "estado": estado,
            "detalle_estado": detalle_estado,
        })
        aristas_archivos.append({
            "origen": "raiz",
            "destino": nodo_id,
            "tipo": "contiene",
        })

    for archivo_raiz in archivos_raiz_paths:
        es_suelto = archivo_raiz.name in sueltos_set
        try:
            peso_a = archivo_raiz.stat().st_size
        except OSError:
            peso_a = 0
        nodo_id = f"archivo:{archivo_raiz.name}"
        nodos_archivos.append({
            "id": nodo_id,
            "etiqueta": archivo_raiz.name,
            "ruta": archivo_raiz.name,
            "tipo": "archivo_suelto" if es_suelto else "archivo_raiz",
            "archivos": 1,
            "peso": peso_a,
            "peso_texto": medidor_estructura._humano(peso_a),
            "profundidad": 1,
            "estado": "alerta" if es_suelto else "ok",
            "detalle_estado": "suelto_en_raiz" if es_suelto else "raiz_esperado",
        })
        aristas_archivos.append({
            "origen": "raiz",
            "destino": nodo_id,
            "tipo": "suelto_raiz" if es_suelto else "archivo_raiz",
        })

    return {
        "ok": True,
        "ruta_app": str(raiz),
        "nombre_proyecto": raiz.name,
        "grafo_documental": {
            "nodos": nodos_doc,
            "aristas": aristas_doc,
        },
        "grafo_archivos": {
            "nodos": nodos_archivos,
            "aristas": aristas_archivos,
        },
        "resumen": {
            "total_docs_detectados": len(docs_raw),
            "total_docs_faltantes": len(docs_faltantes),
            "total_aristas_doc": len(aristas_doc),
            "total_carpetas": len(medidas_por_nombre),
            "carpetas_con_alerta": carpetas_con_alerta,
            "sueltos_raiz": len(sueltos_raiz),
            "archivos_total": archivos_total,
            "peso_total_bytes": peso_total_bytes,
            "peso_total_texto": medidor_estructura._humano(peso_total_bytes),
            "total_propuestas": len(propuesta_doc.get("propuestas") or []),
            "penalizacion": int(medicion.get("penalizacion") or 0),
        },
        "organizacion": propuesta_doc.get("organizacion") or {},
        "propuestas": propuesta_doc.get("propuestas") or [],
    }
