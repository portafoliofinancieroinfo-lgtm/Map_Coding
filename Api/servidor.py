"""Servidor HTTP FastAPI de Map_Coding (Documentacion, Front y Back)."""

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
import re
from typing import Any, Literal
from urllib.parse import quote, unquote, urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from Backend import base_datos, rutas
from Modulos.Auditoria import auditor, auditor_ui_externa, examen_pisa
from Modulos.Codigo import (
    cartografia,
    explorador,
    generador,
    inspector_app,
    referentes_arquitectura,
)
from Modulos.Mcp import servidor_mcp
from Modulos.Referentes import (
    catalogo_vivo,
    exportador_frameworks,
    ingestor,
    proxy_vivo,
    tokens,
)


@asynccontextmanager
async def ciclo_vida(_app: FastAPI):
    """Inicializa directorios y base SQLite al arrancar el servidor."""
    base_datos.inicializar_bd()
    yield


app = FastAPI(
    title="Map_Coding API",
    version="0.2.0",
    lifespan=ciclo_vida,
)

# Defensa contra DNS rebinding: solo Host local ("testserver" es el del TestClient).
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ValueError)
async def _valor_invalido(_peticion: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(LookupError)
@app.exception_handler(FileNotFoundError)
async def _no_encontrado(_peticion: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(RuntimeError)
async def _servicio_no_disponible(_peticion: Request, exc: RuntimeError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc)})


class ReferenteEntrada(BaseModel):
    nombre: str = Field(..., min_length=1)
    origen: str = Field(..., min_length=1)
    tipo: str = Field(default="local")
    etiquetas: list[str] = Field(default_factory=list)
    contexto_app: str = Field(default="general")
    auto_extraer: bool = Field(default=True)


class ReferenteActualizarEntrada(BaseModel):
    guardado: bool | None = Field(default=None)
    etiquetas: list[str] | None = Field(default=None)
    contexto_app: str | None = Field(default=None)


class TemplateExtraidoEntrada(BaseModel):
    nombre: str = Field(..., min_length=1)
    fuente_url: str = Field(default="")
    licencia: str = Field(default="Por verificar")
    etiquetas: list[str] = Field(default_factory=list)
    html: str = Field(default="")
    css: str = Field(default="")
    js: str = Field(default="")
    assets: list[dict[str, str]] = Field(default_factory=list)
    tokens: dict[str, Any] = Field(default_factory=dict)
    componentes: list[dict[str, Any]] = Field(default_factory=list)


class TemplateExtraerEntrada(BaseModel):
    origen: str = Field(..., min_length=1)
    nombre: str = Field(default="")
    licencia: str = Field(default="Por verificar")
    etiquetas: list[str] = Field(default_factory=list)


class ExportarFrameworkEntrada(BaseModel):
    framework: str = Field(..., min_length=1)


class ContrasteWcagEntrada(BaseModel):
    color_a: str = Field(..., min_length=3)
    color_b: str = Field(..., min_length=3)


class ExportarTokensEntrada(BaseModel):
    formato: Literal["css", "tailwind"] = Field(default="css")
    tokens: dict[str, Any] | None = Field(default=None)


class AnalizarAplicacionFrontendEntrada(BaseModel):
    ruta_app: str = Field(default="")
    contexto_app: str = Field(default="")


class CatalogoRutaEntrada(BaseModel):
    ruta_app: str = Field(default="")
    recalcular_hash: bool = Field(default=False)


class CatalogoPiezaEntrada(BaseModel):
    id: str | None = Field(default=None)
    ruta_app: str = Field(default="")
    tipo: Literal["objeto", "pantalla"] | None = Field(default=None)
    nombre: str | None = Field(default=None)
    grupo: str | None = Field(default=None)
    archivo_origen: str | None = Field(default=None)
    html_snapshot: str | None = Field(default=None)
    variantes: list[Any] | None = Field(default=None)
    dialogos: list[Any] | None = Field(default=None)


class MotorMcpActualizarEntrada(BaseModel):
    activo: bool


class CarpetaEntrada(BaseModel):
    ruta: str = Field(default="")


