export type VistaEstudio = "front" | "back" | "documentacion";

export interface SaludServidor {
  estado: string;
  servicio: string;
  modo_offline?: boolean;
}

export interface ClienteIa {
  cliente: string;
  version?: string;
  desde?: string;
  ultimo_latido?: string;
}

export type ClaveColorPieza = "fondo" | "texto" | "primario" | "acento";
export type ColoresPieza = Partial<Record<ClaveColorPieza, string>>;

export type ContextoAppDiseno =
  | "general"
  | "saas_dashboard"
  | "herramienta_dev"
  | "landing_editorial"
  | "ecommerce"
  | "fintech";

export type TipoReferente = "local" | "git" | "web";

export interface ResumenAnalisisReferente {
  colores: string[];
  variables_css?: string[];
  fuentes: string[];
  patrones: string[];
  archivos_escaneados?: number;
}

export interface InterconexionesReferencia {
  front?: string;
  back?: string;
  documentacion?: string;
}

export interface CriterioScorecardReferente {
  nombre: string;
  ok: boolean;
}

export interface ScorecardReferenteWeb {
  puntaje: number;
  criterios: CriterioScorecardReferente[];
  interconexiones?: InterconexionesReferencia;
}

export interface ReferenteWeb {
  id: number;
  nombre: string;
  origen: string;
  tipo: TipoReferente | string;
  estado?: string;
  etiquetas?: string[];
  contexto_app?: ContextoAppDiseno | string;
  guardado?: boolean;
  captura_url?: string;
  paleta: string[];
  tipografia: string[];
  patrones: string[];
  resumen_ia: string;
  resumen?: ResumenAnalisisReferente;
  scorecard?: ScorecardReferenteWeb;
  interconexiones?: InterconexionesReferencia;
  creado_en?: string;
  actualizado_en?: string;
}

export interface RespuestaCrearReferente {
  referente: ReferenteWeb;
  template_extraido?: unknown;
  aviso_extraccion?: string | null;
}

export interface SolicitudAnalizarAplicacionFrontend {
  ruta_app?: string;
  contexto_app?: string;
}

export interface RecomendacionAplicacionFrontend {
  prioridad: "alta" | "media" | "baja";
  titulo: string;
  detalle: string;
}

export interface ComponentesRecomendadosFrontend {
  usos_compartidos: number;
  total_crudas: number;
  etiquetas_crudas: Record<string, number>;
  duplicados: Array<Record<string, unknown>>;
  sugerencias: string[];
}

export interface RespuestaAnalizarAplicacionFrontend {
  ok: boolean;
  nombre_app: string;
  ruta_app: string;
  stack: string[];
  tipo_proyecto: string;
  contexto_app: string;
  que_debes_hacer: RecomendacionAplicacionFrontend[];
  componentes_recomendados: ComponentesRecomendadosFrontend;
  diseno_recomendado: RespuestaDisenoOptimo;
  texto_para_ia: string;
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

export interface ScorecardReferenteArquitectura {
  puntaje_base: number;
  criterios: string[];
  ideal_para?: string;
}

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
  scorecard?: ScorecardReferenteArquitectura;
  interconexiones?: InterconexionesReferencia;
  seguridad?: string[];
  creado_en?: string;
}

export interface RespuestaCompararArquitecturas {
  tipo_proyecto: string;
  escenario: string;
  recomendada: ReferenteArquitectura | null;
  motivo_recomendacion: string;
  opciones: ReferenteArquitectura[];
}

export interface RespuestaExportarKitWeb {
  ok: boolean;
  carpeta_salida: string;
  archivos: string[];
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
}

