import { useState, type FormEvent, type KeyboardEvent } from "react";
import {
  ExternalLink,
  Loader2,
  Plus,
  Sparkles,
  Star,
  Trash2,
} from "lucide-react";
import {
  sembrarReferentesBase,
  type RespuestaGenerarPlantillaReferente,
  type ResultadoApi,
} from "../../Base/api";
import { Avanzado, Aviso } from "../../Base/componentes";
import type {
  ContextoAppDiseno,
  ReferenteWeb,
  TipoReferente,
} from "../../Base/tipos";
import { ModalAgregarReferente } from "./ModalAgregarReferente";
import { ReferenteDetalle } from "./ReferenteDetalle";
import {
  deducirTipo,
  etiquetaContexto,
  nombreDesdeOrigen,
  obtenerMetricasReferente,
  type EstadoPlantillaTarjeta,
  type TabDetalle,
} from "./ReferentesTipos";
import "./referentes.css";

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
  onRecargarReferentes?: (referentes?: ReferenteWeb[]) => Promise<void> | void;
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
  onRecargarReferentes,
}: PropsReferentes) {
  const [modalAbierto, setModalAbierto] = useState(false);
  const [referenteActivoId, setReferenteActivoId] = useState<number | null>(null);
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
  const [sembrandoBase, setSembrandoBase] = useState(false);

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

  async function manejarSembrarBase() {
    if (sembrandoBase) return;
    setSembrandoBase(true);
    setAvisoExtraccion(null);
    try {
      const res = await sembrarReferentesBase();
      if (!res.ok) {
        setAvisoExtraccion(res.error);
        return;
      }
      await onRecargarReferentes?.(res.datos.referentes);
      setAvisoExtraccion(
        res.datos.insertados > 0
          ? `Se cargaron ${res.datos.insertados} referentes base nuevos (${res.datos.total} en total).`
          : `Los 6 referentes base ya estaban cargados (${res.datos.total} en total).`
      );
    } finally {
      setSembrandoBase(false);
    }
  }

  const referenteActivo =
    referenteActivoId !== null
      ? referentes.find((r) => r.id === referenteActivoId) ?? null
      : null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
      {referenteActivo ? (
        <ReferenteDetalle
          referenteActivo={referenteActivo}
          tabDetalle={tabDetalle}
          setTabDetalle={setTabDetalle}
          errorAnalisisPorId={errorAnalisisPorId}
          analizandoId={analizandoId}
          creandoPlantillaId={creandoPlantillaId}
          guardandoId={guardandoId}
          eliminandoId={eliminandoId}
          estadoPlantilla={estadoPlantillaPorId[referenteActivo.id]}
          puedeGenerarPlantilla={Boolean(onGenerarPlantilla)}
          puedeEliminar={Boolean(onEliminarReferente)}
          onVolver={() => setReferenteActivoId(null)}
          onGuardar={(ref) => void manejarGuardar(ref)}
          onAnalisis={(id) => void manejarAnalisis(id)}
          onEliminar={(id) => void manejarEliminar(id)}
          onCambiarContexto={(ref, ctx) => void manejarCambiarContexto(ref, ctx)}
          onCrearPlantilla={(id) => void manejarCrearPlantilla(id)}
        />
      ) : (
        <>
          {error && (
            <div className="aviso aviso-alerta" role="alert">
              No se pudieron cargar tus enlaces: {error}. Recarga la página e inténtalo de nuevo.
            </div>
          )}

          {avisoExtraccion && <Aviso tipo="info">{avisoExtraccion}</Aviso>}

          <div style={{ display: "flex", justifyContent: "flex-end" }}>
            <button
              type="button"
              className="boton-secundario"
              style={{ padding: "5px 10px", fontSize: 12 }}
              disabled={sembrandoBase || cargando}
              onClick={() => void manejarSembrarBase()}
            >
              {sembrandoBase ? <Loader2 size={13} className="icono-girando" /> : <Sparkles size={13} />}
              <span>{sembrandoBase ? "Cargando base…" : "Cargar referentes base (6)"}</span>
            </button>
          </div>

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
                        <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                          {ref.scorecard && (
                            <span className="etiqueta-item">
                              {ref.scorecard.puntaje}/100
                            </span>
                          )}
                          <span className="etiqueta-item">
                            {etiquetaContexto(ref.contexto_app)}
                          </span>
                        </div>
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

      <ModalAgregarReferente
        abierto={modalAbierto}
        enviando={enviando}
        errorRegistro={errorRegistro}
        origen={origen}
        setOrigen={setOrigen}
        nombre={nombre}
        setNombre={setNombre}
        etiquetasTexto={etiquetasTexto}
        setEtiquetasTexto={setEtiquetasTexto}
        contextoApp={contextoApp}
        setContextoApp={setContextoApp}
        onCerrar={cerrarModal}
        onEnvio={(e) => void manejarEnvio(e)}
      />
    </div>
  );
}