class ReferenteArquitecturaEntrada(BaseModel):
    nombre: str = Field(..., min_length=1)
    tipo_proyecto: str = Field(..., min_length=1)
    patron: str = Field(..., min_length=1)
    estructura: list[str] = Field(default_factory=list)
    capas: list[str] = Field(default_factory=list)
    patrones: list[str] = Field(default_factory=list)
    ventajas: list[str] = Field(default_factory=list)
    desventajas: list[str] = Field(default_factory=list)
    cuando_usar: str = Field(default="")
    etiquetas: list[str] = Field(default_factory=list)


class GenerarAppEntrada(BaseModel):
    nombre: str = Field(..., min_length=1)
    ruta_destino: str = Field(..., min_length=1)
    arquetipo: str = Field(default="fullstack-modular")
    descripcion: str = Field(default="")


class AuditoriaEntrada(BaseModel):
    incluir_ui: bool = Field(default=True)
    ruta_app: str | None = Field(default=None)
    incluir_ui_profunda: bool = Field(default=False)
    url_app: str | None = Field(default=None)

    @field_validator("url_app")
    @classmethod
    def _validar_url_app(cls, valor: str | None) -> str | None:
        return auditor_ui_externa.validar_url_local(valor)


class AuditoriaUiEntrada(BaseModel):
    ruta_app: str | None = Field(default=None)
    url_app: str | None = Field(default=None)
    incluir_proporciones: bool = Field(default=False)

    @field_validator("url_app")
    @classmethod
    def _validar_url_app(cls, valor: str | None) -> str | None:
        return auditor_ui_externa.validar_url_local(valor)


class ExplorarProyectoEntrada(BaseModel):
    ruta_app: str | None = Field(default=None)
    profundidad: int = Field(default=3, ge=1, le=5)


class LeerArchivoEntrada(BaseModel):
    ruta_app: str | None = Field(default=None)
    ruta_relativa: str = Field(..., min_length=1)


class AutoAnalizarEntrada(BaseModel):
    ruta_app: str | None = Field(default=None)


class MapaProyectoEntrada(BaseModel):
    ruta_app: str = Field(default="")
    filtro: str = Field(default="")
    forzar: bool = Field(default=False)


class DiagnosticarEstructuraEntrada(BaseModel):
    ruta_app: str = Field(default="")
    patron_objetivo: str = Field(default="monolito_modular")


class PuntajeProyectoEntrada(BaseModel):
    ruta_app: str = Field(default="")
    patron_objetivo: str = Field(default="monolito_modular")
    contexto_app: str = Field(default="herramienta_dev")
    alcance: list[str] | None = Field(default=None)


class DisenoOptimoEntrada(BaseModel):
    contexto_app: str = Field(default="herramienta_dev")


class ProponerFrontendsEntrada(BaseModel):
    ruta_app: str = Field(default="")
    contexto_app: str = Field(default="herramienta_dev")
    nombre_app: str = Field(default="")


class InspectorVivoSesionEntrada(BaseModel):
    url_app: str = Field(..., min_length=1)


class InspectorVivoCambiosEntrada(BaseModel):
    url_app: str = Field(..., min_length=1)
    marcadores: list[dict[str, Any]] = Field(default_factory=list)


@app.get("/api/salud")
def obtener_salud() -> dict[str, Any]:
    """Verifica el estado del servidor de Map_Coding."""
    return {
        "estado": "ok",
        "servicio": "Map_Coding",
    }


@app.post("/api/referentes/sembrar-base")
def sembrar_referentes_base_endpoint() -> dict[str, Any]:
    """Siembra 6 referentes visuales de alta gama de forma idempotente."""
    return ingestor.sembrar_referentes_base()


@app.get("/api/referentes")
def obtener_referentes() -> dict[str, Any]:
    """Lista los referentes web registrados."""
    return {"referentes": ingestor.listar_referentes()}


@app.post("/api/referentes", status_code=201)
def crear_referente(datos: ReferenteEntrada) -> dict[str, Any]:
    """Registra un nuevo referente web local o remoto y ejecuta analisis/extraccion automatica."""
    referente = ingestor.registrar_referente(
        nombre=datos.nombre,
        origen=datos.origen,
        tipo=datos.tipo,
        etiquetas=datos.etiquetas,
        contexto_app=datos.contexto_app,
    )
    template_extraido: dict[str, Any] | None = None
    aviso_extraccion: str | None = None

    if datos.auto_extraer:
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