export interface RespuestaGenerarApp {
  ok: boolean;
  ruta_proyecto: string;
  arquetipo: string;
  proveedor_usado: string;
  archivos_creados: string[];
  resumen_ia: string;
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

export interface ArchivoDocumentacion {
  nombre: string;
  ruta: string;
  contenido: string;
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

export interface ScorecardEstandarDocumentacion {
  puntaje_referencia: number;
  criterios: string[];
  impacto_si_falta?: string;
}

export interface EstandarDocumentacion {
  id: string;
  nombre: string;
  ruta_esperada: string;
  proposito: string;
  plantilla_base: string;
  scorecard?: ScorecardEstandarDocumentacion;
  interconexiones?: InterconexionesReferencia;
  seguridad?: string[];
}

export interface SolicitudDiagnosticoEstructura {
  ruta_app?: string;
  patron_objetivo?: string;
}

export interface CarpetaMedida {
  carpeta: string;
  archivos: number;
  peso_bytes: number;
  peso: string;
  profundidad: number;
  estado: string;
}

export interface RespuestaDiagnosticoEstructura {
  ruta_app: string;
  patron_objetivo: string;
  carpetas_detectadas: string[];
  piezas_existentes: string[];
  carpetas_faltantes: string[];
  documentacion_presente: string[];
  documentacion_faltante: string[];
  movimientos_sugeridos: string[];
  medicion: { archivos_total: number; carpetas_medidas: number; truncado: boolean };
  carpetas_medidas: CarpetaMedida[];
  raiz: { sueltos: string[]; lanzadores: string[]; umbral_sueltos: number };
  carpetas_duplicadas: Array<{ familia: string; carpetas: string[] }>;
  carpetas_huerfanas: string[];
  carpetas_vacias: string[];
  archivos_pesados: Array<{ archivo: string; peso: string; peso_bytes: number }>;
  penalizacion_medicion: number;
  puntaje_organizacion: number;
  puntaje_documentacion: number;
  puntaje_documentacion_y_estructura: number;
}

export type EjeAlcanceProyecto = "documentacion" | "front" | "back";

export interface SolicitudPuntajeProyecto {
  ruta_app?: string;
  patron_objetivo?: string;
  contexto_app?: string;
  alcance?: EjeAlcanceProyecto[];
}

export interface MejoraPriorizadaProyecto {
  eje: string;
  titulo: string;
  detalle: string;
  impacto_puntos: number;
}

export interface PreguntaExamenPisa {
  id: string;
  eje: "documentacion" | "front" | "back" | "seguridad" | string;
  pilar_asociado: "documentacion" | "front" | "back" | string;
  pregunta: string;
  aprobado: boolean;
  que_si: string;
  que_no: string;
  peso: number;
  evidencia: string[];
}

export interface ResumenExamenPisa {
  puntaje_pisa: number;
  puntaje_seguridad: number;
  seguridad_por_pilar: {
    documentacion: number;
    front: number;
    back: number;
    [pilar: string]: number;
  };
  total_preguntas: number;
  aprobadas: number;
  reprobadas: number;
  preguntas: PreguntaExamenPisa[];
}

export interface PantallaPropuestaFrontend {
  nombre: string;
  botones: string[];
  componentes: string[];
}

export interface PropuestaFrontendInteractiva {
  id: string;
  nombre: string;
  tema: "oscuro" | "claro" | "hibrido" | string;
  descripcion: string;
  paleta: {
    fondo: string;
    superficie: string;
    texto: string;
    primario: string;
    acento: string;
  };
  tipografia: {
    display: string;
    cuerpo: string;
    mono: string;
  };
  pantallas: PantallaPropuestaFrontend[];
  html_preview: string;
}

export interface RespuestaProponerFrontends {
  contexto_app: string;
  nombre_app: string;
  referentes_usados: number;
  propuestas: PropuestaFrontendInteractiva[];
}

export interface RespuestaSembrarReferentes {
  ok: boolean;
  insertados: number;
  existentes: number;
  total: number;
  referentes: ReferenteWeb[];
}

export interface HallazgoSello {
  id: string;
  nivel: string;
  peso: number;
  archivo: string;
  linea: number;
  detalle: string;
  como_detectar: string;
  como_arreglar: string;
  exonerada: boolean;
}

export interface ResultadoSello {
  ok: boolean;
  puntaje: number;
  desglose: {
    piso?: number;
    reflejo?: number;
    acabado?: number;
    [nivel: string]: number | undefined;
  };
  hallazgos: HallazgoSello[];
  pendientes_ia?: number;
  total_hallazgos: number;
}

export interface RespuestaPuntajeProyecto {
  ruta_app: string;
  contexto_app: string;
  alcance: EjeAlcanceProyecto[];
  puntaje_global: number;
  puntaje_back: number | null;
  puntaje_front: number | null;
  puntaje_documentacion_y_estructura: number | null;
  puntaje_originalidad?: number | null;
  puntaje_seguridad: number;
  seguridad_por_pilar: {
    documentacion: number;
    front: number;
    back: number;
    [pilar: string]: number;
  };
  examen_pisa?: ResumenExamenPisa;
  desglose: {
    back?: {
      puntaje: number;
      total_endpoints_back: number;
      conectadas: number;
      sin_consumidor: number;
      sin_handler: number;
      total_esquemas_sql: number;
      cartografia_resumen?: ResumenMapaProyecto;
    };
    front?: {
      puntaje: number;
      ok_auditoria: boolean;
      checks_ok: number;
      total_checks: number;
      contraste_wcag_ok: boolean;
      componentes_recomendados?: ComponentesRecomendadosFrontend;
      diseno_recomendado?: RespuestaDisenoOptimo;
    };
    documentacion_y_estructura?: {
      puntaje: number;
      puntaje_organizacion: number;
      puntaje_documentacion: number;
      patron_objetivo: string;
      carpetas_faltantes: string[];
      documentacion_faltante: string[];
      movimientos_sugeridos: string[];
    };
    originalidad?: ResultadoSello;
  };
  mejoras_priorizadas: MejoraPriorizadaProyecto[];
  texto_para_ia?: string;
}

export interface BrechaDisenoOptimo {
  campo: string;
  actual: string;
  recomendado: string;
  motivo: string;
}

export interface RespuestaDisenoOptimo {
  contexto_app: string;
  contextos_disponibles: string[];
  referentes_usados: number;
  fallback_general: boolean;
  paleta_optima: {
    fondo_oscuro: string;
    fondo_claro: string;
    superficie: string;
    texto_sobre_oscuro: string;
    texto_sobre_claro: string;
    primario: string;
    acento: string;
    contraste_oscuro_wcag: number;
    contraste_claro_wcag: number;
  };
  tipografia_dominante: {
    display: string;
    cuerpo: string;
    mono: string;
  };
  layout_dominante: {
    tipo: string;
    densidad: string;
    patrones_frecuentes: string[];
  };
  brechas: BrechaDisenoOptimo[];
}

export type TipoRegistroMundo =
  | "referentes"
  | "documentos"
  | "hallazgos"
  | "decisiones"
  | "propuestas";

export interface MundoReferente {
  id: number;
  proyecto?: string;
  nombre: string;
  tipo?: string;
  origen?: string;
  descripcion?: string;
  resumen?: string;
  etiquetas?: string[];
  creado_en?: string;
  actualizado_en?: string;
}

export interface MundoDocumento {
  id: number;
  proyecto?: string;
  titulo: string;
  ruta?: string;
  tipo?: string;
  estado?: string;
  resumen?: string;
  contenido?: string;
  creado_en?: string;
  actualizado_en?: string;
}

export interface MundoHallazgo {
  id: number;
  proyecto?: string;
  titulo: string;
  severidad?: string;
  categoria?: string;
  estado?: string;
  archivo?: string;
  detalle?: string;
  creado_en?: string;
  actualizado_en?: string;
}

export interface MundoDecision {
  id: number;
  proyecto?: string;
  titulo: string;
  contexto?: string;
  decision?: string;
  consecuencias?: string;
  estado?: string;
  creado_en?: string;
  actualizado_en?: string;
}

export interface MundoPropuesta {
  id: number;
  proyecto?: string;
  proyecto_ruta?: string;
  titulo: string;
  nombre?: string;
  origen_archivo?: string;
  resumen?: string;
  html?: string;
  html_saneado?: string;
  objetivo?: string;
  alcance?: string;
  prioridad?: string;
  estado?: string;
  detalle?: string;
  creado_en?: string;
  actualizado_en?: string;
}

export interface MundoResumen {
  proyecto?: string;
  referentes: number;
  documentos: number;
  hallazgos_abiertos: number;
  hallazgos_total?: number;
  decisiones: number;
  propuestas: number;
}

export interface CambioPerfilPisa {
  clave: string;
  antes: unknown;
  despues: unknown;
}

export interface EntradaPerfilPisa {
  justificacion?: string;
  explicacion_simple?: string;
}

export interface PropuestaPisa {
  id: number;
  proyecto_ruta: string;
  huella: string;
  creado_en?: string;
  cambios: CambioPerfilPisa[];
  perfil: {
    contexto?: EntradaPerfilPisa;
    variables?: Record<string, EntradaPerfilPisa>;
    preguntas?: Record<string, EntradaPerfilPisa>;
  };
}

export type DecisionPisa = "aprobada" | "rechazada";

export type TipoNodoGrafo = "front" | "api" | "modulo" | "sql";

export interface NodoGrafoImpacto {
  id: string;
  tipo: TipoNodoGrafo | string;
  etiqueta: string;
  archivo?: string;
}

export interface AristaGrafoImpacto {
  origen: string;
  destino: string;
  tipo: string;
}

export interface ResumenGrafoImpacto {
  total_nodos: number;
  total_aristas: number;
  por_tipo_nodo: Record<string, number>;
  por_tipo_arista: Record<string, number>;
  total_impactados: number;
}

export interface RespuestaGrafoImpacto {
  ok: boolean;
  ruta_app: string;
  archivo_objetivo: string;
  resumen: ResumenGrafoImpacto;
  nodos: NodoGrafoImpacto[];
  aristas: AristaGrafoImpacto[];
  impactados: string[];
  rutas_impactadas: string[];
  nodos_impactados: string[];
}

export type CategoriaNodoDocumental =
  | "raiz_doc"
  | "manual"
  | "adr"
  | "plan"
  | "skill"
  | "faltante"
  | "codigo";

export type EstadoNodoDocumental = "ok" | "faltante";

export interface NodoGrafoDocumental {
  id: string;
  etiqueta: string;
  ruta: string;
  categoria: CategoriaNodoDocumental | string;
  estado: EstadoNodoDocumental | string;
  tamano_bytes: number;
  tamano_texto: string;
  lineas: number;
}

export interface AristaGrafoDocumental {
  origen: string;
  destino: string;
  tipo: string;
}

export type TipoNodoArchivo = "raiz" | "carpeta" | "archivo_raiz" | "archivo_suelto";

export type EstadoNodoArchivo = "ok" | "alerta" | "huerfana" | "duplicada";

export interface NodoGrafoArchivo {
  id: string;
  etiqueta: string;
  ruta: string;
  tipo: TipoNodoArchivo | string;
  archivos: number;
  peso: number;
  peso_texto: string;
  profundidad: number;
  estado: EstadoNodoArchivo | string;
  detalle_estado?: string;
}

export interface AristaGrafoArchivo {
  origen: string;
  destino: string;
  tipo: string;
}

export interface PropuestaOrganizacionDoc {
  id: string;
  tipo: string;
  prioridad: string;
  objetivo: string;
  titulo: string;
  accion_sugerida: string;
  plantilla_sugerida?: string;
}

export interface ResumenGrafoDocumental {
  total_docs_detectados: number;
  total_docs_faltantes: number;
  total_aristas_doc: number;
  total_carpetas: number;
  carpetas_con_alerta: number;
  sueltos_raiz: number;
  archivos_total: number;
  peso_total_bytes: number;
  peso_total_texto: string;
  total_propuestas: number;
  penalizacion: number;
}

export interface RespuestaGrafoDocumental {
  ok: boolean;
  ruta_app: string;
  nombre_proyecto: string;
  grafo_documental: {
    nodos: NodoGrafoDocumental[];
    aristas: AristaGrafoDocumental[];
  };
  grafo_archivos: {
    nodos: NodoGrafoArchivo[];
    aristas: AristaGrafoArchivo[];
  };
  resumen: ResumenGrafoDocumental;
  organizacion: {
    sueltos_raiz?: string[];
    carpetas_duplicadas?: Array<{ familia: string; carpetas: string[] }>;
    carpetas_huerfanas?: string[];
    carpetas_vacias?: string[];
    archivos_pesados?: Array<{ archivo: string; peso: string; peso_bytes: number }>;
    penalizacion?: number;
  };
  propuestas: PropuestaOrganizacionDoc[];
}

export interface IndiceFaltanteBd {
  tabla: string;
  columna: string;
}

export interface SaludSqliteBd {
  journal_mode: string | null;
  foreign_keys: boolean | null;
  freelist_count: number;
  page_count: number;
  page_size: number;
  integrity_check: string | null;
  indices_faltantes_id: IndiceFaltanteBd[];
  alertas: string[];
}

export interface TablaAuditadaBd {
  nombre: string;
  filas: number;
  columnas: Array<{ nombre: string; tipo: string; notnull: boolean; pk: boolean }>;
  indices: Array<{ nombre: string; unique: boolean; columnas: string[] }>;
  columnas_id_sin_indice: string[];
}

export interface ArchivoBdAuditado {
  nombre: string;
  ruta_relativa: string;
  ruta_absoluta: string;
  tamano_bytes: number;
  tamano_texto: string;
  es_sqlite_valido: boolean;
  error: string | null;
  salud: SaludSqliteBd;
  tablas: TablaAuditadaBd[];
}

export interface ConexionBdDetectada {
  archivo: string;
  linea: number;
  motor: string;
  patron: string;
  objetivo: string;
  tipo_objetivo: string;
  fragmento: string;
}

export interface TablaDuplicadaBd {
  tipo: string;
  tablas: string[];
  fuentes: string[];
  similitud: number;
  columnas_comunes: string[];
  motivo: string;
}

export interface TablaHuerfanaBd {
  nombre: string;
  fuentes: string[];
  filas: number;
  motivo: string;
}

export interface AccionPlanPodaFusionBd {
  id: string;
  tipo: string;
  prioridad: string;
  titulo: string;
  descripcion: string;
  sql_sugerido: string;
  segura: boolean;
}

export interface ReferenciaBuenaPracticaBd {
  id: string;
  titulo: string;
  categoria: string;
  resumen: string;
  regla_clave: string;
  cuando_aplicar: string;
  ejemplo_sql_o_pragma: string;
  fuente: string;
}

export interface RespuestaAuditoriaBd {
  ok: boolean;
  ruta_proyecto: string;
  usa_bd_unica: boolean;
  motivo_bd_unica: string;
  objetivos_bd: string[];
  resumen: {
    total_archivos_bd: number;
    total_archivos_sql: number;
    total_conexiones: number;
    total_tablas: number;
    total_duplicados: number;
    total_huerfanas: number;
    total_indices_faltantes: number;
    total_alertas_salud: number;
    total_acciones_plan: number;
  };
  bases_datos: ArchivoBdAuditado[];
  archivos_sql: Array<{ ruta_relativa: string; tablas: Array<{ nombre: string; columnas: string[] }> }>;
  conexiones: ConexionBdDetectada[];
  tablas_duplicadas: TablaDuplicadaBd[];
  tablas_huerfanas: TablaHuerfanaBd[];
  plan_poda_fusion: AccionPlanPodaFusionBd[];
  referencias_buenas_practicas: ReferenciaBuenaPracticaBd[];
}

export interface EstadoOptimizarSqlite {
  tamano_bytes: number;
  tamano_texto: string;
  journal_mode: string;
  foreign_keys: boolean;
  freelist_count: number;
  page_count: number;
  page_size: number;
  integrity_check: string;
}

export interface RespuestaOptimizarBd {
  ok: boolean;
  modo: "dry_run" | "aplicado" | string;
  aplicado: boolean;
  ruta_bd: string;
  respaldo: string | null;
  estado_actual: EstadoOptimizarSqlite;
  estado_antes: EstadoOptimizarSqlite;
  estado_despues: EstadoOptimizarSqlite | null;
  ahorro_bytes: number;
  acciones_propuestas: string[];
  acciones_ejecutadas: string[];
  resumen: string;
}

export interface OcurrenciaRutaDuplicadaApi {
  archivo: string;
  linea: number;
  ruta: string;
  funcion: string;
  ubicacion: string;
}

export interface RutaDuplicadaApi {
  metodo: string;
  ruta_normalizada: string;
  cantidad: number;
  ocurrencias: OcurrenciaRutaDuplicadaApi[];
  motivo: string;
}

export interface EndpointHuerfanoApi {
  ruta: string;
  metodos: string[];
  cobertura_interna: boolean;
  tipo_huerfano: "cli_o_interno" | "posible_muerto" | string;
  referencias_internas: string[];
  endpoints: Array<{
    archivo: string;
    linea: number;
    metodo: string;
    funcion: string;
    ubicacion: string;
  }>;
  motivo: string;
}

export interface LlamadaRotaApi {
  ruta: string;
  archivos_front: string[];
  ubicaciones: string[];
  motivo: string;
}

export interface RutaLegacyApi {
  metodo: string;
  ruta: string;
  archivo: string;
  linea: number;
  ubicacion: string;
  funcion: string;
  motivo: string;
}

export interface SdkApiDetectado {
  paquete: string;
  ecosistema: "python" | "node" | string;
  categoria: string;
  fuente_manifiesto: string;
  ubicacion: string;
  archivos_uso?: string[];
  total_usos?: number;
  comando_desinstalar?: string;
  motivo?: string;
}

export interface VariableApiDetectada {
  variable: string;
  archivo: string;
  linea: number;
  ubicacion: string;
  archivos_uso: string[];
  total_usos: number;
  motivo?: string;
}

export interface ApiExternaDispersa {
  dominio: string;
  total_archivos: number;
  total_ocurrencias: number;
  archivos: string[];
  ubicaciones: string[];
  motivo: string;
}

export interface AccionPlanLimpiezaApi {
  id: string;
  tipo: string;
  prioridad: "alta" | "media" | "baja" | string;
  titulo: string;
  ubicacion: string;
  accion_sugerida: string;
  segura: boolean;
}

export interface RespuestaLimpiarApi {
  ok: boolean;
  ruta_proyecto: string;
  puntaje_limpieza_api: number;
  resumen: {
    total_endpoints_back: number;
    total_rutas_duplicadas: number;
    total_endpoints_huerfanos: number;
    total_huerfanos_muertos: number;
    total_huerfanos_cli_interno: number;
    total_llamadas_rotas: number;
    total_rutas_legacy: number;
    total_sdks_en_uso: number;
    total_sdks_sin_uso: number;
    total_variables_api_en_uso: number;
    total_variables_api_sin_uso: number;
    total_apis_externas_dispersas: number;
    total_acciones_plan: number;
  };
  rutas_duplicadas: RutaDuplicadaApi[];
  endpoints_huerfanos: EndpointHuerfanoApi[];
  llamadas_rotas: LlamadaRotaApi[];
  rutas_legacy: RutaLegacyApi[];
  sdks_en_uso: SdkApiDetectado[];
  sdks_sin_uso: SdkApiDetectado[];
  variables_api_en_uso: VariableApiDetectada[];
  variables_api_sin_uso: VariableApiDetectada[];
  apis_externas_dispersas: ApiExternaDispersa[];
  plan_limpieza: AccionPlanLimpiezaApi[];
  texto_para_ia: string;
}

export interface PropuestaEstiloLocal {
  slug: string;
  nombre: string;
  modo: "claro" | "oscuro" | string;
  descripcion: string;
  activa: boolean;
  colores: Record<string, string>;
  css: string;
}

export interface RespuestaPropuestasEstilos {
  ok: boolean;
  raiz: string;
  activo: string | null;
  total: number;
  propuestas: PropuestaEstiloLocal[];
}

export interface RespuestaAplicarEstilo {
  ok: boolean;
  slug: string;
  formato: string;
  wcag_ok: boolean;
  advertencias: string[];
  tokens_archivo: string;
  decision_archivo: string;
  archivo_salida: string;
  codigo: string;
}
