export type VistaEstudio =
  | "inicio"
  | "documentacion"
  | "front"
  | "back"
  | "marketing";

export type SuiteEstudio =
  | "chats"
  | "frontend"
  | "diseno_marketing"
  | "backend_codigo";

export interface BorradorChat {
  objetivo: string;
  ruta_app?: string;
  modo?: ModoAsistente;
}

export type ProveedorCodigo = "ollama" | "gemini" | "claude";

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

export interface SlideCarrusel {
  titular: string;
  subtitulo: string;
  cta: string;
}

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
  marca_id?: number;
  slides?: SlideCarrusel[];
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
  etiquetas?: string[];
  guardado?: boolean;
  captura_url?: string;
  paleta: string[];
  tipografia: string[];
  patrones: string[];
  resumen_ia: string;
  resumen?: ResumenAnalisisReferente;
  creado_en?: string;
  actualizado_en?: string;
}

export interface AssetTemplate {
  tipo: string;
  ruta: string;
}

export interface ComponenteTemplate {
  etiqueta: string;
  id?: string;
  clases?: string[];
  cantidad?: number;
}

export interface TemplateExtraido {
  id: number;
  nombre: string;
  fuente_url: string;
  licencia: string;
  etiquetas: string[];
  html: string;
  css: string;
  js: string;
  assets: AssetTemplate[];
  tokens: Record<string, unknown>;
  componentes: ComponenteTemplate[];
  captura_url?: string;
  creado_en?: string;
}

export type FrameworkExportacion = "html" | "react" | "vue" | "svelte";

export interface ResultadoExportarFramework {
  framework: FrameworkExportacion;
  nombre_template: string;
  estructura_carpetas: string[];
  archivos: Record<string, string>;
  instrucciones: string[];
  licencia: string;
  fuente_url: string;
}

export interface ResultadoTendencia {
  titulo: string;
  url: string;
  fuente: string;
  categoria: "diseno" | "marketing" | string;
  fecha: string;
  resumen: string;
}

export interface RespuestaTendencias {
  consulta: string;
  categoria: string;
  resultados: ResultadoTendencia[];
  fuentes_consultadas: string[];
  errores_fuentes: string[];
}

export interface ReferenciaRedSocial {
  id: number;
  nombre: string;
  url: string;
  plataforma: string;
  etiquetas: string[];
  notas: string;
  creado_en: string;
}

export type TipoProyectoArquitectura =
  | "api_backend"
  | "frontend_spa"
  | "fullstack_local"
  | "automatizacion_cli";

export type EscenarioArquitectura =
  | "mvp_rapido"
  | "equilibrado"
  | "alta_complejidad"
  | "equipo_grande";

export interface ReferenteArquitectura {
  id: number;
  nombre: string;
  tipo_proyecto: TipoProyectoArquitectura | string;
  patron: string;
  estructura: string[];
  capas: string[];
  patrones: string[];
  ventajas: string[];
  desventajas: string[];
  cuando_usar: string;
  etiquetas: string[];
  es_base: boolean;
  creado_en?: string;
}

export interface RespuestaCompararArquitecturas {
  tipo_proyecto: string;
  escenario: string;
  recomendada: ReferenteArquitectura | null;
  motivo_recomendacion: string;
  opciones: ReferenteArquitectura[];
}

export interface EnrutamientoPrompt {
  nivel_riesgo: "alto" | "medio" | "bajo" | string;
  proveedor_recomendado: ProveedorCodigo | string;
  verificador_recomendado: ProveedorCodigo | string | null;
  usar_nube: boolean;
  motivo: string;
}

export interface RespuestaRefinarPrompt {
  ok: boolean;
  origen_ia: boolean;
  proveedor_usado: string;
  prompt_original: string;
  prompt_refinado: string;
  preguntas: string[];
  plan_seco: string[];
  redundancias_detectadas: string[];
  enrutamiento: EnrutamientoPrompt;
}

export interface RespuestaVerificarCruzada {
  ok: boolean;
  verificador: string;
  veredicto: string;
  analisis?: string;
  error?: string;
}

export interface InfoMotorVisual {
  disponible: boolean;
  capacidades: string[];
  detalle: string;
}

export interface EstadoMotorVisual {
  gemini_nube: InfoMotorVisual;
  comfyui_local: InfoMotorVisual;
  gemma_vision_local: InfoMotorVisual;
  nota_vram: string;
}

