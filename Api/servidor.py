"""Servidor HTTP FastAPI de Map_Studio."""

import asyncio
from contextlib import asynccontextmanager
import json
from pathlib import Path
import re
from typing import Any, Literal
from urllib.parse import quote, urlsplit
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from Backend.formatos import FORMATOS_REDES
from Backend import base_datos, cola_gpu, colores, configuracion, rutas
from Modulos.Auditoria import auditor, auditor_ui_externa
from Modulos.Codigo import (
    agente_stream,
    asistente_router,
    cartografia,
    explorador,
    generador,
    historial_chat,
    inspector_app,
    orquestador_swarm,
    proveedores_ia,
    refinador_prompts,
    referentes_arquitectura,
    skills_catalogo,
)
from Modulos.Diseno import gestor_plantillas, marcas_piezas, tendencias_redes, tokens
from Modulos.Flujos import kanban
from Modulos.Ia import motores
from Modulos.Mcp import servidor_mcp
from Modulos.Multimedia import generador_visual, procesador
from Modulos.Publicacion import canales
from Modulos.Redaccion import cliente_ollama
from Modulos.Referentes import catalogo_vivo, exportador_frameworks, ingestor, proxy_vivo
from Modulos.Render import exportador


@asynccontextmanager
async def ciclo_vida(_app: FastAPI):
    """Inicializa directorios y base SQLite al arrancar el servidor."""
    base_datos.inicializar_bd()
    yield