@app.patch("/api/referentes/{referente_id}")
def actualizar_referente_endpoint(referente_id: int, datos: ReferenteActualizarEntrada) -> dict[str, Any]:
    """Actualiza estado guardado, etiquetas y contexto_app de un referente web."""
    return {
        "referente": ingestor.actualizar_referente(
            referente_id=referente_id,
            guardado=datos.guardado,
            etiquetas=datos.etiquetas,
            contexto_app=datos.contexto_app,
        )
    }


@app.delete("/api/referentes/{referente_id}")
def eliminar_referente_endpoint(referente_id: int) -> dict[str, Any]:
    """Elimina un referente web por id."""
    return ingestor.eliminar_referente(referente_id)


@app.get("/api/referentes/capturas/{nombre_archivo}")
def obtener_captura_referente(nombre_archivo: str) -> FileResponse:
    """Sirve la captura PNG de un referente o template validando que no escape de CAPTURAS_REFERENTES."""
    if not nombre_archivo or Path(nombre_archivo).name != nombre_archivo:
        raise HTTPException(status_code=400, detail="Nombre de captura invalido")
    carpeta_base = rutas.CAPTURAS_REFERENTES.resolve()
    ruta_objetivo = (carpeta_base / nombre_archivo).resolve()
    if ruta_objetivo.parent != carpeta_base:
        raise HTTPException(status_code=400, detail="Ruta de captura no permitida")
    if not ruta_objetivo.is_file():
        raise HTTPException(status_code=404, detail="Captura no encontrada")
    return FileResponse(path=ruta_objetivo, media_type="image/png", filename=ruta_objetivo.name)


@app.post("/api/referentes/{referente_id}/analizar")
def ejecutar_analisis_referente(referente_id: int) -> dict[str, Any]:
    """Escanea un referente registrado y actualiza su resumen de tokens."""
    return ingestor.analizar_referente(referente_id)


@app.get("/api/templates-extraidos")
def listar_templates_extraidos_endpoint() -> dict[str, Any]:
    """Lista los templates extraidos guardados."""
    return {"templates": ingestor.listar_templates_extraidos()}


@app.post("/api/templates-extraidos", status_code=201)
def crear_template_extraido_endpoint(datos: TemplateExtraidoEntrada) -> dict[str, Any]:
    """Guarda manualmente un template extraido completo."""
    tpl = ingestor.crear_template_extraido(
        nombre=datos.nombre,
        fuente_url=datos.fuente_url,
        licencia=datos.licencia,
        etiquetas=datos.etiquetas,
        html=datos.html,
        css=datos.css,
        js=datos.js,
        assets=datos.assets,
        tokens=datos.tokens,
        componentes=datos.componentes,
    )
    return {"template": tpl}


@app.post("/api/templates-extraidos/extraer", status_code=201)
def extraer_template_endpoint(datos: TemplateExtraerEntrada) -> dict[str, Any]:
    """Extrae HTML, CSS, JS, assets, tokens y componentes desde una URL o carpeta local."""
    tpl = ingestor.extraer_y_guardar_template(
        origen=datos.origen,
        nombre=datos.nombre,
        licencia=datos.licencia,
        etiquetas=datos.etiquetas,
    )
    return {"template": tpl}


@app.delete("/api/templates-extraidos/{template_id}")
def eliminar_template_extraido_endpoint(template_id: int) -> dict[str, Any]:
    """Elimina un template extraido."""
    return ingestor.eliminar_template_extraido(template_id)


@app.post("/api/templates-extraidos/{template_id}/exportar")
def exportar_template_framework_endpoint(template_id: int, datos: ExportarFrameworkEntrada) -> dict[str, Any]:
    """Genera estructura de carpetas, archivos e instrucciones en HTML, React, Vue o Svelte."""
    tpl = ingestor.obtener_template_extraido(template_id)
    return exportador_frameworks.exportar_template_framework(tpl, datos.framework)


@app.get("/api/frontend/tokens")
def obtener_tokens_frontend() -> dict[str, Any]:
    """Devuelve los design tokens activos del estudio."""
    return {"tokens": tokens.cargar_tokens_personalizados()}


@app.put("/api/frontend/tokens")
def guardar_tokens_frontend(datos: dict[str, Any]) -> dict[str, Any]:
    """Guarda design tokens personalizados."""
    payload = datos.get("tokens", datos) if isinstance(datos, dict) else {}
    return {"tokens": tokens.guardar_tokens_personalizados(payload)}


