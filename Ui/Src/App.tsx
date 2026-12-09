import { useEffect, useState } from "react";
import {
  Clapperboard,
  Code2,
  Compass,
  Database,
  Home,
  Kanban,
  Layers,
  LayoutGrid,
  LayoutTemplate,
  Loader2,
  MessageSquareText,
  Monitor,
  Palette,
  PenTool,
  Power,
  RefreshCw,
  Send,
  ShieldCheck,
  Sparkles,
  Sliders,
  TrendingUp,
} from "lucide-react";
import {
  actualizarReferente,
  analizarReferente,
  crearReferente,
  crearTareaFlujo,
  detenerMotorIA,
  eliminarTareaFlujo,
  generarPlantillaDesdeReferente,
  iniciarMotorIA,
  moverTareaFlujo,
  obtenerMotoresIA,
  obtenerPlantillas,
  obtenerProveedoresCodigo,
  obtenerReferentes,
  obtenerSalud,
  obtenerTareasFlujo,
  planificarRepurposing,
  type MotorIA,
  type RespuestaGenerarPlantillaReferente,
  type ResultadoApi,
} from "./Base/api";
import {
  aplicarTemaEstudio,
  guardarProveedorIA,
  leerProveedorIA,
  leerTemaEstudio,
  suscribirProveedorIA,
  type TemaEstudio,
} from "./Base/preferencias";
import type {
  BorradorChat,
  EstadoKanban,
  PiezaActiva,
  PlantillaEstudio,
  ProveedorCodigo,
  ReferenteWeb,
  RespuestaProveedoresCodigo,
  SaludServidor,
  SuiteEstudio,
  TareaFlujo,
  TipoReferente,
  VistaEstudio,
} from "./Base/tipos";
import { Asistente } from "./Modulos/Asistente/Asistente";
import { Auditoria } from "./Modulos/Auditoria/Auditoria";
import { Codigo } from "./Modulos/Codigo/Codigo";
import { EntornoBackend } from "./Modulos/Codigo/EntornoBackend";
import { ReferentesArquitectura } from "./Modulos/Codigo/ReferentesArquitectura";
import { EstudioVisualIA } from "./Modulos/Diseno/EstudioVisualIA";
import { TendenciasRedes } from "./Modulos/Diseno/TendenciasRedes";
import { Flujos } from "./Modulos/Flujos/Flujos";
import { ComponentesUi } from "./Modulos/Frontend/ComponentesUi";
import { LandingsUi } from "./Modulos/Frontend/LandingsUi";
import { TemplatesExtraidas } from "./Modulos/Frontend/TemplatesExtraidas";
import { TokensUi } from "./Modulos/Frontend/TokensUi";
import { Inicio } from "./Modulos/Inicio/Inicio";
import { Lienzo } from "./Modulos/Lienzo/Lienzo";
import { MediaLab } from "./Modulos/MediaLab/MediaLab";
import { Plantillas } from "./Modulos/Plantillas/Plantillas";
import { Publicacion } from "./Modulos/Publicacion/Publicacion";
import { Referentes } from "./Modulos/Referentes/Referentes";

const SUITES_ESTUDIO: Array<{
  id: SuiteEstudio;
  etiqueta: string;
  descripcion: string;
  vistas: VistaEstudio[];
  vistaDefecto: VistaEstudio;
  icono: typeof Palette;
}> = [
  {
    id: "chats",
    etiqueta: "1. Chats y Agentes",
    descripcion: "Chat multi-modelo, /swarm, /auto_mejora y ajustes MCP",
    vistas: ["asistente"],
    vistaDefecto: "asistente",
    icono: MessageSquareText,
  },
  {
    id: "frontend",
    etiqueta: "2. Frontend y UI",
    descripcion: "Referentes web, templates extraídas, design tokens, componentes y landings",
    vistas: ["referentes", "templates_extraidos", "tokens_ui", "componentes_ui", "landings"],
    vistaDefecto: "referentes",
    icono: Compass,
  },
  {
    id: "diseno_marketing",
    etiqueta: "3. Diseño y Marketing",
    descripcion: "Lienzo, diseños, clips verticales, estudio visual IA, tendencias, Kanban y publicación",
    vistas: ["lienzo", "plantillas", "medialab", "estudio_visual", "flujos", "publicacion", "tendencias_redes"],
    vistaDefecto: "lienzo",
    icono: Palette,
  },
  {
    id: "backend_codigo",
    etiqueta: "4. Backend y Código",
    descripcion: "Generador de apps, referentes de arquitectura, inspector y auto-auditoría",
    vistas: ["codigo", "referentes_arquitectura", "auditoria", "entorno"],
    vistaDefecto: "codigo",
    icono: Code2,
  },
];

