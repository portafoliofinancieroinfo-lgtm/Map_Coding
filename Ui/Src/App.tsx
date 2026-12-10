import { useEffect, useState } from "react";
import {
  BookOpen,
  Code2,
  Compass,
  ExternalLink,
  Palette,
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
import { Codigo } from "./Modulos/Codigo/Codigo";
import { EntornoBackend } from "./Modulos/Codigo/EntornoBackend";
import { ReferentesArquitectura } from "./Modulos/Codigo/ReferentesArquitectura";
import { Documentacion } from "./Modulos/Documentacion/Documentacion";
import { ComponentesUi } from "./Modulos/Frontend/ComponentesUi";
import { LandingsUi } from "./Modulos/Frontend/LandingsUi";
import { TemplatesExtraidas } from "./Modulos/Frontend/TemplatesExtraidas";
import { TokensUi } from "./Modulos/Frontend/TokensUi";
import { Referentes } from "./Modulos/Referentes/Referentes";

const ELEMENTOS_NAV: Array<{
  id: VistaEstudio;
  etiqueta: string;
  subtitulo: string;
  icono: typeof Palette;
}> = [
  {
    id: "documentacion",
    etiqueta: "Documentación",
    subtitulo: "Manual vivo del programa, contratos y Auto-Auditoría.",
    icono: BookOpen,
  },
  {
    id: "front",
    etiqueta: "Front",
    subtitulo: "Referentes web, Templates multi-framework, Tokens WCAG, Componentes y Landings.",
    icono: Compass,
  },
  {
    id: "back",
    etiqueta: "Back",
    subtitulo: "Proyectos y código, Arquitecturas, Entorno y Base de Datos.",
    icono: Code2,
  },
];

type TabFront = "referentes" | "templates" | "tokens" | "componentes" | "landings";
type TabBack = "proyectos" | "arquitecturas" | "entorno";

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

export function App() {
  const [vista, setVista] = useState<VistaEstudio>("documentacion");
  const [tabFront, setTabFront] = useState<TabFront>("referentes");
  const [tabBack, setTabBack] = useState<TabBack>("proyectos");

  const [salud, setSalud] = useState<SaludServidor>({
    estado: "cargando",
    servicio: "Map_Coding",
    motor_gpu_activo: null,
    modo_offline: true,
  });
  const [tema, setTema] = useState<TemaEstudio>(() => leerTemaEstudio());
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
  }): Promise<string | null> {
    const resultado = await crearReferente(entrada);
    if (!resultado.ok) return resultado.error;
    const referente = resultado.datos;
    setReferentes((previos) => [referente, ...previos]);
    return null;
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
              <p className="marca-sub">Familia Maps · Documentación, Front y Back</p>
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

          <div className="estado-divisor" style={{ margin: "14px 0" }} />

          <div
            style={{
              display: "flex",
              flexDirection: "column",
              gap: "6px",
              padding: "0 4px",
            }}
          >
            <span
              style={{
                fontSize: "11px",
                textTransform: "uppercase",
                letterSpacing: "0.06em",
                opacity: 0.65,
              }}
            >
              Familia Maps
            </span>
            <a
              href="http://127.0.0.1:4317"
              target="_blank"
              rel="noopener noreferrer"
              className="nav-boton"
              style={{ textDecoration: "none", fontSize: "13px" }}
            >
              <ExternalLink size={14} />
              <span>Map_Chat</span>
            </a>
            <a
              href="http://127.0.0.1:8766"
              target="_blank"
              rel="noopener noreferrer"
              className="nav-boton"
              style={{ textDecoration: "none", fontSize: "13px" }}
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
          <div hidden={vista !== "documentacion"}>
            <Documentacion />
          </div>

          <div hidden={vista !== "front"}>
            <div className="grupo-chips" style={{ marginBottom: 14 }}>
              {(
                [
                  ["referentes", "Referencias externas · Web"],
                  ["templates", "Templates extraídas"],
                  ["tokens", "Design Tokens y WCAG"],
                  ["componentes", "Componentes UI"],
                  ["landings", "Landings"],
                ] as Array<[TabFront, string]>
              ).map(([id, label]) => (
                <button
                  key={id}
                  type="button"
                  className={`chip-formato ${tabFront === id ? "activo" : ""}`}
                  onClick={() => setTabFront(id)}
                >
                  {label}
                </button>
              ))}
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
              />
            </div>
            <div hidden={tabFront !== "templates"}>
              <TemplatesExtraidas />
            </div>
            <div hidden={tabFront !== "tokens"}>
              <TokensUi />
            </div>
            <div hidden={tabFront !== "componentes"}>
              <ComponentesUi />
            </div>
            <div hidden={tabFront !== "landings"}>
              <LandingsUi />
            </div>
          </div>

          <div hidden={vista !== "back"}>
            <div className="grupo-chips" style={{ marginBottom: 14 }}>
              {(
                [
                  ["proyectos", "Proyectos y Código"],
                  ["arquitecturas", "Referencias externas · Arquitecturas"],
                  ["entorno", "Entorno y Base de Datos"],
                ] as Array<[TabBack, string]>
              ).map(([id, label]) => (
                <button
                  key={id}
                  type="button"
                  className={`chip-formato ${tabBack === id ? "activo" : ""}`}
                  onClick={() => setTabBack(id)}
                >
                  {label}
                </button>
              ))}
            </div>
            <div hidden={tabBack !== "proyectos"}>
              <Codigo />
            </div>
            <div hidden={tabBack !== "arquitecturas"}>
              <ReferentesArquitectura />
            </div>
            <div hidden={tabBack !== "entorno"}>
              <EntornoBackend />
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;
