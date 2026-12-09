import { useEffect, useState, type FormEvent } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Bot,
  CalendarDays,
  Kanban,
  Layers,
  Loader2,
  Plus,
  Trash2,
  Workflow,
} from "lucide-react";
import {
  obtenerEstadoOllama,
  obtenerEstadoPublicacion,
} from "../../Base/api";
import type {
  EstadoKanban,
  MapaCanalesPublicacion,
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
    fecha_programada?: string;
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
  const [fechaProgramada, setFechaProgramada] = useState("");
  const [vistaTablero, setVistaTablero] = useState<"kanban" | "calendario">("kanban");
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
  const [errorCanales, setErrorCanales] = useState<string | null>(null);

  async function cargarEstadoCanales() {
    setErrorCanales(null);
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
  }

  useEffect(() => {
    void cargarEstadoCanales();
  }, []);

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
        fecha_programada: fechaProgramada.trim(),
      });
      if (fallo) {
        setErrorTablero(fallo);
        return;
      }
      setExitoCrear(`Se creó «${titulo.trim()}» en la columna Ideas.`);
      setTitulo("");
      setDescripcion("");
      setFechaProgramada("");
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
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="flujos-fecha">
              Fecha programada (opcional)
            </label>
            <input
              id="flujos-fecha"
              type="date"
              className="campo-entrada"
              style={{ maxWidth: 220 }}
              value={fechaProgramada}
              onChange={(evento) => setFechaProgramada(evento.target.value)}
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
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="flujos-fecha">
              Fecha programada (opcional)
            </label>
            <input
              id="flujos-fecha"
              type="date"
              className="campo-entrada"
              style={{ maxWidth: 220 }}
              value={fechaProgramada}
              onChange={(evento) => setFechaProgramada(evento.target.value)}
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

      <Avanzado resumen="Automatización con n8n">
        <strong style={{ fontSize: "13px" }}>Plantilla n8n_flujo_base</strong>
        <Ayuda>
          Punto de partida para crear automatizaciones en n8n que reaccionen a
          los cambios de tus tarjetas de Planificar.
        </Ayuda>
      </Avanzado>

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
          <div className="barra-acciones-linea">
            <div className="grupo-chips" role="tablist" aria-label="Vista de planificación">
              <button
                type="button"
                role="tab"
                aria-selected={vistaTablero === "kanban"}
                className={`chip-formato ${vistaTablero === "kanban" ? "activo" : ""}`}
                onClick={() => setVistaTablero("kanban")}
              >
                <Kanban size={13} />
                <span>Tablero Kanban</span>
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={vistaTablero === "calendario"}
                className={`chip-formato ${vistaTablero === "calendario" ? "activo" : ""}`}
                onClick={() => setVistaTablero("calendario")}
              >
                <CalendarDays size={13} />
                <span>Calendario editorial</span>
              </button>
            </div>
          </div>

          {vistaTablero === "calendario" ? (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 12 }}>
              {Array.from(
                tareas.reduce((mapa, tarea) => {
                  const clave = tarea.fecha_programada?.trim() || "Sin fecha";
                  const lista = mapa.get(clave) ?? [];
                  lista.push(tarea);
                  mapa.set(clave, lista);
                  return mapa;
                }, new Map<string, TareaFlujo[]>())
              )
                .sort(([a], [b]) => a.localeCompare(b))
                .map(([fecha, items]) => (
                  <section key={fecha} className="columna-kanban">
                    <header className="cabecera-columna">
                      <span>{fecha}</span>
                      <span>{items.length}</span>
                    </header>
                    {items.map((t) => (
                      <article key={t.id} className="tarjeta-kanban">
                        <h4 className="tarjeta-kanban-titulo">{t.titulo}</h4>
                        <span className="etiqueta-item">{t.estado}</span>
                      </article>
                    ))}
                  </section>
                ))}
            </div>
          ) : (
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
          )}
        </>
      )}
    </div>
  );
}
