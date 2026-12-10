import type {
  ActivoExportado,
  ArchivoDocumentacion,
  ArquetipoApp,
  ArquetipoEstetico,
  CatalogoChatRespuesta,
  EstadoKanban,
  EstadoMotorVisual,
  ConversacionChat,
  ConversacionConMensajes,
  EstadoMultimedia,
  EventoChatStream,
  FaseAlcanceApp,
  FormatoPieza,
  FrameworkExportacion,
  HerramientaMcp,
  MapaCanalesPublicacion,
  MarcaEstudio,
  MarcadorInspectorVivo,
  ModeloOllamaInfo,
  MotorMcp,
  PiezaGuardada,
  PlantillaEstudio,
  ReferenciaRedSocial,
  ReferenteArquitectura,
  ReferenteWeb,
  RespuestaAnalizarImagenGemma,
  RespuestaAsistente,
  RespuestaAuditoria,
  RespuestaAuditoriaUi,
  RespuestaAutoAnalisis,
  RespuestaAutoIterarEstudio,
  RespuestaCambiosInspectorVivo,
  RespuestaCatalogoVivo,
  RespuestaCompararArquitecturas,
  RespuestaConsultarCodigo,
  RespuestaEjecutarSwarm,
  RespuestaEliminarTarea,
  RespuestaEnviarPublicacion,
  RespuestaEstadoPublicacion,
  RespuestaExplorarProyecto,
  RespuestaExportarKitWeb,
  RespuestaGenerarApp,
  RespuestaGenerarImagenIA,
  RespuestaGenerarVideoIA,
  RespuestaGuardarPiezaCatalogoVivo,
  RespuestaIterarPieza,
  RespuestaLeerArchivo,
  RespuestaMapaProyecto,
  RespuestaPlanSwarm,
  RespuestaPlantillas,
  RespuestaProcesarClipVertical,
  RespuestaProveedoresCodigo,
  RespuestaRefinarPrompt,
  RespuestaRepurposing,
  RespuestaSesionInspectorVivo,
  RespuestaTareas,
  RespuestaTendencias,
  RespuestaValidarCatalogoVivo,
  RespuestaVerificarCruzada,
  ResultadoContrasteWcag,
  ResultadoElegirCarpeta,
  ResultadoExportarFramework,
  ResultadoValidarCarpeta,
  ResumenAnalisisReferente,
  SaludServidor,
  SolicitudAsistente,
  SolicitudAuditoria,
  SolicitudAuditoriaUi,
  SolicitudAutoAnalisis,
  SolicitudChatStream,
  SolicitudConsultarCodigo,
  SolicitudCrearTareaFlujo,
  SolicitudEnviarPublicacion,
  SolicitudGenerarApp,
  SolicitudGuardarPiezaCatalogoVivo,
  SolicitudIterarPieza,
  SolicitudProcesarClipVertical,
  SolicitudRepurposing,
  TareaFlujo,
  TareaSwarmPlan,
  TemplateExtraido,
  TipoReferente,
  TokensFrontend,
  VariantePieza,
} from "./tipos";

export type ResultadoApi<T> = { ok: true; datos: T } | { ok: false; error: string };

const ERROR_RED = "No se pudo contactar con el backend.";

async function extraerMensajeError(respuesta: Response): Promise<string> {
  let detalle = `Error HTTP ${respuesta.status}`;
  try {
    const cuerpoError = (await respuesta.json()) as {
      detail?: unknown;
      error?: unknown;
      message?: unknown;
    };
    const candidato = [cuerpoError.detail, cuerpoError.error, cuerpoError.message].find(
      (valor): valor is string => typeof valor === "string"
    );
    detalle = candidato ?? detalle;
  } catch {
    // Ignorar si el cuerpo de error no es JSON valido
  }
  return detalle;
}

/** Unico punto de acceso HTTP: nunca lanza y nunca fabrica datos. */
async function llamarApi<T>(
  ruta: string,
  opciones?: RequestInit
): Promise<ResultadoApi<T>> {
  let respuesta: Response;
  try {
    respuesta = await fetch(ruta, {
      ...opciones,
      headers: { "Content-Type": "application/json", ...opciones?.headers },
    });
  } catch {
    return { ok: false, error: ERROR_RED };
  }
  if (!respuesta.ok) {
    return { ok: false, error: await extraerMensajeError(respuesta) };
  }
  try {
    return { ok: true, datos: (await respuesta.json()) as T };
  } catch {
    return { ok: false, error: "Respuesta invalida del backend." };
  }
}

function enviarJson<T>(
  ruta: string,
  cuerpo: unknown,
  metodo: "POST" | "PATCH" | "PUT" = "POST"
): Promise<ResultadoApi<T>> {
  return llamarApi<T>(ruta, { method: metodo, body: JSON.stringify(cuerpo) });
}

function transformar<T, U>(
  resultado: ResultadoApi<T>,
  convertir: (datos: T) => U
): ResultadoApi<U> {
  return resultado.ok ? { ok: true, datos: convertir(resultado.datos) } : resultado;
}

function textos(valor: unknown): string[] {
  return Array.isArray(valor)
    ? valor.filter((item): item is string => typeof item === "string")
    : [];
}

function texto(valor: unknown): string {
  return typeof valor === "string" ? valor : "";
}

const FORMATOS_VALIDOS: FormatoPieza[] = ["4:5", "9:16", "16:9", "landing"];

const ARQUETIPOS_VALIDOS: ArquetipoEstetico[] = [
  "m13-fusion",
  "questrade-editorial",
  "zero-bento",
  "kit-101-redes",
];

/** Pista en el codigo de la plantilla -> arquetipo visual del lienzo. */
const PISTAS_ARQUETIPO: Array<[string, ArquetipoEstetico]> = [
  ["m13", "m13-fusion"],
  ["questrade", "questrade-editorial"],
  ["zero", "zero-bento"],
  ["101", "kit-101-redes"],
];

