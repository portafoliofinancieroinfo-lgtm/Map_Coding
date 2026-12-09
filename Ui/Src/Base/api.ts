import type {
  ArquetipoEstetico,
  EstadoKanban,
  EstadoMultimedia,
  FormatoPieza,
  HerramientaMcp,
  PlantillaEstudio,
  ReferenteWeb,
  RespuestaAutoIterarEstudio,
  RespuestaEliminarTarea,
  RespuestaEnviarPublicacion,
  RespuestaEstadoPublicacion,
  RespuestaExportarKitWeb,
  RespuestaHerramientasMcp,
  RespuestaIterarPieza,
  RespuestaPlantillas,
  RespuestaProcesarClipVertical,
  RespuestaRepurposing,
  RespuestaTareas,
  ResultadoAutoIterarEstudio,
  ResultadoEnviarPublicacion,
  ResultadoExportarKitWeb,
  ResultadoIterarPieza,
  ResultadoProcesarClipVertical,
  ResultadoRepurposing,
  ResumenAnalisisReferente,
  SaludServidor,
  SolicitudCrearTareaFlujo,
  SolicitudEnviarPublicacion,
  SolicitudIterarPieza,
  SolicitudProcesarClipVertical,
  SolicitudRepurposing,
  MapaCanalesPublicacion,
  TareaFlujo,
  TipoReferente,
  VariantePieza,
} from "./tipos";

const PLANTILLAS_OFFLINE: PlantillaEstudio[] = [
  {
    codigo: "m13-fusion",
    nombre: "M13 Fusion",
    arquetipo: "m13-fusion",
    descripcion:
      "Fondo profundo #0D043A con acentos azul electrico #206FE3 y magenta creativo #F9AFED para lanzamientos de alto impacto.",
    formato_base: "4:5",
    contraste_claro: false,
    etiqueta: "LANZAMIENTO 2026",
    titular_ejemplo: "Arquitectura visual para productos que escalan",
    subtitulo_ejemplo:
      "Sistema modular de diseno y automatizacion creativa con IA local.",
    cta_ejemplo: "Explorar estudio",
    paleta: ["#0D043A", "#032787", "#206FE3", "#F9AFED"],
    metrica_bento: "2+3 Bento",
  },
  {
    codigo: "questrade-editorial",
    nombre: "Questrade Editorial",
    arquetipo: "questrade-editorial",
    descripcion:
      "Superficie blanca limpia con divisores de 1px, jerarquia financiera sobria y acento primario #206FE3.",
    formato_base: "landing",
    contraste_claro: true,
    etiqueta: "INFORME ESTRATEGICO",
    titular_ejemplo: "Precision editorial en cada punto de contacto",
    subtitulo_ejemplo:
      "Contraste claro de alta legibilidad para comparativas, datos y landing pages.",
    cta_ejemplo: "Ver reporte",
    paleta: ["#FFFFFF", "#0D043A", "#206FE3", "#B8C3E8"],
    metrica_bento: "1px Grid",
  },
  {
    codigo: "zero-bento",
    nombre: "Zero Bento",
    arquetipo: "zero-bento",
    descripcion:
      "Titulares display grandes y apretados con modulos asimetricos 2+3 y contraste frio #B8C3E8.",
    formato_base: "16:9",
    contraste_claro: false,
    etiqueta: "SISTEMA ZERO",
    titular_ejemplo: "Menos ruido. Mas senal visual.",
    subtitulo_ejemplo:
      "Composicion geometrica de alto contraste pensada para miniaturas y keynotes.",
    cta_ejemplo: "Abrir en lienzo",
    paleta: ["#0D043A", "#206FE3", "#7090E8", "#FFFFFF"],
    metrica_bento: "Display Tight",
  },
  {
    codigo: "kit-101-redes",
    nombre: "101 Kit Redes",
    arquetipo: "kit-101-redes",
    descripcion:
      "Tarjetas showcase estilo 101 GenAI optimizadas para carruseles 4:5 y clips verticales 9:16.",
    formato_base: "9:16",
    contraste_claro: false,
    etiqueta: "101 GENAI KIT",
    titular_ejemplo: "3 flujos locales para producir 10x mas rapido",
    subtitulo_ejemplo:
      "Guion, diseno y subtitulos automaticos sin salir de tu estacion de trabajo.",
    cta_ejemplo: "Guardar plantilla",
    paleta: ["#032787", "#206FE3", "#7090E8", "#F9AFED"],
    metrica_bento: "Showcase 9:16",
  },
];

