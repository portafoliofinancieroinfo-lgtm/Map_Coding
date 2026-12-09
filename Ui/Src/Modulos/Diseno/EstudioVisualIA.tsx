import { useEffect, useState, type FormEvent } from "react";
import { Eye, Film, Image as ImageIcon, Loader2, RefreshCw, Sparkles } from "lucide-react";
import {
  analizarImagenGemma,
  generarImagenVisualIA,
  generarVideoVisualIA,
  listarActivosDiseno,
  obtenerEstadoMotorVisual,
} from "../../Base/api";
import { Aviso, Paso } from "../../Base/componentes";
import type {
  ActivoExportado,
  EstadoMotorVisual,
  RespuestaAnalizarImagenGemma,
  RespuestaGenerarImagenIA,
  RespuestaGenerarVideoIA,
} from "../../Base/tipos";

export function EstudioVisualIA() {
  const [estadoVisual, setEstadoVisual] = useState<EstadoMotorVisual | null>(null);
  const [activos, setActivos] = useState<ActivoExportado[]>([]);
  const [cargandoEstado, setCargandoEstado] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Fotos
  const [promptImagen, setPromptImagen] = useState("");
  const [aspectoImagen, setAspectoImagen] = useState("1:1");
  const [motorImagen, setMotorImagen] = useState("auto");
  const [generandoImg, setGenerandoImg] = useState(false);
  const [resultadoImg, setResultadoImg] = useState<RespuestaGenerarImagenIA | null>(null);

  // Video nube
  const [promptVideo, setPromptVideo] = useState("");
  const [aspectoVideo, setAspectoVideo] = useState("9:16");
  const [duracionVideo, setDuracionVideo] = useState(5);
  const [generandoVid, setGenerandoVid] = useState(false);
  const [resultadoVid, setResultadoVid] = useState<RespuestaGenerarVideoIA | null>(null);

  // Gemma 3 ojo visual
  const [archivoAnalizar, setArchivoAnalizar] = useState("");
  const [preguntaGemma, setPreguntaGemma] = useState("");
  const [analizandoGemma, setAnalizandoGemma] = useState(false);
  const [resultadoGemma, setResultadoGemma] = useState<RespuestaAnalizarImagenGemma | null>(null);

  async function cargarEstado() {
    setCargandoEstado(true);
    setError(null);
    try {
      const [resEst, resAct] = await Promise.all([
        obtenerEstadoMotorVisual(),
        listarActivosDiseno(),
      ]);
      if (resEst.ok) setEstadoVisual(resEst.datos);
      else setError(resEst.error);
      if (resAct.ok) {
        const imgs = resAct.datos.filter((a) => a.tipo === "imagen");
        setActivos(imgs);
        if (imgs.length > 0 && !archivoAnalizar) {
          setArchivoAnalizar(imgs[0].nombre);
        }
      }
    } finally {
      setCargandoEstado(false);
    }
  }

  useEffect(() => {
    void cargarEstado();
  }, []);

  async function manejarGenerarImagen(e: FormEvent) {
    e.preventDefault();
    if (!promptImagen.trim() || generandoImg) return;
    setGenerandoImg(true);
    setError(null);
    try {
      const res = await generarImagenVisualIA({
        prompt: promptImagen.trim(),
        aspecto: aspectoImagen,
        motor: motorImagen,
      });
      if (!res.ok) {
        setError(res.error);
        return;
      }
      setResultadoImg(res.datos);
      await cargarEstado();
    } finally {
      setGenerandoImg(false);
    }
  }

  async function manejarGenerarVideo(e: FormEvent) {
    e.preventDefault();
    if (!promptVideo.trim() || generandoVid) return;
    setGenerandoVid(true);
    setError(null);
    try {
      const res = await generarVideoVisualIA({
        prompt: promptVideo.trim(),
        aspecto: aspectoVideo,
        duracion_segundos: duracionVideo,
      });
      if (!res.ok) {
        setError(res.error);
        return;
      }
      setResultadoVid(res.datos);
    } finally {
      setGenerandoVid(false);
    }
  }

  async function manejarAnalizarGemma(e: FormEvent) {
    e.preventDefault();
    if (!archivoAnalizar.trim() || analizandoGemma) return;
    setAnalizandoGemma(true);
    setError(null);
    try {
      const res = await analizarImagenGemma({
        nombre_archivo: archivoAnalizar.trim(),
        origen: "exportaciones",
        pregunta: preguntaGemma.trim() || undefined,
      });
      if (!res.ok) {
        setError(res.error);
        return;
      }
      setResultadoGemma(res.datos);
    } finally {
      setAnalizandoGemma(false);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <Paso
        numero={1}
        titulo="Motores visuales IA (Fotos, Video y Ojo local)"
        ayuda="Motor separado del chat de texto: fotos y video se delegan a la nube; Gemma 3 analiza imágenes en local."
      >
        <div style={{ display: "flex", justifyContent: "flex-end" }}>
          <button
            type="button"
            className="boton-secundario"
            disabled={cargandoEstado}
            onClick={() => void cargarEstado()}
          >
            <RefreshCw size={14} />
            <span>Actualizar estado</span>
          </button>
        </div>

        {error && <Aviso tipo="alerta">{error}</Aviso>}

        {estadoVisual && (
          <>
            <div className="grid-proveedores">
              <div className={`tarjeta-proveedor ${estadoVisual.gemini_nube.disponible ? "activo" : ""}`}>
                <div className="tarjeta-proveedor-cabecera">
                  <strong>Gemini Nube (Imagen + Veo)</strong>
                  <span className={`pildora-estado ${estadoVisual.gemini_nube.disponible ? "disponible" : "offline"}`}>
                    {estadoVisual.gemini_nube.disponible ? "Listo" : "Sin API Key"}
                  </span>
                </div>
                <p className="ayuda-campo">{estadoVisual.gemini_nube.detalle}</p>
              </div>
              <div className={`tarjeta-proveedor ${estadoVisual.comfyui_local.disponible ? "activo" : ""}`}>
                <div className="tarjeta-proveedor-cabecera">
                  <strong>ComfyUI Local (Fotos)</strong>
                  <span className={`pildora-estado ${estadoVisual.comfyui_local.disponible ? "disponible" : "offline"}`}>
                    {estadoVisual.comfyui_local.disponible ? "Activo" : "Apagado"}
                  </span>
                </div>
                <p className="ayuda-campo">{estadoVisual.comfyui_local.detalle}</p>
              </div>
              <div className={`tarjeta-proveedor ${estadoVisual.gemma_vision_local.disponible ? "activo" : ""}`}>
                <div className="tarjeta-proveedor-cabecera">
                  <strong>Gemma 3 Local (Ojo visual)</strong>
                  <span className={`pildora-estado ${estadoVisual.gemma_vision_local.disponible ? "disponible" : "offline"}`}>
                    {estadoVisual.gemma_vision_local.disponible ? "Disponible" : "No detectado"}
                  </span>
                </div>
                <p className="ayuda-campo">{estadoVisual.gemma_vision_local.detalle}</p>
              </div>
            </div>
            <Aviso tipo="info">{estadoVisual.nota_vram}</Aviso>
          </>
        )}
      </Paso>

      <Paso
        numero={2}
        titulo="Generar fotografía de marketing"
        ayuda="Crea imágenes de producto, portadas o fondos publicitarios usando Gemini Imagen en la nube."
      >
        <form onSubmit={(e) => void manejarGenerarImagen(e)} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <textarea
            className="campo-area"
            rows={2}
            placeholder="Ej. Fotografia editorial minimalista de producto tecnologico sobre mesa oscura con luz azul sutil..."
            value={promptImagen}
            onChange={(e) => setPromptImagen(e.target.value)}
          />
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <select className="campo-select" value={aspectoImagen} onChange={(e) => setAspectoImagen(e.target.value)}>
              <option value="1:1">1:1 (Feed)</option>
              <option value="4:5">4:5 (Instagram)</option>
              <option value="9:16">9:16 (Stories / Reels)</option>
              <option value="16:9">16:9 (Banner / YouTube)</option>
            </select>
            <select className="campo-select" value={motorImagen} onChange={(e) => setMotorImagen(e.target.value)}>
              <option value="auto">Automático (Nube prioritaria)</option>
              <option value="gemini">Gemini Imagen (Nube)</option>
              <option value="comfyui">ComfyUI (Local)</option>
            </select>
            <button type="submit" className="boton-primario" disabled={generandoImg || !promptImagen.trim()}>
              {generandoImg ? <Loader2 size={14} className="icono-girando" /> : <ImageIcon size={14} />}
              <span>{generandoImg ? "Generando…" : "Generar fotografía"}</span>
            </button>
          </div>
        </form>

        {resultadoImg && (
          <div className="ref-tarjeta" style={{ marginTop: 10 }}>
            <strong>Imagen generada ({resultadoImg.motor}): {resultadoImg.archivo}</strong>
            <img
              src={resultadoImg.url_descarga}
              alt="Fotografia generada por IA"
              style={{ maxWidth: 360, borderRadius: 8, border: "var(--borde-oscuro)" }}
            />
          </div>
        )}
      </Paso>

      <Paso
        numero={3}
        titulo="Generar video de marketing en la nube (Gemini Veo)"
        ayuda="Envía solicitudes de video corto vertical u horizontal sin saturar la GPU local."
      >
        <form onSubmit={(e) => void manejarGenerarVideo(e)} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <textarea
            className="campo-area"
            rows={2}
            placeholder="Ej. Toma cinematica lenta de escritorio creativo con pantalla mostrando graficos..."
            value={promptVideo}
            onChange={(e) => setPromptVideo(e.target.value)}
          />
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <select className="campo-select" value={aspectoVideo} onChange={(e) => setAspectoVideo(e.target.value)}>
              <option value="9:16">9:16 (Reels / TikTok)</option>
              <option value="16:9">16:9 (YouTube / Web)</option>
            </select>
            <select
              className="campo-select"
              value={duracionVideo}
              onChange={(e) => setDuracionVideo(Number(e.target.value))}
            >
              <option value={5}>5 segundos</option>
              <option value={6}>6 segundos</option>
              <option value={8}>8 segundos</option>
            </select>
            <button type="submit" className="boton-primario" disabled={generandoVid || !promptVideo.trim()}>
              {generandoVid ? <Loader2 size={14} className="icono-girando" /> : <Film size={14} />}
              <span>{generandoVid ? "Enviando…" : "Generar video en nube"}</span>
            </button>
          </div>
        </form>

        {resultadoVid && (
          <Aviso tipo="exito">
            {resultadoVid.detalle} Operación: <code>{resultadoVid.operacion || resultadoVid.estado}</code>
          </Aviso>
        )}
      </Paso>

      <Paso
        numero={4}
        titulo="Analizar imagen con Gemma 3 (Ojo local)"
        ayuda="Usa gemma3:4b en local para revisar composición, contraste y legibilidad de tus piezas exportadas."
      >
        <form onSubmit={(e) => void manejarAnalizarGemma(e)} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <select
            className="campo-select"
            value={archivoAnalizar}
            onChange={(e) => setArchivoAnalizar(e.target.value)}
          >
            <option value="">Selecciona una imagen exportada…</option>
            {activos.map((a) => (
              <option key={a.nombre} value={a.nombre}>
                {a.nombre}
              </option>
            ))}
          </select>
          <input
            className="campo-entrada"
            placeholder="Pregunta opcional (por defecto analiza composición, contraste y 3 mejoras)"
            value={preguntaGemma}
            onChange={(e) => setPreguntaGemma(e.target.value)}
          />
          <div>
            <button type="submit" className="boton-primario" disabled={analizandoGemma || !archivoAnalizar}>
              {analizandoGemma ? <Loader2 size={14} className="icono-girando" /> : <Eye size={14} />}
              <span>{analizandoGemma ? "Analizando…" : "Analizar con Gemma 3"}</span>
            </button>
          </div>
        </form>

        {resultadoGemma && (
          <div className="ref-tarjeta" style={{ marginTop: 10 }}>
            <strong>
              <Sparkles size={14} /> Diagnóstico visual ({resultadoGemma.modelo})
            </strong>
            <p style={{ margin: 0, whiteSpace: "pre-wrap" }}>{resultadoGemma.analisis}</p>
          </div>
        )}
      </Paso>
    </div>
  );
}
