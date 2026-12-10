import { useState, type FormEvent, type KeyboardEvent } from "react";
import {
  ArrowLeft,
  Bookmark,
  BookmarkCheck,
  ExternalLink,
  LayoutTemplate,
  Loader2,
  Plus,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import type {
  RespuestaGenerarPlantillaReferente,
  ResultadoApi,
} from "../../Base/api";
import { Avanzado, Aviso, Ayuda } from "../../Base/componentes";
import type { ContextoAppDiseno, ReferenteWeb, TipoReferente } from "../../Base/tipos";
import { ComponentesUi } from "../Frontend/ComponentesUi";
import { LandingsUi } from "../Frontend/LandingsUi";
import { TemplatesExtraidas } from "../Frontend/TemplatesExtraidas";
import { TokensUi } from "../Frontend/TokensUi";
import "./referentes.css";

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
  }) => Promise<string | null>;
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
  const [tabDetalle, setTabDetalle] = useState<TabDetalle>("resumen");

  const [nombre, setNombre] = useState("");
  const [origen, setOrigen] = useState("");
  const [etiquetasTexto, setEtiquetasTexto] = useState("");
  const [contextoApp, setContextoApp] = useState<ContextoAppDiseno>("general");
  const [soloGuardados, setSoloGuardados] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [errorRegistro, setErrorRegistro] = useState<string | null>(null);
  const [analizandoId, setAnalizandoId] = useState<number | null>(null);
  const [guardandoId, setGuardandoId] = useState<number | null>(null);
  const [eliminandoId, setEliminandoId] = useState<number | null>(null);
  const [errorAnalisisPorId, setErrorAnalisisPorId] = useState<Record<number, string>>({});
  const [creandoPlantillaId, setCreandoPlantillaId] = useState<number | null>(null);
  const [estadoPlantillaPorId, setEstadoPlantillaPorId] = useState<
    Record<number, EstadoPlantillaTarjeta>
  >({});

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
    try {
      const fallo = await onAgregarReferente({
        nombre: nombre.trim() || nombreDesdeOrigen(origenLimpio),
        origen: origenLimpio,
        tipo: deducirTipo(origenLimpio),
        contexto_app: contextoApp,
        ...(etiquetas.length > 0 ? { etiquetas } : {}),
      });
      if (fallo) {
        setErrorRegistro(fallo);
        return;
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
                    onClick={() => void manejarGuardar(referenteActivo)}
                  >
                    {referenteActivo.guardado ? <BookmarkCheck size={14} /> : <Bookmark size={14} />}
                    <span>{referenteActivo.guardado ? "Guardado" : "Guardar"}</span>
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
          <div className="grupo-chips">
            <button
              type="button"
              className={`chip-formato ${!soloGuardados ? "activo" : ""}`}
              onClick={() => setSoloGuardados(false)}
            >
              Todos ({referentes.length})
            </button>
            <button
              type="button"
              className={`chip-formato ${soloGuardados ? "activo" : ""}`}
              onClick={() => setSoloGuardados(true)}
            >
              Guardados ({referentes.filter((r) => r.guardado).length})
            </button>
          </div>

          {error && (
            <div className="aviso aviso-alerta" role="alert">
              No se pudieron cargar tus enlaces: {error}. Recarga la página e inténtalo de nuevo.
            </div>
          )}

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

              {referentes
                .filter((ref) => !soloGuardados || ref.guardado)
                .map((ref) => {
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
                  const analizando = analizandoId === ref.id;
                  const creando = creandoPlantillaId === ref.id;
                  const guardando = guardandoId === ref.id;
                  const ocupado = analizando || creando;
                  const estadoPlantilla = estadoPlantillaPorId[ref.id];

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
                              <span key={`${hex}-${i}`} style={{ backgroundColor: hex }} title={hex} />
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
                          <span className="etiqueta-item">{etiquetaContexto(ref.contexto_app)}</span>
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

                      {analizando ? (
                        <Aviso tipo="info">Analizando… puede tardar unos segundos.</Aviso>
                      ) : hayError ? (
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

                      {estadoPlantilla &&
                        (estadoPlantilla.ok ? (
                          <Aviso tipo="exito">{estadoPlantilla.mensaje}</Aviso>
                        ) : (
                          <div className="aviso aviso-alerta" role="alert">
                            {estadoPlantilla.mensaje}
                          </div>
                        ))}

                      <div className="campo-grupo" style={{ marginTop: 4 }}>
                        <label
                          className="campo-etiqueta"
                          htmlFor={`ref-ctx-${ref.id}`}
                          onClick={(evento) => evento.stopPropagation()}
                        >
                          Contexto
                        </label>
                        <select
                          id={`ref-ctx-${ref.id}`}
                          className="campo-select"
                          disabled={guardando}
                          value={ref.contexto_app ?? "general"}
                          onClick={(evento) => evento.stopPropagation()}
                          onChange={(evento) =>
                            void manejarCambiarContexto(ref, evento.target.value)
                          }
                        >
                          {CONTEXTOS_APP.map((ctx) => (
                            <option key={ctx.id} value={ctx.id}>
                              {ctx.etiqueta}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="ref-acciones">
                        <button
                          type="button"
                          className="boton-secundario"
                          disabled={guardando}
                          onClick={(evento) => {
                            evento.stopPropagation();
                            void manejarGuardar(ref);
                          }}
                        >
                          {ref.guardado ? <BookmarkCheck size={14} /> : <Bookmark size={14} />}
                          <span>{ref.guardado ? "Guardado" : "Guardar"}</span>
                        </button>
                        <button
                          type="button"
                          className="boton-secundario"
                          disabled={ocupado}
                          onClick={(evento) => {
                            evento.stopPropagation();
                            void manejarAnalisis(ref.id);
                          }}
                        >
                          {analizando ? (
                            <Loader2 size={14} />
                          ) : (
                            <Sparkles size={14} color="#F9AFED" />
                          )}
                          <span>
                            {analizando ? "Analizando…" : analizado ? "Re-analizar" : "Analizar"}
                          </span>
                        </button>
                        <button
                          type="button"
                          className="boton-primario"
                          disabled={!analizado || ocupado}
                          onClick={(evento) => {
                            evento.stopPropagation();
                            void manejarCrearPlantilla(ref.id);
                          }}
                        >
                          {creando ? <Loader2 size={14} /> : <LayoutTemplate size={14} />}
                          <span>{creando ? "Creando…" : "Usar como referencia"}</span>
                        </button>
                        {onEliminarReferente && (
                          <button
                            type="button"
                            className="boton-secundario"
                            disabled={ocupado || eliminandoId === ref.id}
                            aria-label={`Eliminar ${ref.nombre}`}
                            title="Eliminar referente"
                            onClick={(evento) => {
                              evento.stopPropagation();
                              void manejarEliminar(ref.id);
                            }}
                          >
                            {eliminandoId === ref.id ? (
                              <Loader2 size={14} />
                            ) : (
                              <Trash2 size={14} />
                            )}
                            <span>Eliminar</span>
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
                  Indica una web, un repositorio o una carpeta de tu equipo con un diseño que te guste.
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

              {enviando && <Aviso tipo="info">Guardando… un momento.</Aviso>}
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
                  <span>{enviando ? "Guardando…" : "Añadir referente"}</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