const REFERENTES_OFFLINE: ReferenteWeb[] = [
  {
    id: 1,
    nombre: "M13 Ventures",
    origen: "https://m13.co",
    tipo: "url",
    estado: "analizado",
    paleta: ["#0D043A", "#032787", "#206FE3", "#F9AFED"],
    tipografia: ["Display geometrica apretada", "Sans tecnica de cuerpo"],
    patrones: [
      "Gradientes profundos en azul cobalto",
      "Acentos magenta para cifras clave",
      "Bloques editoriales con aire generoso",
    ],
    resumen_ia:
      "Identidad nocturna de alto contraste con foco en tipografia display y acentos luminosos controlados.",
  },
  {
    id: 2,
    nombre: "101 GenAI Showcase",
    origen: "https://101genai.com",
    tipo: "url",
    estado: "analizado",
    paleta: ["#0D043A", "#206FE3", "#7090E8", "#FFFFFF"],
    tipografia: ["Titular condensado", "Monoespaciada para etiquetas"],
    patrones: [
      "Tarjetas showcase en grilla bento 2+3",
      "Badges de estado con borde de 1px",
      "Microcopy directo orientado a accion",
    ],
    resumen_ia:
      "Estructura modular orientada a demostracion de capacidades IA con jerarquia clara entre titulo, metrica y CTA.",
  },
];

const TAREAS_OFFLINE: TareaFlujo[] = [
  {
    id: 1,
    titulo: "Carrusel lanzamiento Map_Studio",
    descripcion: "Adaptar arquetipo M13 Fusion a formato 4:5 con 5 laminas.",
    estado: "idea",
    prioridad: 1,
    webhook_n8n: "",
  },
  {
    id: 2,
    titulo: "Guion Reel flujo Ollama + Faster-Whisper",
    descripcion: "Hook de 3 segundos + demo de recorte 9:16 en RTX 3050.",
    estado: "guion_ia",
    prioridad: 2,
    webhook_n8n: "http://127.0.0.1:5678/webhook/guion",
  },
  {
    id: 3,
    titulo: "Landing comparativa Questrade Editorial",
    descripcion: "Seccion alterna fondo claro con divisores de 1px.",
    estado: "diseno",
    prioridad: 2,
    webhook_n8n: "",
  },
  {
    id: 4,
    titulo: "Miniatura YouTube Zero Bento",
    descripcion: "Variante A/B de titular corto con acento #F9AFED.",
    estado: "aprobado",
    prioridad: 3,
    webhook_n8n: "",
  },
  {
    id: 5,
    titulo: "Kit 101 GenAI para redes",
    descripcion: "Paquete exportado y programado en flujo n8n.",
    estado: "publicado",
    prioridad: 4,
    webhook_n8n: "http://127.0.0.1:5678/webhook/publicar",
  },
];

let siguienteIdReferenteOffline = 100;
let siguienteIdTareaOffline = 100;

async function extraerMensajeError(respuesta: Response): Promise<string> {
  let detalle = `Error HTTP ${respuesta.status}`;
  try {
    const cuerpoError = (await respuesta.json()) as {
      detail?: string;
      error?: string;
      message?: string;
    };
    detalle =
      cuerpoError.detail ?? cuerpoError.error ?? cuerpoError.message ?? detalle;
  } catch {
    // Ignorar si el cuerpo de error no es JSON valido
  }
  return detalle;
}

async function pedirJson<T>(ruta: string, opciones?: RequestInit): Promise<T> {
  const respuesta = await fetch(ruta, {
    headers: {
      "Content-Type": "application/json",
      ...(opciones?.headers ?? {}),
    },
    ...opciones,
  });

  if (!respuesta.ok) {
    throw new Error(`HTTP ${respuesta.status}`);
  }

  return (await respuesta.json()) as T;
}