function normalizarPlantilla(cruda: Record<string, unknown>): PlantillaEstudio | null {
  if (typeof cruda.codigo !== "string") return null;
  const codigo = cruda.codigo;

  const arquetipo =
    ARQUETIPOS_VALIDOS.find((valor) => valor === cruda.arquetipo) ??
    PISTAS_ARQUETIPO.find(([pista]) => codigo.includes(pista))?.[1] ??
    // shortcut: plantillas sin pista de arquetipo (p. ej. ref_*) se pintan con el tema M13, afinar si se añaden arquetipos
    "m13-fusion";

  const formato_base =
    [cruda.formato_base, ...(Array.isArray(cruda.formatos) ? cruda.formatos : [])].find(
      (valor): valor is FormatoPieza => FORMATOS_VALIDOS.includes(valor as FormatoPieza)
    ) ?? "4:5";

  const paleta =
    cruda.paleta && typeof cruda.paleta === "object" && !Array.isArray(cruda.paleta)
      ? textos(Object.values(cruda.paleta))
      : textos(cruda.paleta);

  const slots = Array.isArray(cruda.slots) ? (cruda.slots as Record<string, unknown>[]) : [];
  const porSlot = (id: string, alterno: unknown) =>
    texto(alterno) || texto(slots.find((slot) => slot?.id === id)?.valor_defecto);

  return {
    codigo,
    nombre: texto(cruda.nombre) || codigo,
    arquetipo,
    descripcion: texto(cruda.descripcion),
    formato_base,
    contraste_claro:
      typeof cruda.contraste_claro === "boolean"
        ? cruda.contraste_claro
        : arquetipo === "questrade-editorial",
    etiqueta: porSlot("etiqueta_superior", cruda.etiqueta),
    titular_ejemplo: porSlot("titular", cruda.titular_ejemplo),
    subtitulo_ejemplo: porSlot("subtitulo", cruda.subtitulo_ejemplo),
    cta_ejemplo: porSlot("cta", cruda.cta_ejemplo),
    paleta,
    metrica_bento: texto(cruda.metrica_bento),
  };
}

export async function obtenerSalud(): Promise<SaludServidor> {
  const resultado = await llamarApi<SaludServidor>("/api/salud");
  if (resultado.ok) return { ...resultado.datos, modo_offline: false };
  return {
    estado: "offline",
    servicio: "Map_Studio",
    motor_gpu_activo: null,
    modo_offline: true,
  };
}

export async function obtenerPlantillas(): Promise<ResultadoApi<RespuestaPlantillas>> {
  const resultado = await llamarApi<{
    tokens?: Record<string, unknown>;
    plantillas?: Record<string, unknown>[];
  }>("/api/plantillas");
  return transformar(resultado, (datos) => ({
    tokens: datos.tokens ?? {},
    plantillas: Array.isArray(datos.plantillas)
      ? datos.plantillas
          .map(normalizarPlantilla)
          .filter((plantilla): plantilla is PlantillaEstudio => plantilla !== null)
      : [],
  }));
}

function normalizarResumenReferente(
  crudo: unknown
): ResumenAnalisisReferente | undefined {
  if (!crudo || typeof crudo !== "object") {
    return undefined;
  }
  const obj = crudo as Record<string, unknown>;
  return {
    colores: textos(obj.colores),
    variables_css: Array.isArray(obj.variables_css) ? textos(obj.variables_css) : undefined,
    fuentes: textos(obj.fuentes),
    patrones: textos(obj.patrones),
    archivos_escaneados:
      typeof obj.archivos_escaneados === "number" ? obj.archivos_escaneados : undefined,
  };
}

function normalizarReferente(crudo: Record<string, unknown>): ReferenteWeb {
  let resumenCrudo = crudo.resumen;
  if (!resumenCrudo && typeof crudo.resumen_json === "string" && crudo.resumen_json.trim()) {
    try {
      resumenCrudo = JSON.parse(crudo.resumen_json);
    } catch {
      resumenCrudo = undefined;
    }
  }
  const resumen = normalizarResumenReferente(resumenCrudo);
  const paleta = Array.isArray(crudo.paleta) ? textos(crudo.paleta) : resumen?.colores ?? [];
  const tipografia = Array.isArray(crudo.tipografia)
    ? textos(crudo.tipografia)
    : resumen?.fuentes ?? [];
  const patrones = Array.isArray(crudo.patrones)
    ? textos(crudo.patrones)
    : resumen?.patrones ?? [];
  const resumen_ia =
    typeof crudo.resumen_ia === "string"
      ? crudo.resumen_ia
      : resumen?.archivos_escaneados !== undefined
        ? `ADN extraido de ${resumen.archivos_escaneados} archivo(s).`
        : "";

  return {
    id: typeof crudo.id === "number" ? crudo.id : 0,
    nombre: typeof crudo.nombre === "string" ? crudo.nombre : "Referente",
    origen: texto(crudo.origen),
    tipo: typeof crudo.tipo === "string" ? crudo.tipo : "web",
    estado: typeof crudo.estado === "string" ? crudo.estado : "registrado",
    etiquetas: Array.isArray(crudo.etiquetas) ? textos(crudo.etiquetas) : [],
    guardado: Boolean(crudo.guardado),
    captura_url: typeof crudo.captura_url === "string" ? crudo.captura_url : "",
    paleta,
    tipografia,
    patrones,
    resumen_ia,
    resumen,
    creado_en: typeof crudo.creado_en === "string" ? crudo.creado_en : undefined,
    actualizado_en:
      typeof crudo.actualizado_en === "string" ? crudo.actualizado_en : undefined,
  };
}

export async function obtenerReferentes(): Promise<ResultadoApi<ReferenteWeb[]>> {
  const resultado = await llamarApi<{ referentes?: Record<string, unknown>[] }>(
    "/api/referentes"
  );
  return transformar(resultado, (datos) =>
    Array.isArray(datos.referentes) ? datos.referentes.map(normalizarReferente) : []
  );
}

export async function crearReferente(entrada: {
  nombre: string;
  origen: string;
  tipo: TipoReferente | string;
  etiquetas?: string[];
}): Promise<ResultadoApi<ReferenteWeb>> {
  const resultado = await enviarJson<{ referente: Record<string, unknown> }>(
    "/api/referentes",
    entrada
  );
  return transformar(resultado, (datos) => normalizarReferente(datos.referente));
}

export async function actualizarReferente(
  referenteId: number,
  cambios: { guardado?: boolean; etiquetas?: string[] }
): Promise<ResultadoApi<ReferenteWeb>> {
  const resultado = await enviarJson<{ referente: Record<string, unknown> }>(
    `/api/referentes/${referenteId}`,
    cambios,
    "PATCH"
  );
  return transformar(resultado, (datos) => normalizarReferente(datos.referente));
}

export async function listarTemplatesExtraidos(): Promise<ResultadoApi<TemplateExtraido[]>> {
  const res = await llamarApi<{ templates: TemplateExtraido[] }>("/api/templates-extraidos");
  return transformar(res, (crudo) => (Array.isArray(crudo.templates) ? crudo.templates : []));
}

export async function extraerTemplate(entrada: {
  origen: string;
  nombre?: string;
  licencia?: string;
  etiquetas?: string[];
}): Promise<ResultadoApi<TemplateExtraido>> {
  const res = await enviarJson<{ template: TemplateExtraido }>(
    "/api/templates-extraidos/extraer",
    entrada
  );
  return transformar(res, (crudo) => crudo.template);
}

export async function eliminarTemplateExtraido(
  templateId: number
): Promise<ResultadoApi<{ eliminado: boolean; id: number }>> {
  return llamarApi<{ eliminado: boolean; id: number }>(
    `/api/templates-extraidos/${templateId}`,
    { method: "DELETE" }
  );
}

