import { useCallback, useEffect, useState } from "react";
import { ArrowUpRight, Download, ExternalLink, RefreshCw } from "lucide-react";
import {
  exportarRender,
  generarCopyIA,
  iterarPiezaIA,
  listarExportaciones,
  elegirModeloRedaccion,
  obtenerEstadoOllama,
  validarReglasMarca,
  type EscalaDispositivoExportacion,
  type EstadoOllama,
  type ItemExportacion,
  type RespuestaExportarRender,
  type RespuestaValidarMarca,
  type TipoImagenExportacion,
} from "../../Base/api";
import type { PiezaActiva } from "../../Base/tipos";
import { clasesColores, variablesColores } from "../../Base/colores";
import { Avanzado, Aviso } from "../../Base/componentes";
import { nombreDestino } from "./-barra-formatos";
import "./lienzo.css";
import { InspectorLienzo } from "./-inspector";

interface PropsLienzo {
  pieza: PiezaActiva;
  onActualizarPieza: (parcial: Partial<PiezaActiva>) => void;
}

function claseFormato(formato: PiezaActiva["formato"]): string {
  switch (formato) {
    case "4:5":
      return "formato-4-5";
    case "9:16":
      return "formato-9-16";
    case "16:9":
      return "formato-16-9";
    case "landing":
      return "formato-landing";
  }
}

function formatearTamano(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  const kb = bytes / 1024;
  if (kb < 1024) return `${kb.toFixed(1)} KB`;
  return `${(kb / 1024).toFixed(2)} MB`;
}

function formatearFecha(iso: string): string {
  const fecha = new Date(iso);
  if (Number.isNaN(fecha.getTime())) return iso;
  return fecha.toLocaleString();
}

