"""Servidor HTTP puro de Map_Coding basado en libreria estandar (Documentacion, Front y Back)."""

from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sqlite3
from typing import Any
from urllib.parse import parse_qs, quote, unquote, urlsplit

from Api import validacion
from Api.enrutador import Enrutador, ErrorHttp, Peticion, Respuesta
from Backend import base_datos, rutas
from Modulos.Auditoria import auditor, auditor_ui_externa, examen_pisa, sello
from Modulos.Codigo import (
    cartografia,
    explorador,
    generador,
    inspector_app,
    referentes_arquitectura,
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
    catalogo_vivo,
    exportador_frameworks,
    ingestor,
    proxy_vivo,
    tokens,
)

enrutador = Enrutador()
enrutador.incluir_estaticos(rutas.RAIZ / "Ui" / "dist")


@enrutador.ruta("GET", "/api/salud")
def obtener_salud() -> dict[str, Any]:
    """Verifica el estado del servidor de Map_Coding."""
    return {
        "estado": "ok",
        "servicio": "Map_Coding",
    }


@enrutador.ruta("POST", "/api/referentes/sembrar-base")
def sembrar_referentes_base_endpoint() -> dict[str, Any]:
    """Siembra 6 referentes visuales de alta gama de forma idempotente."""
    return ingestor.sembrar_referentes_base()


@enrutador.ruta("GET", "/api/referentes")
def obtener_referentes() -> dict[str, Any]:
    """Lista los referentes web registrados."""
    return {"referentes": ingestor.listar_referentes()}


@enrutador.ruta("POST", "/api/referentes", estado_defecto=201)
def crear_referente(datos: dict[str, Any]) -> dict[str, Any]:
    """Registra un nuevo referente web local o remoto y ejecuta analisis/extraccion automatica."""
    entrada = validacion.validar_referente_entrada(datos)
    referente = ingestor.registrar_referente(
        nombre=entrada["nombre"],
        origen=entrada["origen"],
        tipo=entrada["tipo"],
        etiquetas=entrada["etiquetas"],
        contexto_app=entrada["contexto_app"],
    )
    template_extraido: dict[str, Any] | None = None
    aviso_extraccion: str | None = None

    if entrada["auto_extraer"]:
        avisos: list[str] = []
        try:
            res_analisis = ingestor.analizar_referente(referente["id"])
            if isinstance(res_analisis, dict) and isinstance(res_analisis.get("referente"), dict):
                referente = res_analisis["referente"]
        except (RuntimeError, ValueError, LookupError, ImportError, OSError) as exc:
            avisos.append(f"Analisis omitido: {exc}")

        try:
            template_extraido = ingestor.extraer_y_guardar_template(
                origen=referente["origen"],
                nombre=referente["nombre"],
                etiquetas=referente.get("etiquetas"),
            )
        except (RuntimeError, ValueError, LookupError, ImportError, OSError) as exc:
            avisos.append(f"Extraccion de template omitida: {exc}")

        if avisos:
            aviso_extraccion = " | ".join(avisos)

        actualizado = next(
            (r for r in ingestor.listar_referentes() if r["id"] == referente["id"]),
            None,
        )
        if actualizado is not None:
            referente = actualizado

    return {
        "referente": referente,
        "template_extraido": template_extraido,
        "aviso_extraccion": aviso_extraccion,
    }


@enrutador.ruta("PATCH", "/api/referentes/{referente_id:int}")
def actualizar_referente_endpoint(referente_id: int, datos: dict[str, Any]) -> dict[str, Any]:
    """Actualiza estado guardado, etiquetas y contexto_app de un referente web."""
    entrada = validacion.validar_referente_actualizar_entrada(datos)
    return {
        "referente": ingestor.actualizar_referente(
            referente_id=referente_id,
            guardado=entrada["guardado"],
            etiquetas=entrada["etiquetas"],
            contexto_app=entrada["contexto_app"],
        )
    }


@enrutador.ruta("DELETE", "/api/referentes/{referente_id:int}")
def eliminar_referente_endpoint(referente_id: int) -> dict[str, Any]:
    """Elimina un referente web por id."""
    return ingestor.eliminar_referente(referente_id)


@enrutador.ruta("GET", "/api/referentes/capturas/{nombre_archivo}")
def obtener_captura_referente(nombre_archivo: str) -> Respuesta:
    """Sirve la captura PNG de un referente o template validando que no escape de CAPTURAS_REFERENTES."""
    if not nombre_archivo or Path(nombre_archivo).name != nombre_archivo:
        raise ErrorHttp(400, "Nombre de captura invalido")
    carpeta_base = rutas.CAPTURAS_REFERENTES.resolve()
    ruta_objetivo = (carpeta_base / nombre_archivo).resolve()
    if ruta_objetivo.parent != carpeta_base:
        raise ErrorHttp(400, "Ruta de captura no permitida")
    if not ruta_objetivo.is_file():
        raise ErrorHttp(404, "Captura no encontrada")
    return Respuesta(
        estado=200,
        cuerpo=ruta_objetivo.read_bytes(),
        tipo_contenido="image/png",
        cabeceras={"Content-Disposition": f'inline; filename="{ruta_objetivo.name}"'},
    )


@enrutador.ruta("POST", "/api/referentes/{referente_id:int}/analizar")
def ejecutar_analisis_referente(referente_id: int) -> dict[str, Any]:
    """Escanea un referente registrado y actualiza su resumen de tokens."""
    return ingestor.analizar_referente(referente_id)


@enrutador.ruta("GET", "/api/templates-extraidos")
def listar_templates_extraidos_endpoint() -> dict[str, Any]:
    """Lista los templates extraidos guardados."""
    return {"templates": ingestor.listar_templates_extraidos()}


@enrutador.ruta("POST", "/api/templates-extraidos", estado_defecto=201)
def crear_template_extraido_endpoint(datos: dict[str, Any]) -> dict[str, Any]:
    """Guarda manualmente un template extraido completo."""
    entrada = validacion.validar_template_extraido_entrada(datos)
    tpl = ingestor.crear_template_extraido(
        nombre=entrada["nombre"],
        fuente_url=entrada["fuente_url"],
        licencia=entrada["licencia"],
        etiquetas=entrada["etiquetas"],
        html=entrada["html"],
        css=entrada["css"],
        js=entrada["js"],
        assets=entrada["assets"],
        tokens=entrada["tokens"],
        componentes=entrada["componentes"],
    )
    return {"template": tpl}


@enrutador.ruta("POST", "/api/templates-extraidos/extraer", estado_defecto=201)
def extraer_template_endpoint(datos: dict[str, Any]) -> dict[str, Any]:
    """Extrae HTML, CSS, JS, assets, tokens y componentes desde una URL o carpeta local."""
    entrada = validacion.validar_template_extraer_entrada(datos)
    tpl = ingestor.extraer_y_guardar_template(
        origen=entrada["origen"],
        nombre=entrada["nombre"],
        licencia=entrada["licencia"],
        etiquetas=entrada["etiquetas"],
    )
    return {"template": tpl}


@enrutador.ruta("DELETE", "/api/templates-extraidos/{template_id:int}")
def eliminar_template_extraido_endpoint(template_id: int) -> dict[str, Any]:
    """Elimina un template extraido."""
    return ingestor.eliminar_template_extraido(template_id)


@enrutador.ruta("POST", "/api/templates-extraidos/{template_id:int}/exportar")
def exportar_template_framework_endpoint(template_id: int, datos: dict[str, Any]) -> dict[str, Any]:
    """Genera estructura de carpetas, archivos e instrucciones en HTML, React, Vue o Svelte."""
    entrada = validacion.validar_exportar_framework_entrada(datos)
    tpl = ingestor.obtener_template_extraido(template_id)
    return exportador_frameworks.exportar_template_framework(tpl, entrada["framework"])


