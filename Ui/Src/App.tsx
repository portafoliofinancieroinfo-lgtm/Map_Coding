import { lazy, useEffect, useState } from "react";
import {
  Activity,
  BookOpen,
  Code2,
  Compass,
  ExternalLink,
  Globe,
  Map,
  Palette,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import {
  actualizarReferente,
  analizarReferente,
  crearReferente,
  eliminarReferente,
  obtenerEstadoIa,
  obtenerReferentes,
  obtenerSalud,
} from "./Base/api";
import { IndicadorIa } from "./Base/IndicadorIa";
import {
  aplicarTemaEstudio,
  leerTemaEstudio,
  type TemaEstudio,
} from "./Base/preferencias";
import type {
  EstadoIa,
  ReferenteWeb,
  SaludServidor,
  TipoReferente,
  VistaEstudio,
} from "./Base/tipos";
import { MUESTRAS_TEMA } from "./Base/paletas";
import { VistaDiferida } from "./Base/VistaDiferida";

// Cada espacio se descarga la primera vez que se abre (ver Base/VistaDiferida.tsx).
const Analisis = lazy(() => import("./Modulos/Analisis/Analisis").then((m) => ({ default: m.Analisis })));
const EntornoBackend = lazy(() => import("./Modulos/Codigo/EntornoBackend").then((m) => ({ default: m.EntornoBackend })));
const ReferentesArquitectura = lazy(() => import("./Modulos/Codigo/ReferentesArquitectura").then((m) => ({ default: m.ReferentesArquitectura })));
const Documentacion = lazy(() => import("./Modulos/Documentacion/Documentacion").then((m) => ({ default: m.Documentacion })));
const MapaVisual = lazy(() => import("./Modulos/Mapa/MapaVisual").then((m) => ({ default: m.MapaVisual })));
const Mundo = lazy(() => import("./Modulos/Mundo/Mundo").then((m) => ({ default: m.Mundo })));
const Referentes = lazy(() => import("./Modulos/Referentes/Referentes").then((m) => ({ default: m.Referentes })));

const ELEMENTOS_NAV: Array<{
  id: VistaEstudio;
  etiqueta: string;
  subtitulo: string;
  icono: typeof Palette;
}> = [
  {
    id: "mapa",
    etiqueta: "Mapa Visual",
    subtitulo: "Lienzo vivo, catálogo de objetos visuales y relaciones front-back-SQL.",
    icono: Map,
  },
  {
    id: "documentacion",
    etiqueta: "Documentación",
    subtitulo: "Referencias documentales, plantillas estructurales y manual vivo.",
    icono: BookOpen,
  },
  {
    id: "front",
    etiqueta: "Front",
    subtitulo: "Referentes visuales, Templates multi-framework, Tokens WCAG, Componentes y Landings.",
    icono: Compass,
  },
  {
    id: "back",
    etiqueta: "Back",
    subtitulo: "Arquitecturas de referencia, seguridad estructural, entorno y base de datos.",
    icono: Code2,
  },
  {
    id: "analisis",
    etiqueta: "Análisis",
    subtitulo: "Diagnóstico unificado: Scorecard 0–100, Examen PISA, seguridad y propuestas de Frontend.",
    icono: Activity,
  },
  {
    id: "mundo",
    etiqueta: "Mundo",
    subtitulo: "Memoria persistente del proyecto: referentes, documentos, hallazgos, decisiones y propuestas.",
    icono: Globe,
  },
];

const TEMAS_ESTUDIO: Array<{
  id: TemaEstudio;
  etiqueta: string;
  muestra: string;
}> = [
  { id: "grafito", etiqueta: "Grafito", muestra: MUESTRAS_TEMA.grafito },
  { id: "negro", etiqueta: "Negro", muestra: MUESTRAS_TEMA.negro },
  { id: "esmeralda", etiqueta: "Esmeralda", muestra: MUESTRAS_TEMA.esmeralda },
  { id: "purpura", etiqueta: "Púrpura", muestra: MUESTRAS_TEMA.purpura },
];

export function App() {
  const [vista, setVista] = useState<VistaEstudio>("mapa");
  const [tabBack, setTabBack] = useState<"arquitecturas" | "entorno">("arquitecturas");

  const [salud, setSalud] = useState<SaludServidor>({
    estado: "cargando",
    servicio: "Map_Coding",
    modo_offline: true,
  });
  const [estadoIa, setEstadoIa] = useState<EstadoIa>({
    conectada: false,
    clientes: [],
  });
  const [tema, setTema] = useState<TemaEstudio>(() => leerTemaEstudio());
  const [rutaApp] = useState("");
  const [referentes, setReferentes] = useState<ReferenteWeb[]>([]);
  const [cargandoInicial, setCargandoInicial] = useState(true);
  const [errorReferentes, setErrorReferentes] = useState<string | null>(null);

  useEffect(() => {
    aplicarTemaEstudio(tema);
  }, [tema]);

  async function cargarDatosEstudio() {
    setCargandoInicial(true);
    try {
      const [resSalud, resReferentes] = await Promise.all([
        obtenerSalud(),
        obtenerReferentes(),
      ]);
      setSalud(resSalud);
      if (resReferentes.ok) setReferentes(resReferentes.datos);
      setErrorReferentes(resReferentes.ok ? null : resReferentes.error);
    } finally {
      setCargandoInicial(false);
    }
  }

  useEffect(() => {
    void cargarDatosEstudio();
  }, []);

  useEffect(() => {
    let activo = true;
    const consultarEstadoIa = async () => {
      const estado = await obtenerEstadoIa();
      if (activo) {
        setEstadoIa(estado);
      }
    };
    void consultarEstadoIa();
    const intervalo = window.setInterval(() => {
      void consultarEstadoIa();
    }, 10000);
    return () => {
      activo = false;
      window.clearInterval(intervalo);
    };
  }, []);

  async function manejarAgregarReferente(entrada: {
    nombre: string;
    origen: string;
    tipo: TipoReferente;
    etiquetas?: string[];
    contexto_app?: string;
    auto_extraer?: boolean;
  }): Promise<{ error: string | null; aviso?: string | null }> {
    const resultado = await crearReferente({
      ...entrada,
      auto_extraer: entrada.auto_extraer ?? true,
    });
    if (!resultado.ok) return { error: resultado.error };
    const { referente, aviso_extraccion } = resultado.datos;
    setReferentes((previos) => [referente, ...previos]);
    return { error: null, aviso: aviso_extraccion ?? null };
  }

  async function manejarActualizarReferente(
    referenteId: number,
    cambios: { guardado?: boolean; etiquetas?: string[]; contexto_app?: string }
  ): Promise<string | null> {
    const resultado = await actualizarReferente(referenteId, cambios);
    if (!resultado.ok) return resultado.error;
    setReferentes((previos) =>
      previos.map((item) => (item.id === referenteId ? resultado.datos : item))
    );
    return null;
  }

  async function manejarEliminarReferente(referenteId: number): Promise<string | null> {
    const resultado = await eliminarReferente(referenteId);
    if (!resultado.ok) return resultado.error;
    setReferentes((previos) => previos.filter((item) => item.id !== referenteId));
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
      const lista = await obtenerReferentes();
      if (!lista.ok) return lista.error;
      setReferentes(lista.datos);
    }
    return null;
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
              <p className="marca-nombre">Map_Coding</p>
              <p className="marca-sub">Familia Maps · Documentación, Front, Back y Análisis</p>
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

          <div className="estado-divisor familia-maps-divisor" />

          <div className="familia-maps-grupo">
            <span className="familia-maps-titulo">
              Familia Maps
            </span>
            <a
              href="http://127.0.0.1:8766"
              target="_blank"
              rel="noopener noreferrer"
              className="nav-boton nav-enlace-externo"
            >
              <ExternalLink size={14} />
              <span>Map_Marketing</span>
            </a>
          </div>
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

          <IndicadorIa estado={estadoIa} />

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
          <VistaDiferida activa={vista === "mapa"}>
            <MapaVisual />
          </VistaDiferida>

          <VistaDiferida activa={vista === "documentacion"}>
            <Documentacion />
          </VistaDiferida>

          <VistaDiferida activa={vista === "front"}>
            <Referentes
              referentes={referentes}
              cargando={cargandoInicial}
              error={errorReferentes}
              onAgregarReferente={manejarAgregarReferente}
              onAnalizarReferente={manejarAnalizarReferente}
              onActualizarReferente={manejarActualizarReferente}
              onEliminarReferente={manejarEliminarReferente}
              onRecargarReferentes={(nuevos) => {
                if (nuevos) {
                  setReferentes(nuevos);
                  setErrorReferentes(null);
                  return;
                }
                void cargarDatosEstudio();
              }}
            />
          </VistaDiferida>

          <VistaDiferida activa={vista === "back"}>
            <div className="grupo-chips" style={{ marginBottom: 14 }}>
              <button
                type="button"
                className={`chip-formato ${tabBack === "arquitecturas" ? "activo" : ""}`}
                onClick={() => setTabBack("arquitecturas")}
              >
                Arquitecturas de referencia
              </button>
              <button
                type="button"
                className={`chip-formato ${tabBack === "entorno" ? "activo" : ""}`}
                onClick={() => setTabBack("entorno")}
              >
                Entorno y Base de Datos
              </button>
            </div>
            <div hidden={tabBack !== "arquitecturas"}>
              <ReferentesArquitectura />
            </div>
            <div hidden={tabBack !== "entorno"}>
              <EntornoBackend />
            </div>
          </VistaDiferida>

          <VistaDiferida activa={vista === "analisis"}>
            <Analisis estadoIa={estadoIa} />
          </VistaDiferida>

          <VistaDiferida activa={vista === "mundo"}>
            <Mundo rutaApp={rutaApp} estadoIa={estadoIa} />
          </VistaDiferida>
        </section>
      </main>
    </div>
  );
}

export default App;