function normalizarPlantilla(cruda: Record<string, unknown>, indice: number): PlantillaEstudio {
  const base = PLANTILLAS_OFFLINE[indice % PLANTILLAS_OFFLINE.length];
  const codigo = typeof cruda.codigo === "string" ? cruda.codigo : base.codigo;
  const arquetipoRaw = typeof cruda.arquetipo === "string" ? cruda.arquetipo : codigo;
  const arquetiposValidos: ArquetipoEstetico[] = [
    "m13-fusion",
    "questrade-editorial",
    "zero-bento",
    "kit-101-redes",
  ];
  const arquetipo = arquetiposValidos.includes(arquetipoRaw as ArquetipoEstetico)
    ? (arquetipoRaw as ArquetipoEstetico)
    : base.arquetipo;

  return {
    codigo,
    nombre: typeof cruda.nombre === "string" ? cruda.nombre : base.nombre,
    arquetipo,
    descripcion:
      typeof cruda.descripcion === "string" ? cruda.descripcion : base.descripcion,
    formato_base:
      cruda.formato_base === "4:5" ||
      cruda.formato_base === "9:16" ||
      cruda.formato_base === "16:9" ||
      cruda.formato_base === "landing"
        ? cruda.formato_base
        : base.formato_base,
    contraste_claro:
      typeof cruda.contraste_claro === "boolean"
        ? cruda.contraste_claro
        : base.contraste_claro,
    etiqueta: typeof cruda.etiqueta === "string" ? cruda.etiqueta : base.etiqueta,
    titular_ejemplo:
      typeof cruda.titular_ejemplo === "string"
        ? cruda.titular_ejemplo
        : base.titular_ejemplo,
    subtitulo_ejemplo:
      typeof cruda.subtitulo_ejemplo === "string"
        ? cruda.subtitulo_ejemplo
        : base.subtitulo_ejemplo,
    cta_ejemplo:
      typeof cruda.cta_ejemplo === "string" ? cruda.cta_ejemplo : base.cta_ejemplo,
    paleta: Array.isArray(cruda.paleta)
      ? cruda.paleta.filter((item): item is string => typeof item === "string")
      : base.paleta,
    metrica_bento:
      typeof cruda.metrica_bento === "string" ? cruda.metrica_bento : base.metrica_bento,
  };
}

export async function obtenerSalud(): Promise<SaludServidor> {
  try {
    const datos = await pedirJson<SaludServidor>("/api/salud");
    return { ...datos, modo_offline: false };
  } catch {
    return {
      estado: "offline",
      servicio: "Map_Studio",
      motor_gpu_activo: null,
      modo_offline: true,
    };
  }
}

export async function obtenerPlantillas(): Promise<RespuestaPlantillas> {
  try {
    const datos = await pedirJson<{
      tokens?: Record<string, unknown>;
      plantillas?: Record<string, unknown>[];
    }>("/api/plantillas");
    const lista = Array.isArray(datos.plantillas) && datos.plantillas.length > 0
      ? datos.plantillas.map(normalizarPlantilla)
      : PLANTILLAS_OFFLINE;
    return {
      tokens: datos.tokens ?? {},
      plantillas: lista,
      modo_offline: false,
    };
  } catch {
    return {
      tokens: {},
      plantillas: PLANTILLAS_OFFLINE,
      modo_offline: true,
    };
  }
}

function normalizarResumenReferente(
  crudo: unknown
): ResumenAnalisisReferente | undefined {
  if (!crudo || typeof crudo !== "object") {
    return undefined;
  }
  const obj = crudo as Record<string, unknown>;
  const colores = Array.isArray(obj.colores)
    ? obj.colores.filter((item): item is string => typeof item === "string")
    : [];
  const fuentes = Array.isArray(obj.fuentes)
    ? obj.fuentes.filter((item): item is string => typeof item === "string")
    : [];
  const patrones = Array.isArray(obj.patrones)
    ? obj.patrones.filter((item): item is string => typeof item === "string")
    : [];
  const variables_css = Array.isArray(obj.variables_css)
    ? obj.variables_css.filter((item): item is string => typeof item === "string")
    : undefined;
  const archivos_escaneados =
    typeof obj.archivos_escaneados === "number" ? obj.archivos_escaneados : undefined;

  return {
    colores,
    variables_css,
    fuentes,
    patrones,
    archivos_escaneados,
  };
}