@enrutador.ruta("GET", "/api/frontend/tokens")
def obtener_tokens_frontend() -> dict[str, Any]:
    """Devuelve los design tokens activos del estudio."""
    return {"tokens": tokens.cargar_tokens_personalizados()}


@enrutador.ruta("PUT", "/api/frontend/tokens")
def guardar_tokens_frontend(datos: dict[str, Any]) -> dict[str, Any]:
    """Guarda design tokens personalizados."""
    payload = datos.get("tokens", datos) if isinstance(datos, dict) else {}
    return {"tokens": tokens.guardar_tokens_personalizados(payload)}


@enrutador.ruta("POST", "/api/frontend/tokens/contraste")
def verificar_contraste_frontend(datos: dict[str, Any]) -> dict[str, Any]:
    """Calcula ratio y cumplimiento WCAG AA/AAA entre dos colores hex."""
    entrada = validacion.validar_contraste_wcag_entrada(datos)
    return tokens.calcular_contraste_wcag(entrada["color_a"], entrada["color_b"])


@enrutador.ruta("POST", "/api/frontend/tokens/exportar")
def exportar_tokens_frontend(datos: dict[str, Any]) -> dict[str, Any]:
    """Exporta tokens en CSS Variables o configuracion Tailwind."""
    entrada = validacion.validar_exportar_tokens_entrada(datos)
    return tokens.exportar_tokens_codigo(entrada["tokens"], entrada["formato"])


@enrutador.ruta("POST", "/api/frontend/exportar-kit")
def exportar_kit_web_frontend(datos: dict[str, Any]) -> dict[str, Any]:
    """Exporta tokens.css y tailwind.tokens.json en la carpeta destino indicada."""
    ruta_raw = str((datos or {}).get("ruta_destino") or "").strip()
    if not ruta_raw or "\x00" in ruta_raw:
        raise ValueError("Debes indicar una carpeta destino valida.")
    destino_crudo = Path(ruta_raw).expanduser()
    if ".." in destino_crudo.parts:
        raise ValueError("Ruta destino no permitida para exportar kit.")
    if destino_crudo.is_symlink() or (
        hasattr(destino_crudo, "is_junction") and destino_crudo.is_junction()
    ):
        raise ValueError("Ruta destino no permitida para exportar kit.")
    destino = destino_crudo.resolve()
    if any(
        parte.lower() in {"datos", ".git", ".venv", "node_modules"} for parte in destino.parts
    ) or destino.is_relative_to(rutas.DATOS.resolve()):
        raise ValueError("Ruta destino no permitida para exportar kit.")
    destino.mkdir(parents=True, exist_ok=True)
    activos = tokens.cargar_tokens_personalizados()
    css = tokens.exportar_tokens_codigo(activos, "css")["codigo"]
    tailwind = tokens.exportar_tokens_codigo(activos, "tailwind")["codigo"]
    archivos = []
    for nombre, contenido in (("tokens.css", css), ("tailwind.tokens.js", tailwind)):
        archivo = (destino / nombre).resolve()
        if archivo.parent != destino:
            raise ValueError("Nombre de archivo invalido.")
        archivo.write_text(contenido, encoding="utf-8")
        archivos.append(str(archivo))
    return {"ok": True, "carpeta_salida": str(destino), "archivos": archivos}