@app.post("/api/frontend/tokens/contraste")
def verificar_contraste_frontend(datos: ContrasteWcagEntrada) -> dict[str, Any]:
    """Calcula ratio y cumplimiento WCAG AA/AAA entre dos colores hex."""
    return tokens.calcular_contraste_wcag(datos.color_a, datos.color_b)


@app.post("/api/frontend/tokens/exportar")
def exportar_tokens_frontend(datos: ExportarTokensEntrada) -> dict[str, Any]:
    """Exporta tokens en CSS Variables o configuracion Tailwind."""
    return tokens.exportar_tokens_codigo(datos.tokens, datos.formato)


@app.post("/api/frontend/exportar-kit")
def exportar_kit_web_frontend(datos: dict[str, Any]) -> dict[str, Any]:
    """Exporta tokens.css y tailwind.tokens.json en la carpeta destino indicada."""
    ruta_raw = str((datos or {}).get("ruta_destino") or "").strip()
    if not ruta_raw:
        raise ValueError("Debes indicar una carpeta destino valida.")
    destino = Path(ruta_raw).expanduser().resolve()
    if any(parte in {".git", ".venv", "node_modules"} for parte in destino.parts):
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


@app.post("/api/frontend/diseno-optimo")
def calcular_diseno_optimo_frontend(datos: DisenoOptimoEntrada | None = None) -> dict[str, Any]:
    """Interpola paleta WCAG, tipografia y layout optimos a partir de referentes del contexto."""
    datos = datos or DisenoOptimoEntrada()
    referentes = ingestor.listar_referentes()
    tokens_actuales = tokens.cargar_tokens_personalizados()
    return tokens.interpolar_diseno_optimo(
        contexto_app=datos.contexto_app,
        referentes=referentes,
        tokens_actuales=tokens_actuales,
    )


