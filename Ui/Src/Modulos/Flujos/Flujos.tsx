import { useEffect, useState, type FormEvent } from "react";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Bot,
  CheckCircle2,
  Layers,
  Loader2,
  Plus,
  RefreshCw,
  Send,
  Share2,
  Trash2,
  Workflow,
} from "lucide-react";
import {
  enviarPublicacion,
  obtenerEstadoOllama,
  obtenerEstadoPublicacion,
} from "../../Base/api";
import type {
  CanalPublicacion,
  EstadoKanban,
  MapaCanalesPublicacion,
  RespuestaEnviarPublicacion,
  TareaFlujo,
} from "../../Base/tipos";

interface PropsFlujos {
  tareas: TareaFlujo[];
  cargando: boolean;
  error: string | null;
  onCrearTarea: (entrada: {
    titulo: string;
    descripcion: string;
    estado: EstadoKanban;
    prioridad: number;
    webhook_n8n: string;
  }) => Promise<string | null>;
  onMoverTarea: (
    tareaId: number,
    nuevoEstado: EstadoKanban
  ) => Promise<string | null>;
  onEliminarTarea: (tareaId: number) => Promise<string | null>;
  onPlanificarRepurposing: (entrada: {
    tema: string;
    canales?: string[];
    webhook_n8n?: string;
  }) => Promise<{
    ok: boolean;
    cantidad: number;
    error: string | null;
  }>;
}

const COLUMNAS: Array<{ id: EstadoKanban; titulo: string }> = [
  { id: "idea", titulo: "Idea" },
  { id: "guion_ia", titulo: "Guion IA" },
  { id: "diseno", titulo: "Diseno" },
  { id: "aprobado", titulo: "Aprobado" },
  { id: "publicado", titulo: "Publicado" },
];

const CANALES_PUBLICACION: Array<{ id: CanalPublicacion; etiqueta: string }> = [
  { id: "facebook", etiqueta: "Facebook" },
  { id: "instagram", etiqueta: "Instagram" },
  { id: "whatsapp", etiqueta: "WhatsApp" },
  { id: "youtube", etiqueta: "YouTube" },
  { id: "tiktok", etiqueta: "TikTok" },
  { id: "n8n", etiqueta: "n8n" },
];

