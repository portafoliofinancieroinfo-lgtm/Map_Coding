import { useState, type FormEvent } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Cpu,
  FolderOpen,
  GitBranch,
  Globe,
  LayoutTemplate,
  Loader2,
  Plus,
  Sparkles,
} from "lucide-react";
import type {
  RespuestaGenerarPlantillaReferente,
  ResultadoApi,
} from "../../Base/api";
import type { ReferenteWeb, TipoReferente } from "../../Base/tipos";

interface PropsReferentes {
  referentes: ReferenteWeb[];
  cargando: boolean;
  error: string | null;
  onAgregarReferente: (entrada: {
    nombre: string;
    origen: string;
    tipo: TipoReferente;
  }) => Promise<string | null>;
  onAnalizarReferente: (referenteId: number) => Promise<string | null>;
  onGenerarPlantilla: (
    referenteId: number
  ) => Promise<ResultadoApi<RespuestaGenerarPlantillaReferente>>;
}

interface EstadoPlantillaTarjeta {
  ok: boolean;
  mensaje: string;
}

export function Referentes({
  referentes,
  cargando,
  error,
  onAgregarReferente,
  onAnalizarReferente,
  onGenerarPlantilla,
}: PropsReferentes) {
  const [nombre, setNombre] = useState("");
  const [origen, setOrigen] = useState("");
  const [tipo, setTipo] = useState<TipoReferente>("web");
  const [enviando, setEnviando] = useState(false);
  const [errorRegistro, setErrorRegistro] = useState<string | null>(null);
  const [analizandoId, setAnalizandoId] = useState<number | null>(null);
  const [creandoPlantillaId, setCreandoPlantillaId] = useState<number | null>(null);
  const [estadoPlantillaPorId, setEstadoPlantillaPorId] = useState<
    Record<number, EstadoPlantillaTarjeta>
  >({});

  async function manejarEnvio(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (!nombre.trim() || !origen.trim()) {
      return;
    }
    setEnviando(true);
    setErrorRegistro(null);
    try {
      const fallo = await onAgregarReferente({
        nombre: nombre.trim(),
        origen: origen.trim(),
        tipo,
      });
      if (fallo) {
        setErrorRegistro(fallo);
        return;
      }
      setNombre("");
      setOrigen("");
    } finally {
      setEnviando(false);
    }
  }

  async function manejarAnalisis(id: number) {
    setAnalizandoId(id);
    try {
      const fallo = await onAnalizarReferente(id);
      setEstadoPlantillaPorId((previo) => {
        const { [id]: _anterior, ...resto } = previo;
        return fallo ? { ...resto, [id]: { ok: false, mensaje: fallo } } : resto;
      });
    } finally {
      setAnalizandoId(null);
    }
  }

  async function manejarCrearPlantilla(id: number) {
    setCreandoPlantillaId(id);
    try {
      const resultado = await onGenerarPlantilla(id);
      if (resultado.ok) {
        const codigo =
          typeof resultado.datos.plantilla.codigo === "string"
            ? resultado.datos.plantilla.codigo
            : `ref-${id}`;
        const motor = resultado.datos.origen_ia
          ? "IA (Ollama)"
          : "base determinista";
        setEstadoPlantillaPorId((previo) => ({
          ...previo,
          [id]: {
            ok: true,
            mensaje: `Plantilla "${codigo}" guardada en Plantillas/ usando ${motor}.`,
          },
        }));
      } else {
        setEstadoPlantillaPorId((previo) => ({
          ...previo,
          [id]: {
            ok: false,
            mensaje: resultado.error,
          },
        }));
      }
    } finally {
      setCreandoPlantillaId(null);
    }
  }

  function placeholderOrigen(tipoActual: TipoReferente): string {
    if (tipoActual === "local") return "C:\\Proyectos\\Referente";
    if (tipoActual === "git") return "https://github.com/usuario/repo.git";
    return "https://ejemplo.com";
  }

  function etiquetaOrigen(tipoActual: TipoReferente): string {
    if (tipoActual === "local") return "Ruta local";
    if (tipoActual === "git") return "URL repositorio (.git)";
    return "Direccion URL web";
  }

  return (
    <div className="rejilla-dos">
      <form className="panel-oscuro" onSubmit={manejarEnvio}>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "8px",
            paddingBottom: "12px",
            borderBottom: "var(--borde-oscuro)",
            marginBottom: "16px",
          }}
        >
          <Plus size={16} color="#F9AFED" />
          <strong style={{ fontSize: "14px" }}>Registrar referente web</strong>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="ref-nombre">
              Nombre del referente
            </label>
            <input
              id="ref-nombre"
              className="campo-entrada"
              placeholder="Ej. Linear Design System"
              value={nombre}
              onChange={(evento) => setNombre(evento.target.value)}
              required
            />
          </div>

          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="ref-tipo">
              Tipo de origen
            </label>
            <select
              id="ref-tipo"
              className="campo-select"
              value={tipo}
              onChange={(evento) => setTipo(evento.target.value as TipoReferente)}
            >
              <option value="web">Web (URL)</option>
              <option value="git">Git (.git)</option>
              <option value="local">Local (carpeta)</option>
            </select>
          </div>

          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="ref-origen">
              {etiquetaOrigen(tipo)}
            </label>
            <input
              id="ref-origen"
              className="campo-entrada"
              placeholder={placeholderOrigen(tipo)}
              value={origen}
              onChange={(evento) => setOrigen(evento.target.value)}
              required
            />
          </div>

          <button type="submit" className="boton-primario" disabled={enviando}>
            <Plus size={15} />
            <span>{enviando ? "Guardando..." : "Agregar referente"}</span>
          </button>

          {errorRegistro && (
            <div role="alert" style={{ fontSize: "12px", color: "#F9AFED" }}>
              {errorRegistro}
            </div>
          )}

          <div
            style={{
              padding: "10px 12px",
              borderRadius: "var(--radio-control)",
              border: "var(--borde-oscuro)",
              background: "rgba(3, 39, 135, 0.22)",
              fontSize: "12px",
              color: "var(--color-texto-frio)",
              display: "flex",
              alignItems: "center",
              gap: "8px",
            }}
          >
            <Cpu size={15} color="#7090E8" />
            <span>
              Extraccion de ADN visual (colores, fuentes y patrones) y generacion de
              plantillas locales.
            </span>
          </div>
        </div>
      </form>

      <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
        {error && (
          <div role="alert" className="panel-oscuro" style={{ fontSize: "12.5px", color: "#F9AFED" }}>
            {error}
          </div>
        )}
        {cargando ? (
          <div className="panel-oscuro">Cargando referentes...</div>
        ) : referentes.length === 0 ? (
          <div className="panel-oscuro">No hay referentes registrados todavia.</div>
        ) : (
          <div className="lista-tarjetas">
            {referentes.map((ref) => {
              const colores = ref.resumen?.colores ?? ref.paleta ?? [];
              const fuentes = ref.resumen?.fuentes ?? ref.tipografia ?? [];
              const patrones = ref.resumen?.patrones ?? ref.patrones ?? [];
              const estadoPlantilla = estadoPlantillaPorId[ref.id];

              return (
                <article
                  key={ref.id}
                  className="panel-oscuro"
                  style={{ display: "flex", flexDirection: "column", gap: "12px" }}
                >
                  <div
                    style={{
                      display: "flex",
                      alignItems: "flex-start",
                      justifyContent: "space-between",
                      gap: "10px",
                    }}
                  >
                    <div>
                      <h3 style={{ margin: 0, fontSize: "16px", fontWeight: 700 }}>
                        {ref.nombre}
                      </h3>
                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: "6px",
                          marginTop: "4px",
                          fontSize: "12px",
                          color: "var(--color-texto-frio)",
                          wordBreak: "break-all",
                        }}
                      >
                        {ref.tipo === "local" ? (
                          <FolderOpen size={13} />
                        ) : ref.tipo === "git" ? (
                          <GitBranch size={13} />
                        ) : (
                          <Globe size={13} />
                        )}
                        <span>{ref.origen}</span>
                      </div>
                    </div>

                    {ref.estado && (
                      <span
                        className={`pildora-estado ${
                          ref.estado === "analizado" ? "en-linea" : "offline"
                        }`}
                      >
                        {ref.estado}
                      </span>
                    )}
                  </div>

                  <div>
                    <span className="campo-etiqueta">Colores hex extraidos</span>
                    <div
                      className="paleta-muestras"
                      style={{ marginTop: "6px", flexWrap: "wrap", gap: "8px" }}
                    >
                      {colores.length === 0 ? (
                        <span style={{ fontSize: "12px", color: "var(--color-texto-frio)" }}>
                          Sin colores analizados
                        </span>
                      ) : (
                        colores.map((hex, indice) => (
                          <span
                            key={`${indice}-${hex}`}
                            style={{
                              display: "inline-flex",
                              alignItems: "center",
                              gap: "6px",
                              padding: "3px 8px",
                              borderRadius: "var(--radio-control)",
                              border: "var(--borde-oscuro)",
                              background: "rgba(13, 4, 58, 0.45)",
                              fontFamily: "var(--fuente-mono)",
                              fontSize: "11px",
                            }}
                          >
                            <span
                              className="muestra-color"
                              style={{ backgroundColor: hex }}
                              title={hex}
                            />
                            <span>{hex}</span>
                          </span>
                        ))
                      )}
                    </div>
                  </div>

                  <div>
                    <span className="campo-etiqueta">Fuentes detectadas</span>
                    <div className="etiqueta-lista" style={{ marginTop: "6px" }}>
                      {fuentes.length === 0 ? (
                        <span style={{ fontSize: "12px", color: "var(--color-texto-frio)" }}>
                          Sin fuentes analizadas
                        </span>
                      ) : (
                        fuentes.map((tip, indice) => (
                          <span key={`${indice}-${tip}`} className="etiqueta-item">
                            {tip}
                          </span>
                        ))
                      )}
                    </div>
                  </div>

                  <div>
                    <span className="campo-etiqueta">Patrones</span>
                    <div className="etiqueta-lista" style={{ marginTop: "6px" }}>
                      {patrones.length === 0 ? (
                        <span style={{ fontSize: "12px", color: "var(--color-texto-frio)" }}>
                          Sin patrones analizados
                        </span>
                      ) : (
                        patrones.map((pat, indice) => (
                          <span key={`${indice}-${pat}`} className="etiqueta-item">
                            {pat}
                          </span>
                        ))
                      )}
                    </div>
                  </div>

                  {ref.resumen_ia && (
                    <p
                      style={{
                        margin: 0,
                        fontSize: "12.5px",
                        lineHeight: 1.45,
                        color: "var(--color-texto-frio)",
                      }}
                    >
                      {ref.resumen_ia}
                    </p>
                  )}

                  <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
                    <button
                      type="button"
                      className="boton-secundario"
                      disabled={analizandoId === ref.id || creandoPlantillaId === ref.id}
                      onClick={() => manejarAnalisis(ref.id)}
                    >
                      {analizandoId === ref.id ? (
                        <Loader2 size={14} />
                      ) : (
                        <Sparkles size={14} color="#F9AFED" />
                      )}
                      <span>
                        {analizandoId === ref.id ? "Analizando ADN..." : "Analizar ADN"}
                      </span>
                    </button>

                    <button
                      type="button"
                      className="boton-primario"
                      disabled={creandoPlantillaId === ref.id || analizandoId === ref.id}
                      onClick={() => manejarCrearPlantilla(ref.id)}
                    >
                      {creandoPlantillaId === ref.id ? (
                        <Loader2 size={14} />
                      ) : (
                        <LayoutTemplate size={14} />
                      )}
                      <span>
                        {creandoPlantillaId === ref.id
                          ? "Creando plantilla..."
                          : "Crear Plantilla"}
                      </span>
                    </button>
                  </div>

                  {estadoPlantilla && (
                    <div
                      role={estadoPlantilla.ok ? "status" : "alert"}
                      style={{
                        padding: "8px 10px",
                        borderRadius: "var(--radio-control)",
                        border: estadoPlantilla.ok
                          ? "1px solid rgba(112, 232, 168, 0.4)"
                          : "1px solid rgba(249, 175, 237, 0.45)",
                        background: estadoPlantilla.ok
                          ? "rgba(32, 111, 227, 0.14)"
                          : "rgba(249, 175, 237, 0.12)",
                        display: "flex",
                        alignItems: "flex-start",
                        gap: "8px",
                        fontSize: "12px",
                        color: estadoPlantilla.ok ? "inherit" : "#F9AFED",
                      }}
                    >
                      {estadoPlantilla.ok ? (
                        <CheckCircle2
                          size={14}
                          color="#70E8A8"
                          style={{ flexShrink: 0, marginTop: "1px" }}
                        />
                      ) : (
                        <AlertCircle
                          size={14}
                          style={{ flexShrink: 0, marginTop: "1px" }}
                        />
                      )}
                      <span>{estadoPlantilla.mensaje}</span>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