export function exportarTemplateFramework(
  templateId: number,
  framework: FrameworkExportacion
): Promise<ResultadoApi<ResultadoExportarFramework>> {
  return enviarJson<ResultadoExportarFramework>(
    `/api/templates-extraidos/${templateId}/exportar`,
    { framework }
  );
}

export function buscarTendenciasDiseno(
  q = "",
  categoria: "todas" | "diseno" | "marketing" = "todas",
  limite = 12
): Promise<ResultadoApi<RespuestaTendencias>> {
  const params = new URLSearchParams({
    q: q.trim(),
    categoria,
    limite: String(limite),
  });
  return llamarApi<RespuestaTendencias>(`/api/diseno/tendencias?${params.toString()}`);
}

export async function listarReferenciasRedes(
  plataforma?: string
): Promise<ResultadoApi<ReferenciaRedSocial[]>> {
  const sufijo = plataforma?.trim()
    ? `?plataforma=${encodeURIComponent(plataforma.trim())}`
    : "";
  const res = await llamarApi<{ referencias: ReferenciaRedSocial[] }>(
    `/api/diseno/referencias-redes${sufijo}`
  );
  return transformar(res, (crudo) => (Array.isArray(crudo.referencias) ? crudo.referencias : []));
}

export async function crearReferenciaRed(entrada: {
  url: string;
  nombre?: string;
  etiquetas?: string[];
  notas?: string;
}): Promise<ResultadoApi<ReferenciaRedSocial>> {
  const res = await enviarJson<{ referencia: ReferenciaRedSocial }>(
    "/api/diseno/referencias-redes",
    entrada
  );
  return transformar(res, (crudo) => crudo.referencia);
}

export function eliminarReferenciaRed(
  referenciaId: number
): Promise<ResultadoApi<{ eliminada: boolean; id: number }>> {
  return llamarApi<{ eliminada: boolean; id: number }>(
    `/api/diseno/referencias-redes/${referenciaId}`,
    { method: "DELETE" }
  );
}

export async function listarReferentesArquitectura(
  tipoProyecto?: string
): Promise<ResultadoApi<ReferenteArquitectura[]>> {
  const sufijo = tipoProyecto?.trim()
    ? `?tipo_proyecto=${encodeURIComponent(tipoProyecto.trim())}`
    : "";
  const res = await llamarApi<{ referentes: ReferenteArquitectura[] }>(
    `/api/codigo/referentes-arquitectura${sufijo}`
  );
  return transformar(res, (crudo) => (Array.isArray(crudo.referentes) ? crudo.referentes : []));
}

export function compararArquitecturasCodigo(
  tipoProyecto: string,
  escenario: string
): Promise<ResultadoApi<RespuestaCompararArquitecturas>> {
  const params = new URLSearchParams({ tipo_proyecto: tipoProyecto, escenario });
  return llamarApi<RespuestaCompararArquitecturas>(
    `/api/codigo/referentes-arquitectura/comparar?${params.toString()}`
  );
}

export async function crearReferenteArquitectura(entrada: {
  nombre: string;
  tipo_proyecto: string;
  patron: string;
  estructura: string[];
  capas: string[];
  patrones: string[];
  ventajas: string[];
  desventajas: string[];
  cuando_usar: string;
  etiquetas?: string[];
}): Promise<ResultadoApi<ReferenteArquitectura>> {
  const res = await enviarJson<{ referente: ReferenteArquitectura }>(
    "/api/codigo/referentes-arquitectura",
    entrada
  );
  return transformar(res, (crudo) => crudo.referente);
}

export function eliminarReferenteArquitectura(
  refId: number
): Promise<ResultadoApi<{ eliminada: boolean; id: number }>> {
  return llamarApi<{ eliminada: boolean; id: number }>(
    `/api/codigo/referentes-arquitectura/${refId}`,
    { method: "DELETE" }
  );
}

export function refinarPromptChat(entrada: {
  prompt: string;
  ruta_app?: string;
  proveedor?: string;
}): Promise<ResultadoApi<RespuestaRefinarPrompt>> {
  return enviarJson<RespuestaRefinarPrompt>("/api/chat/refinar", {
    prompt: entrada.prompt.trim(),
    ...(entrada.ruta_app?.trim() ? { ruta_app: entrada.ruta_app.trim() } : {}),
    ...(entrada.proveedor ? { proveedor: entrada.proveedor } : {}),
  });
}

export function verificarRespuestaChat(entrada: {
  prompt: string;
  respuesta: string;
  proveedor_origen: string;
  proveedor_verificador?: string;
}): Promise<ResultadoApi<RespuestaVerificarCruzada>> {
  return enviarJson<RespuestaVerificarCruzada>("/api/chat/verificar", entrada);
}

export function obtenerEstadoMotorVisual(): Promise<ResultadoApi<EstadoMotorVisual>> {
  return llamarApi<EstadoMotorVisual>("/api/multimedia/visual/estado");
}

export function generarImagenVisualIA(entrada: {
  prompt: string;
  aspecto?: string;
  motor?: string;
}): Promise<ResultadoApi<RespuestaGenerarImagenIA>> {
  return enviarJson<RespuestaGenerarImagenIA>("/api/multimedia/visual/imagen", entrada);
}

export function generarVideoVisualIA(entrada: {
  prompt: string;
  aspecto?: string;
  duracion_segundos?: number;
}): Promise<ResultadoApi<RespuestaGenerarVideoIA>> {
  return enviarJson<RespuestaGenerarVideoIA>("/api/multimedia/visual/video", entrada);
}

export function analizarImagenGemma(entrada: {
  nombre_archivo: string;
  origen?: "exportaciones" | "capturas";
  pregunta?: string;
}): Promise<ResultadoApi<RespuestaAnalizarImagenGemma>> {
  return enviarJson<RespuestaAnalizarImagenGemma>("/api/multimedia/visual/analizar-imagen", entrada);
}

interface RespuestaAnalizarReferente {
  referente_id: number;
  estado: string;
  resumen: ResumenAnalisisReferente | null;
  referente: ReferenteWeb | null;
}

export async function analizarReferente(
  referenteId: number
): Promise<ResultadoApi<RespuestaAnalizarReferente>> {
  const resultado = await llamarApi<{
    referente_id?: number;
    estado?: string;
    resumen?: unknown;
    referente?: Record<string, unknown>;
  }>(`/api/referentes/${referenteId}/analizar`, { method: "POST" });
  return transformar(resultado, (datos) => {
    const referente = datos.referente ? normalizarReferente(datos.referente) : null;
    return {
      referente_id: datos.referente_id ?? referenteId,
      estado: datos.estado ?? referente?.estado ?? "analizado",
      resumen: normalizarResumenReferente(datos.resumen) ?? null,
      referente,
    };
  });
}

