"""Servidor HTTP FastAPI de Map_Studio."""

from contextlib import asynccontextmanager
from pathlib import Path
import re
from typing import Any, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from Backend import base_datos, cola_gpu, colores, rutas
from Modulos.Diseno import gestor_plantillas, tokens
from Modulos.Flujos import kanban
from Modulos.Ia import motores
from Modulos.Mcp import servidor_mcp
from Modulos.Multimedia import procesador
from Modulos.Publicacion import canales
from Modulos.Redaccion import cliente_ollama
from Modulos.Referentes import ingestor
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


class ReferenteEntrada(BaseModel):
    nombre: str = Field(..., min_length=1)
    origen: str = Field(..., min_length=1)
    tipo: str = Field(default="local")


class TareaEntrada(BaseModel):
    titulo: str = Field(..., min_length=1)
    descripcion: str = Field(default="")
    estado: str = Field(default="idea")
    prioridad: int = Field(default=2, ge=1, le=5)
    webhook_n8n: str = Field(default="")


class TareaEstadoEntrada(BaseModel):
    estado: str
    notificar_n8n: bool = True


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
    modelo: str = Field(default="qwen2.5:7b")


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
    modelo: str = Field(default="qwen2.5:7b")


class ProcesarMultimediaEntrada(BaseModel):
    ruta_video: str = Field(..., min_length=1)
    quemar_subtitulos: bool = Field(default=True)
    ruta_portada: str | None = Field(default=None)


class ExportarWebEntrada(BaseModel):
    ruta_destino: str = Field(..., min_length=1)


class AutoIterarEntrada(BaseModel):
    modelo: str = Field(default="qwen2.5:7b")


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
    )
    return {"referente": referente}


