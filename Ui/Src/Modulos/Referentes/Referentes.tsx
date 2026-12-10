import { useState, type FormEvent, type KeyboardEvent } from "react";
import {
  ArrowLeft,
  Check,
  Copy,
  ExternalLink,
  FolderOpen,
  LayoutTemplate,
  Loader2,
  Plus,
  Sparkles,
  Star,
  Trash2,
  X,
} from "lucide-react";
import {
  analizarAplicacionFrontend,
  elegirCarpetaSistema,
  type RespuestaGenerarPlantillaReferente,
  type ResultadoApi,
} from "../../Base/api";
import { Avanzado, Aviso, Ayuda } from "../../Base/componentes";
import type {
  ContextoAppDiseno,
  ReferenteWeb,
  RespuestaAnalizarAplicacionFrontend,
  TipoReferente,
} from "../../Base/tipos";
import { ComponentesUi } from "../Frontend/ComponentesUi";
import { LandingsUi } from "../Frontend/LandingsUi";
import { TemplatesExtraidas } from "../Frontend/TemplatesExtraidas";
import { TokensUi } from "../Frontend/TokensUi";
import "./referentes.css";

type TabFront = "referencias" | "analizar";
type TabDetalle = "resumen" | "templates" | "tokens" | "componentes" | "landings";

const PESTANAS_DETALLE: Array<{ id: TabDetalle; etiqueta: string }> = [
  { id: "resumen", etiqueta: "Resumen y Captura" },
  { id: "templates", etiqueta: "Templates extraídas" },
  { id: "tokens", etiqueta: "Design Tokens y WCAG" },
  { id: "componentes", etiqueta: "Componentes UI" },
  { id: "landings", etiqueta: "Landings" },
];

const CONTEXTOS_APP: Array<{ id: ContextoAppDiseno; etiqueta: string }> = [
  { id: "general", etiqueta: "General" },
  { id: "saas_dashboard", etiqueta: "SaaS / Dashboard" },
  { id: "herramienta_dev", etiqueta: "Herramienta Dev" },
  { id: "landing_editorial", etiqueta: "Landing Editorial" },
  { id: "ecommerce", etiqueta: "E-commerce" },
  { id: "fintech", etiqueta: "Fintech" },
];

function etiquetaContexto(contexto?: string): string {
  return CONTEXTOS_APP.find((c) => c.id === contexto)?.etiqueta ?? contexto ?? "General";
}

interface PropsReferentes {
  referentes: ReferenteWeb[];
  cargando: boolean;
  error: string | null;
  onAgregarReferente: (entrada: {
    nombre: string;
    origen: string;
    tipo: TipoReferente;
    etiquetas?: string[];
    contexto_app?: string;
    auto_extraer?: boolean;
  }) => Promise<{ error: string | null; aviso?: string | null }>;
  onAnalizarReferente: (referenteId: number) => Promise<string | null>;
  onActualizarReferente: (
    referenteId: number,
    cambios: { guardado?: boolean; etiquetas?: string[]; contexto_app?: string }
  ) => Promise<string | null>;
  onEliminarReferente?: (referenteId: number) => Promise<string | null>;
  onGenerarPlantilla?: (
    referenteId: number
  ) => Promise<ResultadoApi<RespuestaGenerarPlantillaReferente>>;
}

interface EstadoPlantillaTarjeta {
  ok: boolean;
  mensaje: string;
}