export interface RespuestaGenerarPlantillaReferente {
  referente_id: number;
  origen_ia: boolean;
  plantilla: Record<string, unknown>;
  resumen_referente: ResumenAnalisisReferente | null;
}

export async function generarPlantillaDesdeReferente(
  referenteId: number
): Promise<ResultadoApi<RespuestaGenerarPlantillaReferente>> {
  const resultado = await llamarApi<{
    referente_id?: number;
    origen_ia?: boolean;
    plantilla?: Record<string, unknown>;
    resumen_referente?: unknown;
  }>(`/api/referentes/${referenteId}/generar-plantilla`, { method: "POST" });
  return transformar(resultado, (crudo) => ({
    referente_id: crudo.referente_id ?? referenteId,
    origen_ia: Boolean(crudo.origen_ia),
    plantilla: crudo.plantilla ?? {},
    resumen_referente: normalizarResumenReferente(crudo.resumen_referente) ?? null,
  }));
}

export async function obtenerTareasFlujo(): Promise<ResultadoApi<RespuestaTareas>> {
  const resultado = await llamarApi<{ estados?: string[]; tareas?: TareaFlujo[] }>(
    "/api/flujos/tareas"
  );
  return transformar(resultado, (datos) => ({
    estados: textos(datos.estados),
    tareas: Array.isArray(datos.tareas) ? datos.tareas : [],
  }));
}

export async function crearTareaFlujo(
  entrada: SolicitudCrearTareaFlujo
): Promise<ResultadoApi<TareaFlujo>> {
  const resultado = await enviarJson<{ tarea: TareaFlujo }>("/api/flujos/tareas", {
    titulo: entrada.titulo,
    descripcion: entrada.descripcion ?? "",
    estado: entrada.estado ?? "idea",
    prioridad: entrada.prioridad ?? 2,
    webhook_n8n: entrada.webhook_n8n ?? "",
    fecha_programada: entrada.fecha_programada ?? "",
  });
  return transformar(resultado, (datos) => datos.tarea);
}

export async function moverTareaFlujo(
  tareaId: number,
  estado: EstadoKanban,
  notificarN8n = true
): Promise<ResultadoApi<TareaFlujo>> {
  const resultado = await enviarJson<{ tarea: TareaFlujo }>(
    `/api/flujos/tareas/${tareaId}`,
    { estado, notificar_n8n: notificarN8n },
    "PATCH"
  );
  return transformar(resultado, (datos) => datos.tarea);
}

export async function eliminarTareaFlujo(
  tareaId: number
): Promise<ResultadoApi<RespuestaEliminarTarea>> {
  const resultado = await llamarApi<{ eliminada?: boolean; id?: number }>(
    `/api/flujos/tareas/${tareaId}`,
    { method: "DELETE" }
  );
  return transformar(resultado, (datos) => ({
    eliminada: Boolean(datos.eliminada ?? true),
    id: typeof datos.id === "number" ? datos.id : tareaId,
  }));
}

export async function planificarRepurposing(
  entrada: SolicitudRepurposing
): Promise<ResultadoApi<TareaFlujo[]>> {
  const resultado = await enviarJson<RespuestaRepurposing>("/api/flujos/repurposing", {
    tema: entrada.tema,
    ...(entrada.canales ? { canales: entrada.canales } : {}),
    ...(entrada.webhook_n8n ? { webhook_n8n: entrada.webhook_n8n } : {}),
  });
  return transformar(resultado, (datos) =>
    Array.isArray(datos.tareas_creadas) ? datos.tareas_creadas : []
  );
}

export type TipoImagenExportacion = "png" | "webp";
export type EscalaDispositivoExportacion = 1 | 2;
type TemaRenderExportacion = "oscuro" | "claro";

interface SolicitudExportarRender {
  plantilla_codigo: string;
  formato: FormatoPieza;
  titular: string;
  subtitulo: string;
  cta: string;
  etiqueta: string;
  variante: VariantePieza;
  tema: TemaRenderExportacion;
  tipo_imagen: TipoImagenExportacion;
  nombre_archivo?: string;
  device_scale_factor?: EscalaDispositivoExportacion;
  colores?: Partial<Record<"fondo" | "texto" | "primario" | "acento", string>>;
}

interface DimensionesRender {
  ancho: number;
  alto: number;
}

export interface RespuestaExportarRender {
  renderizado: boolean;
  estado: string;
  formato: string;
  dimensiones: DimensionesRender;
  archivo: string;
  url_descarga: string;
  ruta_salida: string;
}

export interface ItemExportacion {
  archivo: string;
  tamano_bytes: number;
  modificado_en: string;
  url_descarga: string;
}

export function exportarRender(
  entrada: SolicitudExportarRender
): Promise<ResultadoApi<RespuestaExportarRender>> {
  return enviarJson<RespuestaExportarRender>("/api/render/exportar", entrada);
}

export async function listarExportaciones(): Promise<ResultadoApi<ItemExportacion[]>> {
  const resultado = await llamarApi<{ exportaciones?: ItemExportacion[] }>(
    "/api/render/exportaciones"
  );
  return transformar(resultado, (datos) =>
    Array.isArray(datos.exportaciones) ? datos.exportaciones : []
  );
}

export const MODELO_REDACCION = "qwen2.5:7b";

/** Prefiere el modelo de redaccion si esta instalado; Ollama lista alfabeticamente y gemma3 saldria primero. */
export function elegirModeloRedaccion(instalados: string[] | undefined): string {
  if (!instalados || instalados.length === 0) return MODELO_REDACCION;
  return instalados.includes(MODELO_REDACCION) ? MODELO_REDACCION : instalados[0];
}

export interface MotorIA {
  id: string;
  nombre: string;
  instalado: boolean;
  activo: boolean;
}

export async function obtenerMotoresIA(): Promise<ResultadoApi<MotorIA[]>> {
  const resultado = await llamarApi<{ motores?: MotorIA[] }>("/api/ia/motores");
  if (!resultado.ok) return resultado;
  return {
    ok: true,
    datos: Array.isArray(resultado.datos.motores) ? resultado.datos.motores : [],
  };
}

export async function iniciarMotorIA(
  id: string
): Promise<{ ok: boolean; resultado?: string; error?: string }> {
  const respuesta = await llamarApi<{ resultado?: string }>(
    `/api/ia/motores/${encodeURIComponent(id)}/iniciar`,
    { method: "POST" }
  );
  return respuesta.ok
    ? { ok: true, resultado: respuesta.datos.resultado }
    : { ok: false, error: respuesta.error };
}

export async function detenerMotorIA(
  id: string
): Promise<{ ok: boolean; resultado?: string; error?: string }> {
  const respuesta = await llamarApi<{ resultado?: string }>(
    `/api/ia/motores/${encodeURIComponent(id)}/detener`,
    { method: "POST" }
  );
  return respuesta.ok
    ? { ok: true, resultado: respuesta.datos.resultado }
    : { ok: false, error: respuesta.error };
}

