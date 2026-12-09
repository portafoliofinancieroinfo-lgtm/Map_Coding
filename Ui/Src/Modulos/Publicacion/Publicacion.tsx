import { useEffect, useState, type FormEvent } from "react";
import { Film, Image as ImageIcon, Loader2, RefreshCw, Send } from "lucide-react";
import {
  enviarPublicacion,
  listarActivosDiseno,
  obtenerEstadoPublicacion,
} from "../../Base/api";
import type {
  ActivoExportado,
  CanalPublicacion,
  MapaCanalesPublicacion,
  RespuestaEnviarPublicacion,
} from "../../Base/tipos";
import { Avanzado, Aviso, Ayuda, Paso } from "../../Base/componentes";
import "../Flujos/flujos.css";

const CANALES_PUBLICACION: Array<{ id: CanalPublicacion; etiqueta: string }> = [
  { id: "facebook", etiqueta: "Facebook" },
  { id: "instagram", etiqueta: "Instagram" },
  { id: "whatsapp", etiqueta: "WhatsApp" },
  { id: "youtube", etiqueta: "YouTube" },
  { id: "tiktok", etiqueta: "TikTok" },
  { id: "n8n", etiqueta: "Automatización" },
];

export function Publicacion() {
  const [canalesEstado, setCanalesEstado] = useState<MapaCanalesPublicacion>({});
  const [cargandoCanales, setCargandoCanales] = useState(false);
  const [errorCanales, setErrorCanales] = useState<string | null>(null);
  const [canalPublicacion, setCanalPublicacion] =
    useState<CanalPublicacion>("facebook");
  const [tituloPublicacion, setTituloPublicacion] = useState("");
  const [copyPublicacion, setCopyPublicacion] = useState("");
  const [destinoPublicacion, setDestinoPublicacion] = useState("");
  const [archivoPublicacion, setArchivoPublicacion] = useState("");
  const [activos, setActivos] = useState<ActivoExportado[]>([]);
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
      const [res, resActivos] = await Promise.all([
        obtenerEstadoPublicacion(),
        listarActivosDiseno(),
      ]);
      if (res.ok) {
        setCanalesEstado(res.datos.canales);
      } else {
        setErrorCanales(res.error);
      }
      if (resActivos.ok) {
        setActivos(resActivos.datos);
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

  return (
    <form
      onSubmit={(e) => void manejarEnviarPublicacion(e)}
      style={{ display: "flex", flexDirection: "column", gap: "16px" }}
    >
      <Paso
        numero={1}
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
            {nombreCanal(canalPublicacion)} aún no está conectada, así que solo
            podrás hacer pruebas. Para publicar de verdad hay que conectar la
            cuenta en la configuración de la aplicación.
          </Aviso>
        )}
      </Paso>

      <Paso numero={2} titulo="Escribe el mensaje">
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="pub-titulo">
            Título
          </label>
          <input
            id="pub-titulo"
            className="campo-entrada"
            value={tituloPublicacion}
            disabled={enviandoPublicacion}
            onChange={(evento) => setTituloPublicacion(evento.target.value)}
            required
          />
        </div>
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="pub-texto">
            Texto del mensaje
          </label>
          <textarea
            id="pub-texto"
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
            <label className="campo-etiqueta" htmlFor="pub-destino">
              Número de teléfono del destinatario
            </label>
            <input
              id="pub-destino"
              className="campo-entrada"
              placeholder="Ej.: +34 600 000 000"
              value={destinoPublicacion}
              disabled={enviandoPublicacion}
              onChange={(evento) => setDestinoPublicacion(evento.target.value)}
            />
          </div>
        )}
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="pub-archivo">
            Archivo para acompañar el mensaje (opcional)
          </label>
          <input
            id="pub-archivo"
            className="campo-entrada"
            value={archivoPublicacion}
            disabled={enviandoPublicacion}
            onChange={(evento) => setArchivoPublicacion(evento.target.value)}
          />
          <Ayuda>
            El archivo debe estar en la carpeta de exportaciones de Map_Studio
            (png/jpg para imagen, mp4/mov para video).
          </Ayuda>
          {activos.length > 0 && (
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 6 }}>
              {activos.slice(0, 8).map((activo) => (
                <button
                  key={activo.nombre}
                  type="button"
                  className={`chip-formato ${archivoPublicacion === activo.ruta_archivo ? "activo" : ""}`}
                  onClick={() => setArchivoPublicacion(activo.ruta_archivo)}
                >
                  {activo.tipo === "video" ? <Film size={12} /> : <ImageIcon size={12} />}
                  <span>{activo.nombre}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      </Paso>

      <Paso
        numero={3}
        titulo="Revisa y envía"
        ayuda="Por defecto solo se hace una prueba: no se publica nada."
      >
        <label
          style={{ display: "flex", gap: "8px", alignItems: "center", fontSize: "13px" }}
          htmlFor="pub-modo-real"
        >
          <input
            id="pub-modo-real"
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
            htmlFor="pub-entiendo"
          >
            <input
              id="pub-entiendo"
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
            No se pudo completar: {errorPublicacion} No se ha publicado nada.
            Revisa los datos e inténtalo de nuevo.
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
                {nombreCanal(respuestaPublicacion.canal)}. No se publicó nada.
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
  );
}
