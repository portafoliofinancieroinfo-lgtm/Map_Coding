import { useCallback, useEffect, useState } from "react";
import {
  ArrowUpRight,
  CheckCircle2,
  Download,
  ExternalLink,
  FolderOutput,
  Image as ImageIcon,
  RefreshCw,
} from "lucide-react";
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
import { BarraFormatos } from "./-barra-formatos";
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
    setMensajeExportacion(`Pieza ${pieza.codigo} (${pieza.formato}) exportada en JSON.`);
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
      <BarraFormatos
        formato={pieza.formato}
        variante={pieza.variante}
        onCambiarFormato={(formato) => onActualizarPieza({ formato })}
        onCambiarVariante={(variante) => onActualizarPieza({ variante })}
        onExportar={exportarPieza}
      />

      {mensajeExportacion && (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "8px",
            padding: "10px 14px",
            borderRadius: "var(--radio-control)",
            border: "var(--borde-acento)",
            background: "rgba(32, 111, 227, 0.16)",
            fontSize: "13px",
          }}
        >
          <CheckCircle2 size={16} color="#F9AFED" />
          <span>{mensajeExportacion}</span>
        </div>
      )}

      <div className="lienzo-distribucion">
        <div className="escenario-lienzo">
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
              <div style={{ display: "flex", flexDirection: "column", gap: "2px" }}>
                <span style={{ fontSize: "11px", opacity: 0.72, fontFamily: "var(--fuente-mono)" }}>
                  {pieza.arquetipo.toUpperCase()}
                </span>
                <span style={{ fontSize: "12px", fontWeight: 600 }}>
                  Formato {pieza.formato} / Var {pieza.variante}
                </span>
              </div>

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

      {ultimaExportacion && (
        <section
          className="panel-oscuro"
          aria-label="Resultado de exportacion reciente"
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: "16px",
            borderColor: "rgba(249, 175, 237, 0.35)",
          }}
        >
          <a
            href={ultimaExportacion.url_descarga}
            target="_blank"
            rel="noreferrer"
            style={{
              display: "block",
              width: "96px",
              height: "96px",
              borderRadius: "var(--radio-control)",
              overflow: "hidden",
              border: "var(--borde-oscuro)",
              background: "rgba(13, 4, 58, 0.7)",
              flexShrink: 0,
            }}
          >
            <img
              src={ultimaExportacion.url_descarga}
              alt={ultimaExportacion.archivo}
              decoding="async"
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
            />
          </a>

          <div
            style={{
              flex: 1,
              minWidth: "220px",
              display: "flex",
              flexDirection: "column",
              gap: "6px",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <CheckCircle2 size={16} color="#F9AFED" />
              <strong style={{ fontSize: "14px" }}>{ultimaExportacion.archivo}</strong>
              <span
                style={{
                  fontFamily: "var(--fuente-mono)",
                  fontSize: "11px",
                  color: "var(--color-texto-frio)",
                }}
              >
                {ultimaExportacion.formato} / {ultimaExportacion.dimensiones.ancho}x
                {ultimaExportacion.dimensiones.alto}px ({ultimaExportacion.estado})
              </span>
            </div>

            <div
              style={{
                fontFamily: "var(--fuente-mono)",
                fontSize: "11px",
                color: "var(--color-texto-frio)",
                wordBreak: "break-all",
              }}
            >
              {ultimaExportacion.ruta_salida}
            </div>

            <div style={{ display: "flex", gap: "10px", marginTop: "4px" }}>
              <a
                href={ultimaExportacion.url_descarga}
                download={ultimaExportacion.archivo}
                className="boton-primario"
                style={{ textDecoration: "none", fontSize: "12px", padding: "6px 12px" }}
              >
                <Download size={14} />
                <span>Descargar</span>
              </a>
              <a
                href={ultimaExportacion.url_descarga}
                target="_blank"
                rel="noreferrer"
                className="boton-secundario"
                style={{ textDecoration: "none", fontSize: "12px", padding: "6px 12px" }}
              >
                <ExternalLink size={14} />
                <span>Abrir imagen</span>
              </a>
            </div>
          </div>
        </section>
      )}

      <section className="panel-oscuro" aria-label="Ultimas exportaciones">
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            paddingBottom: "10px",
            borderBottom: "var(--borde-oscuro)",
            marginBottom: "12px",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <FolderOutput size={16} color="#7090E8" />
            <strong style={{ fontSize: "14px" }}>Ultimas exportaciones</strong>
            <span
              style={{
                fontFamily: "var(--fuente-mono)",
                fontSize: "11px",
                color: "var(--color-texto-frio)",
              }}
            >
              ({exportaciones.length})
            </span>
          </div>

          <button
            type="button"
            className="boton-secundario"
            disabled={cargandoExportaciones}
            onClick={() => {
              void cargarExportaciones();
            }}
            style={{ padding: "5px 10px", fontSize: "12px" }}
          >
            <RefreshCw size={13} />
            <span>{cargandoExportaciones ? "Actualizando..." : "Actualizar"}</span>
          </button>
        </div>

        {errorExportaciones && (
          <div role="alert" style={{ fontSize: "12px", color: "#F9AFED", marginBottom: "8px" }}>
            {errorExportaciones}
          </div>
        )}
        {exportaciones.length === 0 ? (
          errorExportaciones ? null : (
            <div style={{ fontSize: "12px", color: "var(--color-texto-frio)" }}>
              Aun no hay exportaciones generadas en disco.
            </div>
          )
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
            {exportaciones.slice(0, 8).map((item) => (
              <div
                key={item.archivo}
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: "12px",
                  padding: "8px 10px",
                  borderRadius: "var(--radio-control)",
                  border: "var(--borde-oscuro)",
                  background: "rgba(32, 111, 227, 0.06)",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "10px",
                    minWidth: 0,
                  }}
                >
                  <img
                    src={item.url_descarga}
                    alt={item.archivo}
                    loading="lazy"
                    decoding="async"
                    style={{
                      width: "36px",
                      height: "36px",
                      objectFit: "cover",
                      borderRadius: "6px",
                      border: "var(--borde-oscuro)",
                      flexShrink: 0,
                    }}
                  />
                  <div style={{ minWidth: 0 }}>
                    <div
                      style={{
                        fontSize: "13px",
                        fontWeight: 500,
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {item.archivo}
                    </div>
                    <div
                      style={{
                        fontFamily: "var(--fuente-mono)",
                        fontSize: "11px",
                        color: "var(--color-texto-frio)",
                      }}
                    >
                      {formatearTamano(item.tamano_bytes)} / {formatearFecha(item.modificado_en)}
                    </div>
                  </div>
                </div>

                <div style={{ display: "flex", alignItems: "center", gap: "8px", flexShrink: 0 }}>
                  <a
                    href={item.url_descarga}
                    target="_blank"
                    rel="noreferrer"
                    className="boton-secundario"
                    aria-label={`Ver ${item.archivo}`}
                    style={{ textDecoration: "none", padding: "5px 8px", fontSize: "12px" }}
                  >
                    <ImageIcon size={13} />
                  </a>
                  <a
                    href={item.url_descarga}
                    download={item.archivo}
                    className="boton-secundario"
                    aria-label={`Descargar ${item.archivo}`}
                    style={{ textDecoration: "none", padding: "5px 8px", fontSize: "12px" }}
                  >
                    <Download size={13} />
                  </a>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