export interface EstadoOllama {
  disponible: boolean;
  modelos_instalados: string[];
  error: string | null;
}

interface SolicitudGenerarCopy {
  tema: string;
  formato: FormatoPieza;
  tono?: string;
  modelo?: string;
}

interface RespuestaGenerarCopy {
  titular: string;
  subtitulo: string;
  cta: string;
  etiqueta: string;
  hashtags?: string[];
}

interface SolicitudValidarMarca {
  titular: string;
  subtitulo: string;
  cta: string;
  hashtags?: string[];
  max_hashtags?: number;
}

export interface RespuestaValidarMarca {
  valido: boolean;
  alertas: string[];
}

export async function obtenerEstadoOllama(): Promise<ResultadoApi<EstadoOllama>> {
  const resultado = await llamarApi<{
    disponible?: boolean;
    modelos_instalados?: string[];
    error?: string | null;
  }>("/api/redaccion/estado");
  return transformar(resultado, (datos) => ({
    disponible: Boolean(datos.disponible),
    modelos_instalados: textos(datos.modelos_instalados),
    error: typeof datos.error === "string" ? datos.error : null,
  }));
}

export function generarCopyIA(
  entrada: SolicitudGenerarCopy
): Promise<ResultadoApi<RespuestaGenerarCopy>> {
  return enviarJson<RespuestaGenerarCopy>("/api/redaccion/generar-copy", {
    tema: entrada.tema,
    formato: entrada.formato,
    tono: entrada.tono ?? "directo",
    modelo: entrada.modelo ?? MODELO_REDACCION,
  });
}

export async function validarReglasMarca(
  entrada: SolicitudValidarMarca
): Promise<ResultadoApi<RespuestaValidarMarca>> {
  const resultado = await enviarJson<RespuestaValidarMarca>(
    "/api/redaccion/validar-marca",
    entrada
  );
  return transformar(resultado, (datos) => ({
    valido: Boolean(datos.valido),
    alertas: Array.isArray(datos.alertas) ? datos.alertas : [],
  }));
}

export async function iterarPiezaIA(
  entrada: SolicitudIterarPieza
): Promise<ResultadoApi<RespuestaIterarPieza>> {
  const resultado = await enviarJson<RespuestaIterarPieza>(
    "/api/redaccion/iterar-pieza",
    {
      tema: entrada.tema,
      formato: entrada.formato,
      tono: entrada.tono ?? "directo",
      max_intentos: entrada.max_intentos ?? 3,
      modelo: entrada.modelo ?? MODELO_REDACCION,
    }
  );
  return transformar(resultado, (datos) => ({
    pieza: datos.pieza,
    validacion: {
      valido: Boolean(datos.validacion?.valido),
      alertas: Array.isArray(datos.validacion?.alertas) ? datos.validacion.alertas : [],
    },
    intentos: typeof datos.intentos === "number" ? datos.intentos : 1,
  }));
}

export async function obtenerEstadoMultimedia(): Promise<ResultadoApi<EstadoMultimedia>> {
  const resultado = await llamarApi<{
    ffmpeg_disponible?: boolean;
    faster_whisper_disponible?: boolean;
    motor_gpu_activo?: string | null;
  }>("/api/multimedia/estado");
  return transformar(resultado, (datos) => ({
    ffmpeg_disponible: Boolean(datos.ffmpeg_disponible),
    faster_whisper_disponible: Boolean(datos.faster_whisper_disponible),
    motor_gpu_activo:
      typeof datos.motor_gpu_activo === "string" ? datos.motor_gpu_activo : null,
  }));
}

export function procesarClipVertical(
  entrada: SolicitudProcesarClipVertical
): Promise<ResultadoApi<RespuestaProcesarClipVertical>> {
  const carga: SolicitudProcesarClipVertical = {
    ruta_video: entrada.ruta_video.trim(),
    quemar_subtitulos: entrada.quemar_subtitulos,
    ...(entrada.ruta_portada?.trim()
      ? { ruta_portada: entrada.ruta_portada.trim() }
      : {}),
    ...(entrada.modelo_whisper ? { modelo_whisper: entrada.modelo_whisper } : {}),
    ...(entrada.idioma ? { idioma: entrada.idioma } : {}),
    ...(entrada.encuadre ? { encuadre: entrada.encuadre } : {}),
  };
  return enviarJson<RespuestaProcesarClipVertical>("/api/multimedia/procesar", carga);
}

export async function listarHerramientasMcp(): Promise<ResultadoApi<HerramientaMcp[]>> {
  const resultado = await llamarApi<{ herramientas?: unknown[] }>("/api/mcp/herramientas");
  return transformar(resultado, (datos) =>
    Array.isArray(datos.herramientas)
      ? datos.herramientas
          .filter(
            (item): item is Record<string, unknown> =>
              Boolean(item) && typeof item === "object"
          )
          .map((item) => ({
            nombre: typeof item.nombre === "string" ? item.nombre : "herramienta",
            descripcion: texto(item.descripcion),
          }))
      : []
  );
}

export function exportarKitWeb(
  rutaDestino: string
): Promise<ResultadoApi<RespuestaExportarKitWeb>> {
  return enviarJson<RespuestaExportarKitWeb>("/api/diseno/exportar-web", {
    ruta_destino: rutaDestino.trim(),
  });
}

export function autoIterarEstudio(): Promise<ResultadoApi<RespuestaAutoIterarEstudio>> {
  return enviarJson<RespuestaAutoIterarEstudio>("/api/estudio/auto-iterar", {});
}

export async function obtenerEstadoPublicacion(): Promise<
  ResultadoApi<RespuestaEstadoPublicacion>
> {
  const resultado = await llamarApi<Record<string, unknown>>("/api/publicacion/estado");
  return transformar(resultado, (crudo) => {
    const fuente =
      crudo.canales &&
      typeof crudo.canales === "object" &&
      !Array.isArray(crudo.canales)
        ? (crudo.canales as Record<string, unknown>)
        : crudo;

    const canales: MapaCanalesPublicacion = {};
    for (const [clave, valor] of Object.entries(fuente)) {
      if (valor && typeof valor === "object" && !Array.isArray(valor)) {
        const item = valor as Record<string, unknown>;
        canales[clave] = {
          configurado: Boolean(item.configurado),
          metodo: texto(item.metodo),
        };
      }
    }
    return { canales };
  });
}