export interface RespuestaGenerarImagenIA {
  ok: boolean;
  motor: string;
  aspecto: string;
  archivo: string;
  url_descarga: string;
  ruta_salida: string;
}

export interface RespuestaGenerarVideoIA {
  ok: boolean;
  motor: string;
  estado: string;
  aspecto: string;
  duracion_segundos: number;
  operacion: string;
  detalle: string;
}

export interface RespuestaAnalizarImagenGemma {
  ok: boolean;
  modelo: string;
  archivo: string;
  origen: string;
  analisis: string;
}

export interface TareaFlujo {
  id: number;
  titulo: string;
  descripcion: string;
  estado: EstadoKanban | string;
  prioridad: number;
  webhook_n8n: string;
  fecha_programada?: string;
  creado_en?: string;
}

export interface RespuestaTareas {
  estados: string[];
  tareas: TareaFlujo[];
}

export interface SolicitudCrearTareaFlujo {
  titulo: string;
  descripcion?: string;
  estado?: EstadoKanban;
  prioridad?: number;
  webhook_n8n?: string;
  fecha_programada?: string;
}

export interface RespuestaEliminarTarea {
  eliminada: boolean;
  id: number;
}

export interface SolicitudRepurposing {
  tema: string;
  canales?: string[];
  webhook_n8n?: string;
}

