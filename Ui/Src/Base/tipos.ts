export type VistaEstudio =
  | "lienzo"
  | "plantillas"
  | "referentes"
  | "flujos"
  | "medialab";

export type FormatoPieza = "4:5" | "9:16" | "16:9" | "landing";

export type VariantePieza = "A" | "B";

export type ArquetipoEstetico =
  | "m13-fusion"
  | "questrade-editorial"
  | "zero-bento"
  | "kit-101-redes";

export type EstadoKanban =
  | "idea"
  | "guion_ia"
  | "diseno"
  | "aprobado"
  | "publicado";

export interface SaludServidor {
  estado: string;
  servicio: string;
  motor_gpu_activo: string | null;
  modo_offline?: boolean;
}

export type ClaveColorPieza = "fondo" | "texto" | "primario" | "acento";
export type ColoresPieza = Partial<Record<ClaveColorPieza, string>>;

export interface PiezaActiva {
  codigo: string;
  arquetipo: ArquetipoEstetico;
  formato: FormatoPieza;
  variante: VariantePieza;
  etiqueta: string;
  titular: string;
  subtitulo: string;
  cta: string;
  contraste_claro: boolean;
  /** Colores elegidos por el usuario; los que falten usan el tema. */
  colores?: ColoresPieza;
}

export interface PlantillaEstudio {
  codigo: string;
  nombre: string;
  arquetipo: ArquetipoEstetico;
  descripcion: string;
  formato_base: FormatoPieza;
  contraste_claro: boolean;
  etiqueta: string;
  titular_ejemplo: string;
  subtitulo_ejemplo: string;
  cta_ejemplo: string;
  paleta: string[];
  metrica_bento: string;
}

export interface RespuestaPlantillas {
  tokens: Record<string, unknown>;
  plantillas: PlantillaEstudio[];
  modo_offline?: boolean;
}

export type TipoReferente = "local" | "git" | "web";

export interface ResumenAnalisisReferente {
  colores: string[];
  variables_css?: string[];
  fuentes: string[];
  patrones: string[];
  archivos_escaneados?: number;
}

export interface ReferenteWeb {
  id: number;
  nombre: string;
  origen: string;
  tipo: TipoReferente | string;
  estado?: string;
  paleta: string[];
  tipografia: string[];
  patrones: string[];
  resumen_ia: string;
  resumen?: ResumenAnalisisReferente;
  creado_en?: string;
  actualizado_en?: string;
}

export interface TareaFlujo {
  id: number;
  titulo: string;
  descripcion: string;
  estado: EstadoKanban | string;
  prioridad: number;
  webhook_n8n: string;
  creado_en?: string;
}

export interface RespuestaTareas {
  estados: string[];
  tareas: TareaFlujo[];
  modo_offline?: boolean;
}

export interface SolicitudCrearTareaFlujo {
  titulo: string;
  descripcion?: string;
  estado?: EstadoKanban;
  prioridad?: number;
  webhook_n8n?: string;
}

export interface RespuestaEliminarTarea {
  eliminada: boolean;
  id: number;
  modo_offline?: boolean;
  error?: string | null;
}

export interface SolicitudRepurposing {
  tema: string;
  canales?: string[];
  webhook_n8n?: string;
}

export interface RespuestaRepurposing {
  tareas_creadas: TareaFlujo[];
}

export interface ResultadoRepurposing {
  ok: boolean;
  tareas_creadas: TareaFlujo[];
  modo_offline: boolean;
  error: string | null;
}

export interface PiezaRedaccionIA {
  titular: string;
  subtitulo: string;
  cta: string;
  etiqueta: string;
  hashtags?: string[];
}

export interface ValidacionMarcaIA {
  valido: boolean;
  alertas: string[];
}

export interface SolicitudIterarPieza {
  tema: string;
  formato: FormatoPieza;
  tono?: string;
  max_intentos?: number;
  modelo?: string;
}

export interface RespuestaIterarPieza {
  pieza: PiezaRedaccionIA;
  validacion: ValidacionMarcaIA;
  intentos: number;
}

export interface ResultadoIterarPieza {
  ok: boolean;
  datos: RespuestaIterarPieza | null;
  error: string | null;
}

export interface EstadoMultimedia {
  ffmpeg_disponible: boolean;
  faster_whisper_disponible: boolean;
  motor_gpu_activo: string | null;
  modo_offline?: boolean;
}

export interface SolicitudProcesarClipVertical {
  ruta_video: string;
  quemar_subtitulos: boolean;
  ruta_portada?: string;
}

export interface RespuestaProcesarClipVertical {
  estado?: string;
  procesado?: boolean;
  ruta_salida?: string;
  comando_ffmpeg?: string;
  ruta_subtitulos?: string;
  detalle?: string;
  [clave: string]: unknown;
}

export interface ResultadoProcesarClipVertical {
  ok: boolean;
  datos: RespuestaProcesarClipVertical | null;
  error: string | null;
}

export interface HerramientaMcp {
  nombre: string;
  descripcion: string;
}

export interface RespuestaHerramientasMcp {
  herramientas: HerramientaMcp[];
  modo_offline: boolean;
  error: string | null;
}

export interface RespuestaExportarKitWeb {
  exportado: boolean;
  ruta_salida: string;
  archivos: string[];
}

export interface ResultadoExportarKitWeb {
  ok: boolean;
  datos: RespuestaExportarKitWeb | null;
  error: string | null;
}

export interface PropuestaAutoIteracion {
  objetivo?: string;
  tipo?: string;
  propuesta?: string;
  mejora?: string;
  impacto?: string;
  [clave: string]: unknown;
}

export interface RespuestaAutoIterarEstudio {
  propuestas?: Array<PropuestaAutoIteracion | string>;
  resumen?: string;
  modelo?: string;
  plantillas_analizadas?: number;
  referentes_analizados?: number;
  [clave: string]: unknown;
}

export interface ResultadoAutoIterarEstudio {
  ok: boolean;
  datos: RespuestaAutoIterarEstudio | null;
  error: string | null;
}

export type CanalPublicacion =
  | "facebook"
  | "instagram"
  | "whatsapp"
  | "youtube"
  | "tiktok"
  | "n8n";

export interface EstadoCanalPublicacion {
  configurado: boolean;
  metodo: string;
}

export type MapaCanalesPublicacion = Partial<
  Record<CanalPublicacion, EstadoCanalPublicacion>
> &
  Record<string, EstadoCanalPublicacion>;

export interface RespuestaEstadoPublicacion {
  canales: MapaCanalesPublicacion;
  modo_offline?: boolean;
  error?: string | null;
}

export interface SolicitudEnviarPublicacion {
  canal: CanalPublicacion;
  titulo: string;
  copy: string;
  ruta_archivo?: string;
  destino?: string;
  simular: boolean;
}

export interface RespuestaEnviarPublicacion {
  enviado: boolean;
  estado: string;
  canal: string;
  payload_previsto?: Record<string, unknown>;
  detalle?: string;
}

export interface ResultadoEnviarPublicacion {
  ok: boolean;
  datos: RespuestaEnviarPublicacion | null;
  error: string | null;
}