export function enviarPublicacion(
  entrada: SolicitudEnviarPublicacion
): Promise<ResultadoApi<RespuestaEnviarPublicacion>> {
  const carga: SolicitudEnviarPublicacion = {
    canal: entrada.canal,
    titulo: entrada.titulo.trim(),
    copy: entrada.copy.trim(),
    simular: entrada.simular,
    ...(entrada.ruta_archivo?.trim()
      ? { ruta_archivo: entrada.ruta_archivo.trim() }
      : {}),
    ...(entrada.destino?.trim() ? { destino: entrada.destino.trim() } : {}),
  };
  return enviarJson<RespuestaEnviarPublicacion>("/api/publicacion/enviar", carga);
}

export function obtenerProveedoresCodigo(): Promise<
  ResultadoApi<RespuestaProveedoresCodigo>
> {
  return llamarApi<RespuestaProveedoresCodigo>("/api/codigo/proveedores");
}

export async function obtenerArquetiposApp(): Promise<ResultadoApi<ArquetipoApp[]>> {
  const resultado = await llamarApi<{ arquetipos?: ArquetipoApp[] }>(
    "/api/codigo/arquetipos"
  );
  return transformar(resultado, (datos) =>
    Array.isArray(datos.arquetipos) ? datos.arquetipos : []
  );
}

export function generarAppEstructurada(
  datos: SolicitudGenerarApp
): Promise<ResultadoApi<RespuestaGenerarApp>> {
  return enviarJson<RespuestaGenerarApp>("/api/codigo/generar", {
    nombre: datos.nombre.trim(),
    ruta_destino: datos.ruta_destino.trim(),
    arquetipo: datos.arquetipo,
    descripcion: datos.descripcion.trim(),
    ...(datos.proveedor ? { proveedor: datos.proveedor } : {}),
    ...(datos.modelo?.trim() ? { modelo: datos.modelo.trim() } : {}),
  });
}

export function consultarIaCodigo(
  datos: SolicitudConsultarCodigo
): Promise<ResultadoApi<RespuestaConsultarCodigo>> {
  return enviarJson<RespuestaConsultarCodigo>("/api/codigo/consultar", {
    proveedor: datos.proveedor,
    prompt: datos.prompt.trim(),
    ...(datos.modelo?.trim() ? { modelo: datos.modelo.trim() } : {}),
    ...(datos.sistema?.trim() ? { sistema: datos.sistema.trim() } : {}),
  });
}

export function ejecutarAutoAuditoria(
  datos: SolicitudAuditoria = {}
): Promise<ResultadoApi<RespuestaAuditoria>> {
  return enviarJson<RespuestaAuditoria>("/api/auditoria/ejecutar", {
    incluir_ui: datos.incluir_ui ?? true,
    incluir_ui_profunda: datos.incluir_ui_profunda ?? false,
    analizar_con_ia: datos.analizar_con_ia ?? false,
    ...(datos.proveedor ? { proveedor: datos.proveedor } : {}),
    ...(datos.ruta_app?.trim() ? { ruta_app: datos.ruta_app.trim() } : {}),
    ...(datos.url_app?.trim() ? { url_app: datos.url_app.trim() } : {}),
  });
}

export function ejecutarAuditoriaUi(
  datos: SolicitudAuditoriaUi = {}
): Promise<ResultadoApi<RespuestaAuditoriaUi>> {
  return enviarJson<RespuestaAuditoriaUi>("/api/auditoria/ui", {
    ...(datos.ruta_app?.trim() ? { ruta_app: datos.ruta_app.trim() } : {}),
    ...(datos.url_app?.trim() ? { url_app: datos.url_app.trim() } : {}),
    incluir_proporciones: datos.incluir_proporciones ?? Boolean(datos.url_app?.trim()),
  });
}

export function explorarProyectoCodigo(
  rutaApp?: string,
  profundidad = 3
): Promise<ResultadoApi<RespuestaExplorarProyecto>> {
  return enviarJson<RespuestaExplorarProyecto>("/api/codigo/explorar", {
    ...(rutaApp?.trim() ? { ruta_app: rutaApp.trim() } : {}),
    profundidad,
  });
}

export function leerArchivoProyectoCodigo(
  rutaRelativa: string,
  rutaApp?: string
): Promise<ResultadoApi<RespuestaLeerArchivo>> {
  return enviarJson<RespuestaLeerArchivo>("/api/codigo/leer-archivo", {
    ruta_relativa: rutaRelativa,
    ...(rutaApp?.trim() ? { ruta_app: rutaApp.trim() } : {}),
  });
}

export function generarMapaProyecto(
  entrada: { ruta_app?: string; filtro?: string; forzar?: boolean } = {}
): Promise<ResultadoApi<RespuestaMapaProyecto>> {
  return enviarJson<RespuestaMapaProyecto>("/api/codigo/mapa", {
    ...(entrada.ruta_app?.trim() ? { ruta_app: entrada.ruta_app.trim() } : {}),
    ...(entrada.filtro?.trim() ? { filtro: entrada.filtro.trim() } : {}),
    ...(typeof entrada.forzar === "boolean" ? { forzar: entrada.forzar } : {}),
  });
}

export function autoAnalizarApp(
  datos: SolicitudAutoAnalisis = {}
): Promise<ResultadoApi<RespuestaAutoAnalisis>> {
  return enviarJson<RespuestaAutoAnalisis>("/api/codigo/auto-analizar", {
    ...(datos.ruta_app?.trim() ? { ruta_app: datos.ruta_app.trim() } : {}),
    ...(datos.proveedor ? { proveedor: datos.proveedor } : {}),
    usar_ia: datos.usar_ia ?? false,
  });
}

export function planificarSwarmCodigo(datos: {
  objetivo: string;
  ruta_app?: string;
  alcance?: FaseAlcanceApp[];
}): Promise<ResultadoApi<RespuestaPlanSwarm>> {
  return enviarJson<RespuestaPlanSwarm>("/api/codigo/swarm/plan", {
    objetivo: datos.objetivo.trim(),
    ...(datos.ruta_app?.trim() ? { ruta_app: datos.ruta_app.trim() } : {}),
    ...(datos.alcance && datos.alcance.length > 0 ? { alcance: datos.alcance } : {}),
  });
}

export function ejecutarSwarmCodigo(datos: {
  objetivo: string;
  ruta_app?: string;
  plan?: TareaSwarmPlan[];
  ejecutar_ia?: boolean;
}): Promise<ResultadoApi<RespuestaEjecutarSwarm>> {
  return enviarJson<RespuestaEjecutarSwarm>("/api/codigo/swarm/ejecutar", {
    objetivo: datos.objetivo.trim(),
    ...(datos.ruta_app?.trim() ? { ruta_app: datos.ruta_app.trim() } : {}),
    ...(datos.plan && datos.plan.length > 0 ? { plan: datos.plan } : {}),
    ejecutar_ia: datos.ejecutar_ia ?? false,
  });
}