export interface RespuestaRepurposing {
  tareas_creadas: TareaFlujo[];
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

export interface EstadoMultimedia {
  ffmpeg_disponible: boolean;
  faster_whisper_disponible: boolean;
  motor_gpu_activo: string | null;
}

export type ModeloWhisper = "tiny" | "base" | "small" | "medium";
export type EncuadreClip = "centro" | "rostro";

export interface SolicitudProcesarClipVertical {
  ruta_video: string;
  quemar_subtitulos: boolean;
  ruta_portada?: string;
  modelo_whisper?: ModeloWhisper;
  idioma?: string;
  encuadre?: EncuadreClip;
}

export interface RespuestaProcesarClipVertical {
  estado?: string;
  encuadre?: EncuadreClip;
  nota_encuadre?: string | null;
  procesado?: boolean;
  ruta_salida?: string;
  comando_ffmpeg?: string;
  ruta_subtitulos?: string;
  detalle?: string;
  [clave: string]: unknown;
}

export interface HerramientaMcp {
  nombre: string;
  descripcion: string;
}

export interface RespuestaExportarKitWeb {
  ok: boolean;
  carpeta_salida: string;
  archivos: string[];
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

export interface EstadoProveedorIA {
  disponible: boolean;
  modo: string;
  detalle: string;
}

export interface RespuestaProveedoresCodigo {
  proveedores: {
    ollama: EstadoProveedorIA;
    gemini: EstadoProveedorIA;
    claude: EstadoProveedorIA;
  };
  snippets_mcp: {
    gemini_cli: Record<string, unknown>;
    claude_desktop: Record<string, unknown>;
  };
}

export interface ArquetipoApp {
  codigo: string;
  nombre: string;
  descripcion: string;
  carpetas: string[];
}

export interface SolicitudGenerarApp {
  nombre: string;
  ruta_destino: string;
  arquetipo: string;
  descripcion: string;
  proveedor?: string;
  modelo?: string;
}

export interface RespuestaGenerarApp {
  ok: boolean;
  ruta_proyecto: string;
  arquetipo: string;
  proveedor_usado: string;
  archivos_creados: string[];
  resumen_ia: string;
}

export interface SolicitudConsultarCodigo {
  proveedor: string;
  prompt: string;
  modelo?: string;
  sistema?: string;
}

export interface RespuestaConsultarCodigo {
  ok: boolean;
  proveedor: string;
  modelo: string;
  respuesta: string;
  error?: string;
}

export interface CheckAuditoria {
  nombre: string;
  ok: boolean;
  detalle: string;
  duracion_ms: number;
}

export interface SolicitudAuditoria {
  incluir_ui?: boolean;
  incluir_ui_profunda?: boolean;
  analizar_con_ia?: boolean;
  proveedor?: string;
  ruta_app?: string;
  url_app?: string;
}

export interface RespuestaAuditoria {
  ok: boolean;
  puntaje: number;
  checks: CheckAuditoria[];
  resumen_ia: string;
  timestamp: string;
}

export interface SolicitudAuditoriaUi {
  ruta_app?: string;
  url_app?: string;
  incluir_proporciones?: boolean;
}

export interface SelectorCssMuerto {
  nombre: string;
  archivo: string;
}

export interface ResumenCssMuerto {
  archivos_css: number;
  total_definidos: number;
  clases_muertas: SelectorCssMuerto[];
  ids_muertos: SelectorCssMuerto[];
  total_muertos: number;
}

export interface NombreComponenteRepetido {
  nombre: string;
  archivos: string[];
}

export interface SimilitudEstructuralJsx {
  archivo_a: string;
  archivo_b: string;
  similitud: number;
}

export interface ResumenDuplicadosJsx {
  nombres_repetidos: NombreComponenteRepetido[];
  similitud_estructural: SimilitudEstructuralJsx[];
  total_duplicados: number;
}

export interface ResumenParidadEstilos {
  fuentes_detectadas: string[];
  reglas_globales_etiquetas: Record<string, string[]>;
  asimetrias: string[];
  ok: boolean;
}

export interface ResumenUsosComponentes {
  etiquetas_crudas: Record<string, number>;
  total_crudas: number;
  componentes_compartidos_detectados: string[];
  usos_compartidos: number;
}

export interface ViewportProporciones {
  viewport: string;
  desborde_horizontal: boolean;
  scroll_width: number;
  inner_width: number;
  zonas_recortadas: number;
}

export interface ResumenProporcionesResponsive {
  ejecutado: boolean;
  disponible: boolean;
  motivo: string;
  viewports: ViewportProporciones[];
}

export interface RespuestaAuditoriaUi {
  ok: boolean;
  ruta_app: string;
  url_app: string;
  checks: CheckAuditoria[];
  css_muerto: ResumenCssMuerto;
  duplicados_jsx: ResumenDuplicadosJsx;
  paridad_estilos: ResumenParidadEstilos;
  usos_componentes: ResumenUsosComponentes;
  proporciones_responsive: ResumenProporcionesResponsive;
  timestamp: string;
}

export interface MejoraApp {
  titulo: string;
  impacto: string;
  detalle: string;
}

export interface FaseAlcanceApp {
  fase: string;
  objetivo: string;
  entregables: string[];
  rol_sugerido: string;
}

export interface SolicitudAutoAnalisis {
  ruta_app?: string;
  proveedor?: string;
  usar_ia?: boolean;
}

export interface RespuestaAutoAnalisis {
  ok: boolean;
  ruta_app: string;
  nombre_app: string;
  stack: string[];
  archivos_clave: string[];
  faltantes: string[];
  mejoras: MejoraApp[];
  alcance: FaseAlcanceApp[];
  resumen_ia: string;
  cartografia_resumen?: ResumenMapaProyecto;
}

export interface TareaSwarmPlan {
  id: string;
  titulo: string;
  rol: string;
  proveedor: string;
  modelo_sugerido: string;
  motivo: string;
  archivos_objetivo: string[];
  depende_de: string[];
}

export interface RespuestaPlanSwarm {
  ok: boolean;
  objetivo: string;
  ruta_app: string;
  plan: TareaSwarmPlan[];
}

export interface ResultadoWorkerSwarm {
  id: string;
  titulo: string;
  rol: string;
  proveedor: string;
  estado: string;
  duracion_ms: number;
  resultado: string;
  error?: string;
}

export interface RespuestaEjecutarSwarm {
  ok: boolean;
  objetivo: string;
  total_workers: number;
  completados: number;
  resultados: ResultadoWorkerSwarm[];
  resumen_integrado: string;
}

export type ModoAsistente = "auto" | "agente" | "plan" | "swarm";

export interface SolicitudChatStream {
  mensaje: string;
  conversacion_id?: number;
  proveedor?: string;
  modelo?: string;
  ruta_app?: string;
  modulo?: string;
  sistema_prompt?: string;
  auto_aprobar?: boolean;
  solo_local?: boolean;
  usar_local_complemento?: boolean;
  skills_activas?: string[];
  modulo_destino?: string;
}

export type EventoChatStream =
  | {
      tipo: "inicio";
      conversacion_id: number;
      modelo_elegido?: string;
      motivo_modelo?: string;
      automatico?: boolean;
      tarea?: string;
      modulo_conectado?: string;
      skills_aplicadas?: string[];
    }
  | {
      tipo: "estado";
      fase: string;
      detalle: string;
      paso?: number;
      total_pasos?: number;
      herramienta?: string;
    }
  | { tipo: "texto"; dato: string }
  | { tipo: "herramienta"; nombre: string; argumentos: Record<string, unknown>; resultado: Record<string, unknown> }
  | {
      tipo: "pedir_confirmacion";
      id: string;
      nombre: string;
      argumentos: Record<string, unknown>;
      diff?: string;
      ruta?: string;
    }
  | { tipo: "error"; error: string }
  | { tipo: "fin"; conversacion_id: number; ok: boolean };

export interface SolicitudAsistente {
  mensaje: string;
  ruta_app?: string;
  proveedor?: string;
  modelo?: string;
  ejecutar_swarm_ia?: boolean;
  modo?: ModoAsistente;
  aplicar_archivos?: boolean;
  conversacion_id?: number;
  sistema_prompt?: string;
  adjunto_nombre?: string;
  adjunto_contenido?: string;
  solo_local?: boolean;
  usar_local_complemento?: boolean;
  skills_activas?: string[];
  modulo_destino?: string;
}

export interface RespuestaAsistente {
  ok: boolean;
  accion: string;
  respuesta: string;
  datos: Record<string, unknown> | null;
  sugerencias: string[];
  conversacion_id?: number;
  modelo_elegido?: string;
  motivo_modelo?: string;
  modulo_conectado?: string;
  skills_aplicadas?: string[];
}

export interface FuncionChatCatalogo {
  id: string;
  modulo: string;
  nombre: string;
  comando: string;
  descripcion: string;
}

export interface SkillDisponible {
  id: string;
  nombre: string;
  descripcion: string;
  ruta: string;
}

export interface CatalogoChatRespuesta {
  funciones: FuncionChatCatalogo[];
  skills: SkillDisponible[];
  herramientas_mcp: Array<{ nombre: string; descripcion: string; escritura: boolean; modulo: string }>;
}

export interface ArchivoDocumentacion {
  nombre: string;
  ruta: string;
  contenido: string;
}

export interface ModeloOllamaInfo {
  nombre: string;
  tamano_bytes: number;
}

export interface MotorMcp {
  id: string;
  nombre: string;
  descripcion: string;
  activo: boolean;
  estado: string;
  herramientas: string[];
}

export interface ResultadoElegirCarpeta {
  cancelado: boolean;
  ruta: string;
  existe: boolean;
}

export interface ResultadoValidarCarpeta {
  valida: boolean;
  ruta: string;
  error: string | null;
}

export interface ConversacionChat {
  id: number;
  titulo: string;
  proveedor: string;
  ruta_app: string;
  sistema_prompt: string;
  creado_en: string;
  actualizado_en: string;
  total_mensajes?: number;
}

export interface MensajeChatPersistido {
  id: number;
  conversacion_id: number;
  autor: "usuario" | "asistente";
  texto: string;
  accion: string;
  datos: Record<string, unknown>;
  adjunto_nombre: string;
  creado_en: string;
}

export interface ConversacionConMensajes extends ConversacionChat {
  mensajes: MensajeChatPersistido[];
}

export interface TokensFrontend {
  paleta_m13: Record<string, string>;
  tipografia_zero: Record<string, string>;
  contraste_questrade: Record<string, string>;
  radios: Record<string, number>;
  [clave: string]: unknown;
}

export interface ResultadoContrasteWcag {
  color_a: string;
  color_b: string;
  ratio: number;
  aa_normal: boolean;
  aa_grande: boolean;
  aaa_normal: boolean;
}

export interface MarcaEstudio {
  id: number;
  nombre: string;
  paleta: Record<string, string>;
  tipografia: Record<string, string>;
  creado_en: string;
}

export interface PiezaGuardada {
  id: number;
  marca_id: number | null;
  marca_nombre?: string | null;
  titulo: string;
  formato: FormatoPieza | string;
  contenido: Record<string, unknown>;
  ruta_salida: string;
  creado_en: string;
}

export interface ActivoExportado {
  nombre: string;
  tipo: "imagen" | "video";
  tamano_bytes: number;
  actualizado_en: string;
  ruta_archivo: string;
  url_descarga: string;
}

export interface EntradaArbolProyecto {
  ruta: string;
  tipo: "dir" | "archivo";
  nivel: number;
}

export interface RespuestaExplorarProyecto {
  raiz: string;
  entradas: EntradaArbolProyecto[];
}

export interface RespuestaLeerArchivo {
  ruta: string;
  tamano_bytes: number;
  truncado: boolean;
  contenido: string;
}

export interface ResumenMapaProyecto {
  total_front: number;
  total_endpoints_back: number;
  total_conexiones: number;
  total_esquemas_sql: number;
  conectadas: number;
  sin_consumidor: number;
  sin_handler: number;
}

export interface EntradaFrontMapa {
  archivo: string;
  imports: string[];
  llamadas_api: string[];
}

export interface EndpointBackMapa {
  archivo: string;
  linea: number;
  metodo: string;
  ruta: string;
  funcion: string;
}

export type EstadoConexionMapa = "conectada" | "sin_consumidor" | "sin_handler";

export interface EndpointConexionMapa {
  archivo: string;
  linea: number;
  metodo: string;
  funcion: string;
}

export interface ConexionMapaProyecto {
  ruta: string;
  estado: EstadoConexionMapa;
  metodos_back: string[];
  archivos_front: string[];
  endpoints_back: EndpointConexionMapa[];
}

export interface EsquemaSqlMapa {
  archivo: string;
  linea: number;
  tabla: string;
}

export interface RespuestaMapaProyecto {
  ok: boolean;
  ruta_app: string;
  hash_proyecto: string;
  cacheado: boolean;
  filtro: string;
  resumen: ResumenMapaProyecto;
  front: EntradaFrontMapa[];
  endpoints_back: EndpointBackMapa[];
  conexiones: ConexionMapaProyecto[];
  esquemas_sql: EsquemaSqlMapa[];
}

export interface MarcadorInspectorVivo {
  numero?: number;
  selector?: string;
  texto_visible?: string;
  texto_nuevo?: string;
  estilos_antes?: Record<string, string>;
  estilos_despues?: Record<string, string>;
  origen?: string;
  componente?: string;
  nota?: string;
}

export interface RespuestaSesionInspectorVivo {
  ok: boolean;
  url_app: string;
  puerto: number;
  url_proxy: string;
  url_proxy_target: string;
}

export interface RespuestaCambiosInspectorVivo {
  ok: boolean;
  cambios_mapa: string;
  total: number;
}

export interface MensajeElementoInspectorVivo {
  tipo: "mapstudio:elemento";
  selector: string;
  texto_visible?: string;
  dimensiones?: { width: number; height: number };
  estilos?: Record<string, string>;
  origen?: string;
  componente?: string;
}

export type TipoPiezaCatalogoVivo = "objeto" | "pantalla";

export type EstadoPiezaCatalogoVivo =
  | "sincronizado"
  | "modificado_en_codigo"
  | "origen_inexistente"
  | "pendiente";

export interface ResumenCatalogoVivo {
  total: number;
  objetos: number;
  pantallas: number;
  sincronizados: number;
  modificados: number;
  origen_inexistente: number;
  pendientes: number;
}

export interface PiezaCatalogoVivo {
  id: string;
  ruta_app: string;
  tipo: TipoPiezaCatalogoVivo;
  nombre: string;
  grupo: string;
  archivo_origen: string;
  hash_origen: string;
  html_snapshot: string;
  variantes: unknown[];
  dialogos: unknown[];
  estado: EstadoPiezaCatalogoVivo;
  actualizado_en: string;
}

export interface RespuestaCatalogoVivo {
  ok: boolean;
  ruta_app: string;
  resumen: ResumenCatalogoVivo;
  piezas: PiezaCatalogoVivo[];
}

export interface CambioCatalogoVivo {
  id: string;
  nombre: string;
  archivo_origen: string;
  estado: EstadoPiezaCatalogoVivo | string;
}

export interface RespuestaValidarCatalogoVivo {
  ok: boolean;
  ruta_app: string;
  resumen: ResumenCatalogoVivo;
  errores: string[];
  avisos: string[];
  cambios: CambioCatalogoVivo[];
  piezas: PiezaCatalogoVivo[];
}

export interface SolicitudGuardarPiezaCatalogoVivo {
  id?: string;
  ruta_app?: string;
  tipo?: TipoPiezaCatalogoVivo;
  nombre?: string;
  grupo?: string;
  archivo_origen?: string;
  html_snapshot?: string;
  variantes?: unknown[];
  dialogos?: unknown[];
}

export interface RespuestaGuardarPiezaCatalogoVivo {
  ok: boolean;
  pieza: PiezaCatalogoVivo;
}