app = FastAPI(
    title="Map_Studio API",
    version="0.1.0",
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


class ReferenteActualizarEntrada(BaseModel):
    guardado: bool | None = Field(default=None)
    etiquetas: list[str] | None = Field(default=None)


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


class TareaEntrada(BaseModel):
    titulo: str = Field(..., min_length=1)
    descripcion: str = Field(default="")
    estado: str = Field(default="idea")
    prioridad: int = Field(default=2, ge=1, le=5)
    webhook_n8n: str = Field(default="")
    fecha_programada: str = Field(default="")


class TareaEstadoEntrada(BaseModel):
    estado: str
    notificar_n8n: bool = True
    fecha_programada: str | None = Field(default=None)


class MarcaEntrada(BaseModel):
    nombre: str = Field(..., min_length=1)
    paleta: dict[str, str] = Field(default_factory=dict)
    tipografia: dict[str, str] = Field(default_factory=dict)


class PiezaGuardarEntrada(BaseModel):
    titulo: str = Field(..., min_length=1)
    formato: str = Field(default="4:5")
    contenido: dict[str, Any] = Field(default_factory=dict)
    marca_id: int | None = Field(default=None)
    ruta_salida: str = Field(default="")


class RenderEntrada(BaseModel):
    plantilla_codigo: str = Field(default="fusion_m13", min_length=1)
    formato: str = Field(default="4:5")
    titular: str = Field(..., min_length=1)
    subtitulo: str = Field(default="")
    cta: str = Field(default="")
    etiqueta: str = Field(default="")
    variante: Literal["A", "B"] = Field(default="A")
    tema: Literal["oscuro", "claro"] = Field(default="oscuro")
    tipo_imagen: Literal["png", "webp"] = Field(default="png")
    nombre_archivo: str | None = Field(default=None)
    device_scale_factor: int = Field(default=1, ge=1, le=3)
    colores: dict[str, str] | None = Field(default=None)

    @field_validator("colores")
    @classmethod
    def _validar_colores(cls, valor: dict[str, str] | None) -> dict[str, str] | None:
        if valor is None:
            return None
        for clave, hexa in valor.items():
            if clave not in colores.CLAVES_COLOR_PIEZA or colores.normalizar_hex(hexa) is None:
                raise ValueError(f"Color invalido '{clave}': usa fondo, texto, primario o acento en #RRGGBB.")
        return valor


class CopyEntrada(BaseModel):
    tema: str = Field(..., min_length=1)
    formato: str = Field(default="4:5")
    tono: str = Field(default="directo")
    modelo: str = Field(default=configuracion.MODELO_REDACCION_DEFECTO)


class ValidacionMarcaEntrada(BaseModel):
    titular: str = Field(default="")
    subtitulo: str = Field(default="")
    cta: str = Field(default="")
    hashtags: list[str] | None = Field(default=None)
    max_hashtags: int = Field(default=5, ge=0, le=30)


class RepurposingEntrada(BaseModel):
    tema: str = Field(..., min_length=1)
    canales: list[str] | None = Field(default=None)
    webhook_n8n: str = Field(default="")


class IterarPiezaEntrada(BaseModel):
    tema: str = Field(..., min_length=1)
    formato: str = Field(default="4:5")
    tono: str = Field(default="directo")
    max_intentos: int = Field(default=3, ge=1, le=10)
    modelo: str = Field(default=configuracion.MODELO_REDACCION_DEFECTO)


class ProcesarMultimediaEntrada(BaseModel):
    ruta_video: str = Field(..., min_length=1)
    quemar_subtitulos: bool = Field(default=True)
    ruta_portada: str | None = Field(default=None)
    modelo_whisper: Literal["tiny", "base", "small", "medium"] = Field(default="small")
    idioma: str | None = Field(default=None, pattern=r"^[a-z]{2,3}$")
    encuadre: Literal["centro", "rostro"] = Field(default="centro")


class ExportarWebEntrada(BaseModel):
    ruta_destino: str = Field(..., min_length=1)


class ContrasteWcagEntrada(BaseModel):
    color_a: str = Field(..., min_length=3)
    color_b: str = Field(..., min_length=3)


class ExportarTokensEntrada(BaseModel):
    formato: Literal["css", "tailwind"] = Field(default="css")
    tokens: dict[str, Any] | None = Field(default=None)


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


class AutoIterarEntrada(BaseModel):
    modelo: str = Field(default=configuracion.MODELO_REDACCION_DEFECTO)


class PublicacionEnviarEntrada(BaseModel):
    canal: str = Field(..., min_length=1)
    titulo: str = Field(default="")
    copy: str = Field(..., min_length=1)
    ruta_archivo: str | None = Field(default=None)
    destino: str | None = Field(default=None)
    simular: bool = Field(default=False)


@app.get("/api/salud")
def obtener_salud() -> dict[str, Any]:
    """Verifica el estado del servidor, base de datos y lock de GPU."""
    return {
        "estado": "ok",
        "servicio": "Map_Studio",
        "motor_gpu_activo": cola_gpu.cola_gpu.motor_activo,
    }


@app.get("/api/plantillas")
def obtener_plantillas() -> dict[str, Any]:
    """Lista las plantillas disponibles en Plantillas/ junto con los tokens base."""
    return {
        "tokens": tokens.obtener_tokens_estudio(),
        "plantillas": gestor_plantillas.listar_plantillas(),
    }


@app.get("/api/plantillas/{codigo}")
def obtener_plantilla_por_codigo(codigo: str) -> dict[str, Any]:
    """Obtiene una plantilla especifica por su codigo."""
    plantilla = gestor_plantillas.cargar_plantilla(codigo)
    if not plantilla:
        raise HTTPException(status_code=404, detail="Plantilla no encontrada")
    return plantilla


@app.get("/api/referentes")
def obtener_referentes() -> dict[str, Any]:
    """Lista los referentes web registrados."""
    return {"referentes": ingestor.listar_referentes()}


@app.post("/api/referentes", status_code=201)
def crear_referente(datos: ReferenteEntrada) -> dict[str, Any]:
    """Registra un nuevo referente web local o remoto."""
    referente = ingestor.registrar_referente(
        nombre=datos.nombre,
        origen=datos.origen,
        tipo=datos.tipo,
        etiquetas=datos.etiquetas,
    )
    return {"referente": referente}


@app.patch("/api/referentes/{referente_id}")
def actualizar_referente_endpoint(referente_id: int, datos: ReferenteActualizarEntrada) -> dict[str, Any]:
    """Actualiza estado guardado y etiquetas de un referente web."""
    return {
        "referente": ingestor.actualizar_referente(
            referente_id=referente_id,
            guardado=datos.guardado,
            etiquetas=datos.etiquetas,
        )
    }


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


@app.post("/api/referentes/{referente_id}/analizar")
def ejecutar_analisis_referente(referente_id: int) -> dict[str, Any]:
    """Escanea un referente registrado y actualiza su resumen de tokens."""
    return ingestor.analizar_referente(referente_id)


def _asegurar_ia() -> None:
    """Arranca Ollama solo cuando una funcion de IA lo necesita.

    Si no esta instalado o no responde, la funcion sigue y aplica su propio respaldo o error.
    """
    try:
        motores.iniciar_motor("ollama")
    except (LookupError, OSError):
        pass


def _construir_plantilla_base_referente(
    referente_id: int,
    nombre_referente: str,
    resumen: dict[str, Any],
) -> dict[str, Any]:
    """Arma una plantilla base determinista con los tokens extraidos de un referente."""
    fuentes = resumen.get("fuentes") or []
    patrones = resumen.get("patrones") or []
    return {
        "nombre": f"Referente {nombre_referente}",
        "descripcion": f"Plantilla generada a partir del referente #{referente_id}.",
        "formatos": FORMATOS_REDES,
        "paleta": ingestor.asignar_paleta(resumen.get("colores") or []),
        "tipografia": ingestor.elegir_fuentes(fuentes),
        "patrones": patrones,
        "slots": [
            {"id": "etiqueta_superior", "tipo": "texto", "valor_defecto": "REFERENTE"},
            {"id": "titular", "tipo": "texto", "valor_defecto": f"Estilo {nombre_referente}"},
            {"id": "subtitulo", "tipo": "texto", "valor_defecto": "Sistema visual extraido"},
            {"id": "cta", "tipo": "boton", "valor_defecto": "Explorar"},
        ],
    }


@app.post("/api/referentes/{referente_id}/generar-plantilla")
def generar_plantilla_desde_referente(referente_id: int) -> dict[str, Any]:
    """Analiza un referente y sintetiza una plantilla JSON (con Ollama o base determinista)."""
    analisis = ingestor.analizar_referente(referente_id)

    nombre_ref = ingestor.nombre_referente(referente_id) or f"ref_{referente_id}"
    resumen = analisis.get("resumen", {})

    plantilla_datos = _construir_plantilla_base_referente(referente_id, nombre_ref, resumen)
    origen_ia = False

    _asegurar_ia()
    salud_ollama = cliente_ollama.verificar_salud_ollama()
    if salud_ollama.get("disponible"):
        try:
            sintesis = cliente_ollama.sintetizar_plantilla_desde_referente(
                nombre_referente=nombre_ref,
                resumen=resumen,
                modelo=configuracion.MODELO_REDACCION_DEFECTO,
            )
            # El modelo solo redacta nombre y descripcion: formatos, paleta, tipografia y slots
            # son deterministas porque un 7B los inventa (formatos "png", colores sin contraste).
            textos = {
                k: sintesis[k].strip()
                for k in ("nombre", "descripcion")
                if isinstance(sintesis, dict) and isinstance(sintesis.get(k), str) and sintesis[k].strip()
            }
            if textos:
                plantilla_datos.update(textos)
                origen_ia = True
        except RuntimeError:
            origen_ia = False

    codigo = f"ref_{referente_id}_{nombre_ref}"
    plantilla_guardada = gestor_plantillas.guardar_plantilla(codigo, plantilla_datos)
    return {
        "referente_id": referente_id,
        "origen_ia": origen_ia,
        "plantilla": plantilla_guardada,
        "resumen_referente": resumen,
    }


@app.get("/api/ia/motores")
def listar_motores_ia() -> dict[str, Any]:
    """Lista los motores de IA local configurados y si estan instalados y activos."""
    return {"motores": motores.listar_motores()}


@app.post("/api/ia/motores/{motor_id}/iniciar")
def iniciar_motor_ia(motor_id: str) -> dict[str, Any]:
    """Inicia un motor de IA local de la lista configurada (Ollama por defecto)."""
    try:
        return motores.iniciar_motor(motor_id)
    except FileNotFoundError as exc:  # ejecutable del motor ausente: 409, no el 404 global
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/ia/motores/{motor_id}/detener")
def detener_motor_ia(motor_id: str) -> dict[str, Any]:
    """Apaga un motor de IA local (toggle Prender/Apagar de la UI)."""
    try:
        return motores.detener_motor(motor_id)
    except OSError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/api/redaccion/estado")
def obtener_estado_redaccion() -> dict[str, Any]:
    """Verifica la disponibilidad del servidor local Ollama y sus modelos."""
    return cliente_ollama.verificar_salud_ollama()


@app.post("/api/redaccion/generar-copy")
def generar_copy_redaccion(datos: CopyEntrada) -> dict[str, Any]:
    """Genera copy estructurado para una pieza usando Ollama."""
    _asegurar_ia()
    return cliente_ollama.generar_copy_pieza(
        tema=datos.tema,
        formato=datos.formato,
        tono=datos.tono,
        modelo=datos.modelo,
    )


@app.post("/api/redaccion/validar-marca")
def validar_marca_redaccion(datos: ValidacionMarcaEntrada) -> dict[str, Any]:
    """Valida reglas deterministas de marca sobre titular, subtitulo, cta y hashtags."""
    return cliente_ollama.validar_reglas_marca(
        titular=datos.titular,
        subtitulo=datos.subtitulo,
        cta=datos.cta,
        hashtags=datos.hashtags,
        max_hashtags=datos.max_hashtags,
    )


@app.post("/api/redaccion/iterar-pieza")
def iterar_pieza_redaccion(datos: IterarPiezaEntrada) -> dict[str, Any]:
    """Genera copy con Ollama y re-intenta automaticamente hasta cumplir reglas de marca."""
    _asegurar_ia()
    return cliente_ollama.iterar_copy_con_reglas(
        tema=datos.tema,
        formato=datos.formato,
        tono=datos.tono,
        max_intentos=datos.max_intentos,
        modelo=datos.modelo,
    )


@app.get("/api/flujos/tareas")
def obtener_tareas_flujo(estado: str | None = None) -> dict[str, Any]:
    """Lista las tarjetas del tablero Kanban."""
    tareas = kanban.listar_tareas(estado=estado)
    return {"estados": list(kanban.ESTADOS_KANBAN), "tareas": tareas}


@app.post("/api/flujos/tareas", status_code=201)
def crear_tarea_flujo(datos: TareaEntrada) -> dict[str, Any]:
    """Crea una nueva tarjeta en el tablero Kanban."""
    tarea = kanban.crear_tarea(
        titulo=datos.titulo,
        descripcion=datos.descripcion,
        estado=datos.estado,
        prioridad=datos.prioridad,
        webhook_n8n=datos.webhook_n8n,
        fecha_programada=datos.fecha_programada,
    )
    return {"tarea": tarea}


@app.patch("/api/flujos/tareas/{tarea_id}")
def mover_tarea_flujo(tarea_id: int, datos: TareaEstadoEntrada) -> dict[str, Any]:
    """Cambia el estado de una tarjeta Kanban."""
    tarea = kanban.mover_tarea(
        tarea_id=tarea_id,
        nuevo_estado=datos.estado,
        notificar_n8n=datos.notificar_n8n,
        fecha_programada=datos.fecha_programada,
    )
    return {"tarea": tarea}


@app.delete("/api/flujos/tareas/{tarea_id}")
def eliminar_tarea_flujo(tarea_id: int) -> dict[str, Any]:
    """Elimina una tarjeta del tablero Kanban."""
    eliminada = kanban.eliminar_tarea(tarea_id=tarea_id)
    return {"eliminada": eliminada, "id": tarea_id}


@app.post("/api/flujos/repurposing", status_code=201)
def planificar_repurposing_flujo(datos: RepurposingEntrada) -> dict[str, Any]:
    """Crea tarjetas Kanban de repurposing para los canales indicados o por defecto."""
    tareas_creadas = kanban.planificar_repurposing(
        tema=datos.tema,
        canales=datos.canales,
        webhook_n8n=datos.webhook_n8n,
    )
    return {"tareas_creadas": tareas_creadas}


def _sanitizar_nombre_archivo(nombre: str | None, plantilla: str, formato: str) -> str:
    """Genera un nombre de archivo seguro sin separadores de ruta."""
    if nombre:
        base = Path(nombre).stem
        limpio = re.sub(r"[^a-zA-Z0-9_-]+", "_", base).strip("_")
        if limpio:
            return limpio
    formato_limpio = formato.replace(":", "x")
    plantilla_limpia = re.sub(r"[^a-zA-Z0-9_-]+", "_", plantilla).strip("_") or "pieza"
    return f"{plantilla_limpia}_{formato_limpio}_{uuid4().hex[:8]}"


@app.post("/api/render/exportar")
def exportar_render(datos: RenderEntrada) -> dict[str, Any]:
    """Compila la pieza HTML con tokens M13 y la renderiza con Playwright."""
    ruta_tokens = rutas.PLANTILLAS / "tokens_m13.css"
    tokens_css = ruta_tokens.read_text(encoding="utf-8") if ruta_tokens.exists() else ""

    nombre_limpio = _sanitizar_nombre_archivo(
        datos.nombre_archivo,
        datos.plantilla_codigo,
        datos.formato,
    )

    html_pieza = exportador.compilar_html_pieza(datos.model_dump(), tokens_css)
    resultado = exportador.exportar_pieza_html(
        html_contenido=html_pieza,
        nombre_archivo=nombre_limpio,
        formato=datos.formato,
        tipo_imagen=datos.tipo_imagen,
        device_scale_factor=datos.device_scale_factor,
    )

    archivo = resultado.get("archivo", f"{nombre_limpio}.{datos.tipo_imagen}")
    return {
        "renderizado": resultado["renderizado"],
        "estado": resultado["estado"],
        "formato": resultado["formato"],
        "dimensiones": resultado["dimensiones"],
        "archivo": archivo,
        "url_descarga": f"/api/render/exportaciones/{archivo}",
        "ruta_salida": resultado.get("ruta_salida") or resultado.get("ruta_prevista"),
    }


@app.get("/api/render/exportaciones")
def obtener_exportaciones() -> dict[str, Any]:
    """Lista las exportaciones disponibles ordenadas por fecha descendente."""
    return {"exportaciones": exportador.listar_exportaciones()}


@app.get("/api/render/exportaciones/{nombre_archivo}")
def descargar_exportacion(nombre_archivo: str) -> FileResponse:
    """Descarga una exportacion generada validando que no escape de EXPORTACIONES."""
    if not nombre_archivo or Path(nombre_archivo).name != nombre_archivo:
        raise HTTPException(status_code=400, detail="Nombre de archivo invalido")

    carpeta_base = rutas.EXPORTACIONES.resolve()
    ruta_objetivo = (carpeta_base / nombre_archivo).resolve()
    if ruta_objetivo.parent != carpeta_base:
        raise HTTPException(status_code=400, detail="Ruta de archivo no permitida")
    if not ruta_objetivo.is_file():
        raise HTTPException(status_code=404, detail="Exportacion no encontrada")

    media_type = "image/webp" if ruta_objetivo.suffix.lower() == ".webp" else "image/png"
    return FileResponse(path=ruta_objetivo, media_type=media_type, filename=ruta_objetivo.name)


@app.get("/api/multimedia/estado")
def obtener_estado_multimedia() -> dict[str, Any]:
    """Verifica disponibilidad de FFmpeg, Faster-Whisper y cola_gpu."""
    return procesador.estado_multimedia()


@app.post("/api/multimedia/procesar")
def procesar_multimedia(datos: ProcesarMultimediaEntrada) -> dict[str, Any]:
    """Prepara o ejecuta el recorte vertical 9:16 con subtitulos ASS y portada opcional."""
    return procesador.procesar_clip_vertical(
        ruta_video=datos.ruta_video,
        quemar_subtitulos=datos.quemar_subtitulos,
        ruta_portada=datos.ruta_portada,
        modelo_whisper=datos.modelo_whisper,
        idioma=datos.idioma,
        encuadre=datos.encuadre,
        modelo_ollama_previo=configuracion.MODELO_REDACCION_DEFECTO,
    )


class VisualImagenEntrada(BaseModel):
    prompt: str = Field(..., min_length=1)
    aspecto: str = Field(default="1:1")
    motor: str = Field(default="auto")


class VisualVideoEntrada(BaseModel):
    prompt: str = Field(..., min_length=1)
    aspecto: str = Field(default="9:16")
    duracion_segundos: int = Field(default=5, ge=5, le=8)


class VisualAnalizarImagenEntrada(BaseModel):
    nombre_archivo: str = Field(..., min_length=1)
    origen: str = Field(default="exportaciones")
    pregunta: str = Field(default="")


@app.get("/api/multimedia/visual/estado")
def obtener_estado_motor_visual() -> dict[str, Any]:
    """Informa disponibilidad de Gemini Imagen/Veo (nube), ComfyUI local y Gemma 3 vision."""
    return generador_visual.estado_motor_visual()


@app.post("/api/multimedia/visual/imagen")
def generar_imagen_visual_ia(datos: VisualImagenEntrada) -> dict[str, Any]:
    """Genera una fotografia/imagen de marketing usando motor visual dedicado."""
    return generador_visual.generar_imagen_marketing(
        prompt=datos.prompt,
        aspecto=datos.aspecto,
        motor=datos.motor,
    )


@app.post("/api/multimedia/visual/video")
def generar_video_visual_ia(datos: VisualVideoEntrada) -> dict[str, Any]:
    """Solicita generacion de video de marketing en la nube (Gemini Veo)."""
    return generador_visual.generar_video_marketing(
        prompt=datos.prompt,
        aspecto=datos.aspecto,
        duracion_segundos=datos.duracion_segundos,
    )


@app.post("/api/multimedia/visual/analizar-imagen")
def analizar_imagen_visual_gemma(datos: VisualAnalizarImagenEntrada) -> dict[str, Any]:
    """Analiza una imagen exportada o captura usando gemma3:4b local."""
    _asegurar_ia()
    return generador_visual.analizar_imagen_con_gemma(
        nombre_archivo=datos.nombre_archivo,
        origen=datos.origen,
        pregunta=datos.pregunta,
    )


@app.get("/api/mcp/herramientas")
def obtener_herramientas_mcp() -> dict[str, Any]:
    """Lista las herramientas MCP expuestas por Map_Studio."""
    return {"herramientas": servidor_mcp.listar_herramientas_mcp()}


@app.get("/api/mcp/auditoria")
def obtener_auditoria_mcp(limite: int = 50) -> dict[str, Any]:
    """Lista el registro de auditoria de herramientas MCP ejecutadas."""
    return {"auditoria": servidor_mcp.listar_auditoria_herramientas(limite=limite)}


class MotorMcpActualizarEntrada(BaseModel):
    activo: bool


class CarpetaEntrada(BaseModel):
    ruta: str = Field(default="")


@app.get("/api/mcp/motores")
def listar_motores_mcp_endpoint() -> dict[str, Any]:
    """Lista los motores MCP con su estado activo/desactivado y herramientas."""
    return {"motores": servidor_mcp.listar_motores_mcp()}


@app.patch("/api/mcp/motores/{motor_id}")
def actualizar_motor_mcp_endpoint(motor_id: str, datos: MotorMcpActualizarEntrada) -> dict[str, Any]:
    """Activa o desactiva un motor MCP."""
    return {"motor": servidor_mcp.actualizar_motor_mcp(motor_id, datos.activo)}


@app.post("/api/sistema/elegir-carpeta")
async def elegir_carpeta_sistema(datos: CarpetaEntrada | None = None) -> dict[str, Any]:
    """Abre el selector nativo de carpetas del sistema operativo."""
    ruta_inicial = datos.ruta if datos else None
    return await asyncio.to_thread(explorador.elegir_carpeta_nativa, ruta_inicial)


@app.post("/api/sistema/validar-carpeta")
def validar_carpeta_sistema(datos: CarpetaEntrada) -> dict[str, Any]:
    """Valida si una ruta de carpeta existe en el sistema."""
    return explorador.validar_carpeta_proyecto(datos.ruta)


@app.post("/api/diseno/exportar-web")
def exportar_kit_web_diseno(datos: ExportarWebEntrada) -> dict[str, Any]:
    """Exporta tokens_m13.css y tokens_estudio.json hacia <ruta_destino>/Map_Studio_Tokens/."""
    return gestor_plantillas.exportar_kit_web(datos.ruta_destino)


@app.get("/api/diseno/marcas")
def listar_marcas_diseno() -> dict[str, Any]:
    """Lista los Brand Kits guardados."""
    return {"marcas": marcas_piezas.listar_marcas()}


@app.post("/api/diseno/marcas", status_code=201)
def crear_marca_diseno(datos: MarcaEntrada) -> dict[str, Any]:
    """Crea un Brand Kit."""
    return {"marca": marcas_piezas.crear_marca(datos.nombre, datos.paleta, datos.tipografia)}


@app.delete("/api/diseno/marcas/{marca_id}")
def eliminar_marca_diseno(marca_id: int) -> dict[str, Any]:
    """Elimina un Brand Kit."""
    return marcas_piezas.eliminar_marca(marca_id)


@app.get("/api/diseno/piezas")
def listar_piezas_diseno() -> dict[str, Any]:
    """Lista las piezas guardadas en base de datos."""
    return {"piezas": marcas_piezas.listar_piezas()}


@app.post("/api/diseno/piezas", status_code=201)
def guardar_pieza_diseno(datos: PiezaGuardarEntrada) -> dict[str, Any]:
    """Guarda una pieza (incluyendo slides de carrusel)."""
    return {
        "pieza": marcas_piezas.guardar_pieza(
            titulo=datos.titulo,
            formato=datos.formato,
            contenido=datos.contenido,
            marca_id=datos.marca_id,
            ruta_salida=datos.ruta_salida,
        )
    }


@app.delete("/api/diseno/piezas/{pieza_id}")
def eliminar_pieza_diseno(pieza_id: int) -> dict[str, Any]:
    """Elimina una pieza guardada."""
    return marcas_piezas.eliminar_pieza(pieza_id)


class ReferenciaRedEntrada(BaseModel):
    url: str = Field(..., min_length=1)
    nombre: str = Field(default="")
    etiquetas: list[str] = Field(default_factory=list)
    notas: str = Field(default="")


@app.get("/api/diseno/tendencias")
def buscar_tendencias_diseno(q: str = "", categoria: str = "todas", limite: int = 12) -> dict[str, Any]:
    """Busca tendencias de diseno y marketing con fuente y fecha reales."""
    return tendencias_redes.buscar_tendencias(consulta=q, categoria=categoria, limite=limite)


@app.get("/api/diseno/referencias-redes")
def listar_referencias_redes_diseno(plataforma: str | None = None) -> dict[str, Any]:
    """Lista las referencias de canales y paginas de redes sociales."""
    return {"referencias": tendencias_redes.listar_referencias_redes(plataforma=plataforma)}


@app.post("/api/diseno/referencias-redes", status_code=201)
def crear_referencia_red_diseno(datos: ReferenciaRedEntrada) -> dict[str, Any]:
    """Guarda un canal o pagina de red social por URL."""
    return {
        "referencia": tendencias_redes.crear_referencia_red(
            url=datos.url,
            nombre=datos.nombre,
            etiquetas=datos.etiquetas,
            notas=datos.notas,
        )
    }


@app.delete("/api/diseno/referencias-redes/{referencia_id}")
def eliminar_referencia_red_diseno(referencia_id: int) -> dict[str, Any]:
    """Elimina una referencia de red social."""
    return tendencias_redes.eliminar_referencia_red(referencia_id)


@app.get("/api/diseno/activos")
def listar_activos_diseno() -> dict[str, Any]:
    """Lista imagenes y videos exportados en Datos/Exportaciones."""
    return {"activos": marcas_piezas.listar_activos_exportados()}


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


@app.post("/api/estudio/auto-iterar")
def auto_iterar_estudio(datos: AutoIterarEntrada | None = None) -> dict[str, Any]:
    """Evalua plantillas frente a referentes y propone variantes A/B con Ollama."""
    modelo = datos.modelo if datos is not None else configuracion.MODELO_REDACCION_DEFECTO
    _asegurar_ia()
    plantillas = gestor_plantillas.listar_plantillas()
    referentes = ingestor.listar_referentes()
    resultado = cliente_ollama.ciclo_auto_mejora_estudio(
        plantillas=plantillas,
        referentes=referentes,
        modelo=modelo,
    )
    if resultado.get("estado") == "ollama_offline":
        raise HTTPException(
            status_code=503,
            detail=resultado.get("detalle", "Ollama no disponible"),
        )
    return resultado


@app.get("/api/publicacion/estado")
def obtener_estado_publicacion() -> dict[str, Any]:
    """Devuelve el estado de configuracion de los canales sin exponer secretos."""
    return canales.estado_canales()


@app.post("/api/publicacion/enviar")
def enviar_publicacion(datos: PublicacionEnviarEntrada) -> dict[str, Any]:
    """Publica o simula una pieza en el canal indicado."""
    return canales.publicar_en_canal(
        canal=datos.canal,
        titulo=datos.titulo,
        copy=datos.copy,
        ruta_archivo=datos.ruta_archivo,
        destino=datos.destino,
        simular=datos.simular,
    )


class GenerarAppEntrada(BaseModel):
    nombre: str = Field(..., min_length=1)
    ruta_destino: str = Field(..., min_length=1)
    arquetipo: str = Field(default="fullstack-modular")
    descripcion: str = Field(default="")
    proveedor: str = Field(default="ollama")
    modelo: str | None = Field(default=None)


class ConsultarIaEntrada(BaseModel):
    proveedor: str = Field(default="ollama")
    prompt: str = Field(..., min_length=1)
    modelo: str | None = Field(default=None)
    sistema: str | None = Field(default=None)


class AsistenteEntrada(BaseModel):
    mensaje: str = Field(default="")
    ruta_app: str | None = Field(default=None)
    proveedor: str = Field(default="ollama")
    modelo: str | None = Field(default=None)
    ejecutar_swarm_ia: bool = Field(default=False)
    modo: str = Field(default="auto", pattern="^(auto|agente|plan|swarm)$")
    aplicar_archivos: bool = Field(default=False)
    conversacion_id: int | None = Field(default=None)
    sistema_prompt: str | None = Field(default=None)
    adjunto_nombre: str | None = Field(default=None)
    adjunto_contenido: str | None = Field(default=None)
    solo_local: bool = Field(default=False)
    usar_local_complemento: bool = Field(default=False)
    skills_activas: list[str] = Field(default_factory=list)
    modulo_destino: str | None = Field(default=None)


@app.get("/api/chat/catalogo")
def obtener_catalogo_chat() -> dict[str, Any]:
    """Devuelve todas las funciones disponibles del chat, skills y herramientas MCP."""
    return {
        "funciones": skills_catalogo.listar_funciones_chat(),
        "skills": skills_catalogo.listar_skills_disponibles(),
        "herramientas_mcp": servidor_mcp.listar_herramientas_mcp(),
    }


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


class ConversacionEntrada(BaseModel):
    titulo: str = Field(default="Nueva conversacion")
    proveedor: str = Field(default="ollama")
    ruta_app: str = Field(default="")
    sistema_prompt: str = Field(default="")


class ConversacionActualizarEntrada(BaseModel):
    titulo: str | None = Field(default=None)
    proveedor: str | None = Field(default=None)
    ruta_app: str | None = Field(default=None)
    sistema_prompt: str | None = Field(default=None)


class AuditoriaEntrada(BaseModel):
    incluir_ui: bool = Field(default=True)
    analizar_con_ia: bool = Field(default=False)
    proveedor: str = Field(default="ollama")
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
    proveedor: str = Field(default="ollama")
    usar_ia: bool = Field(default=True)


class MapaProyectoEntrada(BaseModel):
    ruta_app: str = Field(default="")
    filtro: str = Field(default="")
    forzar: bool = Field(default=False)


class SwarmPlanEntrada(BaseModel):
    objetivo: str = Field(..., min_length=1)
    ruta_app: str | None = Field(default=None)
    alcance: list[dict[str, Any]] | None = Field(default=None)
    solo_local: bool = Field(default=False)
    usar_local_complemento: bool = Field(default=False)


class SwarmEjecutarEntrada(BaseModel):
    objetivo: str = Field(..., min_length=1)
    ruta_app: str | None = Field(default=None)
    plan: list[dict[str, Any]] | None = Field(default=None)
    ejecutar_ia: bool = Field(default=True)
    aplicar_archivos: bool = Field(default=False)
    solo_local: bool = Field(default=False)
    usar_local_complemento: bool = Field(default=False)


def _consultar_ia(proveedor: str, prompt: str, modelo: str | None = None, sistema: str | None = None) -> dict[str, Any]:
    """Consulta un proveedor de IA; arranca Ollama solo si es el elegido."""
    if proveedor == "ollama":
        _asegurar_ia()
    return proveedores_ia.consultar_proveedor_ia(proveedor, prompt, modelo, sistema)


@app.get("/api/codigo/proveedores")
def obtener_proveedores_codigo() -> dict[str, Any]:
    """Disponibilidad de proveedores de IA y snippets MCP para clientes."""
    return {
        "proveedores": proveedores_ia.detectar_proveedores(),
        "snippets_mcp": proveedores_ia.obtener_snippets_mcp(),
    }


@app.get("/api/codigo/modelos-ollama")
def obtener_modelos_ollama() -> dict[str, Any]:
    """Lista los modelos locales instalados en Ollama."""
    return {"modelos": proveedores_ia.listar_modelos_ollama()}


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


@app.get("/api/codigo/referentes-arquitectura")
def listar_referentes_arquitectura_endpoint(tipo_proyecto: str | None = None) -> dict[str, Any]:
    """Lista referentes de arquitectura de codigo (sin codigo fuente completo)."""
    return {
        "referentes": referentes_arquitectura.listar_referentes_arquitectura(tipo_proyecto),
        "tipos_proyecto": list(referentes_arquitectura.TIPOS_PROYECTO),
        "escenarios": list(referentes_arquitectura.ESCENARIOS),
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
    """Genera una app estructurada enriquecida por IA (con respaldo determinista)."""
    return generador.generar_estructura_app(
        nombre=datos.nombre,
        ruta_destino=datos.ruta_destino,
        arquetipo=datos.arquetipo,
        descripcion=datos.descripcion,
        proveedor=datos.proveedor,
        modelo=datos.modelo,
        funcion_ia=_consultar_ia,
    )


@app.post("/api/codigo/consultar")
def consultar_ia_codigo(datos: ConsultarIaEntrada) -> dict[str, Any]:
    """Consulta un proveedor de IA para codigo."""
    return _consultar_ia(datos.proveedor, datos.prompt, datos.modelo, datos.sistema)


@app.post("/api/codigo/auto-analizar")
def auto_analizar_codigo(datos: AutoAnalizarEntrada | None = None) -> dict[str, Any]:
    """Modo Automatico: analiza una app y propone faltantes, mejoras y alcance."""
    datos = datos or AutoAnalizarEntrada()
    if datos.usar_ia and datos.proveedor == "ollama":
        _asegurar_ia()
    return inspector_app.analizar_app_automatico(datos.ruta_app, datos.proveedor, datos.usar_ia)


@app.post("/api/codigo/mapa")
def generar_mapa_codigo(datos: MapaProyectoEntrada | None = None) -> dict[str, Any]:
    """Genera o recupera de cache la cartografia Front <-> API <-> Back <-> SQL de un proyecto."""
    datos = datos or MapaProyectoEntrada()
    return cartografia.generar_mapa_proyecto(
        ruta_app=datos.ruta_app or None,
        filtro=datos.filtro,
        forzar=datos.forzar,
    )


@app.post("/api/codigo/swarm/plan")
def planificar_swarm_codigo(datos: SwarmPlanEntrada) -> dict[str, Any]:
    """Modo Swarm: plan de subtareas con proveedor asignado."""
    return orquestador_swarm.planificar_swarm(
        datos.objetivo,
        datos.ruta_app,
        datos.alcance,
        solo_local=datos.solo_local,
        usar_local_complemento=datos.usar_local_complemento,
    )


@app.post("/api/codigo/swarm/ejecutar")
def ejecutar_swarm_codigo(datos: SwarmEjecutarEntrada) -> dict[str, Any]:
    """Modo Swarm: ejecuta las subtareas en paralelo y consolida resultados."""
    if datos.ejecutar_ia and (datos.solo_local or datos.usar_local_complemento):
        _asegurar_ia()
    return orquestador_swarm.ejecutar_swarm(
        datos.objetivo,
        datos.ruta_app,
        datos.plan,
        datos.ejecutar_ia,
        datos.aplicar_archivos,
        solo_local=datos.solo_local,
        usar_local_complemento=datos.usar_local_complemento,
    )


_SISTEMA_ASISTENTE = (
    "Eres el asistente tecnico todo-en-uno de Map_Studio (FastAPI + React, arquitectura modular "
    "Api -> Modulos -> Backend). Responde en espanol, conciso y accionable. "
    "Cuando el usuario plantee una idea, pregunta de diseno o pida tu opinion, responde directamente "
    "evaluando pros, contras y recomendacion concreta (sin saludos genericos ni respuestas enlatadas)."
)


def _asistente_respuesta(
    ok: bool,
    accion: str,
    respuesta: str,
    datos: Any = None,
    sugerencias: list[str] | None = None,
    conversacion_id: int | None = None,
) -> dict[str, Any]:
    salida: dict[str, Any] = {
        "ok": ok,
        "accion": accion,
        "respuesta": respuesta,
        "datos": datos,
        "sugerencias": sugerencias if sugerencias is not None else [],
    }
    if conversacion_id is not None:
        salida["conversacion_id"] = conversacion_id
    return salida


_CONFIRMACIONES_PENDIENTES: dict[str, asyncio.Future[bool]] = {}


class ConfirmarAccionEntrada(BaseModel):
    aprobar: bool


class RefinarPromptEntrada(BaseModel):
    prompt: str = Field(..., min_length=1)
    ruta_app: str | None = Field(default=None)
    proveedor: str | None = Field(default=None)


class VerificarRespuestaEntrada(BaseModel):
    prompt: str = Field(..., min_length=1)
    respuesta: str = Field(..., min_length=1)
    proveedor_origen: str = Field(default="ollama")
    proveedor_verificador: str | None = Field(default=None)


@app.post("/api/chat/refinar")
def refinar_prompt_chat_endpoint(datos: RefinarPromptEntrada) -> dict[str, Any]:
    """Reescribe el prompt, detecta repeticiones, hace preguntas y arma un plan seco."""
    return refinador_prompts.refinar_prompt_y_plan(
        prompt=datos.prompt,
        ruta_app=datos.ruta_app,
        proveedor_preferido=datos.proveedor,
        funcion_ia=_consultar_ia,
    )


@app.post("/api/chat/verificar")
def verificar_respuesta_chat_endpoint(datos: VerificarRespuestaEntrada) -> dict[str, Any]:
    """Verifica una respuesta previa con un proveedor en la nube (Claude o Gemini)."""
    return refinador_prompts.verificar_respuesta_cruzada(
        prompt_original=datos.prompt,
        respuesta_previa=datos.respuesta,
        proveedor_origen=datos.proveedor_origen,
        proveedor_verificador=datos.proveedor_verificador,
        funcion_ia=_consultar_ia,
    )


class ChatStreamEntrada(BaseModel):
    mensaje: str = Field(..., min_length=1)
    conversacion_id: int | None = Field(default=None)
    proveedor: str = Field(default="ollama")
    modelo: str | None = Field(default=None)
    ruta_app: str | None = Field(default=None)
    modulo: str | None = Field(default=None)
    sistema_prompt: str | None = Field(default=None)
    auto_aprobar: bool = Field(default=False)
    solo_local: bool = Field(default=False)
    usar_local_complemento: bool = Field(default=False)
    skills_activas: list[str] = Field(default_factory=list)
    modulo_destino: str | None = Field(default=None)


@app.post("/api/chat/confirmar/{confirmacion_id}")
def confirmar_accion_chat(confirmacion_id: str, datos: ConfirmarAccionEntrada) -> dict[str, Any]:
    """Resuelve una solicitud pendiente de confirmacion de herramienta de escritura."""
    fut = _CONFIRMACIONES_PENDIENTES.get(confirmacion_id)
    if fut is None or fut.done():
        raise HTTPException(status_code=404, detail="Confirmacion no encontrada o ya resuelta.")
    fut.set_result(bool(datos.aprobar))
    return {"ok": True, "id": confirmacion_id, "aprobada": bool(datos.aprobar)}


@app.post("/api/chat/stream")
async def chat_stream_endpoint(datos: ChatStreamEntrada):
    """Ejecuta el agente con Tool Calling y devuelve eventos SSE."""
    mensaje = datos.mensaje.strip()
    if not mensaje:
        raise HTTPException(status_code=400, detail="El mensaje no puede estar vacio.")

    ruta_app_limpia = (datos.ruta_app or "").strip() or None
    if ruta_app_limpia:
        validacion_ruta = explorador.validar_carpeta_proyecto(ruta_app_limpia)
        if not validacion_ruta["valida"]:
            raise HTTPException(status_code=400, detail=validacion_ruta["error"] or "Carpeta de proyecto invalida.")
        ruta_app_limpia = validacion_ruta["ruta"]

    proveedor_solicitado = (datos.proveedor or "auto").strip().lower()
    seleccion_modelo: dict[str, Any] | None = None
    seleccion_nube: dict[str, Any] | None = None

    if datos.solo_local:
        proveedor_efectivo = "ollama"
        seleccion_modelo = proveedores_ia.seleccionar_modelo_ollama(
            mensaje=mensaje,
            modelo_solicitado=datos.modelo,
            modo="agente",
        )
    elif proveedor_solicitado == "auto":
        if datos.usar_local_complemento:
            await asyncio.to_thread(_asegurar_ia)
        seleccion_nube = proveedores_ia.seleccionar_proveedor_automatico(
            mensaje=mensaje,
            modo="agente",
            solo_local=False,
            usar_local_complemento=datos.usar_local_complemento,
        )
        proveedor_efectivo = seleccion_nube["proveedor"]
        if proveedor_efectivo == "ollama":
            # Auto cayo en local: usar el modelo ya elegido (mismo shape que seleccionar_modelo_ollama).
            seleccion_modelo, seleccion_nube = seleccion_nube, None
    else:
        proveedor_efectivo = proveedor_solicitado
        if proveedor_efectivo == "ollama":
            seleccion_modelo = proveedores_ia.seleccionar_modelo_ollama(
                mensaje=mensaje,
                modelo_solicitado=datos.modelo,
                modo="agente",
            )

    modelo_efectivo = (
        seleccion_nube["modelo"]
        if seleccion_nube is not None
        else (datos.modelo if proveedor_efectivo != "ollama" else None)
    )

    conv_id = datos.conversacion_id
    sistema_conv = ""
    if conv_id is not None:
        conv_actual = historial_chat.obtener_conversacion(conv_id)
        sistema_conv = str(conv_actual.get("sistema_prompt") or "")
        if datos.sistema_prompt is not None or ruta_app_limpia is not None:
            historial_chat.actualizar_conversacion(
                conv_id,
                sistema_prompt=datos.sistema_prompt,
                proveedor=datos.proveedor,
                ruta_app=ruta_app_limpia,
            )
            if datos.sistema_prompt is not None:
                sistema_conv = datos.sistema_prompt.strip()
    else:
        creada = historial_chat.crear_conversacion(
            titulo=mensaje[:60].replace("\n", " ").strip() or "Chat Agente",
            proveedor=datos.proveedor,
            ruta_app=ruta_app_limpia or "",
            sistema_prompt=datos.sistema_prompt or "",
        )
        conv_id = int(creada["id"])
        sistema_conv = str(creada.get("sistema_prompt") or "")

    historial_chat.agregar_mensaje(conv_id, "usuario", mensaje)
    reciente = historial_chat.obtener_contexto_reciente(conv_id, limite=8)
    historial_msgs = [
        {"role": "user" if h["autor"] == "usuario" else "assistant", "content": h["texto"]}
        for h in reciente
    ]
    enrutado = skills_catalogo.enrutar_modulo_chat(mensaje, datos.modulo_destino)
    skills_aplicadas: list[str] = []
    bloques_skills: list[str] = []
    for sid in (datos.skills_activas or [])[:3]:
        contenido_sk = skills_catalogo.leer_contenido_skill(str(sid), limite=4000)
        if contenido_sk:
            skills_aplicadas.append(str(sid))
            bloques_skills.append(f"[Skill activa: {sid}]\n{contenido_sk}")

    sistema_base = (datos.sistema_prompt or "").strip() or sistema_conv
    partes_sistema = [p for p in (sistema_base, enrutado["instruccion"], *bloques_skills) if p]
    sistema_efectivo = "\n\n".join(partes_sistema) or None

    async def _generador():
        def _sse(evento: dict[str, Any]) -> str:
            return f"data: {json.dumps(evento, ensure_ascii=False)}\n\n"

        evento_inicio: dict[str, Any] = {
            "tipo": "inicio",
            "conversacion_id": conv_id,
            "modulo_conectado": enrutado["modulo"],
            "skills_aplicadas": skills_aplicadas,
        }
        if seleccion_modelo is not None:
            evento_inicio.update(
                {
                    "modelo_elegido": seleccion_modelo["modelo"],
                    "motivo_modelo": seleccion_modelo["motivo"],
                    "automatico": seleccion_modelo["automatico"],
                    "tarea": seleccion_modelo["tarea"],
                }
            )
        elif seleccion_nube is not None:
            evento_inicio.update(
                {
                    "modelo_elegido": f"{seleccion_nube['proveedor']} · {seleccion_nube['modelo']}",
                    "motivo_modelo": seleccion_nube["motivo"],
                    "automatico": True,
                    "tarea": seleccion_nube["tarea"],
                }
            )
        yield _sse(evento_inicio)
        texto_acumulado: list[str] = []
        herramientas_usadas: list[dict[str, Any]] = []

        if proveedor_efectivo != "ollama":
            yield _sse({
                "tipo": "estado",
                "fase": "consultando",
                "detalle": f"Consultando a {proveedor_efectivo} en la nube...",
            })
            try:
                res = await asyncio.to_thread(
                    _consultar_ia,
                    proveedor_efectivo,
                    mensaje,
                    modelo_efectivo,
                    sistema_efectivo or _SISTEMA_ASISTENTE,
                )
                if res.get("ok"):
                    resp_texto = str(res.get("respuesta") or "")
                    texto_acumulado.append(resp_texto)
                    yield _sse({"tipo": "texto", "dato": resp_texto})
                else:
                    yield _sse({"tipo": "error", "error": str(res.get("error") or "Error de proveedor")})
            except Exception as exc:  # noqa: BLE001
                yield _sse({"tipo": "error", "error": str(exc)})
        else:
            cola: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()
            loop = asyncio.get_running_loop()

            def _inyectar_ruta(nombre: str, args: dict[str, Any]) -> dict[str, Any]:
                copia = dict(args)
                if ruta_app_limpia and nombre in (
                    "explorar_proyecto",
                    "leer_archivo_proyecto",
                    "editar_archivo_proyecto",
                    "analizar_app_automatico",
                ):
                    if not str(copia.get("ruta_app") or "").strip():
                        copia["ruta_app"] = ruta_app_limpia
                return copia

            async def _confirmar(nombre: str, args: dict[str, Any]) -> dict[str, Any]:
                args_eff = _inyectar_ruta(nombre, args)
                diff_info: dict[str, Any] = {}
                if nombre == "editar_archivo_proyecto":
                    previa = await asyncio.to_thread(
                        explorador.generar_diff_archivo,
                        args_eff.get("ruta_app"),
                        str(args_eff.get("ruta_relativa") or ""),
                        args_eff.get("buscar"),
                        args_eff.get("reemplazar"),
                        args_eff.get("contenido_nuevo"),
                    )
                    if not previa.get("ok"):
                        return {"aprobada": False, "error": previa.get("error") or "No se pudo generar el diff."}
                    if not previa.get("cambios"):
                        return {"aprobada": False, "error": "La edicion propuesta no produce cambios."}
                    diff_info = {"diff": previa.get("diff", ""), "ruta": previa.get("ruta", "")}

                if datos.auto_aprobar:
                    return {"aprobada": True}
                conf_id = uuid4().hex[:12]
                fut: asyncio.Future[bool] = loop.create_future()
                _CONFIRMACIONES_PENDIENTES[conf_id] = fut
                await cola.put(
                    {
                        "tipo": "pedir_confirmacion",
                        "id": conf_id,
                        "nombre": nombre,
                        "argumentos": args_eff,
                        **diff_info,
                    }
                )
                try:
                    return {"aprobada": bool(await asyncio.wait_for(fut, timeout=120.0))}
                except TimeoutError:
                    return {"aprobada": False, "error": "Tiempo de espera agotado para confirmar."}
                finally:
                    _CONFIRMACIONES_PENDIENTES.pop(conf_id, None)

            async def _ejecutar(nombre: str, args: dict[str, Any]) -> dict[str, Any]:
                args_eff = _inyectar_ruta(nombre, args)
                return await asyncio.to_thread(servidor_mcp.ejecutar_herramienta_mcp, nombre, args_eff)

            async def _productor() -> None:
                try:
                    modelo_obj = (
                        seleccion_modelo["modelo"]
                        if seleccion_modelo is not None
                        else ((datos.modelo or "").strip() or configuracion.MODELO_REDACCION_DEFECTO)
                    )
                    await cola.put({
                        "tipo": "estado",
                        "fase": "preparando",
                        "detalle": f"Cargando modelo {modelo_obj}...",
                    })
                    await asyncio.to_thread(_asegurar_ia)
                    herrs = servidor_mcp.herramientas_para_ollama(modulo=datos.modulo, limite=9)
                    async for ev in agente_stream.correr_agente_stream(
                        modelo=modelo_obj,
                        historial=historial_msgs,
                        herramientas_ollama=herrs,
                        es_escritura=servidor_mcp.es_herramienta_escritura,
                        ejecutar_herramienta=_ejecutar,
                        confirmar=_confirmar,
                        sistema=sistema_efectivo,
                    ):
                        await cola.put(ev)
                except Exception as exc:  # noqa: BLE001
                    await cola.put({"tipo": "error", "error": str(exc)})
                finally:
                    await cola.put(None)

            tarea = asyncio.create_task(_productor())
            try:
                while True:
                    ev = await cola.get()
                    if ev is None:
                        break
                    if ev.get("tipo") == "texto":
                        texto_acumulado.append(str(ev.get("dato") or ""))
                    elif ev.get("tipo") == "herramienta":
                        herramientas_usadas.append(ev)
                    yield _sse(ev)
            finally:
                if not tarea.done():
                    tarea.cancel()

        texto_final = "".join(texto_acumulado).strip() or "Accion completada."
        await asyncio.to_thread(
            historial_chat.agregar_mensaje,
            conv_id,
            "asistente",
            texto_final,
            "agente",
            {"herramientas": herramientas_usadas} if herramientas_usadas else {},
        )
        yield _sse({"tipo": "fin", "conversacion_id": conv_id, "ok": True})

    return StreamingResponse(_generador(), media_type="text/event-stream")


@app.get("/api/chat/conversaciones")
def listar_conversaciones_chat() -> dict[str, Any]:
    """Lista las conversaciones guardadas del chat."""
    return {"conversaciones": historial_chat.listar_conversaciones()}


@app.post("/api/chat/conversaciones", status_code=201)
def crear_conversacion_chat(datos: ConversacionEntrada | None = None) -> dict[str, Any]:
    """Crea una conversacion nueva del chat."""
    datos = datos or ConversacionEntrada()
    return {
        "conversacion": historial_chat.crear_conversacion(
            titulo=datos.titulo,
            proveedor=datos.proveedor,
            ruta_app=datos.ruta_app,
            sistema_prompt=datos.sistema_prompt,
        )
    }


@app.get("/api/chat/conversaciones/{conv_id}")
def obtener_conversacion_chat(conv_id: int) -> dict[str, Any]:
    """Devuelve una conversacion con su historial completo."""
    return {"conversacion": historial_chat.obtener_conversacion(conv_id)}


@app.patch("/api/chat/conversaciones/{conv_id}")
def actualizar_conversacion_chat(conv_id: int, datos: ConversacionActualizarEntrada) -> dict[str, Any]:
    """Actualiza metadatos de una conversacion."""
    return {
        "conversacion": historial_chat.actualizar_conversacion(
            conv_id,
            titulo=datos.titulo,
            proveedor=datos.proveedor,
            ruta_app=datos.ruta_app,
            sistema_prompt=datos.sistema_prompt,
        )
    }


@app.delete("/api/chat/conversaciones/{conv_id}")
def eliminar_conversacion_chat(conv_id: int) -> dict[str, Any]:
    """Elimina una conversacion y sus mensajes."""
    return historial_chat.eliminar_conversacion(conv_id)


@app.delete("/api/chat/conversaciones")
def vaciar_conversaciones_chat() -> dict[str, Any]:
    """Vacia todo el historial de conversaciones del chat."""
    return historial_chat.eliminar_todas_conversaciones()


@app.post("/api/codigo/asistente")
def asistente_codigo(datos: AsistenteEntrada) -> dict[str, Any]:
    """Chat Automatico todo-en-uno: interpreta el mensaje, guarda historial y ejecuta la accion real."""
    mensaje = datos.mensaje.strip()
    if not mensaje:
        raise HTTPException(status_code=400, detail="El mensaje no puede estar vacio.")

    proveedor_solicitado = (datos.proveedor or "auto").strip().lower()
    seleccion_nube_asist: dict[str, Any] | None = None
    if datos.solo_local:
        proveedor_efectivo = "ollama"
    elif proveedor_solicitado == "auto":
        if datos.usar_local_complemento:
            _asegurar_ia()
        seleccion_nube_asist = proveedores_ia.seleccionar_proveedor_automatico(
            mensaje=mensaje,
            modo=datos.modo,
            solo_local=False,
            usar_local_complemento=datos.usar_local_complemento,
        )
        proveedor_efectivo = seleccion_nube_asist["proveedor"]
    else:
        proveedor_efectivo = proveedor_solicitado

    conv_id = datos.conversacion_id
    sistema_conv = ""
    if conv_id is not None:
        conv_actual = historial_chat.obtener_conversacion(conv_id)
        sistema_conv = str(conv_actual.get("sistema_prompt") or "")
        if datos.sistema_prompt is not None:
            historial_chat.actualizar_conversacion(conv_id, sistema_prompt=datos.sistema_prompt, proveedor=proveedor_efectivo)
            sistema_conv = datos.sistema_prompt.strip()
    else:
        titulo_auto = mensaje[:60].replace("\n", " ").strip() or "Nueva conversacion"
        creada = historial_chat.crear_conversacion(
            titulo=titulo_auto,
            proveedor=proveedor_efectivo,
            ruta_app=datos.ruta_app or "",
            sistema_prompt=datos.sistema_prompt or "",
        )
        conv_id = int(creada["id"])
        sistema_conv = str(creada.get("sistema_prompt") or "")

    adjunto_nombre = (datos.adjunto_nombre or "").strip()
    adjunto_contenido = (datos.adjunto_contenido or "")[:65536]
    historial_chat.agregar_mensaje(conv_id, "usuario", mensaje, adjunto_nombre=adjunto_nombre)

    enrutado_asist = skills_catalogo.enrutar_modulo_chat(mensaje, datos.modulo_destino)
    skills_aplicadas_asist: list[str] = []
    bloques_skills_asist: list[str] = []
    for sid in (datos.skills_activas or [])[:3]:
        contenido_sk = skills_catalogo.leer_contenido_skill(str(sid), limite=4000)
        if contenido_sk:
            skills_aplicadas_asist.append(str(sid))
            bloques_skills_asist.append(f"[Skill activa: {sid}]\n{contenido_sk}")

    def _responder(ok: bool, accion_r: str, texto_r: str, datos_r: Any, sugs_r: list[str]) -> dict[str, Any]:
        historial_chat.agregar_mensaje(conv_id, "asistente", texto_r, accion=accion_r, datos=datos_r if isinstance(datos_r, dict) else {})
        salida_r = _asistente_respuesta(ok, accion_r, texto_r, datos_r, sugs_r, conversacion_id=conv_id)
        salida_r["modulo_conectado"] = enrutado_asist["modulo"]
        salida_r["skills_aplicadas"] = skills_aplicadas_asist
        return salida_r

    intencion = asistente_router.interpretar_intencion(mensaje)
    accion, params = intencion["accion"], intencion["parametros"]
    ruta = params.get("ruta_app") or datos.ruta_app or str(rutas.RAIZ)
    if datos.modo in ("plan", "swarm") and accion != "auto_mejora":
        accion = datos.modo
        params = {**params, "objetivo": params.get("objetivo") or mensaje}

    if accion == "auto_mejora":
        analisis = inspector_app.analizar_app_automatico(datos.ruta_app, proveedor=proveedor_efectivo, usar_ia=False)
        es_propia = not (datos.ruta_app or "").strip()
        auditoria = auditor.ejecutar_auto_auditoria(incluir_ui=False, analizar_con_ia=False) if es_propia else None
        tipo_proyecto = inspector_app.clasificar_tipo_proyecto(analisis.get("stack") or [])
        refs_arq = referentes_arquitectura.listar_referentes_arquitectura(tipo_proyecto)
        comp_arq = referentes_arquitectura.comparar_arquitecturas(tipo_proyecto, "equilibrado")
        refs_web = ingestor.listar_referentes()
        tpls = ingestor.listar_templates_extraidos()
        refs_redes = tendencias_redes.listar_referencias_redes()
        tres_partes = inspector_app.construir_auto_mejora_tres_partes(
            analisis=analisis,
            auditoria=auditoria,
            referentes_arquitectura=refs_arq,
            comparativa_arq=comp_arq,
            referentes_web=refs_web,
            templates_extraidos=tpls,
            referencias_redes=refs_redes,
        )
        faltantes = analisis.get("faltantes", [])[:5]
        mejoras = analisis.get("mejoras", [])[:5]
        concreto = re.sub(r"(?i)/?(auto_?mejora|mejorate|mejórate|mejora esta app|mejorar app|mejorarse a si misma)", "", mensaje).strip()
        hallazgos_poda = [
            c["detalle"]
            for c in (auditoria.get("checks") or [])
            if isinstance(c, dict) and not c.get("ok") and c.get("nombre") == "cohesion_y_poda"
        ]
        sufijo_poda = f" Poda/cohesion: {'; '.join(hallazgos_poda)}." if hallazgos_poda else ""
        arq_rec = (tres_partes.get("backend") or {}).get("arquitectura_recomendada") or {}
        sufijo_refs = (
            f" Tipo: {tipo_proyecto}. Arquitectura recomendada: {arq_rec.get('nombre', 'modular')}."
            f" Frentes: Documentacion ({len((tres_partes.get('documentacion') or {}).get('mejoras') or [])}), "
            f"Backend ({len((tres_partes.get('backend') or {}).get('mejoras') or [])}), "
            f"Frontend ({len((tres_partes.get('frontend') or {}).get('referentes_sugeridos') or [])} referentes)."
        )
        if concreto:
            objetivo = concreto + sufijo_poda + sufijo_refs
        else:
            objetivo = (f"Mejorar la app '{analisis.get('nombre_app', 'app')}'. "
                        f"Faltantes: {'; '.join(map(str, faltantes)) or 'ninguno'}. "
                        f"Mejoras: {'; '.join(map(str, mejoras)) or 'ninguna'}." + sufijo_poda + sufijo_refs)
        if datos.modo == "plan":
            plan_o_ejec = orquestador_swarm.planificar_swarm(
                objetivo,
                datos.ruta_app,
                alcance=analisis.get("alcance"),
                solo_local=datos.solo_local,
                usar_local_complemento=datos.usar_local_complemento,
            )
        else:
            ruta_efectiva = datos.ruta_app or str(rutas.RAIZ)
            ejecutar_ia = (
                datos.modo == "swarm"
                or datos.ejecutar_swarm_ia
                or any(bool(v.get("disponible")) for v in proveedores_ia.detectar_proveedores().values())
            )
            if ejecutar_ia and (datos.solo_local or datos.usar_local_complemento):
                _asegurar_ia()
            plan_o_ejec = orquestador_swarm.ejecutar_swarm(
                objetivo,
                ruta_efectiva,
                ejecutar_ia=ejecutar_ia,
                aplicar_archivos=datos.aplicar_archivos,
                solo_local=datos.solo_local,
                usar_local_complemento=datos.usar_local_complemento,
            )
        texto_resumen = (
            f"Auto-mejora de '{analisis.get('nombre_app', 'app')}' ({tipo_proyecto}): "
            f"{len(analisis.get('faltantes', []))} faltantes, {len(analisis.get('mejoras', []))} mejoras, "
            f"{tres_partes.get('total_referentes_cruzados', 0)} referentes cruzados en 3 frentes. "
            f"{'Plan generado.' if datos.modo == 'plan' else 'Swarm procesado.'}"
        )
        return _responder(True, "auto_mejora", texto_resumen,
                          {"es_propia": es_propia, "nombre_app": analisis.get("nombre_app"), "analisis": analisis,
                           "auditoria": auditoria, "tres_partes": tres_partes, "swarm": plan_o_ejec},
                          ["/auditar", "/swarm", "/auto"])
    if accion == "plan":
        res_plan = orquestador_swarm.planificar_swarm(
            params.get("objetivo") or mensaje,
            datos.ruta_app,
            solo_local=datos.solo_local,
            usar_local_complemento=datos.usar_local_complemento,
        )
        return _responder(
            True, "plan", f"Plan Mode listo: {len(res_plan.get('plan', []))} subtareas asignadas por modelo.",
            res_plan, ["/swarm", "/auditar"])
    if accion == "auto_analizar":
        resultado = inspector_app.analizar_app_automatico(ruta, proveedor_efectivo, False)
        faltantes = resultado.get("faltantes", [])
        texto = (f"Analice '{resultado.get('nombre_app', ruta)}' ({', '.join(resultado.get('stack', [])) or 'stack sin detectar'}). "
                 f"Faltantes: {len(faltantes)}; mejoras propuestas: {len(resultado.get('mejoras', []))}.")
        return _responder(True, accion, texto, resultado,
                          ["/swarm completar los faltantes detectados", "/auditar"])
    if accion == "auditar":
        resultado = auditor.ejecutar_auto_auditoria(incluir_ui=True, analizar_con_ia=False)
        return _responder(True, accion, f"Auditoria completada. Puntaje: {resultado.get('puntaje')}/100.",
                          resultado, ["/auto", "Que motores de IA tengo disponibles?"])
    if accion == "swarm":
        objetivo = params.get("objetivo") or mensaje
        ruta_swarm = params.get("ruta_app") or datos.ruta_app or str(rutas.RAIZ)
        plan = orquestador_swarm.planificar_swarm(
            objetivo,
            ruta_swarm,
            None,
            solo_local=datos.solo_local,
            usar_local_complemento=datos.usar_local_complemento,
        )
        ejecutar_ia = True if datos.modo == "swarm" else datos.ejecutar_swarm_ia
        if ejecutar_ia and (datos.solo_local or datos.usar_local_complemento):
            _asegurar_ia()
        resultado = orquestador_swarm.ejecutar_swarm(
            objetivo,
            ruta_swarm,
            plan.get("plan"),
            ejecutar_ia,
            datos.aplicar_archivos,
            solo_local=datos.solo_local,
            usar_local_complemento=datos.usar_local_complemento,
        )
        texto = (f"Swarm {'ejecutado' if ejecutar_ia else 'simulado'}: "
                 f"{resultado.get('completados', 0)}/{resultado.get('total_workers', 0)} subtareas.")
        return _responder(bool(resultado.get("ok", True)), accion, texto,
                          {"plan": plan, "resultado": resultado}, ["/auditar", "/auto"])
    if accion == "generar":
        nombre, destino = params.get("nombre"), params.get("ruta_destino")
        if not nombre or not destino:
            falta = "el nombre" if not nombre else "la ruta absoluta de destino"
            return _responder(False, accion, f"Para crear la app necesito {falta}. "
                              "Ejemplo: Crea una app llamada Demo en C:\\Proyectos",
                              None, ["Crea una app llamada Demo en C:\\Proyectos"])
        if Path(destino).name == nombre:
            destino = str(Path(destino).parent)
        resultado = generador.generar_estructura_app(
            nombre=nombre, ruta_destino=destino, arquetipo="fullstack-modular",
            descripcion=params.get("descripcion", ""), proveedor=proveedor_efectivo, funcion_ia=_consultar_ia)
        return _responder(True, accion, f"App '{nombre}' generada en {destino}.", resultado,
                          [f"/auto {Path(destino) / nombre}", "/auditar"])
    if accion == "proveedores":
        resultado = {"proveedores": proveedores_ia.detectar_proveedores(),
                     "snippets_mcp": proveedores_ia.obtener_snippets_mcp(),
                     "herramientas_mcp": servidor_mcp.listar_herramientas_mcp()}
        activos = [n for n, p in resultado["proveedores"].items() if isinstance(p, dict) and p.get("disponible")]
        return _responder(True, accion,
                          f"Motores disponibles: {', '.join(activos) or 'ninguno'}. Herramientas MCP: {len(resultado['herramientas_mcp'])}.",
                          resultado, ["/auto", "/auditar"])

    historial_previo = historial_chat.obtener_contexto_reciente(conv_id, limite=8)[:-1]
    bloques_prompt: list[str] = []
    if historial_previo:
        lineas_hist = [
            f"{'Usuario' if h['autor'] == 'usuario' else 'Asistente'}: {h['texto'][:1200]}"
            for h in historial_previo
        ]
        bloques_prompt.append("Historial reciente de la conversacion:\n" + "\n".join(lineas_hist))
    if adjunto_contenido:
        bloques_prompt.append(f"Archivo adjunto ({adjunto_nombre or 'archivo'}):\n```\n{adjunto_contenido}\n```")
    bloques_prompt.append(f"Solicitud actual del usuario:\n{mensaje}")
    prompt_final = "\n\n".join(bloques_prompt)
    sistema_base_asist = (datos.sistema_prompt or "").strip() or sistema_conv or _SISTEMA_ASISTENTE
    sistema_efectivo = "\n\n".join(
        p for p in (sistema_base_asist, enrutado_asist["instruccion"], *bloques_skills_asist) if p
    )

    seleccion_modelo: dict[str, Any] | None = None
    modelo_consulta = seleccion_nube_asist["modelo"] if seleccion_nube_asist is not None else datos.modelo
    if proveedor_efectivo == "ollama":
        seleccion_modelo = proveedores_ia.seleccionar_modelo_ollama(mensaje, datos.modelo, modo=datos.modo)
        modelo_consulta = seleccion_modelo["modelo"]

    respuesta = _consultar_ia(proveedor_efectivo, prompt_final, modelo_consulta, sistema_efectivo)
    info_sel = seleccion_modelo or (
        {
            "modelo": f"{seleccion_nube_asist['proveedor']} · {seleccion_nube_asist['modelo']}",
            "motivo": seleccion_nube_asist["motivo"],
        }
        if seleccion_nube_asist is not None
        else None
    )
    if info_sel is not None and isinstance(respuesta, dict):
        respuesta["modelo_elegido"] = info_sel["modelo"]
        respuesta["motivo_modelo"] = info_sel["motivo"]
    if respuesta.get("ok"):
        salida_resp = _responder(True, "consulta", respuesta.get("respuesta", ""), respuesta,
                                 ["/auto", "/auditar"])
        if info_sel is not None:
            salida_resp["modelo_elegido"] = info_sel["modelo"]
            salida_resp["motivo_modelo"] = info_sel["motivo"]
        return salida_resp
    return _responder(False, "consulta", f"No se pudo consultar a {proveedor_efectivo}: {respuesta.get('error', 'error desconocido')}",
                      None, ["Prueba con otro proveedor (gemini, claude)", "/auditar"])


@app.post("/api/auditoria/ejecutar")
def ejecutar_auditoria(datos: AuditoriaEntrada | None = None) -> dict[str, Any]:
    """Ejecuta la auto-auditoria del estudio o de un proyecto externo."""
    datos = datos or AuditoriaEntrada()
    return auditor.ejecutar_auto_auditoria(
        incluir_ui=datos.incluir_ui,
        analizar_con_ia=datos.analizar_con_ia,
        proveedor=datos.proveedor,
        funcion_ia=_consultar_ia,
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


@app.post("/api/codigo/explorar")
def explorar_proyecto_codigo(datos: ExplorarProyectoEntrada | None = None) -> dict[str, Any]:
    """Lista carpetas y archivos de un proyecto para inspeccion en solo lectura."""
    datos = datos or ExplorarProyectoEntrada()
    return explorador.listar_arbol_proyecto(datos.ruta_app, datos.profundidad)


@app.post("/api/codigo/leer-archivo")
def leer_archivo_codigo(datos: LeerArchivoEntrada) -> dict[str, Any]:
    """Lee un archivo del proyecto bloqueando rutas sensibles y path traversal."""
    return explorador.leer_archivo_proyecto(datos.ruta_app, datos.ruta_relativa)


@app.get("/api/backend/bd")
def inspeccionar_bd_backend() -> dict[str, Any]:
    """Devuelve tablas, columnas y conteo de filas de SQLite."""
    return explorador.inspeccionar_bd_estudio()


@app.get("/api/backend/entorno")
def estado_entorno_backend() -> dict[str, Any]:
    """Devuelve diagnostico tecnico del entorno local sin exponer secretos."""
    return explorador.estado_entorno_tecnico()


def _registrar_herramientas_mcp_estudio() -> None:
    """Conecta los ejecutores reales del estudio al registro MCP."""
    servidor_mcp.registrar_ejecutores_mcp(
        {
            "listar_plantillas": lambda _args: {
                "ok": True,
                "plantillas": gestor_plantillas.listar_plantillas(),
            },
            "exportar_pieza": lambda args: exportar_render(RenderEntrada(**args)),
            "generar_copy_marca": lambda args: _asegurar_ia() or cliente_ollama.generar_copy_pieza(
                tema=str(args.get("tema", "")),
                formato=str(args.get("formato", "4:5")),
                tono=str(args.get("tono", "directo")),
                modelo=str(args.get("modelo", configuracion.MODELO_REDACCION_DEFECTO)),
            ),
            "analizar_referente": lambda args: ingestor.analizar_referente(
                int(args["referente_id"])
            ),
            "planificar_repurposing": lambda args: {
                "ok": True,
                "tareas_creadas": kanban.planificar_repurposing(
                    tema=str(args.get("tema", "")),
                    canales=args.get("canales"),
                ),
            },
            "estado_multimedia": lambda _args: {
                "ok": True,
                **procesador.estado_multimedia(),
            },
            "generar_app_estructurada": lambda args: generar_app_codigo(
                GenerarAppEntrada(**args)
            ),
            "consultar_ia_codigo": lambda args: consultar_ia_codigo(ConsultarIaEntrada(**args)),
            "analizar_app_automatico": lambda args: auto_analizar_codigo(AutoAnalizarEntrada(**args)),
            "generar_mapa_proyecto": lambda args: generar_mapa_codigo(MapaProyectoEntrada(**args)),
            "ejecutar_swarm_codigo": lambda args: ejecutar_swarm_codigo(SwarmEjecutarEntrada(**args)),
            "auditar_estudio": lambda args: ejecutar_auditoria(AuditoriaEntrada(**args)),
            "obtener_config_mcp_clientes": lambda _args: {
                "ok": True,
                **proveedores_ia.obtener_snippets_mcp(),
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


class InspectorVivoSesionEntrada(BaseModel):
    url_app: str = Field(..., min_length=1)


class InspectorVivoCambiosEntrada(BaseModel):
    url_app: str = Field(..., min_length=1)
    marcadores: list[dict[str, Any]] = Field(default_factory=list)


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
            from urllib.parse import unquote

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