export async function consultarAsistenteEstudio(
  datos: SolicitudAsistente
): Promise<ResultadoApi<RespuestaAsistente>> {
  const resultado = await enviarJson<RespuestaAsistente>("/api/codigo/asistente", {
    mensaje: datos.mensaje.trim(),
    ...(datos.ruta_app?.trim() ? { ruta_app: datos.ruta_app.trim() } : {}),
    ...(datos.proveedor ? { proveedor: datos.proveedor } : {}),
    ...(datos.modelo ? { modelo: datos.modelo } : {}),
    ...(datos.modo ? { modo: datos.modo } : {}),
    ...(typeof datos.ejecutar_swarm_ia === "boolean"
      ? { ejecutar_swarm_ia: datos.ejecutar_swarm_ia }
      : {}),
    ...(typeof datos.aplicar_archivos === "boolean"
      ? { aplicar_archivos: datos.aplicar_archivos }
      : {}),
    ...(typeof datos.conversacion_id === "number"
      ? { conversacion_id: datos.conversacion_id }
      : {}),
    ...(datos.sistema_prompt !== undefined
      ? { sistema_prompt: datos.sistema_prompt }
      : {}),
    ...(datos.adjunto_nombre ? { adjunto_nombre: datos.adjunto_nombre } : {}),
    ...(datos.adjunto_contenido ? { adjunto_contenido: datos.adjunto_contenido } : {}),
  });
  return transformar(resultado, (crudo) => ({
    ok: Boolean(crudo.ok),
    accion: texto(crudo.accion) || "consulta",
    respuesta: texto(crudo.respuesta),
    datos:
      crudo.datos && typeof crudo.datos === "object" && !Array.isArray(crudo.datos)
        ? crudo.datos
        : null,
    sugerencias: textos(crudo.sugerencias),
    conversacion_id:
      typeof crudo.conversacion_id === "number" ? crudo.conversacion_id : undefined,
    modelo_elegido:
      typeof crudo.modelo_elegido === "string" ? crudo.modelo_elegido : undefined,
    motivo_modelo:
      typeof crudo.motivo_modelo === "string" ? crudo.motivo_modelo : undefined,
  }));
}

export async function listarConversacionesChat(): Promise<ResultadoApi<ConversacionChat[]>> {
  const resultado = await llamarApi<{ conversaciones: ConversacionChat[] }>("/api/chat/conversaciones");
  return transformar(resultado, (crudo) =>
    Array.isArray(crudo.conversaciones) ? crudo.conversaciones : []
  );
}

export async function crearConversacionChat(entrada?: {
  titulo?: string;
  proveedor?: string;
  ruta_app?: string;
  sistema_prompt?: string;
}): Promise<ResultadoApi<ConversacionChat>> {
  const resultado = await enviarJson<{ conversacion: ConversacionChat }>("/api/chat/conversaciones", entrada ?? {});
  return transformar(resultado, (crudo) => crudo.conversacion);
}

export async function obtenerConversacionChat(convId: number): Promise<ResultadoApi<ConversacionConMensajes>> {
  const resultado = await llamarApi<{ conversacion: ConversacionConMensajes }>(`/api/chat/conversaciones/${convId}`);
  return transformar(resultado, (crudo) => crudo.conversacion);
}

export async function eliminarConversacionChat(convId: number): Promise<ResultadoApi<{ eliminada: boolean; id: number }>> {
  return llamarApi<{ eliminada: boolean; id: number }>(`/api/chat/conversaciones/${convId}`, { method: "DELETE" });
}

export async function eliminarTodasConversacionesChat(): Promise<ResultadoApi<{ eliminadas: number }>> {
  return llamarApi<{ eliminadas: number }>("/api/chat/conversaciones", { method: "DELETE" });
}

export async function obtenerTokensFrontend(): Promise<ResultadoApi<TokensFrontend>> {
  const res = await llamarApi<{ tokens: TokensFrontend }>("/api/frontend/tokens");
  return transformar(res, (crudo) => crudo.tokens);
}

export async function guardarTokensFrontend(tokens: TokensFrontend): Promise<ResultadoApi<TokensFrontend>> {
  const res = await enviarJson<{ tokens: TokensFrontend }>("/api/frontend/tokens", { tokens }, "PUT");
  return transformar(res, (crudo) => crudo.tokens);
}

export async function calcularContrasteWcag(
  colorA: string,
  colorB: string
): Promise<ResultadoApi<ResultadoContrasteWcag>> {
  return enviarJson<ResultadoContrasteWcag>("/api/frontend/tokens/contraste", {
    color_a: colorA,
    color_b: colorB,
  });
}

export async function exportarTokensFrontend(
  formato: "css" | "tailwind",
  tokens?: TokensFrontend
): Promise<ResultadoApi<{ formato: string; codigo: string }>> {
  return enviarJson<{ formato: string; codigo: string }>("/api/frontend/tokens/exportar", {
    formato,
    ...(tokens ? { tokens } : {}),
  });
}

export async function listarMarcasDiseno(): Promise<ResultadoApi<MarcaEstudio[]>> {
  const res = await llamarApi<{ marcas: MarcaEstudio[] }>("/api/diseno/marcas");
  return transformar(res, (crudo) => (Array.isArray(crudo.marcas) ? crudo.marcas : []));
}

export async function crearMarcaDiseno(entrada: {
  nombre: string;
  paleta?: Record<string, string>;
}): Promise<ResultadoApi<MarcaEstudio>> {
  const res = await enviarJson<{ marca: MarcaEstudio }>("/api/diseno/marcas", entrada);
  return transformar(res, (crudo) => crudo.marca);
}

export async function listarPiezasDiseno(): Promise<ResultadoApi<PiezaGuardada[]>> {
  const res = await llamarApi<{ piezas: PiezaGuardada[] }>("/api/diseno/piezas");
  return transformar(res, (crudo) => (Array.isArray(crudo.piezas) ? crudo.piezas : []));
}

export async function guardarPiezaDiseno(entrada: {
  titulo: string;
  formato: string;
  contenido: Record<string, unknown>;
  marca_id?: number;
  ruta_salida?: string;
}): Promise<ResultadoApi<PiezaGuardada>> {
  const res = await enviarJson<{ pieza: PiezaGuardada }>("/api/diseno/piezas", entrada);
  return transformar(res, (crudo) => crudo.pieza);
}

export async function eliminarPiezaDiseno(piezaId: number): Promise<ResultadoApi<{ eliminada: boolean; id: number }>> {
  return llamarApi<{ eliminada: boolean; id: number }>(`/api/diseno/piezas/${piezaId}`, { method: "DELETE" });
}

export async function listarActivosDiseno(): Promise<ResultadoApi<ActivoExportado[]>> {
  const res = await llamarApi<{ activos: ActivoExportado[] }>("/api/diseno/activos");
  return transformar(res, (crudo) => (Array.isArray(crudo.activos) ? crudo.activos : []));
}