function normalizarReferente(crudo: Record<string, unknown>): ReferenteWeb {
  const resumen = normalizarResumenReferente(crudo.resumen);
  const paleta = Array.isArray(crudo.paleta)
    ? crudo.paleta.filter((item): item is string => typeof item === "string")
    : resumen?.colores ?? [];
  const tipografia = Array.isArray(crudo.tipografia)
    ? crudo.tipografia.filter((item): item is string => typeof item === "string")
    : resumen?.fuentes ?? [];
  const patrones = Array.isArray(crudo.patrones)
    ? crudo.patrones.filter((item): item is string => typeof item === "string")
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
    origen: typeof crudo.origen === "string" ? crudo.origen : "",
    tipo: typeof crudo.tipo === "string" ? crudo.tipo : "web",
    estado: typeof crudo.estado === "string" ? crudo.estado : "registrado",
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

export async function obtenerReferentes(): Promise<{
  referentes: ReferenteWeb[];
  modo_offline: boolean;
}> {
  try {
    const datos = await pedirJson<{ referentes?: Record<string, unknown>[] }>(
      "/api/referentes"
    );
    return {
      referentes: Array.isArray(datos.referentes)
        ? datos.referentes.map(normalizarReferente)
        : [],
      modo_offline: false,
    };
  } catch {
    return {
      referentes: REFERENTES_OFFLINE,
      modo_offline: true,
    };
  }
}

export async function crearReferente(entrada: {
  nombre: string;
  origen: string;
  tipo: TipoReferente | string;
}): Promise<{ referente: ReferenteWeb; modo_offline: boolean }> {
  try {
    const datos = await pedirJson<{ referente: Record<string, unknown> }>(
      "/api/referentes",
      {
        method: "POST",
        body: JSON.stringify(entrada),
      }
    );
    return {
      referente: normalizarReferente(datos.referente),
      modo_offline: false,
    };
  } catch {
    siguienteIdReferenteOffline += 1;
    const nuevo: ReferenteWeb = {
      id: siguienteIdReferenteOffline,
      nombre: entrada.nombre,
      origen: entrada.origen,
      tipo: entrada.tipo,
      estado: "registrado",
      paleta: ["#0D043A", "#206FE3", "#7090E8", "#F9AFED"],
      tipografia: ["Display sans", "Body geometrica"],
      patrones: ["Pendiente de analisis con Ollama"],
      resumen_ia: "Referente registrado en modo offline. Ejecuta analisis cuando el API este activo.",
    };
    return { referente: nuevo, modo_offline: true };
  }
}

export interface RespuestaAnalizarReferente {
  ok: boolean;
  referente_id: number;
  estado: string;
  resumen: ResumenAnalisisReferente | null;
  referente: ReferenteWeb | null;
  modo_offline: boolean;
  error: string | null;
}

export async function analizarReferente(
  referenteId: number
): Promise<RespuestaAnalizarReferente> {
  try {
    const respuesta = await fetch(`/api/referentes/${referenteId}/analizar`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
    });
    if (!respuesta.ok) {
      return {
        ok: false,
        referente_id: referenteId,
        estado: "error",
        resumen: null,
        referente: null,
        modo_offline: false,
        error: await extraerMensajeError(respuesta),
      };
    }

    const datos = (await respuesta.json()) as {
      referente_id?: number;
      estado?: string;
      resumen?: unknown;
      referente?: Record<string, unknown>;
    };
    const resumen = normalizarResumenReferente(datos.resumen) ?? null;
    const referente = datos.referente ? normalizarReferente(datos.referente) : null;
    return {
      ok: true,
      referente_id: datos.referente_id ?? referenteId,
      estado: datos.estado ?? referente?.estado ?? "analizado",
      resumen,
      referente,
      modo_offline: false,
      error: null,
    };
  } catch {
    return {
      ok: false,
      referente_id: referenteId,
      estado: "offline",
      resumen: null,
      referente: null,
      modo_offline: true,
      error: "No se pudo conectar con el backend para analizar el referente.",
    };
  }
}

export interface RespuestaGenerarPlantillaReferente {
  referente_id: number;
  origen_ia: boolean;
  plantilla: Record<string, unknown>;
  resumen_referente: ResumenAnalisisReferente | null;
}

export interface ResultadoGenerarPlantillaReferente {
  ok: boolean;
  datos: RespuestaGenerarPlantillaReferente | null;
  modo_offline: boolean;
  error: string | null;
}