const ELEMENTOS_NAV: Array<{
  id: VistaEstudio;
  suite: SuiteEstudio | "global";
  etiqueta: string;
  subtitulo: string;
  icono: typeof PenTool;
}> = [
  {
    id: "inicio",
    suite: "global",
    etiqueta: "Inicio",
    subtitulo: "¿Qué quieres hacer hoy?",
    icono: Home,
  },
  {
    id: "asistente",
    suite: "chats",
    etiqueta: "Chat y Agentes",
    subtitulo: "Ejecuta auto-análisis, auto-auditoría, modo /swarm, proveedores IA y ajustes MCP desde un solo chat.",
    icono: MessageSquareText,
  },
  {
    id: "referentes",
    suite: "frontend",
    etiqueta: "Referentes web",
    subtitulo: "Tarjetas con captura, URL, etiquetas y uso como referencia.",
    icono: Compass,
  },
  {
    id: "templates_extraidos",
    suite: "frontend",
    etiqueta: "Templates extraídas",
    subtitulo: "Extrae HTML, CSS, JS, assets, tokens y expórtalos a HTML, React, Vue o Svelte.",
    icono: LayoutTemplate,
  },
  {
    id: "tokens_ui",
    suite: "frontend",
    etiqueta: "Design Tokens y WCAG",
    subtitulo: "Edita colores, tipografías, valida contraste WCAG y exporta CSS/Tailwind.",
    icono: Sliders,
  },
  {
    id: "componentes_ui",
    suite: "frontend",
    etiqueta: "Componentes UI",
    subtitulo: "Playground interactivo de botones, tarjetas, alertas, inputs y tablas.",
    icono: LayoutGrid,
  },
  {
    id: "landings",
    suite: "frontend",
    etiqueta: "Landings Responsive",
    subtitulo: "Construye y previsualiza landings en escritorio, tablet y móvil.",
    icono: Monitor,
  },
  {
    id: "lienzo",
    suite: "diseno_marketing",
    etiqueta: "Crear publicación",
    subtitulo: "Diseña una imagen para tus redes en cuatro pasos.",
    icono: PenTool,
  },
  {
    id: "plantillas",
    suite: "diseno_marketing",
    etiqueta: "Mis diseños",
    subtitulo: "Modelos listos para usar como punto de partida.",
    icono: LayoutTemplate,
  },
  {
    id: "medialab",
    suite: "diseno_marketing",
    etiqueta: "Clips verticales",
    subtitulo: "Convierte un vídeo en un clip para TikTok, Reels o Shorts.",
    icono: Clapperboard,
  },
  {
    id: "flujos",
    suite: "diseno_marketing",
    etiqueta: "Planificar",
    subtitulo: "Tu tablero de trabajo: por hacer, en proceso y publicado.",
    icono: Kanban,
  },
  {
    id: "publicacion",
    suite: "diseno_marketing",
    etiqueta: "Publicar en redes",
    subtitulo: "Prueba o envía tus publicaciones y clips a tus canales conectados.",
    icono: Send,
  },
  {
    id: "tendencias_redes",
    suite: "diseno_marketing",
    etiqueta: "Tendencias y Redes",
    subtitulo: "Busca tendencias con fuente y fecha, y guarda canales de redes por URL.",
    icono: TrendingUp,
  },
  {
    id: "estudio_visual",
    suite: "diseno_marketing",
    etiqueta: "Estudio Visual IA",
    subtitulo: "Genera fotos y video en nube (Gemini) o analiza piezas con Gemma 3 local.",
    icono: Sparkles,
  },
  {
    id: "codigo",
    suite: "backend_codigo",
    etiqueta: "Proyectos y Código",
    subtitulo: "Generador de apps estructuradas e inspector automático de repositorios.",
    icono: Code2,
  },
  {
    id: "referentes_arquitectura",
    suite: "backend_codigo",
    etiqueta: "Arquitecturas",
    subtitulo: "Tarjetas de referentes de arquitectura, comparador y recomendación por tipo de proyecto.",
    icono: Layers,
  },
  {
    id: "auditoria",
    suite: "backend_codigo",
    etiqueta: "Auto-Auditoría",
    subtitulo: "Verifica tests, arquitectura, SQLite y build UI con diagnóstico opcional de IA.",
    icono: ShieldCheck,
  },
  {
    id: "entorno",
    suite: "backend_codigo",
    etiqueta: "Entorno y Base de Datos",
    subtitulo: "Tablas SQLite, probador de endpoints GET y diagnóstico de entorno técnico.",
    icono: Database,
  },
];

