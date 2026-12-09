import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Loader2, RefreshCw, Scissors } from "lucide-react";
import { obtenerEstadoMultimedia, procesarClipVertical } from "../../Base/api";
import { Avanzado, Aviso, Ayuda, Paso } from "../../Base/componentes";
import type {
  EncuadreClip,
  EstadoMultimedia,
  ModeloWhisper,
  RespuestaProcesarClipVertical,
  SaludServidor,
} from "../../Base/tipos";
import "./medialab.css";

interface PropsMediaLab {
  salud: SaludServidor;
}

const IDIOMAS: { codigo: string; nombre: string }[] = [
  { codigo: "es", nombre: "Español" },
  { codigo: "en", nombre: "Inglés" },
  { codigo: "pt", nombre: "Portugués" },
  { codigo: "fr", nombre: "Francés" },
  { codigo: "it", nombre: "Italiano" },
  { codigo: "de", nombre: "Alemán" },
];

const NOMBRE_ENCUADRE: Record<EncuadreClip, string> = {
  rostro: "siguiendo la cara",
  centro: "centrado",
};

export function MediaLab({ salud }: PropsMediaLab) {
  const [idioma, setIdioma] = useState("es");
  const [encuadre, setEncuadre] = useState<EncuadreClip>("rostro");
  const [modelo, setModelo] = useState<ModeloWhisper>("small");
  const [estadoMedia, setEstadoMedia] = useState<EstadoMultimedia | null>(null);
  const [cargandoEstado, setCargandoEstado] = useState(true);
  const [errorEstado, setErrorEstado] = useState<string | null>(null);
  const [rutaVideo, setRutaVideo] = useState("");
  const [rutaPortada, setRutaPortada] = useState("");
  const [subtitulos, setSubtitulos] = useState(true);
  const [procesando, setProcesando] = useState(false);
  const [errorProceso, setErrorProceso] = useState<string | null>(null);
  const [resultado, setResultado] = useState<RespuestaProcesarClipVertical | null>(null);

  const cargarEstado = useCallback(async () => {
    setCargandoEstado(true);
    const res = await obtenerEstadoMultimedia();
    setEstadoMedia(res.ok ? res.datos : null);
    setErrorEstado(res.ok ? null : res.error);
    setCargandoEstado(false);
  }, []);

  useEffect(() => {
    void cargarEstado();
  }, [cargarEstado]);

  const motorGpu = estadoMedia?.motor_gpu_activo ?? salud.motor_gpu_activo ?? null;
  const faltaVideo = estadoMedia ? !estadoMedia.ffmpeg_disponible : false;
  const faltaSubtitulos = estadoMedia ? !estadoMedia.faster_whisper_disponible : false;
  const sinVideo = !rutaVideo.trim();
  const bloqueado = procesando || sinVideo || faltaVideo;
  const motivo = sinVideo
    ? "Primero elige tu vídeo en el paso 1."
    : faltaVideo
      ? "Falta el programa de vídeo en este equipo (mira el aviso de abajo)."
      : null;

  async function crear(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (bloqueado) return;
    setProcesando(true);
    setErrorProceso(null);
    setResultado(null);
    const res = await procesarClipVertical({
      ruta_video: rutaVideo.trim(),
      quemar_subtitulos: subtitulos,
      ruta_portada: rutaPortada.trim() ? rutaPortada.trim() : undefined,
      modelo_whisper: modelo,
      idioma,
      encuadre,
    });
    setProcesando(false);
    if (!res.ok) {
      setErrorProceso(res.error);
      return;
    }
    setResultado(res.datos);
  }

  return (
    <form
      onSubmit={(e) => void crear(e)}
      style={{ display: "flex", flexDirection: "column", gap: "16px" }}
    >
      <Paso numero={1} titulo="Elige tu vídeo" ayuda="Es el vídeo horizontal del que sacaremos un clip vertical para TikTok o Reels.">
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="media-ruta-video">
            Ruta del archivo de vídeo
          </label>
          <input
            id="media-ruta-video"
            className="campo-entrada"
            placeholder="C:\Videos\mi-clip.mp4"
            value={rutaVideo}
            onChange={(e) => setRutaVideo(e.target.value)}
            aria-describedby="media-ruta-ayuda"
          />
          <p id="media-ruta-ayuda" className="ayuda-campo">
            Escribe o pega la ruta del archivo, por ejemplo C:\Videos\mi-clip.mp4
          </p>
        </div>
      </Paso>

      <Paso numero={2} titulo="¿Cómo quieres recortarlo?" ayuda="El clip vertical es más estrecho que el vídeo original, así que hay que elegir qué parte se queda.">
        <div className="opciones-grandes" role="radiogroup" aria-label="Forma de recortar">
          <label className="opcion-grande">
            <input type="radio" name="encuadre" checked={encuadre === "rostro"} onChange={() => setEncuadre("rostro")} />
            <strong>Seguir la cara</strong>
            <span>El recorte se mueve para mantener a la persona siempre en pantalla.</span>
          </label>
          <label className="opcion-grande">
            <input type="radio" name="encuadre" checked={encuadre === "centro"} onChange={() => setEncuadre("centro")} />
            <strong>Centrado</strong>
            <span>Se queda con la parte central del vídeo, sin moverse.</span>
          </label>
        </div>
      </Paso>

      <Paso numero={3} titulo="¿Quieres subtítulos?" ayuda="Se escriben solos a partir de lo que se dice en el vídeo y se pegan sobre la imagen.">
        <label className="medialab-casilla" htmlFor="media-subtitulos">
          <input id="media-subtitulos" type="checkbox" checked={subtitulos} onChange={(e) => setSubtitulos(e.target.checked)} />
          <span>Sí, añadir subtítulos al clip</span>
        </label>
        {subtitulos && (
          <>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="media-idioma">
                ¿En qué idioma se habla en el vídeo?
              </label>
              <select id="media-idioma" className="campo-select" value={idioma} onChange={(e) => setIdioma(e.target.value)}>
                {IDIOMAS.map((i) => (
                  <option key={i.codigo} value={i.codigo}>
                    {i.nombre}
                  </option>
                ))}
              </select>
            </div>
            <Avanzado resumen="Calidad de la transcripción">
              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="media-modelo">
                  Tamaño del transcriptor
                </label>
                <select id="media-modelo" className="campo-select" value={modelo} onChange={(e) => setModelo(e.target.value as ModeloWhisper)}>
                  <option value="tiny">Mínimo (muy rápido)</option>
                  <option value="base">Pequeño (rápido)</option>
                  <option value="small">Mediano (equilibrado)</option>
                  <option value="medium">Grande (más preciso)</option>
                </select>
                <Ayuda>Más grande = más preciso pero más lento. Si dudas, deja «Mediano».</Ayuda>
              </div>
            </Avanzado>
            {faltaSubtitulos && (
              <Aviso tipo="alerta">
                Este equipo no tiene el programa que escribe los subtítulos. Puedes crear el clip sin subtítulos
                (desmarca la casilla) o pedir a quien instaló Map Studio que lo añada.
              </Aviso>
            )}
          </>
        )}
        <Avanzado resumen="Portada del clip (opcional)">
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="media-ruta-portada">
              Ruta de la imagen de portada
            </label>
            <input
              id="media-ruta-portada"
              className="campo-entrada"
              placeholder="C:\Imagenes\portada.png"
              value={rutaPortada}
              onChange={(e) => setRutaPortada(e.target.value)}
            />
            <Ayuda>Si la dejas vacía, el clip se crea sin portada.</Ayuda>
          </div>
        </Avanzado>
      </Paso>

      <Paso numero={4} titulo="Crea tu clip" ayuda="Puede tardar unos minutos según la duración del vídeo. No cierres esta ventana.">
        <div>
          <button type="submit" className="boton-primario" disabled={bloqueado} aria-describedby="media-motivo">
            {procesando ? <Loader2 size={15} /> : <Scissors size={15} />}
            <span>{procesando ? "Creando tu clip…" : "Crear mi clip vertical"}</span>
          </button>
          {motivo && (
            <p id="media-motivo" className="ayuda-campo">
              {motivo}
            </p>
          )}
        </div>

        {procesando && <Aviso tipo="info">Creando tu clip… puede tardar unos minutos.</Aviso>}

        {faltaVideo && (
          <Aviso tipo="alerta">
            Falta el programa de vídeo que necesita Map Studio para recortar. Instálalo (o pide ayuda a quien instaló
            Map Studio), reinicia la aplicación y vuelve a abrir esta pantalla.
          </Aviso>
        )}

        {errorProceso && (
          <div className="aviso aviso-alerta" role="alert">
            No se pudo crear el clip: {errorProceso}
            <br />
            Revisa que la ruta del vídeo esté bien escrita y que el archivo exista; luego inténtalo de nuevo.
          </div>
        )}

        {resultado && (
          <Aviso tipo="exito">
            <strong>Tu clip está listo</strong>
            {resultado.ruta_salida && (
              <p style={{ margin: "6px 0 0" }}>
                Lo encontrarás aquí: <code>{resultado.ruta_salida}</code>
              </p>
            )}
            {resultado.encuadre && (
              <p style={{ margin: "6px 0 0" }}>
                Recorte aplicado: {NOMBRE_ENCUADRE[resultado.encuadre] ?? resultado.encuadre}
                {resultado.nota_encuadre ? `. ${resultado.nota_encuadre}` : ""}
              </p>
            )}
          </Aviso>
        )}

        {resultado && (
          <Avanzado resumen="Detalles técnicos">
            {resultado.comando_ffmpeg && <pre className="medialab-codigo">{resultado.comando_ffmpeg}</pre>}
            <pre className="medialab-codigo">{JSON.stringify(resultado, null, 2)}</pre>
          </Avanzado>
        )}
      </Paso>

      <Avanzado resumen="Estado del equipo">
        <button
          type="button"
          className="boton-secundario"
          style={{ alignSelf: "flex-start" }}
          onClick={() => void cargarEstado()}
          disabled={cargandoEstado}
        >
          <RefreshCw size={14} />
          <span>{cargandoEstado ? "Comprobando…" : "Volver a comprobar"}</span>
        </button>
        {errorEstado && (
          <div className="aviso aviso-alerta" role="alert">
            No se pudo comprobar el equipo: {errorEstado}
          </div>
        )}
        {estadoMedia && (
          <ul className="medialab-lista">
            <li>La tarjeta gráfica está {motorGpu ? `ocupada con ${motorGpu}` : "libre"}.</li>
            <li>Programa de vídeo: {estadoMedia.ffmpeg_disponible ? "listo" : "falta"}.</li>
            <li>Programa de subtítulos: {estadoMedia.faster_whisper_disponible ? "listo" : "falta"}.</li>
          </ul>
        )}
      </Avanzado>
    </form>
  );
}