export async function generarPlantillaDesdeReferente(
  referenteId: number
): Promise<ResultadoGenerarPlantillaReferente> {
  try {
    const respuesta = await fetch(
      `/api/referentes/${referenteId}/generar-plantilla`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );
    if (!respuesta.ok) {
      return {
        ok: false,
        datos: null,
        modo_offline: false,
        error: await extraerMensajeError(respuesta),
      };
    }

    const crudo = (await respuesta.json()) as {
      referente_id?: number;
      origen_ia?: boolean;
      plantilla?: Record<string, unknown>;
      resumen_referente?: unknown;
    };
    return {
      ok: true,
      datos: {
        referente_id: crudo.referente_id ?? referenteId,
        origen_ia: Boolean(crudo.origen_ia),
        plantilla: crudo.plantilla ?? {},
        resumen_referente: normalizarResumenReferente(crudo.resumen_referente) ?? null,
      },
      modo_offline: false,
      error: null,
    };
  } catch {
    return {
      ok: false,
      datos: null,
      modo_offline: true,
      error: "Backend no disponible para generar plantilla desde referente.",
    };
  }
}

export async function obtenerTareasFlujo(): Promise<RespuestaTareas> {
  try {
    const datos = await pedirJson<{ estados?: string[]; tareas?: TareaFlujo[] }>(
      "/api/flujos/tareas"
    );
    return {
      estados:
        Array.isArray(datos.estados) && datos.estados.length > 0
          ? datos.estados
          : ["idea", "guion_ia", "diseno", "aprobado", "publicado"],
      tareas: Array.isArray(datos.tareas) ? datos.tareas : [],
      modo_offline: false,
    };
  } catch {
    return {
      estados: ["idea", "guion_ia", "diseno", "aprobado", "publicado"],
      tareas: TAREAS_OFFLINE,
      modo_offline: true,
    };
  }
}

export async function crearTareaFlujo(
  entrada: SolicitudCrearTareaFlujo
): Promise<{ tarea: TareaFlujo; modo_offline: boolean }> {
  const carga = {
    titulo: entrada.titulo,
    descripcion: entrada.descripcion ?? "",
    estado: entrada.estado ?? "idea",
    prioridad: entrada.prioridad ?? 2,
    webhook_n8n: entrada.webhook_n8n ?? "",
  };
  try {
    const datos = await pedirJson<{ tarea: TareaFlujo }>("/api/flujos/tareas", {
      method: "POST",
      body: JSON.stringify(carga),
    });
    return { tarea: datos.tarea, modo_offline: false };
  } catch {
    siguienteIdTareaOffline += 1;
    return {
      tarea: {
        id: siguienteIdTareaOffline,
        ...carga,
      },
      modo_offline: true,
    };
  }
}

export async function moverTareaFlujo(
  tareaId: number,
  estado: EstadoKanban,
  notificarN8n = true
): Promise<{ tarea: TareaFlujo | null; modo_offline: boolean }> {
  try {
    const datos = await pedirJson<{ tarea: TareaFlujo }>(
      `/api/flujos/tareas/${tareaId}`,
      {
        method: "PATCH",
        body: JSON.stringify({ estado, notificar_n8n: notificarN8n }),
      }
    );
    return { tarea: datos.tarea, modo_offline: false };
  } catch {
    return { tarea: null, modo_offline: true };
  }
}

export async function eliminarTareaFlujo(
  tareaId: number
): Promise<RespuestaEliminarTarea> {
  try {
    const respuesta = await fetch(`/api/flujos/tareas/${tareaId}`, {
      method: "DELETE",
      headers: {
        "Content-Type": "application/json",
      },
    });
    if (!respuesta.ok) {
      return {
        eliminada: false,
        id: tareaId,
        modo_offline: false,
        error: await extraerMensajeError(respuesta),
      };
    }
    const datos = (await respuesta.json()) as {
      eliminada?: boolean;
      id?: number;
    };
    return {
      eliminada: Boolean(datos.eliminada ?? true),
      id: typeof datos.id === "number" ? datos.id : tareaId,
      modo_offline: false,
      error: null,
    };
  } catch {
    return {
      eliminada: true,
      id: tareaId,
      modo_offline: true,
      error: null,
    };
  }
}

