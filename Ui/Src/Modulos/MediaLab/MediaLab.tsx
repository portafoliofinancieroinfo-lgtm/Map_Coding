import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  Captions,
  CheckCircle2,
  Cpu,
  Film,
  Gauge,
  Loader2,
  Play,
  RefreshCw,
  Scissors,
  Terminal,
} from "lucide-react";
import {
  obtenerEstadoMultimedia,
  procesarClipVertical,
} from "../../Base/api";
import type {
  EstadoMultimedia,
  ModeloWhisper,
  RespuestaProcesarClipVertical,
  SaludServidor,
} from "../../Base/tipos";

interface PropsMediaLab {
  salud: SaludServidor;
}

export function MediaLab({ salud }: PropsMediaLab) {
  const [modoRecorte, setModoRecorte] = useState<"centro" | "rostro" | "bento">("rostro");
  const [idiomaWhisper, setIdiomaWhisper] = useState("es");
  const [modeloWhisper, setModeloWhisper] = useState<ModeloWhisper>("small");

  const [estadoMedia, setEstadoMedia] = useState<EstadoMultimedia | null>(null);
  const [cargandoEstado, setCargandoEstado] = useState(true);
  const [errorEstado, setErrorEstado] = useState<string | null>(null);

  const [rutaVideo, setRutaVideo] = useState("");
  const [rutaPortada, setRutaPortada] = useState("");
  const [quemarSubtitulos, setQuemarSubtitulos] = useState(true);
  const [procesando, setProcesando] = useState(false);
  const [errorProceso, setErrorProceso] = useState<string | null>(null);
  const [resultadoProceso, setResultadoProceso] =
    useState<RespuestaProcesarClipVertical | null>(null);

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

  const motorGpuReal =
    estadoMedia?.motor_gpu_activo ?? salud.motor_gpu_activo ?? null;
  const motorActivoTexto = motorGpuReal ?? "Ninguno (cola libre)";
  const vramUsadaGb = motorGpuReal ? 3.8 : 0.6;
  const vramTotalGb = 6.0;
  const porcentajeVram = Math.round((vramUsadaGb / vramTotalGb) * 100);

  async function manejarProcesar(evento: React.FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (!rutaVideo.trim()) {
      setErrorProceso("Indica la ruta local del video antes de procesar.");
      return;
    }

    setProcesando(true);
    setErrorProceso(null);
    setResultadoProceso(null);

    const res = await procesarClipVertical({
      ruta_video: rutaVideo,
      quemar_subtitulos: quemarSubtitulos,
      ruta_portada: rutaPortada.trim() ? rutaPortada : undefined,
      modelo_whisper: modeloWhisper,
      idioma: idiomaWhisper,
    });

    setProcesando(false);
    if (!res.ok) {
      setErrorProceso(res.error);
      return;
    }

    setResultadoProceso(res.datos);
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
      <div className="bento-medialab">
        <article className="panel-oscuro" style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <Scissors size={18} color="#F9AFED" />
            <h3 style={{ margin: 0, fontSize: "16px" }}>Recorte vertical 9:16</h3>
          </div>
          <p style={{ margin: 0, fontSize: "13px", color: "var(--color-texto-frio)", lineHeight: 1.5 }}>
            Reencuadre automatico de clips 16:9 hacia formato TikTok y Reels con seguimiento de sujeto.
          </p>
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="media-recorte">
              Estrategia de encuadre
            </label>
            <select
              id="media-recorte"
              className="campo-select"
              value={modoRecorte}
              onChange={(evento) =>
                setModoRecorte(evento.target.value as "centro" | "rostro" | "bento")
              }
            >
              <option value="rostro">Seguimiento de rostro</option>
              <option value="centro">Centro geometrico</option>
              <option value="bento">Split pantalla + camara</option>
            </select>
          </div>
          <div
            style={{
              padding: "10px 12px",
              borderRadius: "var(--radio-control)",
              border: "var(--borde-oscuro)",
              fontSize: "12px",
              fontFamily: "var(--fuente-mono)",
              color: "var(--color-acento-suave)",
            }}
          >
            Salida: 1080x1920 / {modoRecorte.toUpperCase()}
          </div>
        </article>

        <article className="panel-oscuro" style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <Captions size={18} color="#7090E8" />
            <h3 style={{ margin: 0, fontSize: "16px" }}>Subtitulos Faster-Whisper</h3>
          </div>
          <p style={{ margin: 0, fontSize: "13px", color: "var(--color-texto-frio)", lineHeight: 1.5 }}>
            Transcripcion local palabra por palabra optimizada para INT8/FP16 en GPU.
          </p>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="whisper-modelo">
                Modelo
              </label>
              <select
                id="whisper-modelo"
                className="campo-select"
                value={modeloWhisper}
                onChange={(evento) => setModeloWhisper(evento.target.value as ModeloWhisper)}
              >
                <option value="tiny">tiny (muy rapido)</option>
                <option value="base">base (rapido)</option>
                <option value="small">small (equilibrado)</option>
                <option value="medium">medium (precision)</option>
              </select>
            </div>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="whisper-idioma">
                Idioma
              </label>
              <select
                id="whisper-idioma"
                className="campo-select"
                value={idiomaWhisper}
                onChange={(evento) => setIdiomaWhisper(evento.target.value)}
              >
                <option value="es">Espanol</option>
                <option value="en">Ingles</option>
              </select>
            </div>
          </div>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "8px",
              fontSize: "12px",
              color: "var(--color-texto-frio)",
            }}
          >
            <Film size={14} color="#F9AFED" />
            <span>Estilo activo: M13 Alto Contraste (.ass / .srt)</span>
          </div>
        </article>

        <article className="panel-claro" style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <Gauge size={18} color="#206FE3" />
              <h3 style={{ margin: 0, fontSize: "16px" }}>Estado de motores y VRAM</h3>
            </div>
            <button
              type="button"
              onClick={() => void cargarEstado()}
              disabled={cargandoEstado}
              title="Actualizar estado multimedia"
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "5px",
                padding: "4px 8px",
                borderRadius: "var(--radio-control)",
                border: "var(--borde-claro)",
                background: "transparent",
                color: "#032787",
                fontSize: "11px",
                fontFamily: "var(--fuente-mono)",
                fontWeight: 700,
                cursor: "pointer",
              }}
            >
              <RefreshCw size={12} />
              <span>{cargandoEstado ? "..." : "RTX 3050 6GB"}</span>
            </button>
          </div>

          {errorEstado && (
            <div role="alert" style={{ fontSize: "12px", color: "#B91C1C" }}>
              {errorEstado}
            </div>
          )}

          <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: "13px" }}>
              <span>Uso estimado</span>
              <strong>
                {vramUsadaGb.toFixed(1)} GB / {vramTotalGb.toFixed(1)} GB ({porcentajeVram}%)
              </strong>
            </div>
            <div className="barra-vram" style={{ background: "rgba(13, 4, 58, 0.12)" }}>
              <div
                className="barra-vram-relleno"
                style={{ width: `${porcentajeVram}%` }}
              />
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px" }}>
            <div
              style={{
                padding: "8px 10px",
                borderRadius: "var(--radio-control)",
                border: "var(--borde-claro)",
                background: "var(--color-superficie-tenue)",
                display: "flex",
                alignItems: "center",
                gap: "6px",
                fontSize: "12px",
              }}
            >
              {estadoMedia?.ffmpeg_disponible ? (
                <CheckCircle2 size={14} color="#15803D" />
              ) : (
                <AlertCircle size={14} color="#B91C1C" />
              )}
              <span>
                FFmpeg: {cargandoEstado ? "..." : !estadoMedia ? "Sin datos" : estadoMedia.ffmpeg_disponible ? "Listo" : "No detectado"}
              </span>
            </div>

            <div
              style={{
                padding: "8px 10px",
                borderRadius: "var(--radio-control)",
                border: "var(--borde-claro)",
                background: "var(--color-superficie-tenue)",
                display: "flex",
                alignItems: "center",
                gap: "6px",
                fontSize: "12px",
              }}
            >
              {estadoMedia?.faster_whisper_disponible ? (
                <CheckCircle2 size={14} color="#15803D" />
              ) : (
                <AlertCircle size={14} color="#B91C1C" />
              )}
              <span>
                Faster-Whisper:{" "}
                {cargandoEstado
                  ? "..."
                  : !estadoMedia
                    ? "Sin datos"
                    : estadoMedia.faster_whisper_disponible
                      ? "Listo"
                      : "No detectado"}
              </span>
            </div>
          </div>

          <div
            style={{
              padding: "10px 12px",
              borderRadius: "var(--radio-control)",
              border: "var(--borde-claro)",
              background: "var(--color-superficie-tenue)",
              display: "flex",
              alignItems: "center",
              gap: "8px",
              fontSize: "12.5px",
            }}
          >
            <Cpu size={15} color="#206FE3" />
            <span>Motor GPU activo: {motorActivoTexto}</span>
          </div>
        </article>
      </div>

      <article className="panel-oscuro" style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: "10px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <Play size={18} color="#F9AFED" />
            <h3 style={{ margin: 0, fontSize: "16px" }}>Procesador de clips verticales 9:16</h3>
          </div>
          <span
            style={{
              fontFamily: "var(--fuente-mono)",
              fontSize: "11px",
              color: "var(--color-acento-suave)",
            }}
          >
            POST /api/multimedia/procesar
          </span>
        </div>

        <form
          onSubmit={(evento) => void manejarProcesar(evento)}
          style={{ display: "flex", flexDirection: "column", gap: "12px" }}
        >
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "12px" }}>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="media-ruta-video">
                Ruta local del video
              </label>
              <input
                id="media-ruta-video"
                type="text"
                className="campo-entrada"
                placeholder="C:\Videos\clip_original.mp4"
                value={rutaVideo}
                onChange={(evento) => setRutaVideo(evento.target.value)}
              />
            </div>

            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="media-ruta-portada">
                Ruta de portada (opcional)
              </label>
              <input
                id="media-ruta-portada"
                type="text"
                className="campo-entrada"
                placeholder="C:\Proyectos\Map_Studio\Exportaciones\portada.png"
                value={rutaPortada}
                onChange={(evento) => setRutaPortada(evento.target.value)}
              />
            </div>
          </div>

          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              flexWrap: "wrap",
              gap: "12px",
            }}
          >
            <label
              htmlFor="media-quemar-subtitulos"
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "8px",
                fontSize: "13px",
                color: "var(--color-texto-frio)",
                cursor: "pointer",
              }}
            >
              <input
                id="media-quemar-subtitulos"
                type="checkbox"
                checked={quemarSubtitulos}
                onChange={(evento) => setQuemarSubtitulos(evento.target.checked)}
              />
              <span>Quemar subtitulos M13 automaticamente (Faster-Whisper)</span>
            </label>

            <button
              type="submit"
              className="boton-primario"
              disabled={procesando}
            >
              {procesando ? <Loader2 size={15} /> : <Scissors size={15} />}
              <span>{procesando ? "Procesando..." : "Procesar 9:16"}</span>
            </button>
          </div>
        </form>

        {errorProceso && (
          <div
            style={{
              padding: "10px 12px",
              borderRadius: "var(--radio-control)",
              border: "1px solid rgba(248, 113, 113, 0.45)",
              background: "rgba(185, 28, 28, 0.16)",
              color: "#FECACA",
              display: "flex",
              alignItems: "center",
              gap: "8px",
              fontSize: "12.5px",
            }}
          >
            <AlertCircle size={15} />
            <span>{errorProceso}</span>
          </div>
        )}

        {resultadoProceso && (
          <div
            style={{
              padding: "12px",
              borderRadius: "var(--radio-control)",
              border: "var(--borde-oscuro)",
              background: "rgba(3, 39, 135, 0.25)",
              display: "flex",
              flexDirection: "column",
              gap: "8px",
              fontSize: "12.5px",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: "8px", color: "#86EFAC" }}>
              <CheckCircle2 size={15} />
              <strong>
                Estado: {resultadoProceso.estado ?? (resultadoProceso.procesado ? "completado" : "generado")}
              </strong>
            </div>

            {resultadoProceso.ruta_salida && (
              <div style={{ fontFamily: "var(--fuente-mono)", color: "var(--color-texto-frio)" }}>
                Salida: {resultadoProceso.ruta_salida}
              </div>
            )}

            {resultadoProceso.comando_ffmpeg && (
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  gap: "4px",
                  padding: "8px 10px",
                  borderRadius: "var(--radio-control)",
                  background: "rgba(13, 4, 58, 0.72)",
                  border: "var(--borde-oscuro)",
                  fontFamily: "var(--fuente-mono)",
                  fontSize: "11.5px",
                  color: "var(--color-acento-suave)",
                  overflowX: "auto",
                }}
              >
                <span style={{ display: "inline-flex", alignItems: "center", gap: "6px", color: "#F9AFED" }}>
                  <Terminal size={12} />
                  <span>Comando FFmpeg generado</span>
                </span>
                <code>{resultadoProceso.comando_ffmpeg}</code>
              </div>
            )}

            {!resultadoProceso.ruta_salida && !resultadoProceso.comando_ffmpeg && (
              <pre
                style={{
                  margin: 0,
                  fontFamily: "var(--fuente-mono)",
                  fontSize: "11.5px",
                  color: "var(--color-texto-frio)",
                  whiteSpace: "pre-wrap",
                }}
              >
                {JSON.stringify(resultadoProceso, null, 2)}
              </pre>
            )}
          </div>
        )}
      </article>
    </div>
  );
}
