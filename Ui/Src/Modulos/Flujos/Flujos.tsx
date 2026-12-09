import { useEffect, useState, type FormEvent } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Bot,
  Layers,
  Loader2,
  Plus,
  RefreshCw,
  Send,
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
import { Avanzado, Aviso, Ayuda, Paso } from "../../Base/componentes";
import "./flujos.css";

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
  { id: "idea", titulo: "Ideas" },
  { id: "guion_ia", titulo: "Escribiendo con IA" },
  { id: "diseno", titulo: "Diseño" },
  { id: "aprobado", titulo: "Aprobado" },
  { id: "publicado", titulo: "Publicado" },
];

const CANALES_PUBLICACION: Array<{ id: CanalPublicacion; etiqueta: string }> = [
  { id: "facebook", etiqueta: "Facebook" },
  { id: "instagram", etiqueta: "Instagram" },
  { id: "whatsapp", etiqueta: "WhatsApp" },
  { id: "youtube", etiqueta: "YouTube" },
  { id: "tiktok", etiqueta: "TikTok" },
  { id: "n8n", etiqueta: "Automatización" },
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
  const [exitoCrear, setExitoCrear] = useState<string | null>(null);

  const [temaRepurposing, setTemaRepurposing] = useState("");
  const [webhookRepurposing, setWebhookRepurposing] = useState("");
  const [planificandoRepurposing, setPlanificandoRepurposing] = useState(false);
  const [mensajeRepurposing, setMensajeRepurposing] = useState<{
    tipo: "exito" | "alerta";
    texto: string;
  } | null>(null);
  const [eliminandoId, setEliminandoId] = useState<number | null>(null);
  const [confirmandoId, setConfirmandoId] = useState<number | null>(null);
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
  const [publicarDeVerdad, setPublicarDeVerdad] = useState(false);
  const [entiendePublicar, setEntiendePublicar] = useState(false);
  const [enviandoPublicacion, setEnviandoPublicacion] = useState(false);
  const [respuestaPublicacion, setRespuestaPublicacion] =
    useState<RespuestaEnviarPublicacion | null>(null);
  const [errorPublicacion, setErrorPublicacion] = useState<string | null>(null);

  const nombreCanal = (id: string) =>
    CANALES_PUBLICACION.find((c) => c.id === id)?.etiqueta ?? id;
  const canalConectado = Boolean(canalesEstado[canalPublicacion]?.configurado);
  const simular = !publicarDeVerdad;
  const faltaTexto = !tituloPublicacion.trim() || !copyPublicacion.trim();
  const motivoBloqueo = enviandoPublicacion
    ? null
    : faltaTexto
      ? "Escribe el título y el texto del mensaje (paso 2)."
      : publicarDeVerdad && !canalConectado
        ? `Falta conectar ${nombreCanal(canalPublicacion)}.`
        : publicarDeVerdad && !entiendePublicar
          ? "Marca la casilla de confirmación para publicar."
          : null;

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
    if (motivoBloqueo || enviandoPublicacion) {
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
        simular,
      });
      if (!res.ok) {
        setErrorPublicacion(res.error);
        return;
      }
      setRespuestaPublicacion(res.datos);
      setEntiendePublicar(false);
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
    setExitoCrear(null);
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
      setExitoCrear(`Se creó «${titulo.trim()}» en la columna Ideas.`);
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
          tipo: "alerta",
          texto:
            (resultado.error ?? "No se pudo preparar la pieza.") +
            " Revisa el tema e inténtalo de nuevo.",
        });
        return;
      }
      setTemaRepurposing("");
      setWebhookRepurposing("");
      setMensajeRepurposing({
        tipo: "exito",
        texto: `Listo: se crearon ${resultado.cantidad} tarjetas, una por cada red, en la columna Ideas.`,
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
      setConfirmandoId(null);
    }
  }

  async function manejarMover(tareaId: number, nuevoEstado: EstadoKanban) {
    setErrorTablero(null);
    setErrorTablero(await onMoverTarea(tareaId, nuevoEstado));
  }

  const n8nConectado = Boolean(canalesEstado.n8n?.configurado);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
      <div className="flujos-fila">
        <span
          className={`pildora-estado ${n8nConectado ? "en-linea" : "offline"}`}
        >
          <Workflow size={13} />
          <span>
            Automatizaciones:{" "}
            {errorCanales
              ? "no se pudo comprobar"
              : n8nConectado
                ? "conectadas"
                : "sin conectar"}
          </span>
        </span>
        <span
          className={`pildora-estado ${ollamaDisponible ? "en-linea" : "offline"}`}
        >
          <Bot size={13} />
          <span>
            Asistente de IA:{" "}
            {ollamaDisponible === null
              ? "comprobando…"
              : ollamaDisponible
                ? "disponible"
                : "se enciende solo cuando lo necesitas"}
          </span>
        </span>
      </div>

      <Paso
        numero={1}
        titulo="Apunta una idea"
        ayuda="Escribe un título y se añadirá a la columna «Ideas». Luego podrás avanzarla paso a paso."
      >
        <form
          onSubmit={manejarCrear}
          style={{ display: "flex", flexDirection: "column", gap: "10px" }}
        >
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="flujos-titulo">
              Título de la tarjeta
            </label>
            <input
              id="flujos-titulo"
              className="campo-entrada"
              placeholder="Ej.: Anuncio de la promoción de verano"
              value={titulo}
              onChange={(evento) => setTitulo(evento.target.value)}
              required
            />
          </div>
          <Avanzado resumen="Automatizaciones (opcional)">
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="flujos-descripcion">
                Descripción corta
              </label>
              <input
                id="flujos-descripcion"
                className="campo-entrada"
                value={descripcion}
                onChange={(evento) => setDescripcion(evento.target.value)}
              />
            </div>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="flujos-aviso-web">
                Dirección a la que avisar cuando la tarjeta cambie
              </label>
              <input
                id="flujos-aviso-web"
                className="campo-entrada"
                placeholder="https://…"
                value={webhookN8n}
                onChange={(evento) => setWebhookN8n(evento.target.value)}
              />
              <Ayuda>
                Déjala vacía si no usas automatizaciones. Si la rellenas, se
                enviará un aviso a esa dirección cada vez que la tarjeta cambie
                de columna.
              </Ayuda>
            </div>
          </Avanzado>
          <div className="flujos-fila">
            <button
              type="submit"
              className="boton-primario"
              disabled={creando || !titulo.trim()}
            >
              {creando ? <Loader2 size={15} /> : <Plus size={15} />}
              <span>{creando ? "Creando…" : "Crear tarjeta"}</span>
            </button>
            {!titulo.trim() && !creando && (
              <Ayuda>Escribe un título para poder crearla.</Ayuda>
            )}
          </div>
          {exitoCrear && <Aviso tipo="exito">{exitoCrear}</Aviso>}
        </form>
      </Paso>

      <section
        className="panel-oscuro"
        aria-label="Preparar una pieza para varias redes"
        style={{ display: "flex", flexDirection: "column", gap: "12px" }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <Layers size={16} color="#F9AFED" />
          <strong style={{ fontSize: "14px" }}>
            Preparar una pieza para varias redes
          </strong>
        </div>
        <Ayuda>
          Escribe un tema y se crearán 3 tarjetas, una por cada red, para que
          adaptes el mismo contenido a cada una.
        </Ayuda>
        <form
          onSubmit={manejarRepurposing}
          style={{ display: "flex", flexDirection: "column", gap: "10px" }}
        >
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="flujos-tema">
              Tema de la pieza
            </label>
            <input
              id="flujos-tema"
              className="campo-entrada"
              placeholder="Ej.: Lanzamiento de nuestra nueva colección"
              value={temaRepurposing}
              disabled={planificandoRepurposing}
              onChange={(evento) => setTemaRepurposing(evento.target.value)}
              required
            />
          </div>
          <Avanzado resumen="Automatizaciones (opcional)">
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="flujos-tema-aviso">
                Dirección a la que avisar cuando las tarjetas cambien
              </label>
              <input
                id="flujos-tema-aviso"
                className="campo-entrada"
                placeholder="https://…"
                value={webhookRepurposing}
                disabled={planificandoRepurposing}
                onChange={(evento) => setWebhookRepurposing(evento.target.value)}
              />
            </div>
          </Avanzado>
          <div className="flujos-fila">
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
                {planificandoRepurposing ? "Preparando…" : "Preparar 3 tarjetas"}
              </span>
            </button>
            {!temaRepurposing.trim() && !planificandoRepurposing && (
              <Ayuda>Escribe el tema para poder prepararlas.</Ayuda>
            )}
          </div>
        </form>
        {mensajeRepurposing && (
          <Aviso tipo={mensajeRepurposing.tipo}>{mensajeRepurposing.texto}</Aviso>
        )}
      </section>

      <section
        aria-label="Publicar"
        style={{ display: "flex", flexDirection: "column", gap: "14px" }}
      >
        <form
          onSubmit={manejarEnviarPublicacion}
          style={{ display: "flex", flexDirection: "column", gap: "14px" }}
        >
          <Paso
            numero={2}
            titulo="¿Dónde quieres publicar?"
            ayuda="Elige una red. Las marcadas como conectadas están listas para publicar de verdad."
          >
            <div className="flujos-canales" role="radiogroup" aria-label="Red">
              {CANALES_PUBLICACION.map((canal) => {
                const conectado = Boolean(canalesEstado[canal.id]?.configurado);
                return (
                  <label
                    key={canal.id}
                    className="flujos-canal"
                    data-activo={canalPublicacion === canal.id}
                  >
                    <input
                      type="radio"
                      name="canal-publicacion"
                      value={canal.id}
                      checked={canalPublicacion === canal.id}
                      disabled={enviandoPublicacion}
                      onChange={() => setCanalPublicacion(canal.id)}
                    />
                    <span>{canal.etiqueta}</span>
                    <span
                      className={`pildora-estado ${conectado ? "en-linea" : "offline"}`}
                    >
                      {conectado ? "Conectada" : "Sin conectar"}
                    </span>
                  </label>
                );
              })}
            </div>
            <div className="flujos-fila">
              <button
                type="button"
                className="boton-secundario"
                disabled={cargandoCanales}
                onClick={() => {
                  void cargarEstadoCanales();
                }}
              >
                {cargandoCanales ? <Loader2 size={13} /> : <RefreshCw size={13} />}
                <span>
                  {cargandoCanales ? "Comprobando…" : "Volver a comprobar conexiones"}
                </span>
              </button>
            </div>
            {errorCanales && (
              <Aviso tipo="alerta">
                No se pudo comprobar qué redes están conectadas: {errorCanales}{" "}
                Pulsa «Volver a comprobar conexiones» o revisa que la aplicación
                esté en marcha.
              </Aviso>
            )}
            {!errorCanales && !cargandoCanales && !canalConectado && (
              <Aviso tipo="info">
                {nombreCanal(canalPublicacion)} aún no está conectada, así que
                solo podrás hacer pruebas. Para publicar de verdad hay que
                conectar la cuenta en la configuración de la aplicación.
              </Aviso>
            )}
          </Paso>

          <Paso numero={3} titulo="Escribe el mensaje">
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="flujos-pub-titulo">
                Título
              </label>
              <input
                id="flujos-pub-titulo"
                className="campo-entrada"
                value={tituloPublicacion}
                disabled={enviandoPublicacion}
                onChange={(evento) => setTituloPublicacion(evento.target.value)}
                required
              />
            </div>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="flujos-pub-texto">
                Texto del mensaje
              </label>
              <textarea
                id="flujos-pub-texto"
                className="campo-entrada"
                rows={4}
                value={copyPublicacion}
                disabled={enviandoPublicacion}
                onChange={(evento) => setCopyPublicacion(evento.target.value)}
                required
              />
            </div>
            {canalPublicacion === "whatsapp" && (
              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="flujos-pub-destino">
                  Número de teléfono del destinatario
                </label>
                <input
                  id="flujos-pub-destino"
                  className="campo-entrada"
                  placeholder="Ej.: +34 600 000 000"
                  value={destinoPublicacion}
                  disabled={enviandoPublicacion}
                  onChange={(evento) => setDestinoPublicacion(evento.target.value)}
                />
              </div>
            )}
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="flujos-pub-archivo">
                Archivo para acompañar el mensaje (opcional)
              </label>
              <input
                id="flujos-pub-archivo"
                className="campo-entrada"
                value={archivoPublicacion}
                disabled={enviandoPublicacion}
                onChange={(evento) => setArchivoPublicacion(evento.target.value)}
              />
              <Ayuda>
                El archivo debe estar en la carpeta de exportaciones de
                Map_Studio (png/jpg para imagen, mp4/mov para video).
              </Ayuda>
            </div>
          </Paso>

          <Paso
            numero={4}
            titulo="Revisa y envía"
            ayuda="Por defecto solo se hace una prueba: no se publica nada."
          >
            <label
              style={{ display: "flex", gap: "8px", alignItems: "center", fontSize: "13px" }}
              htmlFor="flujos-modo-real"
            >
              <input
                id="flujos-modo-real"
                type="checkbox"
                checked={publicarDeVerdad}
                disabled={enviandoPublicacion}
                onChange={(evento) => {
                  setPublicarDeVerdad(evento.target.checked);
                  setEntiendePublicar(false);
                }}
              />
              <span>Quiero publicar de verdad (en vez de probar)</span>
            </label>
            {publicarDeVerdad && (
              <label
                style={{ display: "flex", gap: "8px", alignItems: "center", fontSize: "13px" }}
                htmlFor="flujos-entiendo"
              >
                <input
                  id="flujos-entiendo"
                  type="checkbox"
                  checked={entiendePublicar}
                  disabled={enviandoPublicacion}
                  onChange={(evento) => setEntiendePublicar(evento.target.checked)}
                />
                <span>Entiendo que esto se publicará de verdad</span>
              </label>
            )}
            <div className="flujos-fila">
              <button
                type="submit"
                className="boton-primario"
                disabled={enviandoPublicacion || motivoBloqueo !== null}
              >
                {enviandoPublicacion ? <Loader2 size={15} /> : <Send size={15} />}
                <span>
                  {enviandoPublicacion
                    ? simular
                      ? "Probando…"
                      : "Publicando…"
                    : simular
                      ? "Probar"
                      : "Publicar ahora"}
                </span>
              </button>
              {motivoBloqueo && <Ayuda>{motivoBloqueo}</Ayuda>}
            </div>

            {errorPublicacion && (
              <Aviso tipo="alerta">
                No se pudo completar: {errorPublicacion} No se ha publicado
                nada. Revisa los datos e inténtalo de nuevo.
              </Aviso>
            )}

            {respuestaPublicacion && (
              <>
                {respuestaPublicacion.enviado ? (
                  <Aviso tipo="exito">
                    Se publicó en {nombreCanal(respuestaPublicacion.canal)}.
                    {respuestaPublicacion.detalle
                      ? ` ${respuestaPublicacion.detalle}`
                      : ""}
                  </Aviso>
                ) : respuestaPublicacion.estado === "simulado" ? (
                  <Aviso tipo="exito">
                    Prueba correcta: así se vería en{" "}
                    {nombreCanal(respuestaPublicacion.canal)}. No se publicó
                    nada.
                    <pre className="flujos-vista">
                      {tituloPublicacion}
                      {"\n\n"}
                      {copyPublicacion}
                    </pre>
                  </Aviso>
                ) : (
                  <Aviso tipo="alerta">
                    No se envió porque falta conectar{" "}
                    {nombreCanal(respuestaPublicacion.canal)} o algo falló.
                    {respuestaPublicacion.detalle
                      ? ` ${respuestaPublicacion.detalle}`
                      : ""}
                  </Aviso>
                )}
                <Avanzado resumen="Ver detalles técnicos">
                  <pre className="flujos-json">
                    {JSON.stringify(respuestaPublicacion, null, 2)}
                  </pre>
                </Avanzado>
              </>
            )}
          </Paso>
        </form>
      </section>

      {(error || errorTablero) && (
        <Aviso tipo="alerta">
          {errorTablero ?? error} Inténtalo de nuevo; si sigue fallando,
          recarga la página.
        </Aviso>
      )}

      {cargando ? (
        <Aviso tipo="info">
          <Loader2 size={14} /> Cargando tus tarjetas…
        </Aviso>
      ) : (
        <>
          {tareas.length === 0 && (
            <Aviso tipo="info">
              Aún no tienes tarjetas. Escribe un título en el paso 1 y pulsa
              «Crear tarjeta».
            </Aviso>
          )}
          <div className="tablero-kanban">
            {COLUMNAS.map((columna, indiceColumna) => {
              const tarjetas = tareas.filter((t) => t.estado === columna.id);
              const anterior =
                indiceColumna > 0 ? COLUMNAS[indiceColumna - 1] : null;
              const siguiente =
                indiceColumna < COLUMNAS.length - 1
                  ? COLUMNAS[indiceColumna + 1]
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

                      {confirmandoId === tarea.id ? (
                        <div className="flujos-confirmar" role="alertdialog" aria-label="Confirmar borrado">
                          <span>
                            ¿Borrar «{tarea.titulo}»? No se puede deshacer.
                          </span>
                          <div className="flujos-fila">
                            <button
                              type="button"
                              className="boton-primario"
                              disabled={eliminandoId === tarea.id}
                              onClick={() => void manejarEliminar(tarea.id)}
                            >
                              {eliminandoId === tarea.id ? (
                                <Loader2 size={13} />
                              ) : (
                                <Trash2 size={13} />
                              )}
                              <span>
                                {eliminandoId === tarea.id ? "Borrando…" : "Sí, borrar"}
                              </span>
                            </button>
                            <button
                              type="button"
                              className="boton-secundario"
                              disabled={eliminandoId === tarea.id}
                              onClick={() => setConfirmandoId(null)}
                            >
                              <span>No, conservar</span>
                            </button>
                          </div>
                        </div>
                      ) : (
                        <div
                          style={{
                            display: "flex",
                            flexWrap: "wrap",
                            gap: "4px",
                            paddingTop: "6px",
                            borderTop: "var(--borde-oscuro)",
                          }}
                        >
                          {anterior && (
                            <button
                              type="button"
                              className="boton-secundario"
                              style={{ padding: "5px 8px" }}
                              title={`Devolver a ${anterior.titulo}`}
                              aria-label={`Devolver «${tarea.titulo}» a ${anterior.titulo}`}
                              onClick={() => void manejarMover(tarea.id, anterior.id)}
                            >
                              <ArrowLeft size={13} />
                            </button>
                          )}
                          {siguiente && (
                            <button
                              type="button"
                              className="boton-primario"
                              style={{ padding: "5px 8px" }}
                              title={`Pasar a ${siguiente.titulo}`}
                              aria-label={`Pasar «${tarea.titulo}» a ${siguiente.titulo}`}
                              onClick={() => void manejarMover(tarea.id, siguiente.id)}
                            >
                              <ArrowRight size={13} />
                            </button>
                          )}
                          <button
                            type="button"
                            className="boton-secundario"
                            style={{ padding: "5px 8px" }}
                            title="Borrar tarjeta"
                            aria-label={`Borrar «${tarea.titulo}»`}
                            onClick={() => setConfirmandoId(tarea.id)}
                          >
                            <Trash2 size={13} />
                          </button>
                        </div>
                      )}
                    </article>
                  ))}
                </section>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}