export async function planificarRepurposing(
  entrada: SolicitudRepurposing
): Promise<ResultadoRepurposing> {
  try {
    const respuesta = await fetch("/api/flujos/repurposing", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        tema: entrada.tema,
        ...(entrada.canales ? { canales: entrada.canales } : {}),
        ...(entrada.webhook_n8n ? { webhook_n8n: entrada.webhook_n8n } : {}),
      }),
    });

    if (!respuesta.ok) {
      return {
        ok: false,
        tareas_creadas: [],
        modo_offline: false,
        error: await extraerMensajeError(respuesta),
      };
    }

    const datos = (await respuesta.json()) as RespuestaRepurposing;
    return {
      ok: true,
      tareas_creadas: Array.isArray(datos.tareas_creadas)
        ? datos.tareas_creadas
        : [],
      modo_offline: false,
      error: null,
    };
  } catch {
    const canales = entrada.canales ?? ["4:5", "9:16", "16:9"];
    const tareasOffline: TareaFlujo[] = canales.slice(0, 3).map((canal, idx) => {
      siguienteIdTareaOffline += 1;
      return {
        id: siguienteIdTareaOffline,
        titulo: `[${canal}] ${entrada.tema}`,
        descripcion: `Repurposing automatico para canal ${canal}.`,
        estado: "idea",
        prioridad: idx + 1,
        webhook_n8n: entrada.webhook_n8n ?? "",
      };
    });
    return {
      ok: true,
      tareas_creadas: tareasOffline,
      modo_offline: true,
      error: null,
    };
  }
}

export type TipoImagenExportacion = "png" | "webp";
export type EscalaDispositivoExportacion = 1 | 2;
export type TemaRenderExportacion = "oscuro" | "claro";

export interface SolicitudExportarRender {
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

export interface DimensionesRender {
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

export interface ResultadoExportarRender {
  ok: boolean;
  datos: RespuestaExportarRender | null;
  modo_offline: boolean;
  error: string | null;
}

export interface ItemExportacion {
  archivo: string;
  tamano_bytes: number;
  modificado_en: string;
  url_descarga: string;
}

export interface RespuestaListarExportaciones {
  exportaciones: ItemExportacion[];
  modo_offline: boolean;
  error: string | null;
}

export async function exportarRender(
  entrada: SolicitudExportarRender
): Promise<ResultadoExportarRender> {
  try {
    const respuesta = await fetch("/api/render/exportar", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(entrada),
    });

    if (!respuesta.ok) {
      let detalle = `Error HTTP ${respuesta.status}`;
      try {
        const cuerpoError = (await respuesta.json()) as {
          detail?: string;
          error?: string;
          message?: string;
        };
        detalle =
          cuerpoError.detail ?? cuerpoError.error ?? cuerpoError.message ?? detalle;
      } catch {
        // Ignorar si el cuerpo de error no es JSON valido
      }
      return {
        ok: false,
        datos: null,
        modo_offline: false,
        error: detalle,
      };
    }

    const datos = (await respuesta.json()) as RespuestaExportarRender;
    return {
      ok: true,
      datos,
      modo_offline: false,
      error: null,
    };
  } catch {
    return {
      ok: false,
      datos: null,
      modo_offline: true,
      error: "Backend de render no disponible. Verifica que el servidor API este activo.",
    };
  }
}

export async function listarExportaciones(): Promise<RespuestaListarExportaciones> {
  try {
    const datos = await pedirJson<{ exportaciones?: ItemExportacion[] }>(
      "/api/render/exportaciones"
    );
    return {
      exportaciones: Array.isArray(datos.exportaciones) ? datos.exportaciones : [],
      modo_offline: false,
      error: null,
    };
  } catch {
    return {
      exportaciones: [],
      modo_offline: true,
      error: "No se pudo conectar con el servidor de exportaciones.",
    };
  }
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

export async function obtenerMotoresIA(): Promise<MotorIA[]> {
  try {
    const datos = await pedirJson<{ motores?: MotorIA[] }>("/api/ia/motores");
    return Array.isArray(datos.motores) ? datos.motores : [];
  } catch {
    return [];
  }
}

export async function iniciarMotorIA(
  id: string
): Promise<{ ok: boolean; resultado?: string; error?: string }> {
  try {
    const respuesta = await fetch(`/api/ia/motores/${encodeURIComponent(id)}/iniciar`, {
      method: "POST",
    });
    if (!respuesta.ok) return { ok: false, error: await extraerMensajeError(respuesta) };
    const datos = (await respuesta.json()) as { resultado?: string };
    return { ok: true, resultado: datos.resultado };
  } catch {
    return { ok: false, error: "No se pudo contactar con el backend." };
  }
}

export interface EstadoOllama {
  disponible: boolean;
  modelos_instalados: string[];
  error: string | null;
  modo_offline?: boolean;
}

export interface SolicitudGenerarCopy {
  tema: string;
  formato: FormatoPieza;
  tono?: string;
  modelo?: string;
}

export interface RespuestaGenerarCopy {
  titular: string;
  subtitulo: string;
  cta: string;
  etiqueta: string;
  hashtags?: string[];
}

export interface ResultadoGenerarCopy {
  ok: boolean;
  datos: RespuestaGenerarCopy | null;
  error: string | null;
}

export interface SolicitudValidarMarca {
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

export interface ResultadoValidarMarca {
  ok: boolean;
  datos: RespuestaValidarMarca | null;
  error: string | null;
}

export async function obtenerEstadoOllama(): Promise<EstadoOllama> {
  try {
    const datos = await pedirJson<{
      disponible?: boolean;
      modelos_instalados?: string[];
      error?: string | null;
    }>("/api/redaccion/estado");
    return {
      disponible: Boolean(datos.disponible),
      modelos_instalados: Array.isArray(datos.modelos_instalados)
        ? datos.modelos_instalados.filter((item): item is string => typeof item === "string")
        : [],
      error: typeof datos.error === "string" ? datos.error : null,
      modo_offline: false,
    };
  } catch {
    return {
      disponible: false,
      modelos_instalados: [],
      error: "Backend de redaccion no disponible.",
      modo_offline: true,
    };
  }
}

export async function generarCopyIA(
  entrada: SolicitudGenerarCopy
): Promise<ResultadoGenerarCopy> {
  try {
    const respuesta = await fetch("/api/redaccion/generar-copy", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        tema: entrada.tema,
        formato: entrada.formato,
        tono: entrada.tono ?? "directo",
        modelo: entrada.modelo ?? "qwen2.5:7b",
      }),
    });

    if (!respuesta.ok) {
      return {
        ok: false,
        datos: null,
        error: await extraerMensajeError(respuesta),
      };
    }

    const datos = (await respuesta.json()) as RespuestaGenerarCopy;
    return {
      ok: true,
      datos,
      error: null,
    };
  } catch {
    return {
      ok: false,
      datos: null,
      error: "No se pudo conectar con Ollama/API de redaccion.",
    };
  }
}