export async function consumirChatStream(
  datos: SolicitudChatStream,
  onEvento: (ev: EventoChatStream) => void
): Promise<ResultadoApi<void>> {
  let respuesta: Response;
  try {
    respuesta = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    });
  } catch {
    return { ok: false, error: ERROR_RED };
  }
  if (!respuesta.ok || !respuesta.body) {
    return { ok: false, error: await extraerMensajeError(respuesta) };
  }

  const lector = respuesta.body.getReader();
  const decodificador = new TextDecoder("utf-8");
  let buffer = "";

  try {
    while (true) {
      const { value, done } = await lector.read();
      if (done) break;
      buffer += decodificador.decode(value, { stream: true });
      const lineas = buffer.split("\n");
      buffer = lineas.pop() ?? "";
      for (const linea of lineas) {
        const limpia = linea.trim();
        if (!limpia.startsWith("data: ")) continue;
        try {
          onEvento(JSON.parse(limpia.slice(6)) as EventoChatStream);
        } catch {
          // Ignorar linea JSON incompleta
        }
      }
    }
    return { ok: true, datos: undefined };
  } catch {
    return { ok: false, error: "Se interrumpio la conexion SSE del chat." };
  }
}

export async function responderConfirmacionChat(
  confirmacionId: string,
  aprobar: boolean
): Promise<ResultadoApi<{ ok: boolean; id: string; aprobada: boolean }>> {
  return enviarJson<{ ok: boolean; id: string; aprobada: boolean }>(
    `/api/chat/confirmar/${confirmacionId}`,
    { aprobar }
  );
}

export async function listarModelosOllama(): Promise<ResultadoApi<ModeloOllamaInfo[]>> {
  const res = await llamarApi<{ modelos: ModeloOllamaInfo[] }>("/api/codigo/modelos-ollama");
  return transformar(res, (crudo) => (Array.isArray(crudo.modelos) ? crudo.modelos : []));
}

export function elegirCarpetaSistema(
  rutaInicial?: string
): Promise<ResultadoApi<ResultadoElegirCarpeta>> {
  return enviarJson<ResultadoElegirCarpeta>("/api/sistema/elegir-carpeta", {
    ruta: rutaInicial?.trim() || "",
  });
}

export function validarCarpetaSistema(
  ruta: string
): Promise<ResultadoApi<ResultadoValidarCarpeta>> {
  return enviarJson<ResultadoValidarCarpeta>("/api/sistema/validar-carpeta", {
    ruta: ruta.trim(),
  });
}

export async function listarMotoresMcp(): Promise<ResultadoApi<MotorMcp[]>> {
  const res = await llamarApi<{ motores: MotorMcp[] }>("/api/mcp/motores");
  return transformar(res, (crudo) => (Array.isArray(crudo.motores) ? crudo.motores : []));
}

export async function actualizarMotorMcp(
  motorId: string,
  activo: boolean
): Promise<ResultadoApi<MotorMcp>> {
  const res = await enviarJson<{ motor: MotorMcp }>(
    `/api/mcp/motores/${encodeURIComponent(motorId)}`,
    { activo },
    "PATCH"
  );
  return transformar(res, (crudo) => crudo.motor);
}

export function obtenerCatalogoChat(): Promise<ResultadoApi<CatalogoChatRespuesta>> {
  return llamarApi<CatalogoChatRespuesta>("/api/chat/catalogo");
}

export async function obtenerArchivosDocumentacion(): Promise<ResultadoApi<ArchivoDocumentacion[]>> {
  const res = await llamarApi<{ archivos: ArchivoDocumentacion[] }>("/api/documentacion/archivos");
  return transformar(res, (crudo) => (Array.isArray(crudo.archivos) ? crudo.archivos : []));
}

export function iniciarSesionInspectorVivo(
  url_app: string
): Promise<ResultadoApi<RespuestaSesionInspectorVivo>> {
  return enviarJson<RespuestaSesionInspectorVivo>("/api/inspector-vivo/sesion", {
    url_app: url_app.trim(),
  });
}

export function generarCambiosMapa(
  url_app: string,
  marcadores: MarcadorInspectorVivo[]
): Promise<ResultadoApi<RespuestaCambiosInspectorVivo>> {
  return enviarJson<RespuestaCambiosInspectorVivo>("/api/inspector-vivo/cambios", {
    url_app: url_app.trim(),
    marcadores,
  });
}

export function listarCatalogoVivo(
  ruta_app?: string
): Promise<ResultadoApi<RespuestaCatalogoVivo>> {
  const sufijo = ruta_app?.trim()
    ? `?ruta_app=${encodeURIComponent(ruta_app.trim())}`
    : "";
  return llamarApi<RespuestaCatalogoVivo>(`/api/frontend/catalogo${sufijo}`);
}

export function sincronizarCatalogoVivo(
  entrada: { ruta_app?: string; recalcular_hash?: boolean } = {}
): Promise<ResultadoApi<RespuestaCatalogoVivo>> {
  return enviarJson<RespuestaCatalogoVivo>("/api/frontend/catalogo/sincronizar", {
    ...(entrada.ruta_app?.trim() ? { ruta_app: entrada.ruta_app.trim() } : {}),
    ...(typeof entrada.recalcular_hash === "boolean"
      ? { recalcular_hash: entrada.recalcular_hash }
      : {}),
  });
}

export function validarCatalogoVivo(
  ruta_app?: string
): Promise<ResultadoApi<RespuestaValidarCatalogoVivo>> {
  const cuerpo = ruta_app?.trim() ? { ruta_app: ruta_app.trim() } : {};
  return enviarJson<RespuestaValidarCatalogoVivo>("/api/frontend/catalogo/validar", cuerpo);
}

export function guardarPiezaCatalogoVivo(
  entrada: SolicitudGuardarPiezaCatalogoVivo
): Promise<ResultadoApi<RespuestaGuardarPiezaCatalogoVivo>> {
  return enviarJson<RespuestaGuardarPiezaCatalogoVivo>("/api/frontend/catalogo/pieza", {
    ...(entrada.id !== undefined ? { id: entrada.id } : {}),
    ...(entrada.ruta_app?.trim() ? { ruta_app: entrada.ruta_app.trim() } : {}),
    ...(entrada.tipo ? { tipo: entrada.tipo } : {}),
    ...(entrada.nombre !== undefined ? { nombre: entrada.nombre } : {}),
    ...(entrada.grupo !== undefined ? { grupo: entrada.grupo } : {}),
    ...(entrada.archivo_origen !== undefined
      ? { archivo_origen: entrada.archivo_origen }
      : {}),
    ...(entrada.html_snapshot !== undefined
      ? { html_snapshot: entrada.html_snapshot }
      : {}),
    ...(entrada.variantes !== undefined ? { variantes: entrada.variantes } : {}),
    ...(entrada.dialogos !== undefined ? { dialogos: entrada.dialogos } : {}),
  });
}