@app.post("/api/referentes/{referente_id}/analizar")
def ejecutar_analisis_referente(referente_id: int) -> dict[str, Any]:
    """Escanea un referente registrado y actualiza su resumen de tokens."""
    try:
        return ingestor.analizar_referente(referente_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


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
        "formatos": ["4:5", "9:16", "16:9"],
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
    try:
        analisis = ingestor.analizar_referente(referente_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    referentes = {r["id"]: r for r in ingestor.listar_referentes()}
    nombre_ref = referentes.get(referente_id, {}).get("nombre", f"ref_{referente_id}")
    resumen = analisis.get("resumen", {})

    plantilla_datos = _construir_plantilla_base_referente(referente_id, nombre_ref, resumen)
    origen_ia = False

    salud_ollama = cliente_ollama.verificar_salud_ollama()
    if salud_ollama.get("disponible"):
        try:
            sintesis = cliente_ollama.sintetizar_plantilla_desde_referente(
                nombre_referente=nombre_ref,
                resumen=resumen,
                modelo="qwen2.5:7b",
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
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (FileNotFoundError, OSError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/api/redaccion/estado")
def obtener_estado_redaccion() -> dict[str, Any]:
    """Verifica la disponibilidad del servidor local Ollama y sus modelos."""
    return cliente_ollama.verificar_salud_ollama()


@app.post("/api/redaccion/generar-copy")
def generar_copy_redaccion(datos: CopyEntrada) -> dict[str, Any]:
    """Genera copy estructurado para una pieza usando Ollama."""
    try:
        return cliente_ollama.generar_copy_pieza(
            tema=datos.tema,
            formato=datos.formato,
            tono=datos.tono,
            modelo=datos.modelo,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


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
    try:
        return cliente_ollama.iterar_copy_con_reglas(
            tema=datos.tema,
            formato=datos.formato,
            tono=datos.tono,
            max_intentos=datos.max_intentos,
            modelo=datos.modelo,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/flujos/tareas")
def obtener_tareas_flujo(estado: str | None = None) -> dict[str, Any]:
    """Lista las tarjetas del tablero Kanban."""
    try:
        tareas = kanban.listar_tareas(estado=estado)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"estados": list(kanban.ESTADOS_KANBAN), "tareas": tareas}


@app.post("/api/flujos/tareas", status_code=201)
def crear_tarea_flujo(datos: TareaEntrada) -> dict[str, Any]:
    """Crea una nueva tarjeta en el tablero Kanban."""
    try:
        tarea = kanban.crear_tarea(
            titulo=datos.titulo,
            descripcion=datos.descripcion,
            estado=datos.estado,
            prioridad=datos.prioridad,
            webhook_n8n=datos.webhook_n8n,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"tarea": tarea}


@app.patch("/api/flujos/tareas/{tarea_id}")
def mover_tarea_flujo(tarea_id: int, datos: TareaEstadoEntrada) -> dict[str, Any]:
    """Cambia el estado de una tarjeta Kanban."""
    try:
        tarea = kanban.mover_tarea(
            tarea_id=tarea_id,
            nuevo_estado=datos.estado,
            notificar_n8n=datos.notificar_n8n,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"tarea": tarea}


@app.delete("/api/flujos/tareas/{tarea_id}")
def eliminar_tarea_flujo(tarea_id: int) -> dict[str, Any]:
    """Elimina una tarjeta del tablero Kanban."""
    try:
        eliminada = kanban.eliminar_tarea(tarea_id=tarea_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"eliminada": eliminada, "id": tarea_id}


@app.post("/api/flujos/repurposing", status_code=201)
def planificar_repurposing_flujo(datos: RepurposingEntrada) -> dict[str, Any]:
    """Crea tarjetas Kanban de repurposing para los canales indicados o por defecto."""
    try:
        tareas_creadas = kanban.planificar_repurposing(
            tema=datos.tema,
            canales=datos.canales,
            webhook_n8n=datos.webhook_n8n,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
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

    try:
        html_pieza = exportador.compilar_html_pieza(datos.model_dump(), tokens_css)
        resultado = exportador.exportar_pieza_html(
            html_contenido=html_pieza,
            nombre_archivo=nombre_limpio,
            formato=datos.formato,
            tipo_imagen=datos.tipo_imagen,
            device_scale_factor=datos.device_scale_factor,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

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
    try:
        return procesador.procesar_clip_vertical(
            ruta_video=datos.ruta_video,
            quemar_subtitulos=datos.quemar_subtitulos,
            ruta_portada=datos.ruta_portada,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/mcp/herramientas")
def obtener_herramientas_mcp() -> dict[str, Any]:
    """Lista las herramientas MCP expuestas por Map_Studio."""
    return {"herramientas": servidor_mcp.listar_herramientas_mcp()}


@app.post("/api/diseno/exportar-web")
def exportar_kit_web_diseno(datos: ExportarWebEntrada) -> dict[str, Any]:
    """Exporta tokens_m13.css y tokens_estudio.json hacia <ruta_destino>/Map_Studio_Tokens/."""
    try:
        return gestor_plantillas.exportar_kit_web(datos.ruta_destino)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/estudio/auto-iterar")
def auto_iterar_estudio(datos: AutoIterarEntrada | None = None) -> dict[str, Any]:
    """Evalua plantillas frente a referentes y propone variantes A/B con Ollama."""
    modelo = datos.modelo if datos is not None else "qwen2.5:7b"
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
    try:
        return canales.publicar_en_canal(
            canal=datos.canal,
            titulo=datos.titulo,
            copy=datos.copy,
            ruta_archivo=datos.ruta_archivo,
            destino=datos.destino,
            simular=datos.simular,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _registrar_herramientas_mcp_estudio() -> None:
    """Conecta los ejecutores reales del estudio al registro MCP."""
    servidor_mcp.registrar_ejecutores_mcp(
        {
            "listar_plantillas": lambda _args: {
                "ok": True,
                "plantillas": gestor_plantillas.listar_plantillas(),
            },
            "exportar_pieza": lambda args: exportar_render(RenderEntrada(**args)),
            "generar_copy_marca": lambda args: cliente_ollama.generar_copy_pieza(
                tema=str(args.get("tema", "")),
                formato=str(args.get("formato", "4:5")),
                tono=str(args.get("tono", "directo")),
                modelo=str(args.get("modelo", "qwen2.5:7b")),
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
        }
    )


_registrar_herramientas_mcp_estudio()

_dir_ui_dist = rutas.RAIZ / "Ui" / "dist"
if _dir_ui_dist.is_dir():
    app.mount("/", StaticFiles(directory=str(_dir_ui_dist), html=True), name="ui_estatica")