export async function validarReglasMarca(
  entrada: SolicitudValidarMarca
): Promise<ResultadoValidarMarca> {
  try {
    const respuesta = await fetch("/api/redaccion/validar-marca", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(entrada),
    });

    if (!respuesta.ok) {
      return {
        ok: false,
        datos: null,
        error: await extraerMensajeError(respuesta),
      };
    }

    const datos = (await respuesta.json()) as RespuestaValidarMarca;
    return {
      ok: true,
      datos: {
        valido: Boolean(datos.valido),
        alertas: Array.isArray(datos.alertas) ? datos.alertas : [],
      },
      error: null,
    };
  } catch {
    return {
      ok: false,
      datos: null,
      error: "No se pudo conectar con el validador de marca.",
    };
  }
}

export async function iterarPiezaIA(
  entrada: SolicitudIterarPieza
): Promise<ResultadoIterarPieza> {
  try {
    const respuesta = await fetch("/api/redaccion/iterar-pieza", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        tema: entrada.tema,
        formato: entrada.formato,
        tono: entrada.tono ?? "directo",
        max_intentos: entrada.max_intentos ?? 3,
        modelo: entrada.modelo ?? "qwen2.5:7b",
      }),
    });

    if (!respuesta.ok) {
      return {
        ok: false,
        datos: null,
        error: await extraerMensajeError(respuesta),
      };
    }

    const datos = (await respuesta.json()) as RespuestaIterarPieza;
    return {
      ok: true,
      datos: {
        pieza: datos.pieza,
        validacion: {
          valido: Boolean(datos.validacion?.valido),
          alertas: Array.isArray(datos.validacion?.alertas)
            ? datos.validacion.alertas
            : [],
        },
        intentos: typeof datos.intentos === "number" ? datos.intentos : 1,
      },
      error: null,
    };
  } catch {
    return {
      ok: false,
      datos: null,
      error: "No se pudo conectar con Ollama/API para auto-iterar la pieza.",
    };
  }
}