const TEMAS_ESTUDIO: Array<{
  id: TemaEstudio;
  etiqueta: string;
  muestra: string;
}> = [
  { id: "grafito", etiqueta: "Grafito", muestra: "linear-gradient(135deg, #1e293b 50%, #3b82f6 50%)" },
  { id: "negro", etiqueta: "Negro", muestra: "linear-gradient(135deg, #09090b 50%, #52525b 50%)" },
  { id: "esmeralda", etiqueta: "Esmeralda", muestra: "linear-gradient(135deg, #064e3b 50%, #10b981 50%)" },
  { id: "purpura", etiqueta: "Púrpura", muestra: "linear-gradient(135deg, #12084a 50%, #a855f7 50%)" },
];

const PIEZA_INICIAL: PiezaActiva = {
  codigo: "m13-fusion",
  arquetipo: "m13-fusion",
  formato: "4:5",
  variante: "A",
  etiqueta: "TU MARCA",
  titular: "Tu próxima gran idea empieza aquí",
  subtitulo: "Cuéntalo en una frase corta y clara para que todos lo entiendan.",
  cta: "Descubre más",
  contraste_claro: false,
};

export function App() {
  const [vista, setVista] = useState<VistaEstudio>("asistente");
  const [pieza, setPieza] = useState<PiezaActiva>(PIEZA_INICIAL);
  const [borradorChat, setBorradorChat] = useState<BorradorChat | null>(null);

  function navegarAVista(destino: VistaEstudio) {
    setVista(destino);
  }

  function enviarAlChat(borrador: BorradorChat) {
    setBorradorChat(borrador);
    setVista("asistente");
  }

  const [salud, setSalud] = useState<SaludServidor>({
    estado: "cargando",
    servicio: "Map_Studio",
    motor_gpu_activo: null,
    modo_offline: true,
  });
  const [tema, setTema] = useState<TemaEstudio>(() => leerTemaEstudio());
  const [proveedorIA, setProveedorIA] = useState<ProveedorCodigo>(() => leerProveedorIA());
  const [proveedoresIA, setProveedoresIA] = useState<
    RespuestaProveedoresCodigo["proveedores"] | null
  >(null);
  const [motoresIA, setMotoresIA] = useState<MotorIA[]>([]);
  const [cargandoIA, setCargandoIA] = useState(true);
  const [accionIA, setAccionIA] = useState<"prender" | "apagar" | null>(null);
  const [mensajeIA, setMensajeIA] = useState<string | null>(null);
  const [plantillas, setPlantillas] = useState<PlantillaEstudio[]>([]);
  const [referentes, setReferentes] = useState<ReferenteWeb[]>([]);
  const [tareas, setTareas] = useState<TareaFlujo[]>([]);
  const [cargandoInicial, setCargandoInicial] = useState(true);
  const [errorPlantillas, setErrorPlantillas] = useState<string | null>(null);
  const [errorReferentes, setErrorReferentes] = useState<string | null>(null);
  const [errorTareas, setErrorTareas] = useState<string | null>(null);

  useEffect(() => {
    aplicarTemaEstudio(tema);
  }, [tema]);

  useEffect(() => {
    return suscribirProveedorIA(setProveedorIA);
  }, []);

  async function cargarEstadoIA() {
    setCargandoIA(true);
    try {
      const [resProveedores, resMotores] = await Promise.all([
        obtenerProveedoresCodigo(),
        obtenerMotoresIA(),
      ]);
      if (resProveedores.ok) {
        setProveedoresIA(resProveedores.datos.proveedores);
      }
      if (resMotores.ok) {
        setMotoresIA(resMotores.datos);
      }
    } finally {
      setCargandoIA(false);
    }
  }

  async function cargarDatosEstudio() {
    setCargandoInicial(true);
    setCargandoIA(true);
    try {
      const [
        resSalud,
        resPlantillas,
        resReferentes,
        resTareas,
        resProveedores,
        resMotores,
      ] = await Promise.all([
        obtenerSalud(),
        obtenerPlantillas(),
        obtenerReferentes(),
        obtenerTareasFlujo(),
        obtenerProveedoresCodigo(),
        obtenerMotoresIA(),
      ]);
      setSalud(resSalud);
      if (resPlantillas.ok) setPlantillas(resPlantillas.datos.plantillas);
      if (resReferentes.ok) setReferentes(resReferentes.datos);
      if (resTareas.ok) setTareas(resTareas.datos.tareas);
      if (resProveedores.ok) setProveedoresIA(resProveedores.datos.proveedores);
      if (resMotores.ok) setMotoresIA(resMotores.datos);
      setErrorPlantillas(resPlantillas.ok ? null : resPlantillas.error);
      setErrorReferentes(resReferentes.ok ? null : resReferentes.error);
      setErrorTareas(resTareas.ok ? null : resTareas.error);
    } finally {
      setCargandoInicial(false);
      setCargandoIA(false);
    }
  }

  function manejarCambiarProveedorIA(nuevo: ProveedorCodigo) {
    setProveedorIA(nuevo);
    guardarProveedorIA(nuevo);
    setMensajeIA(null);
  }

  async function manejarAlternarIA() {
    const apagar = ollamaActivo;
    const motorObjetivo =
      motoresIA.find((m) => m.id === "ollama")?.id ??
      motoresIA.find((m) => (apagar ? m.activo : m.instalado && !m.activo))?.id ??
      "ollama";

    setAccionIA(apagar ? "apagar" : "prender");
    setMensajeIA(null);
    try {
      const res = apagar
        ? await detenerMotorIA(motorObjetivo)
        : await iniciarMotorIA(motorObjetivo);
      const [resSalud] = await Promise.all([obtenerSalud(), cargarEstadoIA()]);
      setSalud(resSalud);
      if (!res.ok) {
        setMensajeIA(
          res.error ??
            (apagar
              ? "No se pudo apagar la IA local."
              : "No se pudo prender la IA local.")
        );
      } else {
        setMensajeIA(apagar ? "IA local apagada." : "IA local encendida.");
      }
    } finally {
      setAccionIA(null);
    }
  }

  useEffect(() => {
    void cargarDatosEstudio();
  }, []);

  function actualizarPieza(parcial: Partial<PiezaActiva>) {
    setPieza((previa) => ({ ...previa, ...parcial }));
  }

  function cargarPlantillaEnLienzo(plantilla: PlantillaEstudio) {
    setPieza({
      codigo: plantilla.codigo,
      arquetipo: plantilla.arquetipo,
      formato: plantilla.formato_base,
      variante: "A",
      etiqueta: plantilla.etiqueta,
      titular: plantilla.titular_ejemplo,
      subtitulo: plantilla.subtitulo_ejemplo,
      cta: plantilla.cta_ejemplo,
      contraste_claro: plantilla.contraste_claro,
    });
    navegarAVista("lienzo");
  }

  // Los manejadores devuelven el mensaje de error (o null) para que la vista lo muestre.
  async function manejarAgregarReferente(entrada: {
    nombre: string;
    origen: string;
    tipo: TipoReferente;
    etiquetas?: string[];
  }): Promise<string | null> {
    const resultado = await crearReferente(entrada);
    if (!resultado.ok) return resultado.error;
    const referente = resultado.datos;
    setReferentes((previos) => [referente, ...previos]);
    return null;
  }

  async function manejarActualizarReferente(
    referenteId: number,
    cambios: { guardado?: boolean; etiquetas?: string[] }
  ): Promise<string | null> {
    const resultado = await actualizarReferente(referenteId, cambios);
    if (!resultado.ok) return resultado.error;
    setReferentes((previos) =>
      previos.map((item) => (item.id === referenteId ? resultado.datos : item))
    );
    return null;
  }

  async function manejarAnalizarReferente(referenteId: number): Promise<string | null> {
    const resultado = await analizarReferente(referenteId);
    if (!resultado.ok) return resultado.error;

    const { referente: refActualizado, resumen, estado } = resultado.datos;
    if (refActualizado) {
      setReferentes((previos) =>
        previos.map((item) => (item.id === referenteId ? refActualizado : item))
      );
    } else if (resumen) {
      setReferentes((previos) =>
        previos.map((item) =>
          item.id === referenteId
            ? {
                ...item,
                estado,
                paleta: resumen.colores,
                tipografia: resumen.fuentes,
                patrones: resumen.patrones,
                resumen,
                resumen_ia:
                  resumen.archivos_escaneados !== undefined
                    ? `ADN extraido de ${resumen.archivos_escaneados} archivo(s).`
                    : item.resumen_ia,
              }
            : item
        )
      );
    } else {
      // El servidor no devolvio datos del analisis: se relee la lista real.
      const lista = await obtenerReferentes();
      if (!lista.ok) return lista.error;
      setReferentes(lista.datos);
    }
    return null;
  }

  async function manejarGenerarPlantillaReferente(
    referenteId: number
  ): Promise<ResultadoApi<RespuestaGenerarPlantillaReferente>> {
    const resultado = await generarPlantillaDesdeReferente(referenteId);
    if (resultado.ok) {
      const resPlantillas = await obtenerPlantillas();
      if (resPlantillas.ok) setPlantillas(resPlantillas.datos.plantillas);
      setErrorPlantillas(resPlantillas.ok ? null : resPlantillas.error);
    }
    return resultado;
  }

  async function manejarCrearTarea(entrada: {
    titulo: string;
    descripcion: string;
    estado: EstadoKanban;
    prioridad: number;
    webhook_n8n: string;
    fecha_programada?: string;
  }): Promise<string | null> {
    const resultado = await crearTareaFlujo(entrada);
    if (!resultado.ok) return resultado.error;
    const tarea = resultado.datos;
    setTareas((previas) => [tarea, ...previas]);
    return null;
  }

  async function manejarMoverTarea(
    tareaId: number,
    nuevoEstado: EstadoKanban
  ): Promise<string | null> {
    const resultado = await moverTareaFlujo(tareaId, nuevoEstado, true);
    if (!resultado.ok) return resultado.error;
    const tarea = resultado.datos;
    setTareas((previas) => previas.map((item) => (item.id === tareaId ? tarea : item)));
    return null;
  }

  async function manejarEliminarTarea(tareaId: number): Promise<string | null> {
    const resultado = await eliminarTareaFlujo(tareaId);
    if (!resultado.ok) return resultado.error;
    if (resultado.datos.eliminada) {
      setTareas((previas) => previas.filter((item) => item.id !== tareaId));
      return null;
    }
    return "El servidor no elimino la tarea.";
  }

  async function manejarPlanificarRepurposing(entrada: {
    tema: string;
    canales?: string[];
    webhook_n8n?: string;
  }): Promise<{ ok: boolean; cantidad: number; error: string | null }> {
    const resultado = await planificarRepurposing(entrada);
    if (!resultado.ok) {
      return { ok: false, cantidad: 0, error: resultado.error };
    }

    const resTareas = await obtenerTareasFlujo();
    if (resTareas.ok) setTareas(resTareas.datos.tareas);
    setErrorTareas(resTareas.ok ? null : resTareas.error);

    return { ok: true, cantidad: resultado.datos.length, error: null };
  }

  const vistaActual =
    ELEMENTOS_NAV.find((item) => item.id === vista) ?? ELEMENTOS_NAV[0];

  const suitesOrdenadas = SUITES_ESTUDIO;

  const motorOllama = motoresIA.find((m) => m.id === "ollama");
  const ollamaActivo = Boolean(motorOllama?.activo || proveedoresIA?.ollama?.disponible);
  const infoProveedorActivo = proveedoresIA?.[proveedorIA];
  const iaActiva =
    proveedorIA === "ollama"
      ? ollamaActivo
      : Boolean(infoProveedorActivo?.disponible);
  const sinDatosIA = cargandoIA && !proveedoresIA && motoresIA.length === 0;
  const textoEstadoIA = sinDatosIA
    ? "Comprobando…"
    : iaActiva
      ? proveedorIA !== "ollama" &&
        infoProveedorActivo?.modo?.toLowerCase().includes("cli")
        ? "CLI listo"
        : "Activa"
      : "Apagada";
  const mostrarBotonIA = proveedorIA === "ollama";
  const cambiandoIA = accionIA !== null;

  return (
    <div className="estudio-marco">
      <aside className="barra-lateral">
        <div>
          <div className="marca-estudio">
            <div className="marca-emblema">
              <Sparkles size={16} />
            </div>
            <div>
              <p className="marca-nombre">Map_Studio</p>
              <p className="marca-sub">4 Apps en 1 · IA Local</p>
            </div>
          </div>

          <nav className="nav-lista" aria-label="Navegacion principal">
            <button
              type="button"
              className={`nav-boton ${vista === "inicio" ? "activo" : ""}`}
              onClick={() => navegarAVista("inicio")}
            >
              <Home size={16} />
              <span>Inicio</span>
            </button>
            {suitesOrdenadas.map((suite) => {
              const items = ELEMENTOS_NAV.filter((item) => item.suite === suite.id);
              return (
                <div key={suite.id}>
                  <p className="nav-seccion-titulo">{suite.etiqueta}</p>
                  {items.map((item) => {
                    const Icono = item.icono;
                    return (
                      <button
                        key={item.id}
                        type="button"
                        className={`nav-boton ${vista === item.id ? "activo" : ""}`}
                        onClick={() => navegarAVista(item.id)}
                      >
                        <Icono size={16} />
                        <span>{item.etiqueta}</span>
                      </button>
                    );
                  })}
                </div>
              );
            })}
          </nav>
        </div>

        <div className="estado-sistema">
          <div className="estado-fila">
            <span>Servidor</span>
            <span
              className={`pildora-estado ${
                salud.estado === "cargando" ? "" : salud.modo_offline ? "offline" : "en-linea"
              }`}
            >
              {salud.estado === "cargando" ? "Conectando…" : salud.modo_offline ? "Sin conexión" : "Conectado"}
            </span>
          </div>
          <div className="estado-fila">
            <span>Tarjeta gráfica</span>
            <span style={{ fontSize: "12px" }}>
              {salud.motor_gpu_activo ? `Ocupada (${salud.motor_gpu_activo})` : "Libre"}
            </span>
          </div>

          <div className="estado-divisor" />

          <div className="estado-ia-bloque">
            <label className="estado-fila" htmlFor="selector-ia-lateral">
              <span>IA activa</span>
            </label>
            <select
              id="selector-ia-lateral"
              className="estado-ia-select"
              value={proveedorIA}
              disabled={cambiandoIA}
              onChange={(e) => manejarCambiarProveedorIA(e.target.value as ProveedorCodigo)}
            >
              <option value="ollama">Ollama (Local)</option>
              <option value="gemini">Gemini (agy)</option>
              <option value="claude">Claude (CLI)</option>
            </select>

            <div className="estado-ia-acciones">
              <span
                className={`pildora-estado ${
                  sinDatosIA ? "" : iaActiva ? "disponible" : "offline"
                }`}
              >
                {textoEstadoIA}
              </span>

              {mostrarBotonIA && (
                <button
                  type="button"
                  className={`boton-prender-ia ${ollamaActivo ? "activo" : ""}`}
                  disabled={cambiandoIA}
                  onClick={() => void manejarAlternarIA()}
                >
                  {cambiandoIA ? (
                    <>
                      <Loader2 size={12} className="icono-girando" />
                      <span>{accionIA === "apagar" ? "Apagando…" : "Prendiendo…"}</span>
                    </>
                  ) : (
                    <>
                      <Power size={12} />
                      <span>{ollamaActivo ? "Apagar IA" : "Prender IA"}</span>
                    </>
                  )}
                </button>
              )}
            </div>

            {mensajeIA && <p className="estado-ia-nota">{mensajeIA}</p>}
          </div>

          <div className="estado-divisor" />

          <div className="selector-tema-fila">
            <span>Tema</span>
            <div className="selector-tema-bolitas" role="group" aria-label="Selector de tema de color">
              {TEMAS_ESTUDIO.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  title={item.etiqueta}
                  aria-label={`Tema ${item.etiqueta}`}
                  aria-pressed={tema === item.id}
                  className={`boton-tema ${tema === item.id ? "activo" : ""}`}
                  style={{ background: item.muestra }}
                  onClick={() => setTema(item.id)}
                />
              ))}
            </div>
          </div>
        </div>
      </aside>

      <main className="zona-contenido">
        <header className="cabecera-vista">
          <div>
            <h1 className="titulo-display">{vistaActual.etiqueta}</h1>
            <p className="subtitulo-vista">{vistaActual.subtitulo}</p>
          </div>

          <button
            type="button"
            className="boton-secundario"
            disabled={cargandoInicial}
            onClick={() => void cargarDatosEstudio()}
          >
            <RefreshCw size={14} />
            <span>Actualizar</span>
          </button>
        </header>

        <section className="cuerpo-vista">
          <div hidden={vista !== "inicio"}>
            <Inicio onIr={navegarAVista} />
          </div>

          <div hidden={vista !== "lienzo"}>
            <Lienzo pieza={pieza} onActualizarPieza={actualizarPieza} />
          </div>

          <div hidden={vista !== "plantillas"}>
            <Plantillas
              plantillas={plantillas}
              cargando={cargandoInicial}
              error={errorPlantillas}
              onCargarEnLienzo={cargarPlantillaEnLienzo}
            />
          </div>

          <div hidden={vista !== "referentes"}>
            <Referentes
              referentes={referentes}
              cargando={cargandoInicial}
              error={errorReferentes}
              onAgregarReferente={manejarAgregarReferente}
              onAnalizarReferente={manejarAnalizarReferente}
              onActualizarReferente={manejarActualizarReferente}
              onGenerarPlantilla={manejarGenerarPlantillaReferente}
            />
          </div>

          <div hidden={vista !== "templates_extraidos"}>
            <TemplatesExtraidas />
          </div>

          <div hidden={vista !== "tokens_ui"}>
            <TokensUi />
          </div>

          <div hidden={vista !== "componentes_ui"}>
            <ComponentesUi />
          </div>

          <div hidden={vista !== "landings"}>
            <LandingsUi />
          </div>

          <div hidden={vista !== "flujos"}>
            <Flujos
              tareas={tareas}
              cargando={cargandoInicial}
              error={errorTareas}
              onCrearTarea={manejarCrearTarea}
              onMoverTarea={manejarMoverTarea}
              onEliminarTarea={manejarEliminarTarea}
              onPlanificarRepurposing={manejarPlanificarRepurposing}
            />
          </div>

          <div hidden={vista !== "medialab"}>
            <MediaLab salud={salud} />
          </div>

          <div hidden={vista !== "codigo"}>
            <Codigo onEnviarAlChat={enviarAlChat} />
          </div>

          <div hidden={vista !== "referentes_arquitectura"}>
            <ReferentesArquitectura />
          </div>

          <div hidden={vista !== "publicacion"}>
            <Publicacion />
          </div>

          <div hidden={vista !== "tendencias_redes"}>
            <TendenciasRedes />
          </div>

          <div hidden={vista !== "estudio_visual"}>
            <EstudioVisualIA />
          </div>

          <div hidden={vista !== "auditoria"}>
            <Auditoria />
          </div>

          <div hidden={vista !== "entorno"}>
            <EntornoBackend />
          </div>

          <div hidden={vista !== "asistente"}>
            <Asistente
              borradorInicial={borradorChat}
              onBorradorConsumido={() => setBorradorChat(null)}
            />
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;
