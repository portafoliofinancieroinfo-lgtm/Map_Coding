"""Rutas HTTP de referentes, templates extraidos, tokens, frontend y documentacion."""

from pathlib import Path
from typing import Any

from Api import validacion
from Api.enrutador import Enrutador, ErrorHttp, Respuesta
from Backend import rutas
from Modulos.Auditoria import auditor_ui_externa
from Modulos.Codigo import (
    inspector_app,
)
from Modulos.Referentes import (
    catalogo_vivo,
    exportador_frameworks,
    ingestor,
    tokens,
)

def sembrar_referentes_base_endpoint() -> dict[str, Any]:
    """Siembra 6 referentes visuales de alta gama de forma idempotente."""
    return ingestor.sembrar_referentes_base()


def obtener_referentes() -> dict[str, Any]:
    """Lista los referentes web registrados."""
    return {"referentes": ingestor.listar_referentes()}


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


def eliminar_referente_endpoint(referente_id: int) -> dict[str, Any]:
    """Elimina un referente web por id."""
    return ingestor.eliminar_referente(referente_id)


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


def ejecutar_analisis_referente(referente_id: int) -> dict[str, Any]:
    """Escanea un referente registrado y actualiza su resumen de tokens."""
    return ingestor.analizar_referente(referente_id)


def listar_templates_extraidos_endpoint() -> dict[str, Any]:
    """Lista los templates extraidos guardados."""
    return {"templates": ingestor.listar_templates_extraidos()}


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


def eliminar_template_extraido_endpoint(template_id: int) -> dict[str, Any]:
    """Elimina un template extraido."""
    return ingestor.eliminar_template_extraido(template_id)


def exportar_template_framework_endpoint(template_id: int, datos: dict[str, Any]) -> dict[str, Any]:
    """Genera estructura de carpetas, archivos e instrucciones en HTML, React, Vue o Svelte."""
    entrada = validacion.validar_exportar_framework_entrada(datos)
    tpl = ingestor.obtener_template_extraido(template_id)
    return exportador_frameworks.exportar_template_framework(tpl, entrada["framework"])


def obtener_tokens_frontend() -> dict[str, Any]:
    """Devuelve los design tokens activos del estudio."""
    return {"tokens": tokens.cargar_tokens_personalizados()}


def guardar_tokens_frontend(datos: dict[str, Any]) -> dict[str, Any]:
    """Guarda design tokens personalizados."""
    payload = datos.get("tokens", datos) if isinstance(datos, dict) else {}
    return {"tokens": tokens.guardar_tokens_personalizados(payload)}


def verificar_contraste_frontend(datos: dict[str, Any]) -> dict[str, Any]:
    """Calcula ratio y cumplimiento WCAG AA/AAA entre dos colores hex."""
    entrada = validacion.validar_contraste_wcag_entrada(datos)
    return tokens.calcular_contraste_wcag(entrada["color_a"], entrada["color_b"])


def exportar_tokens_frontend(datos: dict[str, Any]) -> dict[str, Any]:
    """Exporta tokens en CSS Variables o configuracion Tailwind."""
    entrada = validacion.validar_exportar_tokens_entrada(datos)
    return tokens.exportar_tokens_codigo(entrada["tokens"], entrada["formato"])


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


def obtener_catalogo_frontend(ruta_app: str = "") -> dict[str, Any]:
    """Lista las piezas del catalogo vivo guardadas para el proyecto indicado."""
    return catalogo_vivo.listar_catalogo_proyecto(ruta_app)


def sincronizar_catalogo_frontend(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Escanea componentes UI del proyecto y sincroniza el catalogo vivo."""
    entrada = validacion.validar_catalogo_ruta_entrada(datos)
    return catalogo_vivo.sincronizar_catalogo_proyecto(
        ruta_app=entrada["ruta_app"],
        recalcular_hash=entrada["recalcular_hash"],
    )


def validar_catalogo_frontend(datos: dict[str, Any] | None = None) -> dict[str, Any]:
    """Valida el catalogo vivo contra los archivos origen en disco."""
    entrada = validacion.validar_catalogo_ruta_entrada(datos)
    return catalogo_vivo.validar_catalogo_proyecto(ruta_app=entrada["ruta_app"])


def guardar_pieza_catalogo_frontend(datos: dict[str, Any]) -> dict[str, Any]:
    """Guarda o actualiza HTML snapshot, variantes y dialogos de una pieza."""
    entrada = validacion.validar_catalogo_pieza_entrada(datos)
    return catalogo_vivo.guardar_pieza_catalogo(entrada)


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




def registrar_rutas(enrutador: Enrutador) -> None:
    enrutador.ruta("POST", "/api/referentes/sembrar-base")(sembrar_referentes_base_endpoint)
    enrutador.ruta("GET", "/api/referentes")(obtener_referentes)
    enrutador.ruta("POST", "/api/referentes", estado_defecto=201)(crear_referente)
    enrutador.ruta("PATCH", "/api/referentes/{referente_id:int}")(actualizar_referente_endpoint)
    enrutador.ruta("DELETE", "/api/referentes/{referente_id:int}")(eliminar_referente_endpoint)
    enrutador.ruta("GET", "/api/referentes/capturas/{nombre_archivo}")(obtener_captura_referente)
    enrutador.ruta("POST", "/api/referentes/{referente_id:int}/analizar")(ejecutar_analisis_referente)
    enrutador.ruta("GET", "/api/templates-extraidos")(listar_templates_extraidos_endpoint)
    enrutador.ruta("POST", "/api/templates-extraidos", estado_defecto=201)(crear_template_extraido_endpoint)
    enrutador.ruta("POST", "/api/templates-extraidos/extraer", estado_defecto=201)(extraer_template_endpoint)
    enrutador.ruta("DELETE", "/api/templates-extraidos/{template_id:int}")(eliminar_template_extraido_endpoint)
    enrutador.ruta("POST", "/api/templates-extraidos/{template_id:int}/exportar")(exportar_template_framework_endpoint)
    enrutador.ruta("GET", "/api/frontend/tokens")(obtener_tokens_frontend)
    enrutador.ruta("PUT", "/api/frontend/tokens")(guardar_tokens_frontend)
    enrutador.ruta("POST", "/api/frontend/tokens/contraste")(verificar_contraste_frontend)
    enrutador.ruta("POST", "/api/frontend/tokens/exportar")(exportar_tokens_frontend)
    enrutador.ruta("POST", "/api/frontend/exportar-kit")(exportar_kit_web_frontend)
    enrutador.ruta("POST", "/api/frontend/diseno-optimo")(calcular_diseno_optimo_frontend)
    enrutador.ruta("POST", "/api/frontend/proponer-frontends")(proponer_frontends_endpoint)
    enrutador.ruta("POST", "/api/frontend/analizar-aplicacion")(analizar_aplicacion_frontend)
    enrutador.ruta("GET", "/api/frontend/catalogo")(obtener_catalogo_frontend)
    enrutador.ruta("POST", "/api/frontend/catalogo/sincronizar")(sincronizar_catalogo_frontend)
    enrutador.ruta("POST", "/api/frontend/catalogo/validar")(validar_catalogo_frontend)
    enrutador.ruta("POST", "/api/frontend/catalogo/pieza")(guardar_pieza_catalogo_frontend)
    enrutador.ruta("GET", "/api/documentacion/archivos")(listar_archivos_documentacion)