export function Flujos({
  tareas,
  cargando,
  error,
  onCrearTarea,
  onMoverTarea,
  onEliminarTarea,
  onPlanificarRepurposing,
}: PropsFlujos) {
  const [titulo, setTitulo] = useState("");
  const [descripcion, setDescripcion] = useState("");
  const [webhookN8n, setWebhookN8n] = useState("");
  const [creando, setCreando] = useState(false);

  const [temaRepurposing, setTemaRepurposing] = useState("");
  const [webhookRepurposing, setWebhookRepurposing] = useState("");
  const [planificandoRepurposing, setPlanificandoRepurposing] = useState(false);
  const [mensajeRepurposing, setMensajeRepurposing] = useState<{
    tipo: "ok" | "error";
    texto: string;
  } | null>(null);
  const [eliminandoId, setEliminandoId] = useState<number | null>(null);
  const [errorTablero, setErrorTablero] = useState<string | null>(null);
  const [ollamaDisponible, setOllamaDisponible] = useState<boolean | null>(null);

  const [canalesEstado, setCanalesEstado] = useState<MapaCanalesPublicacion>({});
  const [cargandoCanales, setCargandoCanales] = useState(false);
  const [errorCanales, setErrorCanales] = useState<string | null>(null);
  const [canalPublicacion, setCanalPublicacion] =
    useState<CanalPublicacion>("facebook");
  const [tituloPublicacion, setTituloPublicacion] = useState("");
  const [copyPublicacion, setCopyPublicacion] = useState("");
  const [destinoPublicacion, setDestinoPublicacion] = useState("");
  const [archivoPublicacion, setArchivoPublicacion] = useState("");
  const [modoSimulacion, setModoSimulacion] = useState(true);
  const [enviandoPublicacion, setEnviandoPublicacion] = useState(false);
  const [respuestaPublicacion, setRespuestaPublicacion] =
    useState<RespuestaEnviarPublicacion | null>(null);
  const [errorPublicacion, setErrorPublicacion] = useState<string | null>(null);

  async function cargarEstadoCanales() {
    setCargandoCanales(true);
    setErrorCanales(null);
    try {
      const [res, ollama] = await Promise.all([
        obtenerEstadoPublicacion(),
        obtenerEstadoOllama(),
      ]);
      setOllamaDisponible(ollama.ok && ollama.datos.disponible);
      if (res.ok) {
        setCanalesEstado(res.datos.canales);
      } else {
        setErrorCanales(res.error);
      }
    } finally {
      setCargandoCanales(false);
    }
  }

  useEffect(() => {
    void cargarEstadoCanales();
  }, []);

  async function manejarEnviarPublicacion(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (!tituloPublicacion.trim() || !copyPublicacion.trim()) {
      return;
    }
    setEnviandoPublicacion(true);
    setErrorPublicacion(null);
    setRespuestaPublicacion(null);
    try {
      const res = await enviarPublicacion({
        canal: canalPublicacion,
        titulo: tituloPublicacion,
        copy: copyPublicacion,
        destino: destinoPublicacion.trim() || undefined,
        ruta_archivo: archivoPublicacion.trim() || undefined,
        simular: modoSimulacion,
      });
      if (!res.ok) {
        setErrorPublicacion(res.error);
        return;
      }
      setRespuestaPublicacion(res.datos);
    } finally {
      setEnviandoPublicacion(false);
    }
  }

  async function manejarCrear(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (!titulo.trim()) {
      return;
    }
    setCreando(true);
    setErrorTablero(null);
    try {
      const fallo = await onCrearTarea({
        titulo: titulo.trim(),
        descripcion: descripcion.trim(),
        estado: "idea",
        prioridad: 2,
        webhook_n8n: webhookN8n.trim(),
      });
      if (fallo) {
        setErrorTablero(fallo);
        return;
      }
      setTitulo("");
      setDescripcion("");
      setWebhookN8n("");
    } finally {
      setCreando(false);
    }
  }

  async function manejarRepurposing(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (!temaRepurposing.trim()) {
      return;
    }
    setPlanificandoRepurposing(true);
    setMensajeRepurposing(null);
    try {
      const resultado = await onPlanificarRepurposing({
        tema: temaRepurposing.trim(),
        webhook_n8n: webhookRepurposing.trim() || undefined,
      });
      if (!resultado.ok) {
        setMensajeRepurposing({
          tipo: "error",
          texto: resultado.error ?? "No se pudo planificar el repurposing.",
        });
        return;
      }
      setTemaRepurposing("");
      setWebhookRepurposing("");
      setMensajeRepurposing({
        tipo: "ok",
        texto: `Repurposing completado: ${resultado.cantidad} tarjetas creadas en el Kanban.`,
      });
    } finally {
      setPlanificandoRepurposing(false);
    }
  }

  async function manejarEliminar(tareaId: number) {
    setEliminandoId(tareaId);
    setErrorTablero(null);
    try {
      setErrorTablero(await onEliminarTarea(tareaId));
    } finally {
      setEliminandoId(null);
    }
  }

  async function manejarMover(tareaId: number, nuevoEstado: EstadoKanban) {
    setErrorTablero(null);
    setErrorTablero(await onMoverTarea(tareaId, nuevoEstado));
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
      <div
        className="panel-oscuro"
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "14px",
        }}
      >
        <div style={{ display: "flex", flexWrap: "wrap", gap: "10px" }}>
          <span
            className={`pildora-estado ${
              canalesEstado.n8n?.configurado ? "en-linea" : "offline"
            }`}
          >
            <Workflow size={13} />
            <span>
              n8n:{" "}
              {errorCanales
                ? "sin datos"
                : canalesEstado.n8n?.configurado
                  ? "configurado"
                  : "sin configurar"}
            </span>
          </span>
          <span
            className={`pildora-estado ${ollamaDisponible ? "en-linea" : "offline"}`}
          >
            <Bot size={13} />
            <span>
              Ollama:{" "}
              {ollamaDisponible === null
                ? "comprobando..."
                : ollamaDisponible
                  ? "conectado"
                  : "no disponible"}
            </span>
          </span>
        </div>

        <form
          onSubmit={manejarCrear}
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: "8px",
            flex: "1 1 420px",
            justifyContent: "flex-end",
          }}
        >
          <input
            className="campo-entrada"
            style={{ maxWidth: "220px" }}
            aria-label="Nueva pieza o tarea"
            placeholder="Nueva pieza o tarea..."
            value={titulo}
            onChange={(evento) => setTitulo(evento.target.value)}
            required
          />
          <input
            className="campo-entrada"
            style={{ maxWidth: "210px" }}
            aria-label="Descripcion corta"
            placeholder="Descripcion corta"
            value={descripcion}
            onChange={(evento) => setDescripcion(evento.target.value)}
          />
          <input
            className="campo-entrada"
            style={{ maxWidth: "180px" }}
            aria-label="Webhook n8n (opcional)"
            placeholder="Webhook n8n (opcional)"
            value={webhookN8n}
            onChange={(evento) => setWebhookN8n(evento.target.value)}
          />
          <button type="submit" className="boton-primario" disabled={creando}>
            <Plus size={15} />
            <span>{creando ? "Creando..." : "Crear tarjeta"}</span>
          </button>
        </form>
      </div>

      <section
        className="panel-oscuro"
        aria-label="Repurposing 1 pieza a 3 canales"
        style={{
          display: "flex",
          flexDirection: "column",
          gap: "12px",
          borderColor: "rgba(112, 144, 232, 0.35)",
        }}
      >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "10px",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <Layers size={16} color="#F9AFED" />
            <strong style={{ fontSize: "14px" }}>
              Repurposing (1 pieza -&gt; 3 canales)
            </strong>
          </div>
          <span
            style={{
              fontFamily: "var(--fuente-mono)",
              fontSize: "11px",
              color: "var(--color-texto-frio)",
            }}
          >
            Genera 3 tarjetas automaticas en el tablero
          </span>
        </div>

        <form
          onSubmit={manejarRepurposing}
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: "8px",
          }}
        >
          <input
            className="campo-entrada"
            style={{ flex: "2 1 260px" }}
            aria-label="Tema central de la pieza"
            placeholder="Tema central de la pieza (ej. Lanzamiento Map_Studio Fase 3)"
            value={temaRepurposing}
            disabled={planificandoRepurposing}
            onChange={(evento) => setTemaRepurposing(evento.target.value)}
            required
          />
          <input
            className="campo-entrada"
            style={{ flex: "1 1 200px" }}
            aria-label="Webhook n8n (opcional)"
            placeholder="Webhook n8n (opcional)"
            value={webhookRepurposing}
            disabled={planificandoRepurposing}
            onChange={(evento) => setWebhookRepurposing(evento.target.value)}
          />
          <button
            type="submit"
            className="boton-primario"
            disabled={planificandoRepurposing || !temaRepurposing.trim()}
          >
            {planificandoRepurposing ? (
              <Loader2 size={15} />
            ) : (
              <Layers size={15} />
            )}
            <span>
              {planificandoRepurposing
                ? "Planificando..."
                : "Planificar 3 canales"}
            </span>
          </button>
        </form>

        {mensajeRepurposing && (
          <div
            role={mensajeRepurposing.tipo === "error" ? "alert" : "status"}
            style={{
              display: "flex",
              alignItems: "center",
              gap: "8px",
              padding: "8px 10px",
              borderRadius: "var(--radio-control)",
              border:
                mensajeRepurposing.tipo === "error"
                  ? "1px solid rgba(249, 175, 237, 0.45)"
                  : "1px solid rgba(112, 232, 168, 0.4)",
              background:
                mensajeRepurposing.tipo === "error"
                  ? "rgba(249, 175, 237, 0.12)"
                  : "rgba(32, 111, 227, 0.14)",
              fontSize: "12px",
              color:
                mensajeRepurposing.tipo === "error"
                  ? "#F9AFED"
                  : "var(--color-texto-claro)",
            }}
          >
            {mensajeRepurposing.tipo === "error" ? (
              <AlertCircle size={14} color="#F9AFED" />
            ) : (
              <CheckCircle2 size={14} color="#70E8A8" />
            )}
            <span>{mensajeRepurposing.texto}</span>
          </div>
        )}
      </section>

      <section
        className="panel-oscuro"
        aria-label="Publicacion Multi-Canal"
        style={{
          display: "flex",
          flexDirection: "column",
          gap: "12px",
          borderColor: "rgba(32, 111, 227, 0.4)",
        }}
      >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "10px",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <Share2 size={16} color="#7090E8" />
            <strong style={{ fontSize: "14px" }}>
              Publicacion Multi-Canal (Meta / YouTube / TikTok / n8n)
            </strong>
          </div>
          <button
            type="button"
            className="boton-secundario"
            style={{ padding: "5px 10px", fontSize: "12px" }}
            disabled={cargandoCanales}
            onClick={() => {
              void cargarEstadoCanales();
            }}
          >
            {cargandoCanales ? <Loader2 size={13} /> : <RefreshCw size={13} />}
            <span>Actualizar estado</span>
          </button>
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
          {CANALES_PUBLICACION.map((canal) => {
            const info = canalesEstado[canal.id];
            const configurado = Boolean(info?.configurado);
            return (
              <span
                key={canal.id}
                className={`pildora-estado ${
                  configurado ? "en-linea" : "offline"
                }`}
                title={
                  info?.metodo
                    ? `${canal.etiqueta} (${info.metodo})`
                    : `${canal.etiqueta}: revisar credenciales en .env`
                }
              >
                {configurado ? (
                  <CheckCircle2 size={12} />
                ) : (
                  <AlertCircle size={12} />
                )}
                <span>
                  {canal.etiqueta}:{" "}
                  {configurado ? "Configurado" : "Sin credenciales (.env)"}
                </span>
              </span>
            );
          })}
        </div>

        {errorCanales && (
          <div
            role="alert"
            style={{
              fontSize: "12px",
              color: "#F9AFED",
            }}
          >
            {errorCanales}
          </div>
        )}

        <form
          onSubmit={manejarEnviarPublicacion}
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "8px",
          }}
        >
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              gap: "8px",
            }}
          >
            <select
              className="campo-entrada"
              style={{ flex: "0 1 160px" }}
              aria-label="Canal de publicacion"
              value={canalPublicacion}
              disabled={enviandoPublicacion}
              onChange={(evento) =>
                setCanalPublicacion(evento.target.value as CanalPublicacion)
              }
            >
              {CANALES_PUBLICACION.map((canal) => (
                <option key={canal.id} value={canal.id}>
                  {canal.etiqueta}
                </option>
              ))}
            </select>
            <input
              className="campo-entrada"
              style={{ flex: "2 1 220px" }}
              aria-label="Titulo de la publicacion"
              placeholder="Titulo de la publicacion"
              value={tituloPublicacion}
              disabled={enviandoPublicacion}
              onChange={(evento) => setTituloPublicacion(evento.target.value)}
              required
            />
            <input
              className="campo-entrada"
              style={{ flex: "1 1 200px" }}
              aria-label="Destino opcional"
              placeholder="Destino opcional (ej. telefono WhatsApp)"
              value={destinoPublicacion}
              disabled={enviandoPublicacion}
              onChange={(evento) => setDestinoPublicacion(evento.target.value)}
            />
          </div>

          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              gap: "10px",
            }}
          >
            <input
              className="campo-entrada"
              style={{ flex: "3 1 320px" }}
              aria-label="Copy o descripcion para el canal"
              placeholder="Copy o descripcion para el canal..."
              value={copyPublicacion}
              disabled={enviandoPublicacion}
              onChange={(evento) => setCopyPublicacion(evento.target.value)}
              required
            />
            <label
              style={{
                display: "flex",
                alignItems: "center",
                gap: "6px",
                fontSize: "12px",
                color: "var(--color-texto-claro)",
                cursor: "pointer",
                userSelect: "none",
              }}
            >
              <input
                type="checkbox"
                checked={modoSimulacion}
                disabled={enviandoPublicacion}
                onChange={(evento) => setModoSimulacion(evento.target.checked)}
              />
              <span>Modo Simulacion</span>
            </label>
            <button
              type="submit"
              className="boton-primario"
              disabled={
                enviandoPublicacion ||
                !tituloPublicacion.trim() ||
                !copyPublicacion.trim()
              }
            >
              {enviandoPublicacion ? (
                <Loader2 size={15} />
              ) : (
                <Send size={15} />
              )}
              <span>
                {enviandoPublicacion ? "Enviando..." : "Enviar / Probar"}
              </span>
            </button>
          </div>

          <input
            className="campo-entrada"
            aria-label="Archivo a subir (ruta en Exportaciones)"
            placeholder="Archivo a subir (ruta en Exportaciones, opcional)"
            value={archivoPublicacion}
            disabled={enviandoPublicacion}
            onChange={(evento) => setArchivoPublicacion(evento.target.value)}
          />
          <span style={{ fontSize: "11px", color: "var(--color-texto-frio)" }}>
            El archivo debe estar en la carpeta de exportaciones de Map_Studio (png/jpg para imagen, mp4/mov para video)
          </span>
        </form>

        {errorPublicacion && (
          <div
            role="alert"
            style={{
              display: "flex",
              alignItems: "center",
              gap: "8px",
              padding: "8px 10px",
              borderRadius: "var(--radio-control)",
              border: "1px solid rgba(249, 175, 237, 0.45)",
              background: "rgba(249, 175, 237, 0.12)",
              fontSize: "12px",
              color: "#F9AFED",
            }}
          >
            <AlertCircle size={14} color="#F9AFED" />
            <span>{errorPublicacion}</span>
          </div>
        )}

        {respuestaPublicacion && (
          <div
            role="status"
            style={{
              display: "flex",
              flexDirection: "column",
              gap: "6px",
              padding: "10px",
              borderRadius: "var(--radio-control)",
              border: respuestaPublicacion.enviado
                ? "1px solid rgba(112, 232, 168, 0.4)"
                : "1px solid rgba(232, 184, 70, 0.5)",
              background: respuestaPublicacion.enviado
                ? "rgba(32, 111, 227, 0.14)"
                : "rgba(232, 184, 70, 0.12)",
              fontSize: "12px",
              color: "var(--color-texto-claro)",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              {respuestaPublicacion.enviado ? (
                <CheckCircle2 size={14} color="#70E8A8" />
              ) : (
                <AlertTriangle size={14} color="#E8B846" />
              )}
              <span>
                {!respuestaPublicacion.enviado &&
                  (respuestaPublicacion.estado === "simulado"
                    ? "Fue una simulacion: no se publico nada. "
                    : "No se publico. ")}
                Canal: <strong>{respuestaPublicacion.canal}</strong> | Estado:{" "}
                <strong>{respuestaPublicacion.estado}</strong> | Enviado:{" "}
                <strong>{respuestaPublicacion.enviado ? "Si" : "No"}</strong>
              </span>
            </div>
            {respuestaPublicacion.detalle && (
              <div style={{ color: "var(--color-texto-frio)" }}>
                {respuestaPublicacion.detalle}
              </div>
            )}
            {respuestaPublicacion.payload_previsto && (
              <pre
                style={{
                  margin: 0,
                  padding: "8px",
                  borderRadius: "6px",
                  background: "rgba(13, 4, 58, 0.75)",
                  border: "var(--borde-oscuro)",
                  fontFamily: "var(--fuente-mono)",
                  fontSize: "11px",
                  overflowX: "auto",
                }}
              >
                {JSON.stringify(respuestaPublicacion.payload_previsto, null, 2)}
              </pre>
            )}
          </div>
        )}
      </section>

      {(error || errorTablero) && (
        <div
          role="alert"
          className="panel-oscuro"
          style={{ fontSize: "12.5px", color: "#F9AFED" }}
        >
          {errorTablero ?? error}
        </div>
      )}

      {cargando ? (
        <div className="panel-oscuro">Cargando tablero Kanban...</div>
      ) : (
        <div className="tablero-kanban">
          {COLUMNAS.map((columna, indiceColumna) => {
            const tarjetas = tareas.filter((t) => t.estado === columna.id);
            const anterior = indiceColumna > 0 ? COLUMNAS[indiceColumna - 1].id : null;
            const siguiente =
              indiceColumna < COLUMNAS.length - 1
                ? COLUMNAS[indiceColumna + 1].id
                : null;

            return (
              <section key={columna.id} className="columna-kanban">
                <header className="cabecera-columna">
                  <span>{columna.titulo}</span>
                  <span
                    style={{
                      fontFamily: "var(--fuente-mono)",
                      color: "var(--color-acento-creativo)",
                    }}
                  >
                    {tarjetas.length}
                  </span>
                </header>

                {tarjetas.map((tarea) => (
                  <article key={tarea.id} className="tarjeta-kanban">
                    <h4 className="tarjeta-kanban-titulo">{tarea.titulo}</h4>
                    {tarea.descripcion && (
                      <p className="tarjeta-kanban-desc">{tarea.descripcion}</p>
                    )}

                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: "6px",
                        paddingTop: "6px",
                        borderTop: "var(--borde-oscuro)",
                      }}
                    >
                      <span
                        style={{
                          fontFamily: "var(--fuente-mono)",
                          fontSize: "11px",
                          color: "var(--color-acento-suave)",
                        }}
                      >
                        P{tarea.prioridad}
                      </span>

                      <div style={{ display: "flex", gap: "4px" }}>
                        {anterior && (
                          <button
                            type="button"
                            className="boton-secundario"
                            style={{ padding: "5px 8px" }}
                            title={`Mover a ${anterior}`}
                            onClick={() => void manejarMover(tarea.id, anterior)}
                          >
                            <ArrowLeft size={13} />
                          </button>
                        )}
                        {siguiente && (
                          <button
                            type="button"
                            className="boton-primario"
                            style={{ padding: "5px 8px" }}
                            title={`Avanzar a ${siguiente}`}
                            onClick={() => void manejarMover(tarea.id, siguiente)}
                          >
                            <ArrowRight size={13} />
                          </button>
                        )}
                        <button
                          type="button"
                          className="boton-secundario"
                          style={{ padding: "5px 8px" }}
                          title="Eliminar tarjeta"
                          aria-label={`Eliminar ${tarea.titulo}`}
                          disabled={eliminandoId === tarea.id}
                          onClick={() => {
                            void manejarEliminar(tarea.id);
                          }}
                        >
                          {eliminandoId === tarea.id ? (
                            <Loader2 size={13} />
                          ) : (
                            <Trash2 size={13} />
                          )}
                        </button>
                      </div>
                    </div>
                  </article>
                ))}
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}
