import { useEffect, useState } from "react";
import {
  Clapperboard,
  Compass,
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
  type ResultadoGenerarPlantillaReferente,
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
    id: "lienzo",
    etiqueta: "Lienzo",
    subtitulo: "Edicion en vivo con tokens M13, Zero, 101 y Questrade",
    icono: PenTool,
  },
  {
    id: "plantillas",
    etiqueta: "Plantillas",
    subtitulo: "Galeria bento de arquetipos listos para cargar en el lienzo",
    icono: LayoutTemplate,
  },
  {
    id: "referentes",
    etiqueta: "Referentes IA",
    subtitulo: "Ingesta de sitios web y analisis de patrones con Ollama",
    icono: Compass,
  },
  {
    id: "flujos",
    etiqueta: "Flujos",
    subtitulo: "Tablero Kanban de produccion y webhooks n8n",
    icono: Kanban,
  },
  {
    id: "medialab",
    etiqueta: "Media Lab",
    subtitulo: "Recorte 9:16, Faster-Whisper y control VRAM RTX 3050",
    icono: Clapperboard,
  },
];

const PIEZA_INICIAL: PiezaActiva = {
  codigo: "m13-fusion",
  arquetipo: "m13-fusion",
  formato: "4:5",
  variante: "A",
  etiqueta: "MAP STUDIO / 2026",
  titular: "Diseno modular con precision editorial y ritmo IA",
  subtitulo:
    "Sistema visual unificado para piezas sociales, landings y guiones automatizados.",
  cta: "Abrir flujo",
  contraste_claro: false,
};

export function App() {
  const [vista, setVista] = useState<VistaEstudio>("lienzo");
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
      setPlantillas(resPlantillas.plantillas);
      setReferentes(resReferentes.referentes);
      setTareas(resTareas.tareas);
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

  async function manejarAgregarReferente(entrada: {
    nombre: string;
    origen: string;
    tipo: TipoReferente;
  }) {
    const { referente } = await crearReferente(entrada);
    setReferentes((previos) => [referente, ...previos]);
  }

  async function manejarAnalizarReferente(referenteId: number) {
    const resultado = await analizarReferente(referenteId);
    if (resultado.ok && resultado.referente) {
      const refActualizado = resultado.referente;
      setReferentes((previos) =>
        previos.map((item) => (item.id === referenteId ? refActualizado : item))
      );
      return;
    }

    if (resultado.ok && resultado.resumen) {
      const resumen = resultado.resumen;
      setReferentes((previos) =>
        previos.map((item) =>
          item.id === referenteId
            ? {
                ...item,
                estado: resultado.estado,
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
      return;
    }

    setReferentes((previos) =>
      previos.map((item) =>
        item.id === referenteId
          ? {
              ...item,
              estado: "analizado",
              patrones: [
                "Contraste M13 + Questrade 1px",
                "Display apretado Zero",
                "Grilla bento 2+3",
              ],
              resumen_ia:
                "Analisis local completado (fallback): jerarquia clara con acento #206FE3 y #F9AFED.",
            }
          : item
      )
    );
  }

  async function manejarGenerarPlantillaReferente(
    referenteId: number
  ): Promise<ResultadoGenerarPlantillaReferente> {
    const resultado = await generarPlantillaDesdeReferente(referenteId);
    if (resultado.ok) {
      const resPlantillas = await obtenerPlantillas();
      setPlantillas(resPlantillas.plantillas);
    }
    return resultado;
  }

  async function manejarCrearTarea(entrada: {
    titulo: string;
    descripcion: string;
    estado: EstadoKanban;
    prioridad: number;
    webhook_n8n: string;
  }) {
    const { tarea } = await crearTareaFlujo(entrada);
    setTareas((previas) => [tarea, ...previas]);
  }

  async function manejarMoverTarea(tareaId: number, nuevoEstado: EstadoKanban) {
    const { tarea } = await moverTareaFlujo(tareaId, nuevoEstado, true);
    setTareas((previas) =>
      previas.map((item) => {
        if (item.id !== tareaId) {
          return item;
        }
        return tarea ?? { ...item, estado: nuevoEstado };
      })
    );
  }

  async function manejarEliminarTarea(tareaId: number) {
    const resultado = await eliminarTareaFlujo(tareaId);
    if (resultado.eliminada) {
      setTareas((previas) => previas.filter((item) => item.id !== tareaId));
    }
  }

  async function manejarPlanificarRepurposing(entrada: {
    tema: string;
    canales?: string[];
    webhook_n8n?: string;
  }): Promise<{
    ok: boolean;
    cantidad: number;
    error: string | null;
    modo_offline: boolean;
  }> {
    const resultado = await planificarRepurposing(entrada);
    if (!resultado.ok) {
      return {
        ok: false,
        cantidad: 0,
        error: resultado.error,
        modo_offline: resultado.modo_offline,
      };
    }

    if (!resultado.modo_offline) {
      const resTareas = await obtenerTareasFlujo();
      setTareas(resTareas.tareas);
    } else {
      setTareas((previas) => [...resultado.tareas_creadas, ...previas]);
    }

    return {
      ok: true,
      cantidad: resultado.tareas_creadas.length,
      error: null,
      modo_offline: resultado.modo_offline,
    };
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
            <span>API Backend</span>
            <span
              className={`pildora-estado ${
                salud.modo_offline ? "offline" : "en-linea"
              }`}
            >
              {salud.modo_offline ? "Offline" : "En linea"}
            </span>
          </div>
          <div className="estado-fila">
            <span>GPU</span>
            <span style={{ fontFamily: "var(--fuente-mono)", fontSize: "11px" }}>
              {salud.motor_gpu_activo ?? "Libre"}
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
            onClick={() => void cargarDatosEstudio()}
          >
            <RefreshCw size={14} />
            <span>Sincronizar</span>
          </button>
        </header>

        <section className="cuerpo-vista">
          {vista === "lienzo" && (
            <Lienzo pieza={pieza} onActualizarPieza={actualizarPieza} />
          )}

          {vista === "plantillas" && (
            <Plantillas
              plantillas={plantillas}
              cargando={cargandoInicial}
              onCargarEnLienzo={cargarPlantillaEnLienzo}
            />
          )}

          {vista === "referentes" && (
            <Referentes
              referentes={referentes}
              cargando={cargandoInicial}
              onAgregarReferente={manejarAgregarReferente}
              onAnalizarReferente={manejarAnalizarReferente}
              onGenerarPlantilla={manejarGenerarPlantillaReferente}
            />
          )}

          {vista === "flujos" && (
            <Flujos
              tareas={tareas}
              salud={salud}
              cargando={cargandoInicial}
              onCrearTarea={manejarCrearTarea}
              onMoverTarea={manejarMoverTarea}
              onEliminarTarea={manejarEliminarTarea}
              onPlanificarRepurposing={manejarPlanificarRepurposing}
            />
          )}

          {vista === "medialab" && <MediaLab salud={salud} />}
        </section>
      </main>
    </div>
  );
}

export default App;
