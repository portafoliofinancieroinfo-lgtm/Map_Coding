import { useEffect, useState } from "react";
import {
  Clapperboard,
  Compass,
  Home,
  Kanban,
  LayoutTemplate,
  PenTool,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import {
  analizarReferente,
  crearReferente,
  crearTareaFlujo,
  eliminarTareaFlujo,
  generarPlantillaDesdeReferente,
  moverTareaFlujo,
  obtenerPlantillas,
  obtenerReferentes,
  obtenerSalud,
  obtenerTareasFlujo,
  planificarRepurposing,
  type RespuestaGenerarPlantillaReferente,
  type ResultadoApi,
} from "./Base/api";
import type {
  EstadoKanban,
  PiezaActiva,
  PlantillaEstudio,
  ReferenteWeb,
  SaludServidor,
  TareaFlujo,
  TipoReferente,
  VistaEstudio,
} from "./Base/tipos";
import { Flujos } from "./Modulos/Flujos/Flujos";
import { Inicio } from "./Modulos/Inicio/Inicio";
import { Lienzo } from "./Modulos/Lienzo/Lienzo";
import { MediaLab } from "./Modulos/MediaLab/MediaLab";
import { Plantillas } from "./Modulos/Plantillas/Plantillas";
import { Referentes } from "./Modulos/Referentes/Referentes";

const ELEMENTOS_NAV: Array<{
  id: VistaEstudio;
  etiqueta: string;
  subtitulo: string;
  icono: typeof PenTool;
}> = [
  {
    id: "inicio",
    etiqueta: "Inicio",
    subtitulo: "¿Qué quieres hacer hoy?",
    icono: Home,
  },
  {
    id: "lienzo",
    etiqueta: "Crear publicación",
    subtitulo: "Diseña una imagen para tus redes en cuatro pasos.",
    icono: PenTool,
  },
  {
    id: "referentes",
    etiqueta: "Aprender de una web",
    subtitulo: "Pega el enlace de una web que te guste y saca sus colores y tipografías.",
    icono: Compass,
  },
  {
    id: "medialab",
    etiqueta: "Clips verticales",
    subtitulo: "Convierte un vídeo en un clip para TikTok, Reels o Shorts.",
    icono: Clapperboard,
  },
  {
    id: "flujos",
    etiqueta: "Planificar",
    subtitulo: "Tu tablero de trabajo: por hacer, en proceso y publicado.",
    icono: Kanban,
  },
  {
    id: "plantillas",
    etiqueta: "Mis diseños",
    subtitulo: "Modelos listos para usar como punto de partida.",
    icono: LayoutTemplate,
  },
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
  const [vista, setVista] = useState<VistaEstudio>("inicio");
  const [pieza, setPieza] = useState<PiezaActiva>(PIEZA_INICIAL);

  const [salud, setSalud] = useState<SaludServidor>({
    estado: "cargando",
    servicio: "Map_Studio",
    motor_gpu_activo: null,
    modo_offline: true,
  });
  const [plantillas, setPlantillas] = useState<PlantillaEstudio[]>([]);
  const [referentes, setReferentes] = useState<ReferenteWeb[]>([]);
  const [tareas, setTareas] = useState<TareaFlujo[]>([]);
  const [cargandoInicial, setCargandoInicial] = useState(true);
  const [errorPlantillas, setErrorPlantillas] = useState<string | null>(null);
  const [errorReferentes, setErrorReferentes] = useState<string | null>(null);
  const [errorTareas, setErrorTareas] = useState<string | null>(null);

  async function cargarDatosEstudio() {
    setCargandoInicial(true);
    try {
      const [resSalud, resPlantillas, resReferentes, resTareas] = await Promise.all([
        obtenerSalud(),
        obtenerPlantillas(),
        obtenerReferentes(),
        obtenerTareasFlujo(),
      ]);
      setSalud(resSalud);
      if (resPlantillas.ok) setPlantillas(resPlantillas.datos.plantillas);
      if (resReferentes.ok) setReferentes(resReferentes.datos);
      if (resTareas.ok) setTareas(resTareas.datos.tareas);
      setErrorPlantillas(resPlantillas.ok ? null : resPlantillas.error);
      setErrorReferentes(resReferentes.ok ? null : resReferentes.error);
      setErrorTareas(resTareas.ok ? null : resTareas.error);
    } finally {
      setCargandoInicial(false);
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
    setVista("lienzo");
  }

  // Los manejadores devuelven el mensaje de error (o null) para que la vista lo muestre.
  async function manejarAgregarReferente(entrada: {
    nombre: string;
    origen: string;
    tipo: TipoReferente;
  }): Promise<string | null> {
    const resultado = await crearReferente(entrada);
    if (!resultado.ok) return resultado.error;
    const referente = resultado.datos;
    setReferentes((previos) => [referente, ...previos]);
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
              <p className="marca-sub">Diseno + IA Local</p>
            </div>
          </div>

          <nav className="nav-lista" aria-label="Navegacion principal">
            {ELEMENTOS_NAV.map((item) => {
              const Icono = item.icono;
              return (
                <button
                  key={item.id}
                  type="button"
                  className={`nav-boton ${vista === item.id ? "activo" : ""}`}
                  onClick={() => setVista(item.id)}
                >
                  <Icono size={16} />
                  <span>{item.etiqueta}</span>
                </button>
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
            <Inicio onIr={setVista} />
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
              onGenerarPlantilla={manejarGenerarPlantillaReferente}
            />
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
        </section>
      </main>
    </div>
  );
}

export default App;
