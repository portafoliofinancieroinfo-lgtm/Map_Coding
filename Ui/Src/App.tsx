import { lazy, useEffect, useState } from "react";
import {
  BookOpen,
  Code2,
  Compass,
  ExternalLink,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import {
  actualizarReferente,
  analizarReferente,
  crearReferente,
  eliminarReferente,
  obtenerReferentes,
  obtenerSalud,
} from "./Base/api";
import {
  aplicarTemaEstudio,
  leerTemaEstudio,
  type TemaEstudio,
} from "./Base/preferencias";
import type {
  ReferenteWeb,
  SaludServidor,
  TipoReferente,
  VistaEstudio,
} from "./Base/tipos";
import { MUESTRAS_TEMA } from "./Base/paletas";
import { VistaDiferida } from "./Base/VistaDiferida";

// Cada espacio se descarga la primera vez que se abre (ver Base/VistaDiferida.tsx).
const EntornoBackend = lazy(() => import("./Modulos/Codigo/EntornoBackend").then((m) => ({ default: m.EntornoBackend })));
const ExploradorCodigoPanel = lazy(() => import("./Modulos/Codigo/ExploradorCodigoPanel").then((m) => ({ default: m.ExploradorCodigoPanel })));
const GrafoDocumentalPanel = lazy(() => import("./Modulos/Codigo/GrafoDocumentalPanel").then((m) => ({ default: m.GrafoDocumentalPanel })));
const GrafoImpactoPanel = lazy(() => import("./Modulos/Codigo/GrafoImpactoPanel").then((m) => ({ default: m.GrafoImpactoPanel })));
const ReferentesArquitectura = lazy(() => import("./Modulos/Codigo/ReferentesArquitectura").then((m) => ({ default: m.ReferentesArquitectura })));
const Documentacion = lazy(() => import("./Modulos/Documentacion/Documentacion").then((m) => ({ default: m.Documentacion })));
const TokensUi = lazy(() => import("./Modulos/Frontend/TokensUi").then((m) => ({ default: m.TokensUi })));
const MapaVisual = lazy(() => import("./Modulos/Mapa/MapaVisual").then((m) => ({ default: m.MapaVisual })));
const Mundo = lazy(() => import("./Modulos/Mundo/Mundo").then((m) => ({ default: m.Mundo })));
const Referentes = lazy(() => import("./Modulos/Referentes/Referentes").then((m) => ({ default: m.Referentes })));

const ELEMENTOS_NAV: Array<{
  id: VistaEstudio;
  etiqueta: string;
  subtitulo: string;
  icono: typeof Compass;
}> = [
  {
    id: "front",
    etiqueta: "Visor Front",
    subtitulo: "App en vivo, marcado #n, propuestas visuales, referentes y paleta WCAG.",
    icono: Compass,
  },
  {
    id: "back",
    etiqueta: "Grafo Back",
    subtitulo: "Grafo visual interactivo Front → API → Back → SQL, arquetipos y entorno local.",
    icono: Code2,
  },
  {
    id: "documentacion",
    etiqueta: "Docs y Archivos",
    subtitulo: "Documentación viva, árbol de archivos, diagnóstico de carpetas y decisiones.",
    icono: BookOpen,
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
  const [vista, setVista] = useState<VistaEstudio>("front");
  const [tabFront, setTabFront] = useState<"visor" | "referentes" | "paleta">("visor");
  const [tabBack, setTabBack] = useState<"grafo" | "arquitecturas" | "entorno">("grafo");
  const [tabDoc, setTabDoc] = useState<"docs" | "grafo_docs" | "archivos" | "memoria">("docs");

  const [salud, setSalud] = useState<SaludServidor>({
    estado: "cargando",
    servicio: "Map_Coding",
    modo_offline: true,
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
              <p className="marca-sub">Familia Maps · Visor Front, Back y Docs</p>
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
          <VistaDiferida activa={vista === "front"}>
            <div className="grupo-chips e-2b583d" role="tablist" aria-label="Secciones de Visor Front">
              <button
                type="button"
                role="tab"
                aria-selected={tabFront === "visor"}
                className={`chip-formato ${tabFront === "visor" ? "activo" : ""}`}
                onClick={() => setTabFront("visor")}
              >
                App en vivo y Propuestas
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={tabFront === "referentes"}
                className={`chip-formato ${tabFront === "referentes" ? "activo" : ""}`}
                onClick={() => setTabFront("referentes")}
              >
                Referentes visuales ({referentes.length})
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={tabFront === "paleta"}
                className={`chip-formato ${tabFront === "paleta" ? "activo" : ""}`}
                onClick={() => setTabFront("paleta")}
              >
                Paleta y contraste
              </button>
            </div>

            <div hidden={tabFront !== "visor"}>
              <MapaVisual />
            </div>
            <div hidden={tabFront !== "referentes"}>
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
            </div>
            <div hidden={tabFront !== "paleta"}>
              <TokensUi />
            </div>
          </VistaDiferida>

          <VistaDiferida activa={vista === "back"}>
            <div className="grupo-chips e-2b583d" role="tablist" aria-label="Secciones de Grafo Back">
              <button
                type="button"
                role="tab"
                aria-selected={tabBack === "grafo"}
                className={`chip-formato ${tabBack === "grafo" ? "activo" : ""}`}
                onClick={() => setTabBack("grafo")}
              >
                Grafo de impacto
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={tabBack === "arquitecturas"}
                className={`chip-formato ${tabBack === "arquitecturas" ? "activo" : ""}`}
                onClick={() => setTabBack("arquitecturas")}
              >
                Arquitecturas de referencia
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={tabBack === "entorno"}
                className={`chip-formato ${tabBack === "entorno" ? "activo" : ""}`}
                onClick={() => setTabBack("entorno")}
              >
                Entorno y Base de Datos
              </button>
            </div>
            <div hidden={tabBack !== "grafo"}>
              <GrafoImpactoPanel />
            </div>
            <div hidden={tabBack !== "arquitecturas"}>
              <ReferentesArquitectura />
            </div>
            <div hidden={tabBack !== "entorno"}>
              <EntornoBackend />
            </div>
          </VistaDiferida>

          <VistaDiferida activa={vista === "documentacion"}>
            <div className="grupo-chips e-2b583d" role="tablist" aria-label="Secciones de Docs y Archivos">
              <button
                type="button"
                role="tab"
                aria-selected={tabDoc === "docs"}
                className={`chip-formato ${tabDoc === "docs" ? "activo" : ""}`}
                onClick={() => setTabDoc("docs")}
              >
                Documentación viva
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={tabDoc === "grafo_docs"}
                className={`chip-formato ${tabDoc === "grafo_docs" ? "activo" : ""}`}
                onClick={() => setTabDoc("grafo_docs")}
              >
                Grafo Docs y Archivos
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={tabDoc === "archivos"}
                className={`chip-formato ${tabDoc === "archivos" ? "activo" : ""}`}
                onClick={() => setTabDoc("archivos")}
              >
                Árbol y Carpetas
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={tabDoc === "memoria"}
                className={`chip-formato ${tabDoc === "memoria" ? "activo" : ""}`}
                onClick={() => setTabDoc("memoria")}
              >
                Decisiones y Propuestas
              </button>
            </div>
            <div hidden={tabDoc !== "docs"}>
              <Documentacion />
            </div>
            <div hidden={tabDoc !== "grafo_docs"}>
              <GrafoDocumentalPanel />
            </div>
            <div hidden={tabDoc !== "archivos"}>
              <ExploradorCodigoPanel />
            </div>
            <div hidden={tabDoc !== "memoria"}>
              <Mundo rutaApp={rutaApp} />
            </div>
          </VistaDiferida>
        </section>
      </main>
    </div>
  );
}

export default App;