export function Lienzo({ pieza, onActualizarPieza }: PropsLienzo) {
  const [mensajeExportacion, setMensajeExportacion] = useState<string | null>(null);
  const [tipoImagen, setTipoImagen] = useState<TipoImagenExportacion>("png");
  const [escala, setEscala] = useState<EscalaDispositivoExportacion>(1);
  const [exportando, setExportando] = useState(false);
  const [errorExportacion, setErrorExportacion] = useState<string | null>(null);
  const [ultimaExportacion, setUltimaExportacion] =
    useState<RespuestaExportarRender | null>(null);
  const [exportaciones, setExportaciones] = useState<ItemExportacion[]>([]);
  const [cargandoExportaciones, setCargandoExportaciones] = useState(false);
  const [errorExportaciones, setErrorExportaciones] = useState<string | null>(null);
  const [estadoOllama, setEstadoOllama] = useState<EstadoOllama | null>(null);
  const [temaIA, setTemaIA] = useState("");
  const [generandoCopy, setGenerandoCopy] = useState(false);
  const [iterandoIA, setIterandoIA] = useState(false);
  const [intentosIteracion, setIntentosIteracion] = useState<number | null>(null);
  const [validandoMarca, setValidandoMarca] = useState(false);
  const [validacionMarca, setValidacionMarca] =
    useState<RespuestaValidarMarca | null>(null);
  const [errorIA, setErrorIA] = useState<string | null>(null);

  const cargarExportaciones = useCallback(async () => {
    setCargandoExportaciones(true);
    const respuesta = await listarExportaciones();
    if (respuesta.ok) setExportaciones(respuesta.datos);
    setErrorExportaciones(respuesta.ok ? null : respuesta.error);
    setCargandoExportaciones(false);
  }, []);

  const cargarEstadoOllama = useCallback(async () => {
    const resultado = await obtenerEstadoOllama();
    setEstadoOllama(
      resultado.ok
        ? resultado.datos
        : { disponible: false, modelos_instalados: [], error: resultado.error }
    );
  }, []);

  useEffect(() => {
    void cargarExportaciones();
    void cargarEstadoOllama();
  }, [cargarExportaciones, cargarEstadoOllama]);

  async function manejarGenerarCopyIA() {
    if (!temaIA.trim()) return;
    setGenerandoCopy(true);
    setErrorIA(null);
    setValidacionMarca(null);
    setIntentosIteracion(null);

    const resultado = await generarCopyIA({
      tema: temaIA.trim(),
      formato: pieza.formato,
      tono: "directo",
      modelo: elegirModeloRedaccion(estadoOllama?.modelos_instalados),
    });

    setGenerandoCopy(false);

    if (!resultado.ok) {
      setErrorIA(resultado.error);
      return;
    }

    onActualizarPieza({
      etiqueta: resultado.datos.etiqueta,
      titular: resultado.datos.titular,
      subtitulo: resultado.datos.subtitulo,
      cta: resultado.datos.cta,
    });
  }

  async function manejarIterarPiezaIA() {
    if (!temaIA.trim()) return;
    setIterandoIA(true);
    setErrorIA(null);
    setValidacionMarca(null);
    setIntentosIteracion(null);

    const resultado = await iterarPiezaIA({
      tema: temaIA.trim(),
      formato: pieza.formato,
      tono: "directo",
      max_intentos: 3,
      modelo: elegirModeloRedaccion(estadoOllama?.modelos_instalados),
    });

    setIterandoIA(false);

    if (!resultado.ok) {
      setErrorIA(resultado.error);
      return;
    }

    onActualizarPieza({
      etiqueta: resultado.datos.pieza.etiqueta,
      titular: resultado.datos.pieza.titular,
      subtitulo: resultado.datos.pieza.subtitulo,
      cta: resultado.datos.pieza.cta,
    });
    setValidacionMarca(resultado.datos.validacion);
    setIntentosIteracion(resultado.datos.intentos);
  }

  async function manejarValidarMarca() {
    setValidandoMarca(true);
    setErrorIA(null);
    setIntentosIteracion(null);

    const resultado = await validarReglasMarca({
      titular: pieza.titular,
      subtitulo: pieza.subtitulo,
      cta: pieza.cta,
    });

    setValidandoMarca(false);

    if (!resultado.ok) {
      setErrorIA(resultado.error);
      return;
    }

    setValidacionMarca(resultado.datos);
  }

  async function manejarExportarRender() {
    setExportando(true);
    setErrorExportacion(null);

    const resultado = await exportarRender({
      plantilla_codigo: pieza.codigo,
      formato: pieza.formato,
      titular: pieza.titular,
      subtitulo: pieza.subtitulo,
      cta: pieza.cta,
      etiqueta: pieza.etiqueta,
      variante: pieza.variante,
      tema: pieza.contraste_claro ? "claro" : "oscuro",
      colores: pieza.colores,
      tipo_imagen: tipoImagen,
      device_scale_factor: escala,
    });

    setExportando(false);

    if (!resultado.ok) {
      setErrorExportacion(resultado.error);
      return;
    }

    setUltimaExportacion(resultado.datos);
    await cargarExportaciones();
  }

  function exportarPieza() {
    const contenido = JSON.stringify(
      {
        exportado_en: new Date().toISOString(),
        estudio: "Map_Studio",
        pieza,
      },
      null,
      2
    );
    const blob = new Blob([contenido], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const enlace = document.createElement("a");
    enlace.href = url;
    enlace.download = `pieza-${pieza.codigo}-${pieza.formato.replace(":", "x")}-${pieza.variante}.json`;
    enlace.click();
    URL.revokeObjectURL(url);
    setMensajeExportacion(`Pieza ${pieza.codigo} guardada como archivo de datos.`);
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
      <div className="lienzo-distribucion">
        <div className="escenario-lienzo" aria-label="Vista previa de tu publicación">
          <article
            className={`pieza-preview ${claseFormato(pieza.formato)} ${
              pieza.contraste_claro ? "pieza-tema-claro" : "pieza-tema-oscuro"
            } ${pieza.variante === "B" ? "pieza-variante-b" : ""} ${clasesColores(pieza.colores)}`}
            style={variablesColores(pieza.colores)}
          >
            <div>
              <span className="pieza-badge">{pieza.etiqueta || "MAP STUDIO"}</span>
              <h2 className="pieza-titular">{pieza.titular}</h2>
              <p className="pieza-subtitulo">{pieza.subtitulo}</p>
            </div>

            <div className="pieza-pie">
              <span style={{ fontSize: "12px", fontWeight: 600 }}>{nombreDestino(pieza.formato)}</span>
              <span className="pieza-cta">
                <span>{pieza.cta || "Explorar"}</span>
                <ArrowUpRight size={14} />
              </span>
            </div>
          </article>
        </div>

        <InspectorLienzo
          pieza={pieza}
          onActualizar={onActualizarPieza}
          tipoImagen={tipoImagen}
          onCambiarTipoImagen={setTipoImagen}
          escala={escala}
          onCambiarEscala={setEscala}
          exportando={exportando}
          onExportarRender={() => {
            void manejarExportarRender();
          }}
          errorExportacion={errorExportacion}
          ultimaExportacion={ultimaExportacion}
          onExportarArchivoPieza={exportarPieza}
          mensajeExportacion={mensajeExportacion}
          estadoOllama={estadoOllama}
          onRefrescarEstadoIA={() => void cargarEstadoOllama()}
          temaIA={temaIA}
          onCambiarTemaIA={setTemaIA}
          generandoCopy={generandoCopy}
          onGenerarCopyIA={() => {
            void manejarGenerarCopyIA();
          }}
          iterandoIA={iterandoIA}
          onIterarPiezaIA={() => {
            void manejarIterarPiezaIA();
          }}
          intentosIteracion={intentosIteracion}
          validandoMarca={validandoMarca}
          onValidarMarca={() => {
            void manejarValidarMarca();
          }}
          validacionMarca={validacionMarca}
          errorIA={errorIA}
        />
      </div>

      <Avanzado resumen="Mis imágenes anteriores">
        <div className="lienzo-acciones">
          <button type="button" className="boton-secundario" disabled={cargandoExportaciones} onClick={() => void cargarExportaciones()}>
            <RefreshCw size={14} />
            <span>{cargandoExportaciones ? "Actualizando…" : "Actualizar lista"}</span>
          </button>
        </div>
        {errorExportaciones && (
          <Aviso tipo="alerta">
            No se pudo cargar tu lista de imágenes ({errorExportaciones}). Revisa que Map Studio esté funcionando e inténtalo de nuevo.
          </Aviso>
        )}
        {exportaciones.length === 0 ? (
          !errorExportaciones && (
            <Aviso tipo="info">Todavía no has creado ninguna imagen. Cuando termines el paso 4, aparecerá aquí.</Aviso>
          )
        ) : (
          <div className="lienzo-lista">
            {exportaciones.slice(0, 8).map((item) => (
              <div key={item.archivo} className="lienzo-fila">
                <div style={{ display: "flex", alignItems: "center", gap: "10px", minWidth: 0 }}>
                  <img src={item.url_descarga} alt="" loading="lazy" decoding="async" />
                  <div style={{ minWidth: 0 }}>
                    <div style={{ fontSize: "13px", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{item.archivo}</div>
                    <div style={{ fontSize: "12px", color: "#D6DCF5" }}>
                      {formatearTamano(item.tamano_bytes)} · {formatearFecha(item.modificado_en)}
                    </div>
                  </div>
                </div>
                <div style={{ display: "flex", gap: "8px", flexShrink: 0 }}>
                  <a href={item.url_descarga} target="_blank" rel="noreferrer" className="boton-secundario"
                    aria-label={`Abrir ${item.archivo}`} style={{ textDecoration: "none" }}>
                    <ExternalLink size={14} /><span>Abrir</span>
                  </a>
                  <a href={item.url_descarga} download={item.archivo} className="boton-secundario"
                    aria-label={`Descargar ${item.archivo}`} style={{ textDecoration: "none" }}>
                    <Download size={14} /><span>Descargar</span>
                  </a>
                </div>
              </div>
            ))}
          </div>
        )}
      </Avanzado>
    </div>
  );
}