async function postarJsonResultado<T>(
  ruta: string,
  cuerpo: unknown,
  mensajeOffline: string
): Promise<{ ok: boolean; datos: T | null; error: string | null }> {
  try {
    const respuesta = await fetch(ruta, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(cuerpo),
    });

    if (!respuesta.ok) {
      return {
        ok: false,
        datos: null,
        error: await extraerMensajeError(respuesta),
      };
    }

    const datos = (await respuesta.json()) as T;
    return {
      ok: true,
      datos,
      error: null,
    };
  } catch {
    return {
      ok: false,
      datos: null,
      error: mensajeOffline,
    };
  }
}

export async function obtenerEstadoMultimedia(): Promise<EstadoMultimedia> {
  try {
    const datos = await pedirJson<{
      ffmpeg_disponible?: boolean;
      faster_whisper_disponible?: boolean;
      motor_gpu_activo?: string | null;
    }>("/api/multimedia/estado");
    return {
      ffmpeg_disponible: Boolean(datos.ffmpeg_disponible),
      faster_whisper_disponible: Boolean(datos.faster_whisper_disponible),
      motor_gpu_activo:
        typeof datos.motor_gpu_activo === "string" ? datos.motor_gpu_activo : null,
      modo_offline: false,
    };
  } catch {
    return {
      ffmpeg_disponible: false,
      faster_whisper_disponible: false,
      motor_gpu_activo: null,
      modo_offline: true,
    };
  }
}

export async function procesarClipVertical(
  entrada: SolicitudProcesarClipVertical
): Promise<ResultadoProcesarClipVertical> {
  const carga: SolicitudProcesarClipVertical = {
    ruta_video: entrada.ruta_video.trim(),
    quemar_subtitulos: entrada.quemar_subtitulos,
    ...(entrada.ruta_portada?.trim()
      ? { ruta_portada: entrada.ruta_portada.trim() }
      : {}),
  };

  return postarJsonResultado<RespuestaProcesarClipVertical>(
    "/api/multimedia/procesar",
    carga,
    "No se pudo conectar con el servidor multimedia."
  );
}

export async function listarHerramientasMcp(): Promise<RespuestaHerramientasMcp> {
  try {
    const datos = await pedirJson<{ herramientas?: unknown[] }>(
      "/api/mcp/herramientas"
    );
    const herramientas: HerramientaMcp[] = Array.isArray(datos.herramientas)
      ? datos.herramientas
          .filter(
            (item): item is Record<string, unknown> =>
              Boolean(item) && typeof item === "object"
          )
          .map((item) => ({
            nombre: typeof item.nombre === "string" ? item.nombre : "herramienta",
            descripcion:
              typeof item.descripcion === "string" ? item.descripcion : "",
          }))
      : [];
    return {
      herramientas,
      modo_offline: false,
      error: null,
    };
  } catch {
    return {
      herramientas: [],
      modo_offline: true,
      error: "No se pudo consultar el servidor MCP.",
    };
  }
}

export async function exportarKitWeb(
  rutaDestino: string
): Promise<ResultadoExportarKitWeb> {
  return postarJsonResultado<RespuestaExportarKitWeb>(
    "/api/diseno/exportar-web",
    { ruta_destino: rutaDestino.trim() },
    "No se pudo conectar con el exportador de tokens web."
  );
}

export async function autoIterarEstudio(): Promise<ResultadoAutoIterarEstudio> {
  return postarJsonResultado<RespuestaAutoIterarEstudio>(
    "/api/estudio/auto-iterar",
    {},
    "No se pudo conectar con el motor de auto-iteracion del estudio."
  );
}

export async function obtenerEstadoPublicacion(): Promise<RespuestaEstadoPublicacion> {
  try {
    const crudo = await pedirJson<Record<string, unknown>>(
      "/api/publicacion/estado"
    );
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
          metodo: typeof item.metodo === "string" ? item.metodo : "",
        };
      }
    }

    return {
      canales,
      modo_offline: false,
      error: null,
    };
  } catch {
    return {
      canales: {},
      modo_offline: true,
      error: "No se pudo consultar el estado de los canales de publicacion.",
    };
  }
}

export async function enviarPublicacion(
  entrada: SolicitudEnviarPublicacion
): Promise<ResultadoEnviarPublicacion> {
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

  return postarJsonResultado<RespuestaEnviarPublicacion>(
    "/api/publicacion/enviar",
    carga,
    "No se pudo conectar con el servicio de publicacion multi-canal."
  );
}