@app.post("/api/frontend/proponer-frontends")
def proponer_frontends_endpoint(datos: ProponerFrontendsEntrada | None = None) -> dict[str, Any]:
    """Genera 3 propuestas de frontend interactivas basadas en referentes reales."""
    datos = datos or ProponerFrontendsEntrada()
    ruta_limpia = (datos.ruta_app or "").strip()
    nombre = (datos.nombre_app or "").strip() or (Path(ruta_limpia).name if ruta_limpia else "MiApp")
    referentes = ingestor.listar_referentes()
    return tokens.proponer_frontends_interactivos(
        contexto_app=datos.contexto_app,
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


@app.post("/api/frontend/analizar-aplicacion")
def analizar_aplicacion_frontend(datos: AnalizarAplicacionFrontendEntrada | None = None) -> dict[str, Any]:
    """Analiza una aplicacion local y devuelve acciones, componentes y diseno recomendado."""
    datos = datos or AnalizarAplicacionFrontendEntrada()
    analisis = inspector_app.analizar_app_automatico(datos.ruta_app, usar_ia=False)
    ui = auditor_ui_externa.ejecutar_auditoria_ui(datos.ruta_app or None, incluir_proporciones=False)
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
        ingestor.normalizar_contexto_app(datos.contexto_app)
        if datos.contexto_app.strip()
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


@app.get("/api/frontend/catalogo")
def obtener_catalogo_frontend(ruta_app: str = "") -> dict[str, Any]:
    """Lista las piezas del catalogo vivo guardadas para el proyecto indicado."""
    return catalogo_vivo.listar_catalogo_proyecto(ruta_app)


@app.post("/api/frontend/catalogo/sincronizar")
def sincronizar_catalogo_frontend(datos: CatalogoRutaEntrada | None = None) -> dict[str, Any]:
    """Escanea componentes UI del proyecto y sincroniza el catalogo vivo."""
    ruta_app = datos.ruta_app if datos is not None else ""
    recalcular_hash = datos.recalcular_hash if datos is not None else False
    return catalogo_vivo.sincronizar_catalogo_proyecto(
        ruta_app=ruta_app,
        recalcular_hash=recalcular_hash,
    )


@app.post("/api/frontend/catalogo/validar")
def validar_catalogo_frontend(datos: CatalogoRutaEntrada | None = None) -> dict[str, Any]:
    """Valida el catalogo vivo contra los archivos origen en disco."""
    ruta_app = datos.ruta_app if datos is not None else ""
    return catalogo_vivo.validar_catalogo_proyecto(ruta_app=ruta_app)


@app.post("/api/frontend/catalogo/pieza")
def guardar_pieza_catalogo_frontend(datos: CatalogoPiezaEntrada) -> dict[str, Any]:
    """Guarda o actualiza HTML snapshot, variantes y dialogos de una pieza."""
    return catalogo_vivo.guardar_pieza_catalogo(datos.model_dump(exclude_none=True))


@app.get("/api/documentacion/archivos")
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


@app.get("/api/codigo/referentes-arquitectura")
def listar_referentes_arquitectura_endpoint(tipo_proyecto: str | None = None) -> dict[str, Any]:
    """Lista referentes de arquitectura de codigo (sin codigo fuente completo)."""
    return {
        "referentes": referentes_arquitectura.listar_referentes_arquitectura(tipo_proyecto),
        "tipos_proyecto": list(referentes_arquitectura.TIPOS_PROYECTO),
        "escenarios": list(referentes_arquitectura.ESCENARIOS),
    }


@app.get("/api/codigo/estandares-documentacion")
def listar_estandares_documentacion_endpoint() -> dict[str, Any]:
    """Lista los estandares de documentacion tecnica soportados."""
    return {"estandares": referentes_arquitectura.listar_estandares_documentacion()}


@app.post("/api/codigo/diagnosticar-estructura")
def diagnosticar_estructura_endpoint(datos: DiagnosticarEstructuraEntrada | None = None) -> dict[str, Any]:
    """Diagnostica carpetas y documentacion del proyecto frente a un patron objetivo."""
    datos = datos or DiagnosticarEstructuraEntrada()
    return referentes_arquitectura.diagnosticar_estructura_proyecto(
        ruta_app=datos.ruta_app or None,
        patron_objetivo=datos.patron_objetivo,
    )


def _normalizar_alcance_puntaje(alcance: list[str] | None) -> list[str]:
    """Valida y normaliza los ejes solicitados para el scorecard del proyecto."""
    ejes_default = ["documentacion", "front", "back"]
    if alcance is None:
        return ejes_default
    normalizados: list[str] = []
    vistos: set[str] = set()
    for item in alcance:
        eje = str(item or "").strip().lower()
        if not eje:
            continue
        if eje not in {"documentacion", "front", "back"}:
            raise HTTPException(
                status_code=400,
                detail=f"Eje de alcance no valido: '{item}'. Usa: documentacion, front, back.",
            )
        if eje not in vistos:
            vistos.add(eje)
            normalizados.append(eje)
    return normalizados or ejes_default


@app.post("/api/codigo/puntaje-proyecto")
def puntaje_proyecto_endpoint(datos: PuntajeProyectoEntrada | None = None) -> dict[str, Any]:
    """Calcula el scorecard unificado por alcance (documentacion, front, back) y mejoras priorizadas."""
    datos = datos or PuntajeProyectoEntrada()
    alcance = _normalizar_alcance_puntaje(datos.alcance)
    ruta_limpia = (datos.ruta_app or "").strip()
    ruta_objetivo = ruta_limpia or None
    ruta_resuelta = (
        str(Path(ruta_limpia).expanduser().resolve())
        if ruta_limpia
        else str(rutas.RAIZ.resolve())
    )

    puntaje_back: int | None = None
    puntaje_front: int | None = None
    puntaje_doc_est: int | None = None
    desglose: dict[str, Any] = {}
    mejoras: list[dict[str, Any]] = []
    lineas_ia: list[str] = [
        "# Scorecard de Proyecto",
        f"- Ruta: {ruta_resuelta}",
        f"- Alcance: {', '.join(alcance)}",
        f"- Contexto visual: {datos.contexto_app}",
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

        analisis_app = inspector_app.analizar_app_automatico(ruta_limpia, usar_ia=False)
        stack_app = [str(s) for s in (analisis_app.get("stack") or [])]
        tipo_proyecto_app = inspector_app.clasificar_tipo_proyecto(stack_app)
        contexto_efectivo = (
            ingestor.normalizar_contexto_app(datos.contexto_app)
            if datos.contexto_app.strip()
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
            patron_objetivo=datos.patron_objetivo,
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

    pesos = {"back": 0.35, "front": 0.35, "documentacion": 0.30}
    puntajes_eje = {
        "back": puntaje_back,
        "front": puntaje_front,
        "documentacion": puntaje_doc_est,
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
        "contexto_app": datos.contexto_app,
        "alcance": alcance,
        "puntaje_global": puntaje_global,
        "puntaje_back": puntaje_back,
        "puntaje_front": puntaje_front,
        "puntaje_documentacion_y_estructura": puntaje_doc_est,
        "puntaje_seguridad": pisa_res["puntaje_seguridad"],
        "seguridad_por_pilar": pisa_res["seguridad_por_pilar"],
        "examen_pisa": pisa_res,
        "desglose": desglose,
        "mejoras_priorizadas": mejoras,
        "texto_para_ia": "\n".join(lineas_ia),
    }


@app.get("/api/codigo/referentes-arquitectura/comparar")
def comparar_referentes_arquitectura_endpoint(
    tipo_proyecto: str = "api_backend",
    escenario: str = "equilibrado",
) -> dict[str, Any]:
    """Compara opciones arquitectonicas para un tipo de proyecto y recomienda la mejor segun escenario."""
    return referentes_arquitectura.comparar_arquitecturas(tipo_proyecto, escenario)


@app.post("/api/codigo/referentes-arquitectura", status_code=201)
def crear_referente_arquitectura_endpoint(datos: ReferenteArquitecturaEntrada) -> dict[str, Any]:
    """Registra un nuevo referente de arquitectura (solo estructura y criterios)."""
    return {
        "referente": referentes_arquitectura.crear_referencia_arquitectura(
            nombre=datos.nombre,
            tipo_proyecto=datos.tipo_proyecto,
            patron=datos.patron,
            estructura=datos.estructura,
            capas=datos.capas,
            patrones=datos.patrones,
            ventajas=datos.ventajas,
            desventajas=datos.desventajas,
            cuando_usar=datos.cuando_usar,
            etiquetas=datos.etiquetas,
        )
    }


@app.delete("/api/codigo/referentes-arquitectura/{ref_id}")
def eliminar_referente_arquitectura_endpoint(ref_id: int) -> dict[str, Any]:
    """Elimina un referente de arquitectura."""
    return referentes_arquitectura.eliminar_referencia_arquitectura(ref_id)


@app.get("/api/codigo/arquetipos")
def obtener_arquetipos_codigo() -> dict[str, Any]:
    """Lista los arquetipos de app generables."""
    return {"arquetipos": generador.listar_arquetipos_app()}


@app.post("/api/codigo/generar")
def generar_app_codigo(datos: GenerarAppEntrada) -> dict[str, Any]:
    """Genera una app estructurada con plantilla determinista."""
    return generador.generar_estructura_app(
        nombre=datos.nombre,
        ruta_destino=datos.ruta_destino,
        arquetipo=datos.arquetipo,
        descripcion=datos.descripcion,
    )


@app.post("/api/codigo/auto-analizar")
def auto_analizar_codigo(datos: AutoAnalizarEntrada | None = None) -> dict[str, Any]:
    """Modo Automatico: analiza una app y propone faltantes, mejoras y alcance."""
    datos = datos or AutoAnalizarEntrada()
    return inspector_app.analizar_app_automatico(datos.ruta_app, usar_ia=False)


@app.post("/api/codigo/mapa")
def generar_mapa_codigo(datos: MapaProyectoEntrada | None = None) -> dict[str, Any]:
    """Genera o recupera de cache la cartografia Front <-> API <-> Back <-> SQL de un proyecto."""
    datos = datos or MapaProyectoEntrada()
    return cartografia.generar_mapa_proyecto(
        ruta_app=datos.ruta_app or None,
        filtro=datos.filtro,
        forzar=datos.forzar,
    )


@app.post("/api/codigo/explorar")
def explorar_proyecto_codigo(datos: ExplorarProyectoEntrada | None = None) -> dict[str, Any]:
    """Lista carpetas y archivos de un proyecto para inspeccion en solo lectura."""
    datos = datos or ExplorarProyectoEntrada()
    return explorador.listar_arbol_proyecto(datos.ruta_app, datos.profundidad)


@app.post("/api/codigo/leer-archivo")
def leer_archivo_codigo(datos: LeerArchivoEntrada) -> dict[str, Any]:
    """Lee un archivo del proyecto bloqueando rutas sensibles y path traversal."""
    return explorador.leer_archivo_proyecto(datos.ruta_app, datos.ruta_relativa)


@app.post("/api/sistema/elegir-carpeta")
async def elegir_carpeta_sistema(datos: CarpetaEntrada | None = None) -> dict[str, Any]:
    """Abre el selector nativo de carpetas del sistema operativo."""
    ruta_inicial = datos.ruta if datos else None
    return await asyncio.to_thread(explorador.elegir_carpeta_nativa, ruta_inicial)


@app.post("/api/sistema/validar-carpeta")
def validar_carpeta_sistema(datos: CarpetaEntrada) -> dict[str, Any]:
    """Valida si una ruta de carpeta existe en el sistema."""
    return explorador.validar_carpeta_proyecto(datos.ruta)


@app.get("/api/backend/bd")
def inspeccionar_bd_backend() -> dict[str, Any]:
    """Devuelve tablas, columnas y conteo de filas de SQLite."""
    return explorador.inspeccionar_bd_estudio()


@app.get("/api/backend/entorno")
def estado_entorno_backend() -> dict[str, Any]:
    """Devuelve diagnostico tecnico del entorno local sin exponer secretos."""
    return explorador.estado_entorno_tecnico()


@app.post("/api/auditoria/ejecutar")
def ejecutar_auditoria(datos: AuditoriaEntrada | None = None) -> dict[str, Any]:
    """Ejecuta la auto-auditoria del estudio o de un proyecto externo."""
    datos = datos or AuditoriaEntrada()
    return auditor.ejecutar_auto_auditoria(
        incluir_ui=datos.incluir_ui,
        analizar_con_ia=False,
        ruta_app=datos.ruta_app,
        incluir_ui_profunda=datos.incluir_ui_profunda,
        url_app=datos.url_app,
    )


@app.post("/api/auditoria/ui")
def ejecutar_auditoria_ui(datos: AuditoriaUiEntrada | None = None) -> dict[str, Any]:
    """Ejecuta la auditoria tecnica de UI (CSS muerto, duplicados JSX, paridad, usos y proporciones)."""
    datos = datos or AuditoriaUiEntrada()
    return auditor_ui_externa.ejecutar_auditoria_ui(
        ruta_app=datos.ruta_app,
        url_app=datos.url_app,
        incluir_proporciones=datos.incluir_proporciones,
    )


@app.get("/api/mcp/herramientas")
def obtener_herramientas_mcp() -> dict[str, Any]:
    """Lista las herramientas MCP expuestas por Map_Coding."""
    return {"herramientas": servidor_mcp.listar_herramientas_mcp()}


@app.get("/api/mcp/auditoria")
def obtener_auditoria_mcp(limite: int = 50) -> dict[str, Any]:
    """Lista el registro de auditoria de herramientas MCP ejecutadas."""
    return {"auditoria": servidor_mcp.listar_auditoria_herramientas(limite=limite)}


@app.get("/api/mcp/motores")
def listar_motores_mcp_endpoint() -> dict[str, Any]:
    """Lista los motores MCP con su estado activo/desactivado y herramientas."""
    return {"motores": servidor_mcp.listar_motores_mcp()}


@app.patch("/api/mcp/motores/{motor_id}")
def actualizar_motor_mcp_endpoint(motor_id: str, datos: MotorMcpActualizarEntrada) -> dict[str, Any]:
    """Activa o desactiva un motor MCP."""
    return {"motor": servidor_mcp.actualizar_motor_mcp(motor_id, datos.activo)}


def _registrar_herramientas_mcp_estudio() -> None:
    """Conecta los ejecutores reales de Map_Coding al registro MCP."""
    servidor_mcp.registrar_ejecutores_mcp(
        {
            "analizar_referente": lambda args: ingestor.analizar_referente(
                int(args["referente_id"])
            ),
            "generar_app_estructurada": lambda args: generar_app_codigo(
                GenerarAppEntrada(**args)
            ),
            "analizar_app_automatico": lambda args: auto_analizar_codigo(
                AutoAnalizarEntrada(**args)
            ),
            "generar_mapa_proyecto": lambda args: generar_mapa_codigo(
                MapaProyectoEntrada(**args)
            ),
            "auditar_estudio": lambda args: ejecutar_auditoria(
                AuditoriaEntrada(**args)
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
        }
    )


_registrar_herramientas_mcp_estudio()


@app.post("/api/inspector-vivo/sesion")
def iniciar_sesion_inspector_vivo(datos: InspectorVivoSesionEntrada) -> dict[str, Any]:
    """Valida una URL local e inicia una sesion de proxy mismo-origen para el inspector."""
    url_limpia, puerto = proxy_vivo.registrar_sesion_puerto(datos.url_app)
    return {
        "ok": True,
        "url_app": url_limpia,
        "puerto": puerto,
        "url_proxy": f"/api/inspector-vivo/proxy/{puerto}/",
        "url_proxy_target": f"/api/inspector-vivo/proxy/?target={quote(url_limpia, safe='')}",
    }


def _extraer_target_desde_referer(request: Request) -> str | None:
    """Intenta recuperar el target local desde el header Referer si falta ?target=."""
    referer = request.headers.get("referer", "")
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


async def _ejecutar_proxy_local(
    request: Request,
    url_base: str,
    ruta: str,
    prefijo_proxy: str,
) -> Response:
    """Reenvia la peticion al servidor local y devuelve la respuesta sin headers de bloqueo."""
    cuerpo = await request.body() if request.method in {"POST", "PUT", "PATCH"} else None
    pares_query = [
        f"{k}={quote(v, safe='')}"
        for k, v in request.query_params.multi_items()
        if k != "target"
    ]
    ruta_con_query = f"/{ruta.lstrip('/')}" if ruta else "/"
    if pares_query:
        ruta_con_query = f"{ruta_con_query}?{'&'.join(pares_query)}"

    estado, tipo_contenido, contenido = proxy_vivo.reenviar_peticion_local(
        url_base=url_base,
        ruta=ruta_con_query,
        metodo=request.method,
        cuerpo=cuerpo,
        cabeceras=dict(request.headers),
        prefijo_proxy=prefijo_proxy,
    )
    return Response(content=contenido, status_code=estado, media_type=tipo_contenido)


@app.api_route(
    "/api/inspector-vivo/proxy/{puerto:int}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
)
@app.api_route(
    "/api/inspector-vivo/proxy/{puerto:int}/{ruta:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
)
async def proxy_inspector_vivo_puerto(
    request: Request,
    puerto: int,
    ruta: str = "",
) -> Response:
    """Proxy mismo-origen por puerto para que assets relativos y root-relative carguen directo."""
    target_param = request.query_params.get("target")
    url_base = (
        proxy_vivo.validar_url_local(target_param)
        if target_param
        else proxy_vivo.resolver_url_por_puerto(puerto)
    )
    return await _ejecutar_proxy_local(
        request=request,
        url_base=url_base,
        ruta=ruta,
        prefijo_proxy=f"/api/inspector-vivo/proxy/{puerto}/",
    )


@app.api_route(
    "/api/inspector-vivo/proxy",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
)
@app.api_route(
    "/api/inspector-vivo/proxy/{ruta:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
)
async def proxy_inspector_vivo_target(
    request: Request,
    ruta: str = "",
) -> Response:
    """Proxy mismo-origen usando query param ?target=http://localhost:<puerto>."""
    target = request.query_params.get("target") or _extraer_target_desde_referer(request)
    if not target:
        raise ValueError("Parametro 'target' requerido para el proxy del inspector vivo.")
    url_limpia, puerto = proxy_vivo.registrar_sesion_puerto(target)
    return await _ejecutar_proxy_local(
        request=request,
        url_base=url_limpia,
        ruta=ruta,
        prefijo_proxy=f"/api/inspector-vivo/proxy/{puerto}/",
    )


@app.post("/api/inspector-vivo/cambios")
def generar_cambios_inspector_vivo(datos: InspectorVivoCambiosEntrada) -> dict[str, Any]:
    """Genera el bloque estructurado CAMBIOS MAPA con los marcadores del inspector vivo."""
    cambios_mapa = proxy_vivo.formatear_cambios_mapa(datos.url_app, datos.marcadores)
    return {
        "ok": True,
        "cambios_mapa": cambios_mapa,
        "total": len(datos.marcadores),
    }


_dir_ui_dist = rutas.RAIZ / "Ui" / "dist"
if _dir_ui_dist.is_dir():
    app.mount("/", StaticFiles(directory=str(_dir_ui_dist), html=True), name="ui_estatica")
