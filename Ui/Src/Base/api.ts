import type {
  ArchivoDocumentacion,
  ArquetipoApp,
  EstandarDocumentacion,
  FrameworkExportacion,
  MarcadorInspectorVivo,
  MundoDecision,
  MundoResumen,
  ReferenteArquitectura,
  ReferenteWeb,
  RespuestaAnalizarAplicacionFrontend,
  RespuestaAplicarEstilo,
  RespuestaAuditoria,
  RespuestaAuditoriaBd,
  RespuestaAuditoriaUi,
  RespuestaAutoAnalisis,
  RespuestaCambiosInspectorVivo,
  RespuestaCatalogoVivo,
  RespuestaCompararArquitecturas,
  RespuestaCrearReferente,
  RespuestaDiagnosticoEstructura,
  RespuestaDisenoOptimo,
  RespuestaExplorarProyecto,
  RespuestaExportarKitWeb,
  RespuestaGenerarApp,
  RespuestaGrafoDocumental,
  RespuestaGrafoImpacto,
  RespuestaGuardarPiezaCatalogoVivo,
  RespuestaLeerArchivo,
  RespuestaLimpiarApi,
  RespuestaMapaProyecto,
  RespuestaOptimizarBd,
  RespuestaProponerFrontends,
  RespuestaPropuestasEstilos,
  RespuestaPuntajeProyecto,
  RespuestaSembrarReferentes,
  RespuestaSesionInspectorVivo,
  RespuestaValidarCatalogoVivo,
  ResultadoContrasteWcag,
  ResultadoElegirCarpeta,
  ResultadoExportarFramework,
  ResultadoSello,
  ResultadoValidarCarpeta,
  ResumenAnalisisReferente,
  SaludServidor,
  SolicitudAnalizarAplicacionFrontend,
  SolicitudAuditoria,
  SolicitudAuditoriaUi,
  SolicitudAutoAnalisis,
  SolicitudDiagnosticoEstructura,
  SolicitudGenerarApp,
  SolicitudGuardarPiezaCatalogoVivo,
  SolicitudPuntajeProyecto,
  TemplateExtraido,
  TipoReferente,
  PropuestaPisa,
  TipoRegistroMundo,
  TokensFrontend,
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

export async function obtenerSalud(): Promise<SaludServidor> {
  const resultado = await llamarApi<SaludServidor>("/api/salud");
  if (resultado.ok) return { ...resultado.datos, modo_offline: false };
  return {
    estado: "offline",
    servicio: "Map_Coding",
    modo_offline: true,
  };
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

  const scorecard =
    crudo.scorecard && typeof crudo.scorecard === "object"
      ? (crudo.scorecard as ReferenteWeb["scorecard"])
      : undefined;
  const interconexiones =
    crudo.interconexiones && typeof crudo.interconexiones === "object"
      ? (crudo.interconexiones as ReferenteWeb["interconexiones"])
      : scorecard?.interconexiones;

  return {
    id: typeof crudo.id === "number" ? crudo.id : 0,
    nombre: typeof crudo.nombre === "string" ? crudo.nombre : "Referente",
    origen: texto(crudo.origen),
    tipo: typeof crudo.tipo === "string" ? crudo.tipo : "web",
    estado: typeof crudo.estado === "string" ? crudo.estado : "registrado",
    etiquetas: Array.isArray(crudo.etiquetas) ? textos(crudo.etiquetas) : [],
    contexto_app: typeof crudo.contexto_app === "string" ? crudo.contexto_app : undefined,
    guardado: Boolean(crudo.guardado),
    captura_url: typeof crudo.captura_url === "string" ? crudo.captura_url : "",
    paleta,
    tipografia,
    patrones,
    resumen_ia,
    resumen,
    scorecard,
    interconexiones,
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
  contexto_app?: string;
  auto_extraer?: boolean;
}): Promise<ResultadoApi<RespuestaCrearReferente>> {
  const resultado = await enviarJson<{
    referente: Record<string, unknown>;
    template_extraido?: unknown;
    aviso_extraccion?: string | null;
  }>("/api/referentes", {
    ...entrada,
    auto_extraer: entrada.auto_extraer ?? true,
  });
  return transformar(resultado, (datos) => ({
    referente: normalizarReferente(datos.referente),
    template_extraido: datos.template_extraido,
    aviso_extraccion: datos.aviso_extraccion ?? null,
  }));
}

export async function actualizarReferente(
  referenteId: number,
  cambios: { guardado?: boolean; etiquetas?: string[]; contexto_app?: string }
): Promise<ResultadoApi<ReferenteWeb>> {
  const resultado = await enviarJson<{ referente: Record<string, unknown> }>(
    `/api/referentes/${referenteId}`,
    cambios,
    "PATCH"
  );
  return transformar(resultado, (datos) => normalizarReferente(datos.referente));
}

export async function eliminarReferente(
  referenteId: number
): Promise<ResultadoApi<{ ok: boolean; eliminado_id: number }>> {
  return llamarApi<{ ok: boolean; eliminado_id: number }>(`/api/referentes/${referenteId}`, {
    method: "DELETE",
  });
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

export function exportarKitWeb(
  rutaDestino: string
): Promise<ResultadoApi<RespuestaExportarKitWeb>> {
  return enviarJson<RespuestaExportarKitWeb>("/api/frontend/exportar-kit", {
    ruta_destino: rutaDestino.trim(),
  });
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
  });
}