/** Deduce el tipo de origen para que la persona no tenga que elegirlo. */
function deducirTipo(origen: string): TipoReferente {
  if (!/^https?:\/\//i.test(origen)) return "local";
  return /\.git$|github\.com|gitlab\.com|bitbucket\.org/i.test(origen) ? "git" : "web";
}

/** Nombre por defecto: el dominio de la web o el último tramo de la carpeta. */
function nombreDesdeOrigen(origen: string): string {
  try {
    if (/^https?:\/\//i.test(origen)) return new URL(origen).hostname.replace(/^www\./, "");
  } catch {
    /* se usa el texto tal cual */
  }
  const partes = origen.split(/[\\/]+/).filter(Boolean);
  return partes[partes.length - 1] ?? origen;
}

function obtenerMetricasReferente(
  ref: ReferenteWeb,
  errorAnalisisPorId: Record<number, string>
) {
  const colores = ref.resumen?.colores ?? ref.paleta ?? [];
  const fuentes = ref.resumen?.fuentes ?? ref.tipografia ?? [];
  const patrones = ref.resumen?.patrones ?? ref.patrones ?? [];
  const etiquetas = ref.etiquetas ?? [];
  const falloAnalisis = errorAnalisisPorId[ref.id];
  const estadoTexto = (ref.estado ?? "").toLowerCase();
  const hayError = Boolean(falloAnalisis) || /error|fall/.test(estadoTexto);
  const analizado = !hayError && (estadoTexto === "analizado" || colores.length > 0);
  const esUrl = /^https?:\/\//i.test(ref.origen);
  const resumen = analizado
    ? `Encontramos ${colores.length} ${colores.length === 1 ? "color" : "colores"} y ${fuentes.length} ${
        fuentes.length === 1 ? "tipografía" : "tipografías"
      }.`
    : "";

  return {
    colores,
    fuentes,
    patrones,
    etiquetas,
    falloAnalisis,
    hayError,
    analizado,
    esUrl,
    resumen,
  };
}

export function Referentes({
  referentes,
  cargando,
  error,
  onAgregarReferente,
  onAnalizarReferente,
  onActualizarReferente,
  onEliminarReferente,
  onGenerarPlantilla,
}: PropsReferentes) {
  const [modalAbierto, setModalAbierto] = useState(false);
  const [referenteActivoId, setReferenteActivoId] = useState<number | null>(null);
  const [tabFront, setTabFront] = useState<TabFront>("referencias");
  const [tabDetalle, setTabDetalle] = useState<TabDetalle>("resumen");

  const [nombre, setNombre] = useState("");
  const [origen, setOrigen] = useState("");
  const [etiquetasTexto, setEtiquetasTexto] = useState("");
  const [contextoApp, setContextoApp] = useState<ContextoAppDiseno>("general");
  const [enviando, setEnviando] = useState(false);
  const [errorRegistro, setErrorRegistro] = useState<string | null>(null);
  const [avisoExtraccion, setAvisoExtraccion] = useState<string | null>(null);
  const [analizandoId, setAnalizandoId] = useState<number | null>(null);
  const [guardandoId, setGuardandoId] = useState<number | null>(null);
  const [eliminandoId, setEliminandoId] = useState<number | null>(null);
  const [errorAnalisisPorId, setErrorAnalisisPorId] = useState<Record<number, string>>({});
  const [creandoPlantillaId, setCreandoPlantillaId] = useState<number | null>(null);
  const [estadoPlantillaPorId, setEstadoPlantillaPorId] = useState<
    Record<number, EstadoPlantillaTarjeta>
  >({});

  const [rutaApp, setRutaApp] = useState("");
  const [contextoAppAnalisis, setContextoAppAnalisis] = useState("");
  const [eligiendoCarpeta, setEligiendoCarpeta] = useState(false);
  const [analizandoApp, setAnalizandoApp] = useState(false);
  const [errorAnalisisApp, setErrorAnalisisApp] = useState<string | null>(null);
  const [resultadoAnalisisApp, setResultadoAnalisisApp] =
    useState<RespuestaAnalizarAplicacionFrontend | null>(null);
  const [copiadoIa, setCopiadoIa] = useState(false);

  function abrirModal() {
    setErrorRegistro(null);
    setModalAbierto(true);
  }

  function cerrarModal() {
    if (enviando) return;
    setErrorRegistro(null);
    setModalAbierto(false);
  }

  function abrirDetalle(id: number) {
    setReferenteActivoId(id);
    setTabDetalle("resumen");
  }

  async function manejarEnvio(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const origenLimpio = origen.trim();
    if (!origenLimpio) return;
    const etiquetas = etiquetasTexto
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);
    setEnviando(true);
    setErrorRegistro(null);
    setAvisoExtraccion(null);
    try {
      const { error: fallo, aviso } = await onAgregarReferente({
        nombre: nombre.trim() || nombreDesdeOrigen(origenLimpio),
        origen: origenLimpio,
        tipo: deducirTipo(origenLimpio),
        contexto_app: contextoApp,
        auto_extraer: true,
        ...(etiquetas.length > 0 ? { etiquetas } : {}),
      });
      if (fallo) {
        setErrorRegistro(fallo);
        return;
      }
      if (aviso) {
        setAvisoExtraccion(aviso);
      }
      setNombre("");
      setOrigen("");
      setEtiquetasTexto("");
      setContextoApp("general");
      setModalAbierto(false);
    } finally {
      setEnviando(false);
    }
  }

  async function manejarElegirCarpeta() {
    setEligiendoCarpeta(true);
    setErrorAnalisisApp(null);
    try {
      const res = await elegirCarpetaSistema(rutaApp);
      if (!res.ok) {
        setErrorAnalisisApp(res.error);
        return;
      }
      if (!res.datos.cancelado && res.datos.ruta) {
        setRutaApp(res.datos.ruta);
      }
    } finally {
      setEligiendoCarpeta(false);
    }
  }

  async function manejarAnalizarAplicacion(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    setAnalizandoApp(true);
    setErrorAnalisisApp(null);
    setCopiadoIa(false);
    try {
      const res = await analizarAplicacionFrontend({
        ruta_app: rutaApp,
        contexto_app: contextoAppAnalisis,
      });
      if (!res.ok) {
        setErrorAnalisisApp(res.error);
        return;
      }
      setResultadoAnalisisApp(res.datos);
    } finally {
      setAnalizandoApp(false);
    }
  }

  async function manejarCopiarAnalisisIa() {
    if (!resultadoAnalisisApp?.texto_para_ia) return;
    try {
      await navigator.clipboard.writeText(resultadoAnalisisApp.texto_para_ia);
      setCopiadoIa(true);
      window.setTimeout(() => setCopiadoIa(false), 2500);
    } catch {
      setErrorAnalisisApp("No se pudo copiar al portapapeles.");
    }
  }

  async function manejarGuardar(ref: ReferenteWeb) {
    setGuardandoId(ref.id);
    try {
      await onActualizarReferente(ref.id, { guardado: !ref.guardado });
    } finally {
      setGuardandoId(null);
    }
  }

  async function manejarCambiarContexto(ref: ReferenteWeb, nuevoContexto: string) {
    setGuardandoId(ref.id);
    try {
      await onActualizarReferente(ref.id, { contexto_app: nuevoContexto });
    } finally {
      setGuardandoId(null);
    }
  }

  async function manejarAnalisis(id: number) {
    setAnalizandoId(id);
    setErrorAnalisisPorId((previo) => {
      const { [id]: _anterior, ...resto } = previo;
      return resto;
    });
    try {
      const fallo = await onAnalizarReferente(id);
      if (fallo) setErrorAnalisisPorId((previo) => ({ ...previo, [id]: fallo }));
    } finally {
      setAnalizandoId(null);
    }
  }

  async function manejarEliminar(id: number) {
    if (!onEliminarReferente) return;
    setEliminandoId(id);
    try {
      const err = await onEliminarReferente(id);
      if (err) {
        setErrorAnalisisPorId((prev) => ({ ...prev, [id]: err }));
        return;
      }
      if (referenteActivoId === id) {
        setReferenteActivoId(null);
      }
    } finally {
      setEliminandoId(null);
    }
  }

  async function manejarCrearPlantilla(id: number) {
    if (!onGenerarPlantilla) return;
    setCreandoPlantillaId(id);
    setEstadoPlantillaPorId((previo) => {
      const { [id]: _anterior, ...resto } = previo;
      return resto;
    });
    try {
      const resultado = await onGenerarPlantilla(id);
      if (resultado.ok) {
        const codigo =
          typeof resultado.datos.plantilla.codigo === "string"
            ? resultado.datos.plantilla.codigo
            : `ref-${id}`;
        setEstadoPlantillaPorId((previo) => ({
          ...previo,
          [id]: {
            ok: true,
            mensaje: `Listo: guardamos la plantilla «${codigo}». La encontrarás en la sección de plantillas.`,
          },
        }));
      } else {
        setEstadoPlantillaPorId((previo) => ({
          ...previo,
          [id]: {
            ok: false,
            mensaje: `No se pudo crear la plantilla: ${resultado.error}. Comprueba que el asistente de IA esté abierto e inténtalo de nuevo.`,
          },
        }));
      }
    } finally {
      setCreandoPlantillaId(null);
    }
  }

  function manejarTeclaTarjeta(evento: KeyboardEvent<HTMLElement>, id: number) {
    if (evento.target !== evento.currentTarget) return;
    if (evento.key === "Enter" || evento.key === " ") {
      evento.preventDefault();
      abrirDetalle(id);
    }
  }

  const referenteActivo =
    referenteActivoId !== null
      ? referentes.find((r) => r.id === referenteActivoId) ?? null
      : null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
      {referenteActivo ? (
        (() => {
          const {
            colores,
            fuentes,
            patrones,
            etiquetas,
            falloAnalisis,
            hayError,
            analizado,
            esUrl,
            resumen,
          } = obtenerMetricasReferente(referenteActivo, errorAnalisisPorId);
          const analizando = analizandoId === referenteActivo.id;
          const creando = creandoPlantillaId === referenteActivo.id;
          const guardando = guardandoId === referenteActivo.id;
          const eliminadoOcupado = eliminandoId === referenteActivo.id;
          const ocupado = analizando || creando;
          const estadoPlantilla = estadoPlantillaPorId[referenteActivo.id];

          return (
            <div className="ref-detalle">
              <div>
                <button
                  type="button"
                  className="boton-secundario"
                  onClick={() => setReferenteActivoId(null)}
                >
                  <ArrowLeft size={14} />
                  <span>Volver a las tarjetas</span>
                </button>
              </div>

              <header className="ref-detalle-cabecera">
                <div className="ref-detalle-info">
                  <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                    <h2 className="ref-detalle-titulo">{referenteActivo.nombre}</h2>
                    <span className="etiqueta-item">
                      {etiquetaContexto(referenteActivo.contexto_app)}
                    </span>
                  </div>
                  {esUrl ? (
                    <a
                      href={referenteActivo.origen}
                      target="_blank"
                      rel="noreferrer"
                      className="ayuda-campo"
                      style={{ display: "inline-flex", alignItems: "center", gap: 4, wordBreak: "break-all" }}
                    >
                      <span>{referenteActivo.origen}</span>
                      <ExternalLink size={12} />
                    </a>
                  ) : (
                    <p className="ayuda-campo" style={{ wordBreak: "break-all" }}>
                      {referenteActivo.origen}
                    </p>
                  )}
                </div>

                <div className="ref-acciones" style={{ marginTop: 0 }}>
                  <button
                    type="button"
                    className="boton-secundario"
                    disabled={guardando}
                    aria-label="Favorito"
                    title="Favorito"
                    onClick={() => void manejarGuardar(referenteActivo)}
                  >
                    <Star size={14} fill={referenteActivo.guardado ? "currentColor" : "none"} />
                    <span>{referenteActivo.guardado ? "Favorito" : "Marcar favorito"}</span>
                  </button>
                  <button
                    type="button"
                    className="boton-secundario"
                    disabled={ocupado}
                    onClick={() => void manejarAnalisis(referenteActivo.id)}
                  >
                    {analizando ? <Loader2 size={14} /> : <Sparkles size={14} color="#F9AFED" />}
                    <span>{analizando ? "Analizando…" : analizado ? "Re-analizar" : "Analizar"}</span>
                  </button>
                  {onEliminarReferente && (
                    <button
                      type="button"
                      className="boton-secundario"
                      disabled={ocupado || eliminadoOcupado}
                      aria-label={`Eliminar ${referenteActivo.nombre}`}
                      title="Eliminar referente"
                      onClick={() => void manejarEliminar(referenteActivo.id)}
                    >
                      {eliminadoOcupado ? <Loader2 size={14} /> : <Trash2 size={14} />}
                      <span>Eliminar</span>
                    </button>
                  )}
                </div>
              </header>

              <div className="grupo-chips" role="tablist" aria-label="Secciones de Front del referente">
                {PESTANAS_DETALLE.map((pestana) => (
                  <button
                    key={pestana.id}
                    type="button"
                    role="tab"
                    aria-selected={tabDetalle === pestana.id}
                    className={`chip-formato ${tabDetalle === pestana.id ? "activo" : ""}`}
                    onClick={() => setTabDetalle(pestana.id)}
                  >
                    {pestana.etiqueta}
                  </button>
                ))}
              </div>

              {tabDetalle === "resumen" && (
                <section className="ref-detalle-panel" aria-label="Resumen y Captura">
                  <div className="ref-detalle-captura">
                    {referenteActivo.captura_url ? (
                      <img
                        src={referenteActivo.captura_url}
                        alt={`Captura de ${referenteActivo.nombre}`}
                      />
                    ) : colores.length > 0 ? (
                      <div className="ref-captura-paleta" aria-label="Paleta del referente">
                        {colores.slice(0, 5).map((hex, i) => (
                          <span key={`${hex}-${i}`} style={{ backgroundColor: hex }} title={hex} />
                        ))}
                      </div>
                    ) : (
                      <span className="ayuda-campo">Sin captura aún</span>
                    )}
                  </div>

                  {analizando ? (
                    <Aviso tipo="info">Analizando… puede tardar unos segundos.</Aviso>
                  ) : hayError ? (
                    <div className="aviso aviso-alerta" role="alert">
                      No se pudo leer: {falloAnalisis ?? referenteActivo.estado}.
                    </div>
                  ) : analizado ? (
                    <Aviso tipo="exito">Analizado. {resumen}</Aviso>
                  ) : (
                    <Aviso tipo="info">Pendiente de analizar.</Aviso>
                  )}

                  {referenteActivo.resumen_ia && (
                    <p className="ayuda-campo" style={{ margin: 0 }}>
                      {referenteActivo.resumen_ia}
                    </p>
                  )}

                  {etiquetas.length > 0 && (
                    <div className="campo-grupo">
                      <span className="campo-etiqueta">Etiquetas</span>
                      <div className="etiqueta-lista">
                        {etiquetas.map((et) => (
                          <span key={et} className="etiqueta-item">
                            {et}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {(colores.length > 0 || fuentes.length > 0 || patrones.length > 0) && (
                    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                      {colores.length > 0 && (
                        <div className="campo-grupo">
                          <span className="campo-etiqueta">Paleta de colores</span>
                          <div className="ref-muestras">
                            {colores.map((hex, indice) => (
                              <span key={`${indice}-${hex}`} className="ref-muestra">
                                <span
                                  className="muestra-color"
                                  style={{ backgroundColor: hex }}
                                  title={hex}
                                />
                                <span>{hex}</span>
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                      {(fuentes.length > 0 || patrones.length > 0) && (
                        <div className="campo-grupo">
                          <span className="campo-etiqueta">Fuentes y patrones</span>
                          <div className="etiqueta-lista">
                            {fuentes.map((tip, indice) => (
                              <span key={`${indice}-${tip}`} className="etiqueta-item">
                                {tip}
                              </span>
                            ))}
                            {patrones.map((pat, indice) => (
                              <span key={`${indice}-${pat}`} className="etiqueta-item">
                                {pat}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  <div className="campo-grupo" style={{ maxWidth: 320 }}>
                    <label className="campo-etiqueta" htmlFor={`ref-detalle-ctx-${referenteActivo.id}`}>
                      Contexto
                    </label>
                    <select
                      id={`ref-detalle-ctx-${referenteActivo.id}`}
                      className="campo-select"
                      disabled={guardando}
                      value={referenteActivo.contexto_app ?? "general"}
                      onChange={(evento) =>
                        void manejarCambiarContexto(referenteActivo, evento.target.value)
                      }
                    >
                      {CONTEXTOS_APP.map((ctx) => (
                        <option key={ctx.id} value={ctx.id}>
                          {ctx.etiqueta}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                    <div>
                      <button
                        type="button"
                        className="boton-primario"
                        disabled={!analizado || ocupado || !onGenerarPlantilla}
                        onClick={() => void manejarCrearPlantilla(referenteActivo.id)}
                      >
                        {creando ? <Loader2 size={14} /> : <LayoutTemplate size={14} />}
                        <span>{creando ? "Creando…" : "Usar como referencia"}</span>
                      </button>
                      {!analizado && (
                        <Ayuda>Analiza este referente para habilitar la creación de plantilla.</Ayuda>
                      )}
                    </div>
                    {estadoPlantilla &&
                      (estadoPlantilla.ok ? (
                        <Aviso tipo="exito">{estadoPlantilla.mensaje}</Aviso>
                      ) : (
                        <div className="aviso aviso-alerta" role="alert">
                          {estadoPlantilla.mensaje}
                        </div>
                      ))}
                  </div>
                </section>
              )}

              {tabDetalle === "templates" && <TemplatesExtraidas />}
              {tabDetalle === "tokens" && <TokensUi />}
              {tabDetalle === "componentes" && <ComponentesUi />}
              {tabDetalle === "landings" && <LandingsUi />}
            </div>
          );
        })()
      ) : (
        <>
          <div className="grupo-chips" role="tablist" aria-label="Secciones de Front">
            <button
              type="button"
              role="tab"
              aria-selected={tabFront === "referencias"}
              className={`chip-formato ${tabFront === "referencias" ? "activo" : ""}`}
              onClick={() => setTabFront("referencias")}
            >
              Referencias ({referentes.length})
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tabFront === "analizar"}
              className={`chip-formato ${tabFront === "analizar" ? "activo" : ""}`}
              onClick={() => setTabFront("analizar")}
            >
              Analizar aplicación
            </button>
          </div>

          {tabFront === "referencias" && (
            <>
              {error && (
                <div className="aviso aviso-alerta" role="alert">
                  No se pudieron cargar tus enlaces: {error}. Recarga la página e inténtalo de nuevo.
                </div>
              )}

              {avisoExtraccion && <Aviso tipo="info">{avisoExtraccion}</Aviso>}

              {cargando ? (
                <Aviso tipo="info">Cargando tus enlaces… un momento.</Aviso>
              ) : (
                <div className="ref-grid">
                  <button
                    type="button"
                    className="ref-tarjeta ref-card-agregar"
                    onClick={abrirModal}
                  >
                    <Plus size={36} />
                    <span>Añadir referente</span>
                  </button>

                  {referentes.map((ref) => {
                    const {
                      colores,
                      fuentes,
                      patrones,
                      etiquetas,
                      falloAnalisis,
                      hayError,
                      analizado,
                      esUrl,
                      resumen,
                    } = obtenerMetricasReferente(ref, errorAnalisisPorId);
                    const guardando = guardandoId === ref.id;
                    const eliminando = eliminandoId === ref.id;

                    return (
                      <article
                        key={ref.id}
                        className="ref-tarjeta ref-tarjeta-interactiva"
                        tabIndex={0}
                        onClick={() => abrirDetalle(ref.id)}
                        onKeyDown={(evento) => manejarTeclaTarjeta(evento, ref.id)}
                      >
                        <div className="ref-captura">
                          {ref.captura_url ? (
                            <img src={ref.captura_url} alt={`Captura de ${ref.nombre}`} />
                          ) : colores.length > 0 ? (
                            <div className="ref-captura-paleta" aria-label="Paleta del referente">
                              {colores.slice(0, 5).map((hex, i) => (
                                <span
                                  key={`${hex}-${i}`}
                                  style={{ backgroundColor: hex }}
                                  title={hex}
                                />
                              ))}
                            </div>
                          ) : (
                            <span className="ayuda-campo">Sin captura aún</span>
                          )}
                        </div>

                        <div>
                          <div
                            style={{
                              display: "flex",
                              alignItems: "center",
                              justifyContent: "space-between",
                              gap: 8,
                              flexWrap: "wrap",
                            }}
                          >
                            <h3 style={{ margin: 0, fontSize: "16px" }}>{ref.nombre}</h3>
                            <span className="etiqueta-item">
                              {etiquetaContexto(ref.contexto_app)}
                            </span>
                          </div>
                          {esUrl ? (
                            <a
                              href={ref.origen}
                              target="_blank"
                              rel="noreferrer"
                              className="ayuda-campo"
                              style={{
                                display: "inline-flex",
                                alignItems: "center",
                                gap: 4,
                                wordBreak: "break-all",
                              }}
                              onClick={(evento) => evento.stopPropagation()}
                            >
                              <span>{ref.origen}</span>
                              <ExternalLink size={12} />
                            </a>
                          ) : (
                            <p className="ayuda-campo" style={{ wordBreak: "break-all" }}>
                              {ref.origen}
                            </p>
                          )}
                        </div>

                        {etiquetas.length > 0 && (
                          <div className="etiqueta-lista">
                            {etiquetas.map((et) => (
                              <span key={et} className="etiqueta-item">
                                {et}
                              </span>
                            ))}
                          </div>
                        )}

                        {hayError ? (
                          <div className="aviso aviso-alerta" role="alert">
                            No se pudo leer: {falloAnalisis ?? ref.estado}.
                          </div>
                        ) : analizado ? (
                          <Aviso tipo="exito">Analizado. {resumen}</Aviso>
                        ) : (
                          <Aviso tipo="info">Pendiente de analizar.</Aviso>
                        )}

                        {analizado && (
                          <div onClick={(evento) => evento.stopPropagation()}>
                            <Avanzado resumen="Ver tokens y detalles">
                              <div className="ref-muestras" style={{ marginBottom: 8 }}>
                                {colores.map((hex, indice) => (
                                  <span key={`${indice}-${hex}`} className="ref-muestra">
                                    <span
                                      className="muestra-color"
                                      style={{ backgroundColor: hex }}
                                      title={hex}
                                    />
                                    <span>{hex}</span>
                                  </span>
                                ))}
                              </div>
                              <div className="etiqueta-lista">
                                {fuentes.map((tip, indice) => (
                                  <span key={`${indice}-${tip}`} className="etiqueta-item">
                                    {tip}
                                  </span>
                                ))}
                                {patrones.map((pat, indice) => (
                                  <span key={`${indice}-${pat}`} className="etiqueta-item">
                                    {pat}
                                  </span>
                                ))}
                              </div>
                            </Avanzado>
                          </div>
                        )}

                        <div className="ref-acciones-iconos">
                          <button
                            type="button"
                            className={`ref-boton-icono ${ref.guardado ? "favorito-activo" : ""}`}
                            disabled={guardando}
                            aria-label="Favorito"
                            title="Favorito"
                            aria-pressed={Boolean(ref.guardado)}
                            onClick={(evento) => {
                              evento.stopPropagation();
                              void manejarGuardar(ref);
                            }}
                          >
                            <Star size={15} fill={ref.guardado ? "currentColor" : "none"} />
                          </button>
                          {onEliminarReferente && (
                            <button
                              type="button"
                              className="ref-boton-icono peligro"
                              disabled={eliminando}
                              aria-label="Eliminar"
                              title="Eliminar"
                              onClick={(evento) => {
                                evento.stopPropagation();
                                void manejarEliminar(ref.id);
                              }}
                            >
                              {eliminando ? (
                                <Loader2 size={15} className="icono-girando" />
                              ) : (
                                <Trash2 size={15} />
                              )}
                            </button>
                          )}
                        </div>
                      </article>
                    );
                  })}
                </div>
              )}
            </>
          )}

          {tabFront === "analizar" && (
            <section className="analizar-app-panel" aria-label="Analizar aplicación">
              <form className="analizar-app-formulario" onSubmit={manejarAnalizarAplicacion}>
                <div className="campo-grupo">
                  <label className="campo-etiqueta" htmlFor="analizar-ruta-app">
                    Carpeta de la aplicación (opcional si analizas el proyecto actual)
                  </label>
                  <div className="analizar-app-ruta-fila">
                    <input
                      id="analizar-ruta-app"
                      className="campo-entrada"
                      placeholder="C:\Proyectos\MiAplicacion"
                      value={rutaApp}
                      onChange={(evento) => setRutaApp(evento.target.value)}
                    />
                    <button
                      type="button"
                      className="boton-secundario"
                      disabled={eligiendoCarpeta || analizandoApp}
                      onClick={() => void manejarElegirCarpeta()}
                    >
                      {eligiendoCarpeta ? (
                        <Loader2 size={14} className="icono-girando" />
                      ) : (
                        <FolderOpen size={14} />
                      )}
                      <span>Elegir carpeta</span>
                    </button>
                  </div>
                </div>

                <div className="analizar-app-controles">
                  <div className="campo-grupo" style={{ minWidth: 240, flex: "0 1 320px" }}>
                    <label className="campo-etiqueta" htmlFor="analizar-contexto-app">
                      Contexto de diseño (opcional)
                    </label>
                    <select
                      id="analizar-contexto-app"
                      className="campo-select"
                      value={contextoAppAnalisis}
                      disabled={analizandoApp}
                      onChange={(evento) => setContextoAppAnalisis(evento.target.value)}
                    >
                      <option value="">Automático (detectar)</option>
                      {CONTEXTOS_APP.map((ctx) => (
                        <option key={ctx.id} value={ctx.id}>
                          {ctx.etiqueta}
                        </option>
                      ))}
                    </select>
                  </div>

                  <button
                    type="submit"
                    className="boton-primario"
                    disabled={analizandoApp}
                  >
                    {analizandoApp ? (
                      <Loader2 size={14} className="icono-girando" />
                    ) : (
                      <Sparkles size={14} />
                    )}
                    <span>{analizandoApp ? "Analizando…" : "Analizar aplicación"}</span>
                  </button>
                </div>
              </form>

              {errorAnalisisApp && (
                <div className="aviso aviso-alerta" role="alert">
                  {errorAnalisisApp}
                </div>
              )}

              {resultadoAnalisisApp && (
                <>
                  <div className="analizar-app-resumen">
                    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                        <h2 style={{ margin: 0, fontSize: "18px" }}>
                          {resultadoAnalisisApp.nombre_app}
                        </h2>
                        <span className="etiqueta-item">{resultadoAnalisisApp.tipo_proyecto}</span>
                        <span className="etiqueta-item">
                          {etiquetaContexto(resultadoAnalisisApp.contexto_app)}
                        </span>
                      </div>
                      <p className="ayuda-campo" style={{ margin: 0, wordBreak: "break-all" }}>
                        {resultadoAnalisisApp.ruta_app}
                      </p>
                      {resultadoAnalisisApp.stack.length > 0 && (
                        <div className="etiqueta-lista">
                          {resultadoAnalisisApp.stack.map((tech) => (
                            <span key={tech} className="etiqueta-item">
                              {tech}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    <button
                      type="button"
                      className="boton-primario"
                      onClick={() => void manejarCopiarAnalisisIa()}
                    >
                      {copiadoIa ? <Check size={14} /> : <Copy size={14} />}
                      <span>{copiadoIa ? "¡Copiado para IA!" : "Copiar análisis para IA"}</span>
                    </button>
                  </div>

                  <div className="analizar-app-bloques">
                    <article className="analizar-app-bloque">
                      <h3>Qué debes hacer</h3>
                      {resultadoAnalisisApp.que_debes_hacer.length === 0 ? (
                        <Aviso tipo="exito">
                          No se detectaron acciones prioritarias pendientes.
                        </Aviso>
                      ) : (
                        <div className="analizar-tarea-lista">
                          {resultadoAnalisisApp.que_debes_hacer.map((item, idx) => (
                            <div key={`${item.titulo}-${idx}`} className="analizar-tarea-item">
                              <div className="analizar-tarea-cabecera">
                                <span className={`analizar-prioridad-badge ${item.prioridad}`}>
                                  {item.prioridad}
                                </span>
                                <strong>{item.titulo}</strong>
                              </div>
                              <p className="ayuda-campo" style={{ margin: 0 }}>
                                {item.detalle}
                              </p>
                            </div>
                          ))}
                        </div>
                      )}
                    </article>

                    <article className="analizar-app-bloque">
                      <h3>Qué componentes deberías usar</h3>
                      <div className="etiqueta-lista">
                        <span className="etiqueta-item">
                          Usos compartidos: {resultadoAnalisisApp.componentes_recomendados.usos_compartidos}
                        </span>
                        <span className="etiqueta-item">
                          Etiquetas crudas: {resultadoAnalisisApp.componentes_recomendados.total_crudas}
                        </span>
                        <span className="etiqueta-item">
                          Duplicados: {resultadoAnalisisApp.componentes_recomendados.duplicados.length}
                        </span>
                      </div>

                      {Object.keys(resultadoAnalisisApp.componentes_recomendados.etiquetas_crudas)
                        .length > 0 && (
                        <div className="campo-grupo">
                          <span className="campo-etiqueta">Etiquetas HTML crudas detectadas</span>
                          <div className="etiqueta-lista">
                            {Object.entries(
                              resultadoAnalisisApp.componentes_recomendados.etiquetas_crudas
                            ).map(([etiqueta, cantidad]) => (
                              <span key={etiqueta} className="etiqueta-item">
                                &lt;{etiqueta}&gt;: {cantidad}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      {resultadoAnalisisApp.componentes_recomendados.duplicados.length > 0 && (
                        <div className="campo-grupo">
                          <span className="campo-etiqueta">Posibles duplicados</span>
                          <ul style={{ margin: "4px 0 0 18px", padding: 0, fontSize: 13 }}>
                            {resultadoAnalisisApp.componentes_recomendados.duplicados.map(
                              (dup, idx) => (
                                <li key={idx}>
                                  {typeof dup.nombre === "string"
                                    ? dup.nombre
                                    : typeof dup.archivo_a === "string" &&
                                        typeof dup.archivo_b === "string"
                                      ? `${dup.archivo_a} ↔ ${dup.archivo_b}`
                                      : JSON.stringify(dup)}
                                </li>
                              )
                            )}
                          </ul>
                        </div>
                      )}

                      {resultadoAnalisisApp.componentes_recomendados.sugerencias.length > 0 && (
                        <div className="campo-grupo">
                          <span className="campo-etiqueta">Sugerencias de componentes</span>
                          <ul style={{ margin: "4px 0 0 18px", padding: 0, fontSize: 13 }}>
                            {resultadoAnalisisApp.componentes_recomendados.sugerencias.map(
                              (sug, idx) => (
                                <li key={idx}>{sug}</li>
                              )
                            )}
                          </ul>
                        </div>
                      )}
                    </article>

                    <article className="analizar-app-bloque">
                      <h3>Qué diseño deberías usar</h3>
                      <div className="etiqueta-lista">
                        <span className="etiqueta-item">
                          Referentes usados: {resultadoAnalisisApp.diseno_recomendado.referentes_usados}
                        </span>
                        <span className="etiqueta-item">
                          WCAG Oscuro:{" "}
                          {resultadoAnalisisApp.diseno_recomendado.paleta_optima.contraste_oscuro_wcag}
                          :1
                        </span>
                        <span className="etiqueta-item">
                          WCAG Claro:{" "}
                          {resultadoAnalisisApp.diseno_recomendado.paleta_optima.contraste_claro_wcag}
                          :1
                        </span>
                      </div>

                      <div className="analizar-paleta-grid">
                        {(
                          [
                            [
                              "fondo_oscuro",
                              resultadoAnalisisApp.diseno_recomendado.paleta_optima.fondo_oscuro,
                            ],
                            [
                              "fondo_claro",
                              resultadoAnalisisApp.diseno_recomendado.paleta_optima.fondo_claro,
                            ],
                            [
                              "superficie",
                              resultadoAnalisisApp.diseno_recomendado.paleta_optima.superficie,
                            ],
                            [
                              "texto_sobre_oscuro",
                              resultadoAnalisisApp.diseno_recomendado.paleta_optima
                                .texto_sobre_oscuro,
                            ],
                            [
                              "texto_sobre_claro",
                              resultadoAnalisisApp.diseno_recomendado.paleta_optima
                                .texto_sobre_claro,
                            ],
                            [
                              "primario",
                              resultadoAnalisisApp.diseno_recomendado.paleta_optima.primario,
                            ],
                            [
                              "acento",
                              resultadoAnalisisApp.diseno_recomendado.paleta_optima.acento,
                            ],
                          ] as const
                        ).map(([clave, hex]) => (
                          <div key={clave} className="analizar-paleta-item">
                            <span
                              className="muestra-color"
                              style={{
                                backgroundColor: hex,
                                width: 20,
                                height: 20,
                                borderRadius: 4,
                                flexShrink: 0,
                              }}
                              title={hex}
                            />
                            <span style={{ fontSize: 12 }}>
                              <strong>{clave}</strong>
                              <br />
                              <code className="celda-mono">{hex}</code>
                            </span>
                          </div>
                        ))}
                      </div>

                      <div className="analizar-subgrid">
                        <div className="analizar-tarea-item">
                          <strong style={{ fontSize: 13 }}>Tipografía dominante</strong>
                          <ul style={{ margin: "4px 0 0 16px", padding: 0, fontSize: 13 }}>
                            <li>
                              Display:{" "}
                              <code className="celda-mono">
                                {resultadoAnalisisApp.diseno_recomendado.tipografia_dominante.display}
                              </code>
                            </li>
                            <li>
                              Cuerpo:{" "}
                              <code className="celda-mono">
                                {resultadoAnalisisApp.diseno_recomendado.tipografia_dominante.cuerpo}
                              </code>
                            </li>
                            <li>
                              Mono:{" "}
                              <code className="celda-mono">
                                {resultadoAnalisisApp.diseno_recomendado.tipografia_dominante.mono}
                              </code>
                            </li>
                          </ul>
                        </div>

                        <div className="analizar-tarea-item">
                          <strong style={{ fontSize: 13 }}>Layout dominante</strong>
                          <ul style={{ margin: "4px 0 0 16px", padding: 0, fontSize: 13 }}>
                            <li>
                              Tipo:{" "}
                              <strong>
                                {resultadoAnalisisApp.diseno_recomendado.layout_dominante.tipo}
                              </strong>
                            </li>
                            <li>
                              Densidad:{" "}
                              <strong>
                                {resultadoAnalisisApp.diseno_recomendado.layout_dominante.densidad}
                              </strong>
                            </li>
                            {resultadoAnalisisApp.diseno_recomendado.layout_dominante
                              .patrones_frecuentes.length > 0 && (
                              <li>
                                Patrones:{" "}
                                {resultadoAnalisisApp.diseno_recomendado.layout_dominante.patrones_frecuentes.join(
                                  ", "
                                )}
                              </li>
                            )}
                          </ul>
                        </div>
                      </div>

                      {resultadoAnalisisApp.diseno_recomendado.brechas.length > 0 && (
                        <div className="campo-grupo">
                          <span className="campo-etiqueta">Brechas de diseño detectadas</span>
                          <div className="analizar-tarea-lista">
                            {resultadoAnalisisApp.diseno_recomendado.brechas.map((brecha, idx) => (
                              <div key={`${brecha.campo}-${idx}`} className="analizar-tarea-item">
                                <strong>{brecha.campo}</strong>
                                <span className="ayuda-campo">
                                  Actual: <code>{brecha.actual}</code> → Recomendado:{" "}
                                  <code>{brecha.recomendado}</code>
                                </span>
                                <span className="ayuda-campo">{brecha.motivo}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </article>
                  </div>
                </>
              )}
            </section>
          )}
        </>
      )}

      {modalAbierto && (
        <div
          className="ref-modal-fondo"
          onClick={cerrarModal}
          onKeyDown={(evento) => {
            if (evento.key === "Escape") cerrarModal();
          }}
        >
          <div
            className="ref-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="ref-modal-titulo"
            onClick={(evento) => evento.stopPropagation()}
          >
            <div className="ref-modal-cabecera">
              <div>
                <h2 id="ref-modal-titulo" className="ref-modal-titulo">
                  Añadir referente
                </h2>
                <p className="ayuda-campo" style={{ margin: "4px 0 0" }}>
                  Solo pega el enlace o carpeta: el sistema analiza y extrae automáticamente toda la
                  información y las templates completas.
                </p>
              </div>
              <button
                type="button"
                className="boton-secundario"
                aria-label="Cerrar modal"
                disabled={enviando}
                onClick={cerrarModal}
              >
                <X size={15} />
              </button>
            </div>

            <form
              onSubmit={manejarEnvio}
              style={{ display: "flex", flexDirection: "column", gap: "12px" }}
            >
              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="ref-origen">
                  Enlace o carpeta
                </label>
                <input
                  id="ref-origen"
                  className="campo-entrada"
                  placeholder="https://ejemplo.com"
                  value={origen}
                  onChange={(evento) => setOrigen(evento.target.value)}
                  aria-describedby="ref-origen-ayuda"
                  autoFocus
                />
                <p id="ref-origen-ayuda" className="ayuda-campo">
                  Ejemplos: https://linear.app, https://github.com/usuario/proyecto o
                  C:\Proyectos\MiDiseño.
                </p>
              </div>

              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="ref-nombre">
                  Nombre (opcional)
                </label>
                <input
                  id="ref-nombre"
                  className="campo-entrada"
                  placeholder="Si lo dejas vacío, usaremos el nombre de la web"
                  value={nombre}
                  onChange={(evento) => setNombre(evento.target.value)}
                />
              </div>

              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="ref-etiquetas">
                  Etiquetas (opcional, separadas por coma)
                </label>
                <input
                  id="ref-etiquetas"
                  className="campo-entrada"
                  placeholder="saas, minimalista, oscuro, bento"
                  value={etiquetasTexto}
                  onChange={(evento) => setEtiquetasTexto(evento.target.value)}
                />
              </div>

              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="ref-contexto">
                  Contexto de la aplicación
                </label>
                <select
                  id="ref-contexto"
                  className="campo-select"
                  value={contextoApp}
                  onChange={(evento) => setContextoApp(evento.target.value as ContextoAppDiseno)}
                >
                  {CONTEXTOS_APP.map((ctx) => (
                    <option key={ctx.id} value={ctx.id}>
                      {ctx.etiqueta}
                    </option>
                  ))}
                </select>
              </div>

              {enviando && (
                <Aviso tipo="info">
                  Analizando y extrayendo información y templates… puede tardar unos segundos.
                </Aviso>
              )}
              {errorRegistro && (
                <div className="aviso aviso-alerta" role="alert">
                  No se pudo añadir: {errorRegistro}. Revisa que el enlace o la carpeta estén bien escritos.
                </div>
              )}

              <div className="ref-modal-acciones">
                <button
                  type="button"
                  className="boton-secundario"
                  disabled={enviando}
                  onClick={cerrarModal}
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  className="boton-primario"
                  disabled={enviando || !origen.trim()}
                >
                  <Plus size={15} />
                  <span>{enviando ? "Extrayendo…" : "Añadir referente"}</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