@enrutador.ruta("POST", "/api/frontend/diseno-optimo")
def calcular_diseno_optimo_frontend(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Interpola paleta WCAG, tipografia y layout optimos a partir de referentes del contexto."""
    entrada = validacion.validar_diseno_optimo_entrada(datos)
    referentes = ingestor.listar_referentes()
    tokens_actuales = tokens.cargar_tokens_personalizados()
    return tokens.interpolar_diseno_optimo(
        contexto_app=entrada["contexto_app"],
        referentes=referentes,
        tokens_actuales=tokens_actuales,
    )


@enrutador.ruta("POST", "/api/frontend/proponer-frontends")
def proponer_frontends_endpoint(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Genera 3 propuestas de frontend interactivas basadas en referentes reales."""
    entrada = validacion.validar_proponer_frontends_entrada(datos)
    ruta_limpia = (entrada["ruta_app"] or "").strip()
    nombre = (entrada["nombre_app"] or "").strip() or (Path(ruta_limpia).name if ruta_limpia else "MiApp")
    referentes = ingestor.listar_referentes()
    return tokens.proponer_frontends_interactivos(
        contexto_app=entrada["contexto_app"],
        referentes=referentes,
        nombre_app=nombre,
    )


def _construir_diagnostico_frontend(
    analisis: dict[str, Any],
    ui: dict[str, Any],
    diseno: dict[str, Any],
    tipo_proyecto: str,
    contexto_efectivo: str,
) -> dict[str, Any]:
    """Deriva acciones concretas, componentes recomendados y resumen IA desde la auditoria."""
    acciones: list[dict[str, str]] = []
    css_muerto = ui.get("css_muerto") or {}
    duplicados_jsx = ui.get("duplicados_jsx") or {}
    paridad_estilos = ui.get("paridad_estilos") or {}
    usos_comp = ui.get("usos_componentes") or {}

    total_muertos = int(css_muerto.get("total_muertos", 0))
    if total_muertos > 0:
        muestra = [c.get("nombre", "") for c in (css_muerto.get("clases_muertas") or [])[:5]]
        muestra += [i.get("nombre", "") for i in (css_muerto.get("ids_muertos") or [])[:3]]
        ejemplos = ", ".join(m for m in muestra if m)
        acciones.append({
            "prioridad": "media",
            "titulo": f"Eliminar {total_muertos} selectores CSS sin uso",
            "detalle": f"Selectores detectados sin referencias: {ejemplos}." if ejemplos else f"Total: {total_muertos}.",
        })

    nombres_rep = list(duplicados_jsx.get("nombres_repetidos") or [])
    similitudes = list(duplicados_jsx.get("similitud_estructural") or [])
    total_dups = int(duplicados_jsx.get("total_duplicados", len(nombres_rep) + len(similitudes)))
    if total_dups > 0:
        partes_dup: list[str] = []
        if nombres_rep:
            partes_dup.append("nombres repetidos: " + ", ".join(d["nombre"] for d in nombres_rep[:4]))
        if similitudes:
            partes_dup.append(
                "estructura similar: "
                + ", ".join(f"{s['archivo_a']} ~ {s['archivo_b']}" for s in similitudes[:3])
            )
        acciones.append({
            "prioridad": "alta" if (nombres_rep or total_dups >= 3) else "media",
            "titulo": f"Consolidar {total_dups} componentes JSX duplicados",
            "detalle": "; ".join(partes_dup) + ".",
        })

    asimetrias = [str(a) for a in (paridad_estilos.get("asimetrias") or []) if str(a).strip()]
    if asimetrias:
        acciones.append({
            "prioridad": "alta",
            "titulo": "Unificar paridad de estilos y base compartida",
            "detalle": " ".join(asimetrias),
        })

    reglas_globales = paridad_estilos.get("reglas_globales_etiquetas") or {}
    if reglas_globales:
        acciones.append({
            "prioridad": "baja",
            "titulo": "Encapsular reglas CSS globales sobre etiquetas",
            "detalle": f"Archivos con selectores globales de etiqueta: {', '.join(list(reglas_globales)[:4])}.",
        })

    etiquetas_crudas = {str(k): int(v) for k, v in (usos_comp.get("etiquetas_crudas") or {}).items()}
    total_crudas = int(usos_comp.get("total_crudas", 0))
    usos_compartidos = int(usos_comp.get("usos_compartidos", 0))
    if total_crudas > 0:
        top_crudas = sorted(
            ((tag, cnt) for tag, cnt in etiquetas_crudas.items() if cnt > 0),
            key=lambda par: -par[1],
        )
        resumen_tags = ", ".join(f"<{tag}> ({cnt})" for tag, cnt in top_crudas[:5])
        acciones.append({
            "prioridad": "alta" if usos_compartidos == 0 else "media",
            "titulo": "Migrar etiquetas HTML crudas a componentes compartidos",
            "detalle": f"Etiquetas detectadas: {resumen_tags}. Usos compartidos actuales: {usos_compartidos}.",
        })

    brechas = list(diseno.get("brechas") or [])
    for brecha in brechas:
        campo = str(brecha.get("campo") or "token")
        acciones.append({
            "prioridad": "alta" if "contraste" in campo else "media",
            "titulo": f"Ajustar token de diseno {campo}",
            "detalle": (
                f"Actual: {brecha.get('actual', '')} -> "
                f"Recomendado: {brecha.get('recomendado', '')}. {brecha.get('motivo', '')}"
            ).strip(),
        })

    sugerencias: list[str] = []
    mapa_sugerencias = {
        "button": "Extraer componente compartido Boton para unificar variantes y estados de foco.",
        "input": "Usar componente CampoTexto reutilizable con etiqueta, validacion y contraste WCAG.",
        "select": "Encapsular <select> en un componente Selector accesible compartido.",
        "table": "Centralizar <table> en un componente TablaDatos con cabeceras y scroll responsive.",
    }
    for tag, sug in mapa_sugerencias.items():
        if etiquetas_crudas.get(tag, 0) > 0:
            sugerencias.append(sug)
    if total_dups > 0:
        sugerencias.append("Mover componentes repetidos o similares a una carpeta Base/ o shared/ comun.")
    if usos_compartidos == 0 and total_crudas > 0:
        sugerencias.append("Crear modulo de primitivas UI compartidas para evitar estilos inline y duplicacion.")

    duplicados_lista: list[dict[str, Any]] = [
        {"tipo": "nombre_repetido", **d} for d in nombres_rep
    ] + [
        {"tipo": "similitud_estructural", **s} for s in similitudes
    ]

    componentes_recomendados = {
        "usos_compartidos": usos_compartidos,
        "total_crudas": total_crudas,
        "etiquetas_crudas": etiquetas_crudas,
        "duplicados": duplicados_lista,
        "sugerencias": sugerencias,
    }

    nombre_app = str(analisis.get("nombre_app") or "")
    ruta_app = str(analisis.get("ruta_app") or "")
    stack = [str(s) for s in (analisis.get("stack") or [])]
    paleta = diseno.get("paleta_optima") or {}
    tipografia = diseno.get("tipografia_dominante") or {}
    layout = diseno.get("layout_dominante") or {}

    lineas_ia = [
        f"# Diagnostico Frontend: {nombre_app}",
        f"- Ruta: {ruta_app}",
        f"- Stack: {', '.join(stack) if stack else 'no detectado'} ({tipo_proyecto})",
        f"- Contexto visual: {contexto_efectivo}",
        f"- Componentes: {usos_compartidos} usos compartidos, {total_crudas} etiquetas crudas, {total_dups} duplicados.",
        f"- Paleta optima: fondo={paleta.get('fondo_oscuro')}, primario={paleta.get('primario')}, acento={paleta.get('acento')}, contraste_oscuro={paleta.get('contraste_oscuro_wcag')}",
        f"- Tipografia: display={tipografia.get('display')} | cuerpo={tipografia.get('cuerpo')} | mono={tipografia.get('mono')}",
        f"- Layout dominante: {layout.get('tipo')} (densidad {layout.get('densidad')})",
        "",
        "## Que debes hacer",
    ]
    if acciones:
        for idx, acc in enumerate(acciones, start=1):
            lineas_ia.append(f"{idx}. [{acc['prioridad'].upper()}] {acc['titulo']}: {acc['detalle']}")
    else:
        lineas_ia.append("1. [BAJA] Sin hallazgos criticos en UI; mantener paridad de tokens y componentes.")

    if sugerencias:
        lineas_ia.append("")
        lineas_ia.append("## Componentes recomendados")
        for sug in sugerencias:
            lineas_ia.append(f"- {sug}")

    return {
        "ok": True,
        "nombre_app": nombre_app,
        "ruta_app": ruta_app,
        "stack": stack,
        "tipo_proyecto": tipo_proyecto,
        "contexto_app": contexto_efectivo,
        "que_debes_hacer": acciones,
        "componentes_recomendados": componentes_recomendados,
        "diseno_recomendado": diseno,
        "texto_para_ia": "\n".join(lineas_ia),
    }


@enrutador.ruta("POST", "/api/frontend/analizar-aplicacion")
def analizar_aplicacion_frontend(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Analiza una aplicacion local y devuelve acciones, componentes y diseno recomendado."""
    entrada = validacion.validar_analizar_aplicacion_frontend_entrada(datos)
    analisis = inspector_app.analizar_app_automatico(entrada["ruta_app"])
    ui = auditor_ui_externa.ejecutar_auditoria_ui(entrada["ruta_app"] or None, incluir_proporciones=False)
    referentes = ingestor.listar_referentes()

    stack = [str(s) for s in (analisis.get("stack") or [])]
    tipo_proyecto = inspector_app.clasificar_tipo_proyecto(stack)
    mapa_contexto = {
        "fullstack_local": "saas_dashboard",
        "frontend_spa": "landing_editorial",
        "api_backend": "herramienta_dev",
        "automatizacion_cli": "herramienta_dev",
    }
    contexto_efectivo = (
        ingestor.normalizar_contexto_app(entrada["contexto_app"])
        if entrada["contexto_app"].strip()
        else mapa_contexto.get(tipo_proyecto, "general")
    )
    diseno = tokens.interpolar_diseno_optimo(
        contexto_efectivo,
        referentes,
        tokens.cargar_tokens_personalizados(),
    )
    return _construir_diagnostico_frontend(
        analisis=analisis,
        ui=ui,
        diseno=diseno,
        tipo_proyecto=tipo_proyecto,
        contexto_efectivo=contexto_efectivo,
    )


@enrutador.ruta("GET", "/api/frontend/catalogo")
def obtener_catalogo_frontend(ruta_app: str = "") -> dict[str, Any]:
    """Lista las piezas del catalogo vivo guardadas para el proyecto indicado."""
    return catalogo_vivo.listar_catalogo_proyecto(ruta_app)


@enrutador.ruta("POST", "/api/frontend/catalogo/sincronizar")
def sincronizar_catalogo_frontend(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Escanea componentes UI del proyecto y sincroniza el catalogo vivo."""
    entrada = validacion.validar_catalogo_ruta_entrada(datos)
    return catalogo_vivo.sincronizar_catalogo_proyecto(
        ruta_app=entrada["ruta_app"],
        recalcular_hash=entrada["recalcular_hash"],
    )


@enrutador.ruta("POST", "/api/frontend/catalogo/validar")
def validar_catalogo_frontend(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Valida el catalogo vivo contra los archivos origen en disco."""
    entrada = validacion.validar_catalogo_ruta_entrada(datos)
    return catalogo_vivo.validar_catalogo_proyecto(ruta_app=entrada["ruta_app"])


@enrutador.ruta("POST", "/api/frontend/catalogo/pieza")
def guardar_pieza_catalogo_frontend(datos: dict[str, Any]) -> dict[str, Any]:
    """Guarda o actualiza HTML snapshot, variantes y dialogos de una pieza."""
    entrada = validacion.validar_catalogo_pieza_entrada(datos)
    return catalogo_vivo.guardar_pieza_catalogo(entrada)


@enrutador.ruta("GET", "/api/documentacion/archivos")
def listar_archivos_documentacion() -> dict[str, Any]:
    """Lista los archivos markdown en Documentacion/ para el modulo de Documentacion."""
    carpeta_doc = rutas.RAIZ / "Documentacion"
    archivos: list[dict[str, Any]] = []
    if carpeta_doc.is_dir():
        for ruta_doc in sorted(carpeta_doc.glob("*.md"), key=lambda p: p.name.lower()):
            archivos.append({
                "nombre": ruta_doc.name,
                "ruta": str(ruta_doc.relative_to(rutas.RAIZ)).replace("\\", "/"),
                "contenido": ruta_doc.read_text(encoding="utf-8", errors="replace")[:40000],
            })
    return {"archivos": archivos}


@enrutador.ruta("GET", "/api/codigo/referentes-arquitectura")
def listar_referentes_arquitectura_endpoint(tipo_proyecto: str | None = None) -> dict[str, Any]:
    """Lista referentes de arquitectura de codigo (sin codigo fuente completo)."""
    return {
        "referentes": referentes_arquitectura.listar_referentes_arquitectura(tipo_proyecto),
        "tipos_proyecto": list(referentes_arquitectura.TIPOS_PROYECTO),
        "escenarios": list(referentes_arquitectura.ESCENARIOS),
    }


@enrutador.ruta("GET", "/api/codigo/estandares-documentacion")
def listar_estandares_documentacion_endpoint() -> dict[str, Any]:
    """Lista los estandares de documentacion tecnica soportados."""
    return {"estandares": referentes_arquitectura.listar_estandares_documentacion()}


@enrutador.ruta("POST", "/api/codigo/diagnosticar-estructura")
def diagnosticar_estructura_endpoint(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Diagnostica carpetas y documentacion del proyecto frente a un patron objetivo."""
    entrada = validacion.validar_diagnosticar_estructura_entrada(datos)
    return referentes_arquitectura.diagnosticar_estructura_proyecto(
        ruta_app=entrada["ruta_app"] or None,
        patron_objetivo=entrada["patron_objetivo"],
    )


def _obtener_exoneraciones_sello(proyecto_ruta: str) -> dict[str, str]:
    """Extrae exoneraciones de reglas P/R/A + numero desde las decisiones del proyecto (el piso exige motivo)."""
    exoneradas: dict[str, str] = {}
    try:
        items = decisiones.listar_decisiones(proyecto_ruta, limite=200)
    except sqlite3.Error:
        return exoneradas
    for item in items:
        titulo = str(item.get("titulo") or "")
        motivo = str(item.get("decision") or titulo).strip()
        for regla_id in re.findall(r"\b[PRA]\d+\b", titulo.upper()):
            exoneradas.setdefault(regla_id, motivo)
    return exoneradas


def _guardar_hallazgos_sello(proyecto_ruta: str, resultado: dict[str, Any]) -> None:
    """Persiste hallazgos del Sello de Originalidad en el mundo del proyecto."""
    mapa_sev = {"piso": "alta", "reflejo": "media", "acabado": "baja"}
    for item in resultado.get("hallazgos") or []:
        nivel = str(item.get("nivel") or "reflejo").lower()
        evidencia = item.get("evidencia") or []
        archivo_rel = str(evidencia[0]).split(":", 1)[0] if evidencia else ""
        detalle = str(item.get("como_arreglar") or "")
        if evidencia:
            detalle = f"{detalle}\n\nEvidencia:\n- " + "\n- ".join(
                str(ev) for ev in evidencia[:5]
            )
        hallazgos.guardar_hallazgo(
            proyecto_ruta=proyecto_ruta,
            titulo=f"[{item.get('id')}] {item.get('descripcion') or item.get('id')}",
            descripcion=detalle.strip(),
            severidad=mapa_sev.get(nivel, "media"),
            archivo_relacionado=archivo_rel,
            etiquetas=["sello", nivel, str(item.get("id") or "")],
        )


def _normalizar_alcance_puntaje(alcance: list[str] | None) -> list[str]:
    """Valida y normaliza los ejes solicitados para el scorecard del proyecto."""
    ejes_default = ["documentacion", "front", "back", "originalidad"]
    if alcance is None:
        return ejes_default
    normalizados: list[str] = []
    vistos: set[str] = set()
    for item in alcance:
        eje = str(item or "").strip().lower()
        if not eje:
            continue
        if eje not in {"documentacion", "front", "back", "originalidad"}:
            raise ErrorHttp(
                400,
                f"Eje de alcance no valido: '{item}'. Usa: documentacion, front, back, originalidad.",
            )
        if eje not in vistos:
            vistos.add(eje)
            normalizados.append(eje)
    return normalizados or ejes_default


@enrutador.ruta("POST", "/api/codigo/puntaje-proyecto")
def puntaje_proyecto_endpoint(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Calcula el scorecard unificado por alcance (documentacion, front, back) y mejoras priorizadas."""
    entrada = validacion.validar_puntaje_proyecto_entrada(datos)
    alcance = _normalizar_alcance_puntaje(entrada["alcance"])
    ruta_limpia = (entrada["ruta_app"] or "").strip()
    ruta_objetivo = ruta_limpia or None
    ruta_resuelta = (
        str(Path(ruta_limpia).expanduser().resolve())
        if ruta_limpia
        else str(rutas.RAIZ.resolve())
    )

    puntaje_back: int | None = None
    puntaje_front: int | None = None
    puntaje_doc_est: int | None = None
    puntaje_originalidad: int | None = None
    desglose: dict[str, Any] = {}
    mejoras: list[dict[str, Any]] = []
    lineas_ia: list[str] = [
        "# Scorecard de Proyecto",
        f"- Ruta: {ruta_resuelta}",
        f"- Alcance: {', '.join(alcance)}",
        f"- Contexto visual: {entrada['contexto_app']}",
    ]

    if "back" in alcance:
        mapa = cartografia.generar_mapa_proyecto(ruta_app=ruta_objetivo)
        resumen_mapa = mapa.get("resumen") or {}
        total_conex = int(resumen_mapa.get("total_conexiones") or 0)
        conectadas = int(resumen_mapa.get("conectadas") or 0)
        sin_consumidor = int(resumen_mapa.get("sin_consumidor") or 0)
        sin_handler = int(resumen_mapa.get("sin_handler") or 0)
        total_endpoints = int(resumen_mapa.get("total_endpoints_back") or 0)
        total_sql = int(resumen_mapa.get("total_esquemas_sql") or 0)
        if total_conex > 0:
            base_back = (
                round((conectadas / total_conex) * 80)
                + (10 if total_endpoints > 0 else 0)
                + (10 if total_sql > 0 else 0)
            )
        elif total_endpoints > 0:
            base_back = 70 + (15 if total_sql > 0 else 0)
        else:
            base_back = 40
        puntaje_back = max(0, min(100, base_back - min(20, sin_handler * 5)))
        desglose["back"] = {
            "puntaje": puntaje_back,
            "total_endpoints_back": total_endpoints,
            "conectadas": conectadas,
            "sin_consumidor": sin_consumidor,
            "sin_handler": sin_handler,
            "total_esquemas_sql": total_sql,
            "cartografia_resumen": resumen_mapa,
        }
        if sin_handler > 0:
            mejoras.append({
                "eje": "back",
                "titulo": f"Resolver {sin_handler} llamadas API sin handler backend",
                "detalle": "Conecta o elimina llamadas frontend que apuntan a endpoints inexistentes.",
                "impacto_puntos": min(20, sin_handler * 5),
            })
        if sin_consumidor > 0:
            mejoras.append({
                "eje": "back",
                "titulo": f"Revisar {sin_consumidor} endpoints sin consumidor frontend",
                "detalle": "Documenta o poda endpoints huerfanos detectados por Cartografia.",
                "impacto_puntos": min(12, sin_consumidor * 2),
            })
        if total_sql == 0:
            mejoras.append({
                "eje": "back",
                "titulo": "Agregar esquema SQL versionado",
                "detalle": "No se detectaron archivos .sql en el proyecto.",
                "impacto_puntos": 10,
            })

    if "front" in alcance:
        ui_res = auditor_ui_externa.ejecutar_auditoria_ui(ruta_app=ruta_objetivo)
        checks_ui = ui_res.get("checks") or []
        checks_ok = sum(1 for c in checks_ui if c.get("ok"))
        tokens_actuales = tokens.cargar_tokens_personalizados()
        fondo_actual = str(tokens_actuales.get("paleta_m13", {}).get("fondo_abismo") or "#0D043A")
        texto_actual = str(tokens_actuales.get("contraste_questrade", {}).get("texto_sobre_oscuro") or "#FFFFFF")
        try:
            contraste_ok = bool(tokens.calcular_contraste_wcag(fondo_actual, texto_actual).get("aa_normal"))
        except ValueError:
            contraste_ok = False
        base_ui = round((checks_ok / max(1, len(checks_ui))) * 85) if checks_ui else 50
        puntaje_front = max(0, min(100, base_ui + (15 if contraste_ok else 0)))

        analisis_app = inspector_app.analizar_app_automatico(ruta_limpia)
        stack_app = [str(s) for s in (analisis_app.get("stack") or [])]
        tipo_proyecto_app = inspector_app.clasificar_tipo_proyecto(stack_app)
        contexto_efectivo = (
            ingestor.normalizar_contexto_app(entrada["contexto_app"])
            if entrada["contexto_app"].strip()
            else "herramienta_dev"
        )
        diseno_recomendado = tokens.interpolar_diseno_optimo(
            contexto_efectivo,
            ingestor.listar_referentes(),
            tokens_actuales,
        )
        diag_front = _construir_diagnostico_frontend(
            analisis=analisis_app,
            ui=ui_res,
            diseno=diseno_recomendado,
            tipo_proyecto=tipo_proyecto_app,
            contexto_efectivo=contexto_efectivo,
        )
        desglose["front"] = {
            "puntaje": puntaje_front,
            "ok_auditoria": bool(ui_res.get("ok")),
            "checks_ok": checks_ok,
            "total_checks": len(checks_ui),
            "contraste_wcag_ok": contraste_ok,
            "componentes_recomendados": diag_front["componentes_recomendados"],
            "diseno_recomendado": diseno_recomendado,
        }
        for chk in checks_ui:
            if not chk.get("ok"):
                mejoras.append({
                    "eje": "front",
                    "titulo": f"Corregir check UI '{chk.get('nombre')}'",
                    "detalle": str(chk.get("detalle") or "Revisar auditoria tecnica de UI."),
                    "impacto_puntos": 15,
                })
        if not contraste_ok:
            mejoras.append({
                "eje": "front",
                "titulo": "Elevar contraste WCAG AA (>= 4.5) en tokens",
                "detalle": f"El par {fondo_actual} / {texto_actual} no alcanza AA normal.",
                "impacto_puntos": 15,
            })

    if "documentacion" in alcance:
        diag = referentes_arquitectura.diagnosticar_estructura_proyecto(
            ruta_app=ruta_objetivo,
            patron_objetivo=entrada["patron_objetivo"],
        )
        ruta_resuelta = diag["ruta_app"]
        puntaje_doc_est = int(diag["puntaje_documentacion_y_estructura"])
        desglose["documentacion_y_estructura"] = {
            "puntaje": puntaje_doc_est,
            "puntaje_organizacion": diag["puntaje_organizacion"],
            "puntaje_documentacion": diag["puntaje_documentacion"],
            "patron_objetivo": diag["patron_objetivo"],
            "carpetas_faltantes": diag["carpetas_faltantes"],
            "documentacion_faltante": diag["documentacion_faltante"],
            "movimientos_sugeridos": diag["movimientos_sugeridos"],
        }
        for sug in diag.get("movimientos_sugeridos", [])[:4]:
            mejoras.append({
                "eje": "documentacion_y_estructura",
                "titulo": sug,
                "detalle": f"Patron objetivo: {diag['patron_objetivo']}.",
                "impacto_puntos": 10,
            })

    if "originalidad" in alcance:
        sello_res = sello.evaluar_sello(
            ruta_resuelta,
            exoneradas=_obtener_exoneraciones_sello(ruta_resuelta),
        )
        puntaje_originalidad = int(sello_res["puntaje"])
        hallazgos_sello = sello_res.get("hallazgos") or []
        desglose["originalidad"] = {
            "puntaje": puntaje_originalidad,
            "desglose_niveles": sello_res.get("resumen_niveles") or {},
            "total_hallazgos": len(hallazgos_sello),
            "hallazgos": [
                {
                    "id": h["id"],
                    "nivel": h["nivel"],
                    "descripcion": h["descripcion"],
                    "ocurrencias": h.get("ocurrencias", 1),
                }
                for h in hallazgos_sello[:10]
            ],
        }
        for hallazgo_sello in hallazgos_sello[:5]:
            mejoras.append({
                "eje": "originalidad",
                "titulo": f"[{hallazgo_sello['id']}] {hallazgo_sello['descripcion']}",
                "detalle": str(hallazgo_sello.get("como_arreglar") or ""),
                "impacto_puntos": int(hallazgo_sello.get("peso") or 4),
            })

    pesos = {
        "back": 0.30,
        "front": 0.25,
        "documentacion": 0.25,
        "originalidad": 0.20,
    }
    puntajes_eje = {
        "back": puntaje_back,
        "front": puntaje_front,
        "documentacion": puntaje_doc_est,
        "originalidad": puntaje_originalidad,
    }
    peso_total = sum(pesos[e] for e in alcance)
    puntaje_global = round(
        sum(pesos[e] * int(puntajes_eje[e] or 0) for e in alcance) / max(0.01, peso_total)
    )

    pisa_res = examen_pisa.ejecutar_examen_pisa(Path(ruta_resuelta), alcance=alcance)
    for hallazgo in pisa_res.get("preguntas") or []:
        if hallazgo.get("eje") != "seguridad" or hallazgo.get("aprobado"):
            continue
        pilar = str(hallazgo.get("pilar_asociado") or "back")
        if pilar not in alcance:
            continue
        evidencia = ", ".join(hallazgo.get("evidencia") or [])
        detalle = str(hallazgo.get("que_no") or hallazgo.get("pregunta") or "")
        if evidencia:
            detalle = f"{detalle} Evidencia: {evidencia}."
        mejoras.append({
            "eje": pilar if len(alcance) == 1 else "seguridad",
            "titulo": f"[Seguridad/{pilar}] {hallazgo.get('pregunta')}",
            "detalle": detalle,
            "impacto_puntos": min(25, int(hallazgo.get("peso") or 5) * 3),
        })

    mejoras.sort(key=lambda m: -int(m["impacto_puntos"]))

    lineas_ia[1] = f"- Ruta: {ruta_resuelta}"
    lineas_ia.append(f"- Puntaje global: {puntaje_global}/100")
    if "back" in alcance and puntaje_back is not None:
        b = desglose["back"]
        lineas_ia.extend([
            "",
            f"## Back ({puntaje_back}/100)",
            f"- Endpoints: {b['total_endpoints_back']} | Conectadas: {b['conectadas']} | Sin consumidor: {b['sin_consumidor']} | Sin handler: {b['sin_handler']} | SQL: {b['total_esquemas_sql']}",
        ])
    if "front" in alcance and puntaje_front is not None:
        f = desglose["front"]
        comp = f["componentes_recomendados"]
        lineas_ia.extend([
            "",
            f"## Front ({puntaje_front}/100)",
            f"- Checks UI: {f['checks_ok']}/{f['total_checks']} | Contraste WCAG AA: {'OK' if f['contraste_wcag_ok'] else 'Revisar'}",
            f"- Componentes: {comp['usos_compartidos']} compartidos, {comp['total_crudas']} etiquetas crudas, {len(comp['duplicados'])} duplicados.",
        ])
    if "documentacion" in alcance and puntaje_doc_est is not None:
        d = desglose["documentacion_y_estructura"]
        lineas_ia.extend([
            "",
            f"## Documentacion y Estructura ({puntaje_doc_est}/100)",
            f"- Patron objetivo: {d['patron_objetivo']} | Organizacion: {d['puntaje_organizacion']}/100 | Documentacion: {d['puntaje_documentacion']}/100",
            f"- Carpetas faltantes: {', '.join(d['carpetas_faltantes']) or 'ninguna'}",
            f"- Documentacion faltante: {', '.join(d['documentacion_faltante']) or 'ninguna'}",
        ])
    if "originalidad" in alcance and puntaje_originalidad is not None:
        orig = desglose["originalidad"]
        niv = orig["desglose_niveles"]
        lineas_ia.extend([
            "",
            f"## Originalidad ({puntaje_originalidad}/100)",
            f"- Hallazgos: {orig['total_hallazgos']} (piso: {niv.get('piso', 0)}, reflejo: {niv.get('reflejo', 0)}, acabado: {niv.get('acabado', 0)})",
        ])

    seg_pilares = pisa_res["seguridad_por_pilar"]
    lineas_ia.extend([
        "",
        f"## Seguridad ({pisa_res['puntaje_seguridad']}/100) | Examen PISA ({pisa_res['puntaje_pisa']}/100)",
        f"- Pilares OWASP ASVS -> Documentacion: {seg_pilares['documentacion']}/100 | Front: {seg_pilares['front']}/100 | Back: {seg_pilares['back']}/100",
        f"- Criterios PISA aprobados: {pisa_res['aprobadas']}/{pisa_res['total_preguntas']}",
    ])

    lineas_ia.extend(["", "## Mejoras priorizadas"])
    if mejoras:
        for idx, mej in enumerate(mejoras, start=1):
            lineas_ia.append(
                f"{idx}. [{mej['eje']} | +{mej['impacto_puntos']} pts] {mej['titulo']}: {mej['detalle']}"
            )
    else:
        lineas_ia.append("1. Sin hallazgos criticos en los ejes analizados.")

    return {
        "ruta_app": ruta_resuelta,
        "contexto_app": entrada["contexto_app"],
        "alcance": alcance,
        "puntaje_global": puntaje_global,
        "puntaje_back": puntaje_back,
        "puntaje_front": puntaje_front,
        "puntaje_documentacion_y_estructura": puntaje_doc_est,
        "puntaje_originalidad": puntaje_originalidad,
        "puntaje_seguridad": pisa_res["puntaje_seguridad"],
        "seguridad_por_pilar": pisa_res["seguridad_por_pilar"],
        "examen_pisa": pisa_res,
        "desglose": desglose,
        "mejoras_priorizadas": mejoras,
        "texto_para_ia": "\n".join(lineas_ia),
    }


@enrutador.ruta("GET", "/api/codigo/referentes-arquitectura/comparar")
def comparar_referentes_arquitectura_endpoint(
    tipo_proyecto: str = "api_backend",
    escenario: str = "equilibrado",
) -> dict[str, Any]:
    """Compara opciones arquitectonicas para un tipo de proyecto y recomienda la mejor segun escenario."""
    return referentes_arquitectura.comparar_arquitecturas(tipo_proyecto, escenario)


@enrutador.ruta("POST", "/api/codigo/referentes-arquitectura", estado_defecto=201)
def crear_referente_arquitectura_endpoint(datos: dict[str, Any]) -> dict[str, Any]:
    """Registra un nuevo referente de arquitectura (solo estructura y criterios)."""
    entrada = validacion.validar_referente_arquitectura_entrada(datos)
    return {
        "referente": referentes_arquitectura.crear_referencia_arquitectura(
            nombre=entrada["nombre"],
            tipo_proyecto=entrada["tipo_proyecto"],
            patron=entrada["patron"],
            estructura=entrada["estructura"],
            capas=entrada["capas"],
            patrones=entrada["patrones"],
            ventajas=entrada["ventajas"],
            desventajas=entrada["desventajas"],
            cuando_usar=entrada["cuando_usar"],
            etiquetas=entrada["etiquetas"],
        )
    }


@enrutador.ruta("DELETE", "/api/codigo/referentes-arquitectura/{ref_id:int}")
def eliminar_referente_arquitectura_endpoint(ref_id: int) -> dict[str, Any]:
    """Elimina un referente de arquitectura."""
    return referentes_arquitectura.eliminar_referencia_arquitectura(ref_id)


@enrutador.ruta("GET", "/api/codigo/arquetipos")
def obtener_arquetipos_codigo() -> dict[str, Any]:
    """Lista los arquetipos de app generables."""
    return {"arquetipos": generador.listar_arquetipos_app()}


@enrutador.ruta("POST", "/api/codigo/generar")
def generar_app_codigo(datos: dict[str, Any]) -> dict[str, Any]:
    """Genera una app estructurada con plantilla determinista."""
    entrada = validacion.validar_generar_app_entrada(datos)
    return generador.generar_estructura_app(
        nombre=entrada["nombre"],
        ruta_destino=entrada["ruta_destino"],
        arquetipo=entrada["arquetipo"],
        descripcion=entrada["descripcion"],
    )


@enrutador.ruta("POST", "/api/codigo/auto-analizar")
def auto_analizar_codigo(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Modo Automatico: analiza una app y propone faltantes, mejoras y alcance."""
    entrada = validacion.validar_auto_analizar_entrada(datos)
    return inspector_app.analizar_app_automatico(entrada["ruta_app"])


@enrutador.ruta("POST", "/api/codigo/mapa")
def generar_mapa_codigo(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Genera o recupera de cache la cartografia Front <-> API <-> Back <-> SQL de un proyecto."""
    entrada = validacion.validar_mapa_proyecto_entrada(datos)
    return cartografia.generar_mapa_proyecto(
        ruta_app=entrada["ruta_app"] or None,
        filtro=entrada["filtro"],
        forzar=entrada["forzar"],
    )


@enrutador.ruta("POST", "/api/codigo/explorar")
def explorar_proyecto_codigo(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Lista carpetas y archivos de un proyecto para inspeccion en solo lectura."""
    entrada = validacion.validar_explorar_proyecto_entrada(datos)
    return explorador.listar_arbol_proyecto(entrada["ruta_app"], entrada["profundidad"])


@enrutador.ruta("POST", "/api/codigo/leer-archivo")
def leer_archivo_codigo(datos: dict[str, Any]) -> dict[str, Any]:
    """Lee un archivo del proyecto bloqueando rutas sensibles y path traversal."""
    entrada = validacion.validar_leer_archivo_entrada(datos)
    return explorador.leer_archivo_proyecto(entrada["ruta_app"], entrada["ruta_relativa"])


@enrutador.ruta("POST", "/api/sistema/elegir-carpeta")
def elegir_carpeta_sistema(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Abre el selector nativo de carpetas del sistema operativo."""
    entrada = validacion.validar_carpeta_entrada(datos) if datos is not None else {}
    ruta_inicial = entrada.get("ruta") if entrada else None
    return explorador.elegir_carpeta_nativa(ruta_inicial)


@enrutador.ruta("POST", "/api/sistema/validar-carpeta")
def validar_carpeta_sistema(datos: dict[str, Any]) -> dict[str, Any]:
    """Valida si una ruta de carpeta existe en el sistema."""
    entrada = validacion.validar_carpeta_entrada(datos)
    return explorador.validar_carpeta_proyecto(entrada["ruta"])


@enrutador.ruta("GET", "/api/backend/bd")
def inspeccionar_bd_backend() -> dict[str, Any]:
    """Devuelve tablas, columnas y conteo de filas de SQLite."""
    return explorador.inspeccionar_bd_estudio()


@enrutador.ruta("GET", "/api/backend/entorno")
def estado_entorno_backend() -> dict[str, Any]:
    """Devuelve diagnostico tecnico del entorno local sin exponer secretos."""
    return explorador.estado_entorno_tecnico()


@enrutador.ruta("POST", "/api/auditoria/ejecutar")
def ejecutar_auditoria(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Ejecuta la auto-auditoria del estudio o de un proyecto externo."""
    entrada = validacion.validar_auditoria_entrada(datos)
    return auditor.ejecutar_auto_auditoria(
        incluir_ui=entrada["incluir_ui"],
        analizar_con_ia=False,
        ruta_app=entrada["ruta_app"],
        incluir_ui_profunda=entrada["incluir_ui_profunda"],
        url_app=entrada["url_app"],
    )


@enrutador.ruta("POST", "/api/auditoria/ui")
def ejecutar_auditoria_ui(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Ejecuta la auditoria tecnica de UI (CSS muerto, duplicados JSX, paridad, usos y proporciones)."""
    entrada = validacion.validar_auditoria_ui_entrada(datos)
    return auditor_ui_externa.ejecutar_auditoria_ui(
        ruta_app=entrada["ruta_app"],
        url_app=entrada["url_app"],
        incluir_proporciones=entrada["incluir_proporciones"],
    )


@enrutador.ruta("POST", "/api/auditoria/sello")
def ejecutar_auditoria_sello(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Evalua el Sello de Originalidad estatico aplicando exoneraciones de decisiones."""
    entrada = validacion.validar_sello_entrada(datos)
    ruta_limpia = (entrada["ruta_app"] or "").strip()
    ruta_obj = (
        str(Path(ruta_limpia).expanduser().resolve())
        if ruta_limpia
        else str(rutas.RAIZ.resolve())
    )
    resultado = sello.evaluar_sello(
        ruta_obj,
        exoneradas=_obtener_exoneraciones_sello(ruta_obj),
    )
    if entrada.get("guardar_hallazgos"):
        _guardar_hallazgos_sello(ruta_obj, resultado)
    return resultado


@enrutador.ruta("POST", "/api/auditoria/sello-render")
def ejecutar_auditoria_sello_render(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Evalua el Sello de Originalidad sobre un render local en Playwright."""
    entrada = validacion.validar_sello_render_entrada(datos)
    url_app = (entrada.get("url_app") or "").strip()
    if not url_app:
        raise ValueError("url_app es obligatoria para evaluar el sello en render.")
    ruta_limpia = (entrada.get("ruta_app") or "").strip()
    ruta_obj = (
        str(Path(ruta_limpia).expanduser().resolve())
        if ruta_limpia
        else str(rutas.RAIZ.resolve())
    )
    return sello.evaluar_sello_render(
        url_app,
        exoneradas=_obtener_exoneraciones_sello(ruta_obj),
    )


@enrutador.ruta("GET", "/api/mcp/herramientas")
def obtener_herramientas_mcp() -> dict[str, Any]:
    """Lista las herramientas MCP expuestas por Map_Coding."""
    return {"herramientas": servidor_mcp.listar_herramientas_mcp()}


@enrutador.ruta("GET", "/api/mcp/auditoria")
def obtener_auditoria_mcp(limite: int = 50) -> dict[str, Any]:
    """Lista el registro de auditoria de herramientas MCP ejecutadas."""
    return {"auditoria": servidor_mcp.listar_auditoria_herramientas(limite=limite)}


@enrutador.ruta("GET", "/api/mcp/motores")
def listar_motores_mcp_endpoint() -> dict[str, Any]:
    """Lista los motores MCP con su estado activo/desactivado y herramientas."""
    return {"motores": servidor_mcp.listar_motores_mcp()}


@enrutador.ruta("PATCH", "/api/mcp/motores/{motor_id}")
def actualizar_motor_mcp_endpoint(motor_id: str, datos: dict[str, Any]) -> dict[str, Any]:
    """Activa o desactiva un motor MCP."""
    entrada = validacion.validar_motor_mcp_actualizar_entrada(datos)
    return {"motor": servidor_mcp.actualizar_motor_mcp(motor_id, entrada["activo"])}


@enrutador.ruta("GET", "/api/ia/estado")
def obtener_estado_ia_endpoint() -> dict[str, Any]:
    """Devuelve el estado de conexion de clientes MCP y los snippets de configuracion."""
    return {
        **servidor_mcp.obtener_estado_ia(),
        "config_mcp": servidor_mcp.obtener_snippets_mcp(),
    }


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


@enrutador.ruta("GET", "/api/mundo/resumen")
def obtener_resumen_mundo_endpoint(proyecto: str = "") -> dict[str, Any]:
    """Devuelve el resumen agregado del mundo de un proyecto."""
    return resumen.resumen_mundo(_resolver_proyecto_mundo(proyecto))


@enrutador.ruta("GET", "/api/mundo/referentes")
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


@enrutador.ruta("GET", "/api/mundo/documentos")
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


@enrutador.ruta("GET", "/api/mundo/hallazgos")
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


@enrutador.ruta("GET", "/api/mundo/decisiones")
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


@enrutador.ruta("GET", "/api/mundo/propuestas")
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


@enrutador.ruta("DELETE", "/api/mundo/referentes/{item_id:int}")
def eliminar_referente_mundo_endpoint(item_id: int, proyecto: str = "") -> dict[str, Any]:
    """Elimina un referente del mundo del proyecto."""
    return _eliminar_item_mundo(referentes.eliminar_referente, item_id, proyecto, "Referente")


@enrutador.ruta("DELETE", "/api/mundo/documentos/{item_id:int}")
def eliminar_documento_mundo_endpoint(item_id: int, proyecto: str = "") -> dict[str, Any]:
    """Elimina un documento del mundo del proyecto."""
    return _eliminar_item_mundo(documentos.eliminar_documento, item_id, proyecto, "Documento")


@enrutador.ruta("DELETE", "/api/mundo/hallazgos/{item_id:int}")
def eliminar_hallazgo_mundo_endpoint(item_id: int, proyecto: str = "") -> dict[str, Any]:
    """Elimina un hallazgo del mundo del proyecto."""
    return _eliminar_item_mundo(hallazgos.eliminar_hallazgo, item_id, proyecto, "Hallazgo")


@enrutador.ruta("DELETE", "/api/mundo/decisiones/{item_id:int}")
def eliminar_decision_mundo_endpoint(item_id: int, proyecto: str = "") -> dict[str, Any]:
    """Elimina una decision del mundo del proyecto."""
    return _eliminar_item_mundo(decisiones.eliminar_decision, item_id, proyecto, "Decision")


@enrutador.ruta("DELETE", "/api/mundo/propuestas/{item_id:int}")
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


@enrutador.ruta("POST", "/api/inspector-vivo/sesion")
def iniciar_sesion_inspector_vivo(datos: dict[str, Any]) -> dict[str, Any]:
    """Valida una URL local e inicia una sesion de proxy mismo-origen para el inspector."""
    entrada = validacion.validar_inspector_vivo_sesion_entrada(datos)
    url_limpia, puerto = proxy_vivo.registrar_sesion_puerto(entrada["url_app"])
    return {
        "ok": True,
        "url_app": url_limpia,
        "puerto": puerto,
        "url_proxy": f"/api/inspector-vivo/proxy/{puerto}/",
        "url_proxy_target": f"/api/inspector-vivo/proxy/?target={quote(url_limpia, safe='')}",
    }


def _extraer_target_desde_referer(peticion: Peticion) -> str | None:
    """Intenta recuperar el target local desde el header Referer si falta ?target=."""
    referer = peticion.cabecera("referer")
    if not referer:
        return None
    partes_ref = urlsplit(referer)
    match_puerto = re.search(r"/api/inspector-vivo/proxy/(\d+)(?:/|$)", partes_ref.path)
    if match_puerto:
        return proxy_vivo.resolver_url_por_puerto(int(match_puerto.group(1)))
    for clave, valor in (
        par.split("=", 1) for par in partes_ref.query.split("&") if "=" in par
    ):
        if clave == "target":
            return unquote(valor)
    return None


def _ejecutar_proxy_local(
    peticion: Peticion,
    url_base: str,
    ruta: str,
    prefijo_proxy: str,
) -> Respuesta:
    """Reenvia la peticion al servidor local y devuelve la respuesta sin headers de bloqueo."""
    cuerpo = peticion.cuerpo_bytes if peticion.metodo in {"POST", "PUT", "PATCH"} else None
    pares_query = [
        f"{k}={quote(v, safe='')}"
        for k, valores in peticion.query.items()
        for v in valores
        if k != "target"
    ]
    ruta_con_query = f"/{ruta.lstrip('/')}" if ruta else "/"
    if pares_query:
        ruta_con_query = f"{ruta_con_query}?{'&'.join(pares_query)}"

    estado, tipo_contenido, contenido = proxy_vivo.reenviar_peticion_local(
        url_base=url_base,
        ruta=ruta_con_query,
        metodo=peticion.metodo,
        cuerpo=cuerpo,
        cabeceras=dict(peticion.cabeceras),
        prefijo_proxy=prefijo_proxy,
    )
    return Respuesta(estado=estado, cuerpo=contenido, tipo_contenido=tipo_contenido)


_METODOS_PROXY = ("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD")


@enrutador.ruta(_METODOS_PROXY, "/api/inspector-vivo/proxy/{puerto:int}")
@enrutador.ruta(_METODOS_PROXY, "/api/inspector-vivo/proxy/{puerto:int}/")
@enrutador.ruta(_METODOS_PROXY, "/api/inspector-vivo/proxy/{puerto:int}/{ruta:path}")
def proxy_inspector_vivo_puerto(
    peticion: Peticion,
    puerto: int,
    ruta: str = "",
) -> Respuesta:
    """Proxy mismo-origen por puerto para que assets relativos y root-relative carguen directo."""
    target_param = peticion.parametro_query("target")
    url_base = (
        proxy_vivo.validar_url_local(target_param)
        if target_param
        else proxy_vivo.resolver_url_por_puerto(puerto)
    )
    return _ejecutar_proxy_local(
        peticion=peticion,
        url_base=url_base,
        ruta=ruta,
        prefijo_proxy=f"/api/inspector-vivo/proxy/{puerto}/",
    )


@enrutador.ruta(_METODOS_PROXY, "/api/inspector-vivo/proxy")
@enrutador.ruta(_METODOS_PROXY, "/api/inspector-vivo/proxy/")
@enrutador.ruta(_METODOS_PROXY, "/api/inspector-vivo/proxy/{ruta:path}")
def proxy_inspector_vivo_target(
    peticion: Peticion,
    ruta: str = "",
) -> Respuesta:
    """Proxy mismo-origen usando query param ?target=http://localhost:<puerto>."""
    target = peticion.parametro_query("target") or _extraer_target_desde_referer(peticion)
    if not target:
        raise ValueError("Parametro 'target' requerido para el proxy del inspector vivo.")
    url_limpia, puerto = proxy_vivo.registrar_sesion_puerto(target)
    return _ejecutar_proxy_local(
        peticion=peticion,
        url_base=url_limpia,
        ruta=ruta,
        prefijo_proxy=f"/api/inspector-vivo/proxy/{puerto}/",
    )


@enrutador.ruta("POST", "/api/inspector-vivo/cambios")
def generar_cambios_inspector_vivo(datos: dict[str, Any]) -> dict[str, Any]:
    """Genera el bloque estructurado CAMBIOS MAPA con los marcadores del inspector vivo."""
    entrada = validacion.validar_inspector_vivo_cambios_entrada(datos)
    cambios_mapa = proxy_vivo.formatear_cambios_mapa(entrada["url_app"], entrada["marcadores"])
    return {
        "ok": True,
        "cambios_mapa": cambios_mapa,
        "total": len(entrada["marcadores"]),
    }


_HOSTS_LOCALES = {"127.0.0.1", "localhost", "::1"}


def _host_local(valor: str) -> bool:
    """True si 'host[:puerto]' (o una URL) apunta a loopback."""
    destino = urlsplit(valor if "//" in valor else "//" + valor).hostname
    return (destino or "").lower() in _HOSTS_LOCALES


def origen_permitido(cabeceras: Any) -> bool:
    """Defensa contra CSRF y DNS rebinding: el servidor ejecuta builds y lee rutas del disco.

    Exige Host de loopback y, si el navegador manda Origin, que tambien lo sea. Los clientes sin
    Origin (curl, MCP, scripts) pasan; una pagina externa siempre lo manda en POST.
    """
    if not _host_local(cabeceras.get("Host", "")):
        return False
    origen = cabeceras.get("Origin")
    return origen is None or _host_local(origen)


class ManejadorHttp(BaseHTTPRequestHandler):
    """Adaptador HTTP de libreria estandar sobre Enrutador."""

    def _atender_peticion(self) -> None:
        if not origen_permitido(self.headers):
            cuerpo = b'{"error": "Origen no permitido"}'
            self.send_response(403)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(cuerpo)
            return
        partes = urlsplit(self.path)
        query = parse_qs(partes.query, keep_blank_values=True)

        longitud_raw = self.headers.get("Content-Length")
        cuerpo_bytes = b""
        if longitud_raw:
            try:
                longitud = int(longitud_raw)
            except ValueError:
                longitud = 0
            if longitud > 0:
                cuerpo_bytes = self.rfile.read(min(longitud, enrutador.tamano_maximo_cuerpo + 1))

        peticion = Peticion(
            metodo=self.command,
            ruta=partes.path,
            query=query,
            cabeceras=dict(self.headers.items()),
            cuerpo_bytes=cuerpo_bytes,
        )
        respuesta = enrutador.despachar(peticion)

        if isinstance(respuesta.cuerpo, bytes):
            payload = respuesta.cuerpo
        elif isinstance(respuesta.cuerpo, str):
            payload = respuesta.cuerpo.encode("utf-8")
        elif respuesta.cuerpo is None:
            payload = b""
        else:
            payload = json.dumps(respuesta.cuerpo, ensure_ascii=False).encode("utf-8")

        self.send_response(respuesta.estado)
        self.send_header("Content-Type", respuesta.tipo_contenido)
        self.send_header("Content-Length", str(len(payload)))
        for clave, valor in respuesta.cabeceras.items():
            if clave.lower() not in {"content-type", "content-length"}:
                self.send_header(clave, valor)
        self.end_headers()

        if self.command != "HEAD" and payload:
            self.wfile.write(payload)

    def do_GET(self) -> None:
        """Atiende peticiones GET."""
        self._atender_peticion()

    def do_POST(self) -> None:
        """Atiende peticiones POST."""
        self._atender_peticion()

    def do_PUT(self) -> None:
        """Atiende peticiones PUT."""
        self._atender_peticion()

    def do_PATCH(self) -> None:
        """Atiende peticiones PATCH."""
        self._atender_peticion()

    def do_DELETE(self) -> None:
        """Atiende peticiones DELETE."""
        self._atender_peticion()

    def do_OPTIONS(self) -> None:
        """Atiende peticiones OPTIONS."""
        self._atender_peticion()

    def do_HEAD(self) -> None:
        """Atiende peticiones HEAD."""
        self._atender_peticion()


def iniciar_servidor(host: str = "127.0.0.1", puerto: int = 8765) -> None:
    """Inicializa la base de datos y arranca el servidor HTTP multi-hilo solo en loopback."""
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError(f"Host de escucha no permitido (solo loopback local): {host}")
    base_datos.inicializar_bd()
    servidor = ThreadingHTTPServer((host, puerto), ManejadorHttp)
    try:
        servidor.serve_forever()
    finally:
        servidor.server_close()


if __name__ == "__main__":
    iniciar_servidor()