export function ejecutarAutoAuditoria(
  datos: SolicitudAuditoria = {}
): Promise<ResultadoApi<RespuestaAuditoria>> {
  return enviarJson<RespuestaAuditoria>("/api/auditoria/ejecutar", {
    incluir_ui: datos.incluir_ui ?? true,
    incluir_ui_profunda: datos.incluir_ui_profunda ?? false,
    analizar_con_ia: datos.analizar_con_ia ?? false,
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

export async function evaluarSello(rutaApp: string): Promise<ResultadoApi<ResultadoSello>> {
  // La API devuelve `resumen_niveles` y no trae `total_hallazgos`: se adaptan al tipo que usa la UI.
  const res = await enviarJson<ResultadoSello & { resumen_niveles?: ResultadoSello["desglose"] }>(
    "/api/auditoria/sello",
    { ruta_app: rutaApp },
  );
  if (!res.ok) {
    return res;
  }
  const d = res.datos;
  return {
    ...res,
    datos: { ...d, desglose: d.desglose ?? d.resumen_niveles ?? {}, total_hallazgos: d.total_hallazgos ?? d.hallazgos.length },
  };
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

export function obtenerGrafoImpacto(
  rutaApp?: string,
  archivoObjetivo?: string
): Promise<ResultadoApi<RespuestaGrafoImpacto>> {
  const params = new URLSearchParams();
  if (rutaApp?.trim()) params.set("ruta_app", rutaApp.trim());
  if (archivoObjetivo?.trim()) params.set("archivo_objetivo", archivoObjetivo.trim());
  const qs = params.toString();
  return llamarApi<RespuestaGrafoImpacto>(
    `/api/codigo/grafo-impacto${qs ? `?${qs}` : ""}`
  );
}

export function obtenerGrafoDocumental(
  rutaApp?: string
): Promise<ResultadoApi<RespuestaGrafoDocumental>> {
  const params = new URLSearchParams();
  if (rutaApp?.trim()) params.set("ruta_app", rutaApp.trim());
  const qs = params.toString();
  return llamarApi<RespuestaGrafoDocumental>(
    `/api/codigo/grafo-documental${qs ? `?${qs}` : ""}`
  );
}

export function autoAnalizarApp(
  datos: SolicitudAutoAnalisis = {}
): Promise<ResultadoApi<RespuestaAutoAnalisis>> {
  return enviarJson<RespuestaAutoAnalisis>(
    "/api/codigo/auto-analizar",
    datos.ruta_app?.trim() ? { ruta_app: datos.ruta_app.trim() } : {}
  );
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

export async function obtenerEstandaresDocumentacion(): Promise<
  ResultadoApi<EstandarDocumentacion[]>
> {
  const res = await llamarApi<{ estandares?: EstandarDocumentacion[] }>(
    "/api/codigo/estandares-documentacion"
  );
  return transformar(res, (crudo) => (Array.isArray(crudo.estandares) ? crudo.estandares : []));
}

export function diagnosticarEstructuraProyecto(
  datos: SolicitudDiagnosticoEstructura = {}
): Promise<ResultadoApi<RespuestaDiagnosticoEstructura>> {
  return enviarJson<RespuestaDiagnosticoEstructura>(
    "/api/codigo/diagnosticar-estructura",
    {
      ...(datos.ruta_app?.trim() ? { ruta_app: datos.ruta_app.trim() } : {}),
      ...(datos.patron_objetivo?.trim()
        ? { patron_objetivo: datos.patron_objetivo.trim() }
        : {}),
    }
  );
}

export function obtenerPuntajeProyecto(
  datos: SolicitudPuntajeProyecto = {}
): Promise<ResultadoApi<RespuestaPuntajeProyecto>> {
  return enviarJson<RespuestaPuntajeProyecto>("/api/codigo/puntaje-proyecto", {
    ...(datos.ruta_app?.trim() ? { ruta_app: datos.ruta_app.trim() } : {}),
    ...(datos.patron_objetivo?.trim()
      ? { patron_objetivo: datos.patron_objetivo.trim() }
      : {}),
    ...(datos.contexto_app?.trim() ? { contexto_app: datos.contexto_app.trim() } : {}),
    ...(datos.alcance && datos.alcance.length > 0 ? { alcance: datos.alcance } : {}),
  });
}

export function obtenerDisenoOptimo(
  contextoApp: string
): Promise<ResultadoApi<RespuestaDisenoOptimo>> {
  return enviarJson<RespuestaDisenoOptimo>("/api/frontend/diseno-optimo", {
    contexto_app: contextoApp,
  });
}

export function analizarAplicacionFrontend(
  datos: SolicitudAnalizarAplicacionFrontend = {}
): Promise<ResultadoApi<RespuestaAnalizarAplicacionFrontend>> {
  return enviarJson<RespuestaAnalizarAplicacionFrontend>(
    "/api/frontend/analizar-aplicacion",
    {
      ...(datos.ruta_app?.trim() ? { ruta_app: datos.ruta_app.trim() } : {}),
      ...(datos.contexto_app !== undefined ? { contexto_app: datos.contexto_app } : {}),
    }
  );
}

export function proponerFrontendsInteractivos(
  datos: { ruta_app?: string; contexto_app?: string; nombre_app?: string } = {}
): Promise<ResultadoApi<RespuestaProponerFrontends>> {
  return enviarJson<RespuestaProponerFrontends>("/api/frontend/proponer-frontends", {
    ...(datos.ruta_app?.trim() ? { ruta_app: datos.ruta_app.trim() } : {}),
    ...(datos.contexto_app?.trim() ? { contexto_app: datos.contexto_app.trim() } : {}),
    ...(datos.nombre_app?.trim() ? { nombre_app: datos.nombre_app.trim() } : {}),
  });
}

export async function sembrarReferentesBase(): Promise<ResultadoApi<RespuestaSembrarReferentes>> {
  const resultado = await enviarJson<{
    ok: boolean;
    insertados: number;
    existentes: number;
    total: number;
    referentes?: Record<string, unknown>[];
  }>("/api/referentes/sembrar-base", {});
  return transformar(resultado, (datos) => ({
    ok: Boolean(datos.ok),
    insertados: typeof datos.insertados === "number" ? datos.insertados : 0,
    existentes: typeof datos.existentes === "number" ? datos.existentes : 0,
    total: typeof datos.total === "number" ? datos.total : 0,
    referentes: Array.isArray(datos.referentes)
      ? datos.referentes.map(normalizarReferente)
      : [],
  }));
}

function consultaProyecto(proyecto?: string): string {
  const limpio = proyecto?.trim();
  return limpio ? `?proyecto=${encodeURIComponent(limpio)}` : "";
}

export async function obtenerResumenMundo(
  proyecto?: string
): Promise<ResultadoApi<MundoResumen>> {
  const resultado = await llamarApi<Record<string, unknown>>(
    `/api/mundo/resumen${consultaProyecto(proyecto)}`
  );
  return transformar(resultado, (datos) => {
    const fuente =
      datos.resumen && typeof datos.resumen === "object"
        ? (datos.resumen as Record<string, unknown>)
        : datos;
    const conteos =
      fuente.conteos && typeof fuente.conteos === "object"
        ? (fuente.conteos as Record<string, unknown>)
        : fuente;
    const numero = (clave: string) =>
      typeof conteos[clave] === "number" ? (conteos[clave] as number) : 0;
    return {
      proyecto: typeof fuente.proyecto === "string" ? fuente.proyecto : proyecto,
      referentes: numero("referentes"),
      documentos: numero("documentos"),
      hallazgos_abiertos:
        typeof conteos.hallazgos_abiertos === "number"
          ? conteos.hallazgos_abiertos
          : numero("hallazgos"),
      hallazgos_total:
        typeof conteos.hallazgos_total === "number" ? conteos.hallazgos_total : undefined,
      decisiones: numero("decisiones"),
      propuestas: numero("propuestas"),
    };
  });
}

export async function listarMundo<T = Record<string, unknown>>(
  tipo: TipoRegistroMundo,
  proyecto?: string
): Promise<ResultadoApi<T[]>> {
  const resultado = await llamarApi<unknown>(
    `/api/mundo/${encodeURIComponent(tipo)}${consultaProyecto(proyecto)}`
  );
  return transformar(resultado, (datos) => {
    if (Array.isArray(datos)) return datos as T[];
    if (datos && typeof datos === "object") {
      const obj = datos as Record<string, unknown>;
      const lista = obj[tipo] ?? obj.items ?? obj.registros ?? obj.datos;
      if (Array.isArray(lista)) return lista as T[];
    }
    return [];
  });
}

export function eliminarRegistroMundo(
  tipo: TipoRegistroMundo,
  id: number,
  proyecto?: string
): Promise<ResultadoApi<{ ok: boolean; id?: number }>> {
  return llamarApi<{ ok: boolean; id?: number }>(
    `/api/mundo/${encodeURIComponent(tipo)}/${id}${consultaProyecto(proyecto)}`,
    { method: "DELETE" }
  );
}

export function registrarDecisionMundo(entrada: {
  proyecto?: string;
  regla_id?: string;
  titulo?: string;
  decision: string;
}): Promise<ResultadoApi<{ ok: boolean; decision: MundoDecision }>> {
  return enviarJson<{ ok: boolean; decision: MundoDecision }>(
    "/api/mundo/decisiones",
    {
      ...(entrada.proyecto ? { proyecto: entrada.proyecto } : {}),
      ...(entrada.regla_id ? { regla_id: entrada.regla_id } : {}),
      ...(entrada.titulo ? { titulo: entrada.titulo } : {}),
      decision: entrada.decision,
    },
    "POST"
  );
}

export async function listarPropuestasPisa(
  rutaApp?: string
): Promise<ResultadoApi<PropuestaPisa[]>> {
  const consulta = rutaApp ? `?ruta_app=${encodeURIComponent(rutaApp)}` : "";
  const resultado = await llamarApi<{ propuestas: PropuestaPisa[] }>(
    `/api/pisa/propuestas${consulta}`
  );
  return transformar(resultado, (datos) => datos.propuestas ?? []);
}

export function auditarBasesDatosBackend(
  rutaApp?: string
): Promise<ResultadoApi<RespuestaAuditoriaBd>> {
  const consulta = rutaApp?.trim()
    ? `?ruta_app=${encodeURIComponent(rutaApp.trim())}`
    : "";
  return llamarApi<RespuestaAuditoriaBd>(`/api/backend/bd/auditar${consulta}`);
}

export function optimizarBaseDatosBackend(
  rutaBd: string,
  aplicar = false
): Promise<ResultadoApi<RespuestaOptimizarBd>> {
  return enviarJson<RespuestaOptimizarBd>("/api/backend/bd/optimizar", {
    ruta_bd: rutaBd.trim(),
    aplicar,
  });
}

export function analizarLimpiezaApiBackend(
  rutaApp?: string
): Promise<ResultadoApi<RespuestaLimpiarApi>> {
  const consulta = rutaApp?.trim()
    ? `?ruta_app=${encodeURIComponent(rutaApp.trim())}`
    : "";
  return llamarApi<RespuestaLimpiarApi>(`/api/codigo/limpiar-api${consulta}`);
}

export function listarPropuestasEstilos(
  rutaApp?: string
): Promise<ResultadoApi<RespuestaPropuestasEstilos>> {
  const consulta = rutaApp?.trim()
    ? `?ruta=${encodeURIComponent(rutaApp.trim())}`
    : "";
  return llamarApi<RespuestaPropuestasEstilos>(`/api/estilos/propuestas${consulta}`);
}

export function aplicarPropuestaEstilo(
  slug: string,
  rutaApp?: string,
  formato: "css" | "tailwind" = "css"
): Promise<ResultadoApi<RespuestaAplicarEstilo>> {
  return enviarJson<RespuestaAplicarEstilo>("/api/estilos/aplicar", {
    slug,
    ruta: rutaApp?.trim() || "",
    formato,
  });
}
