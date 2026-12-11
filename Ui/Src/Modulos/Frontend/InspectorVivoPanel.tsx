import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import {
  Copy,
  Crosshair,
  Globe,
  Loader2,
  Monitor,
  RefreshCw,
  RotateCcw,
  Smartphone,
  Trash2,
} from "lucide-react";
import { generarCambiosMapa, iniciarSesionInspectorVivo } from "../../Base/api";
import { Aviso, Ayuda, Paso } from "../../Base/componentes";
import { COLORES_CAMPO_DEFECTO } from "../../Base/paletas";
import type {
  MarcadorInspectorVivo,
  MensajeElementoInspectorVivo,
  RespuestaSesionInspectorVivo,
} from "../../Base/tipos";

type ModoViewportVivo = "escritorio" | "movil";
type PropEstiloVivo = "color" | "backgroundColor" | "fontSize" | "padding";

interface MarcadorVivoLocal {
  id: number;
  selector: string;
  texto_visible: string;
  texto_nuevo: string;
  dimensiones?: { width: number; height: number };
  estilos_antes: Record<PropEstiloVivo, string>;
  estilos_despues: Record<PropEstiloVivo, string>;
  origen: string;
  componente: string;
  nota: string;
}

const CAMPOS_ESTILO_VIVO: Array<{
  clave: PropEstiloVivo;
  etiqueta: string;
  placeholder: string;
  esColor?: boolean;
}> = [
  { clave: "color", etiqueta: "Color", placeholder: COLORES_CAMPO_DEFECTO.color, esColor: true },
  { clave: "backgroundColor", etiqueta: "Fondo", placeholder: COLORES_CAMPO_DEFECTO.fondo, esColor: true },
  { clave: "fontSize", etiqueta: "Tamaño fuente", placeholder: "16px" },
  { clave: "padding", etiqueta: "Padding", placeholder: "8px 14px" },
];

function extraerEstilosIniciales(
  estilos?: Record<string, string>
): Record<PropEstiloVivo, string> {
  const fuente = estilos ?? {};
  return {
    color: fuente.color ?? "",
    backgroundColor: fuente.backgroundColor ?? fuente["background-color"] ?? "",
    fontSize: fuente.fontSize ?? fuente["font-size"] ?? "",
    padding: fuente.padding ?? "",
  };
}

function normalizarHexColor(valor: string, defecto: string): string {
  const limpio = valor.trim();
  if (/^#[0-9a-fA-F]{6}$/.test(limpio)) return limpio;
  if (/^#[0-9a-fA-F]{3}$/.test(limpio)) {
    return `#${limpio[1]}${limpio[1]}${limpio[2]}${limpio[2]}${limpio[3]}${limpio[3]}`;
  }
  const rgb = limpio.match(/^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/i);
  if (rgb) {
    const aHex = (n: string) =>
      Math.max(0, Math.min(255, Number(n)))
        .toString(16)
        .padStart(2, "0");
    return `#${aHex(rgb[1])}${aHex(rgb[2])}${aHex(rgb[3])}`;
  }
  return defecto;
}

interface PropsInspectorVivoPanel {
  alCambiarProxy?: (url: string | null) => void;
}

export function InspectorVivoPanel({ alCambiarProxy }: PropsInspectorVivoPanel) {
  const [urlApp, setUrlApp] = useState("http://127.0.0.1:5173");
  const [sesionVivo, setSesionVivo] = useState<RespuestaSesionInspectorVivo | null>(null);
  const [conectandoVivo, setConectandoVivo] = useState(false);
  const [modoInspeccion, setModoInspeccion] = useState(true);
  const [viewportVivo, setViewportVivo] = useState<ModoViewportVivo>("escritorio");
  const [marcadores, setMarcadores] = useState<MarcadorVivoLocal[]>([]);
  const [enviandoCambios, setEnviandoCambios] = useState(false);
  const [errorVivo, setErrorVivo] = useState<string | null>(null);
  const [avisoVivo, setAvisoVivo] = useState<string | null>(null);
  const [ultimoBloqueCambios, setUltimoBloqueCambios] = useState<string | null>(null);
  const iframeRef = useRef<HTMLIFrameElement | null>(null);
  const contadorMarcadorRef = useRef(1);

  const enviarMensajeIframe = useCallback((payload: Record<string, unknown>) => {
    iframeRef.current?.contentWindow?.postMessage(payload, "*");
  }, []);

  useEffect(() => {
    if (!sesionVivo) return;
    enviarMensajeIframe({ tipo: "mapstudio:modo", activo: modoInspeccion });
  }, [modoInspeccion, sesionVivo, enviarMensajeIframe]);

  useEffect(() => {
    function manejarMensajeIframe(evento: MessageEvent) {
      if (!sesionVivo) return;
      const datos = evento.data as Partial<MensajeElementoInspectorVivo> | null;
      if (!datos || typeof datos !== "object" || datos.tipo !== "mapstudio:elemento") {
        return;
      }
      if (typeof datos.selector !== "string" || !datos.selector.trim()) return;

      const estilosIniciales = extraerEstilosIniciales(datos.estilos);
      const textoVisible = typeof datos.texto_visible === "string" ? datos.texto_visible : "";
      const nuevoMarcador: MarcadorVivoLocal = {
        id: contadorMarcadorRef.current++,
        selector: datos.selector.trim(),
        texto_visible: textoVisible,
        texto_nuevo: textoVisible,
        dimensiones: datos.dimensiones,
        estilos_antes: { ...estilosIniciales },
        estilos_despues: { ...estilosIniciales },
        origen: typeof datos.origen === "string" ? datos.origen : "",
        componente: typeof datos.componente === "string" ? datos.componente : "",
        nota: "",
      };
      setMarcadores((prev) => [...prev, nuevoMarcador]);
      setErrorVivo(null);
    }

    window.addEventListener("message", manejarMensajeIframe);
    return () => window.removeEventListener("message", manejarMensajeIframe);
  }, [sesionVivo]);

  async function manejarConectarApp(evento: FormEvent) {
    evento.preventDefault();
    const urlLimpia = urlApp.trim();
    if (!urlLimpia) {
      setErrorVivo("Ingresa la URL local de la app (ej. http://127.0.0.1:5173).");
      return;
    }
    setConectandoVivo(true);
    setErrorVivo(null);
    setAvisoVivo(null);
    try {
      const res = await iniciarSesionInspectorVivo(urlLimpia);
      if (!res.ok) {
        setErrorVivo(res.error);
        return;
      }
      setSesionVivo(res.datos);
      alCambiarProxy?.(res.datos.url_app);
      setMarcadores([]);
      setUltimoBloqueCambios(null);
      setModoInspeccion(true);
      setAvisoVivo(`Conectado a ${res.datos.url_app} mediante proxy local.`);
    } finally {
      setConectandoVivo(false);
    }
  }

  function manejarCargaIframe() {
    enviarMensajeIframe({ tipo: "mapstudio:modo", activo: modoInspeccion });
  }

  function actualizarTextoMarcador(id: number, nuevoTexto: string) {
    let selectorObjetivo = "";
    setMarcadores((prev) =>
      prev.map((m) => {
        if (m.id !== id) return m;
        selectorObjetivo = m.selector;
        return { ...m, texto_nuevo: nuevoTexto };
      })
    );
    if (selectorObjetivo) {
      enviarMensajeIframe({
        tipo: "mapstudio:preview",
        selector: selectorObjetivo,
        texto: nuevoTexto,
      });
    }
  }

  function actualizarEstiloMarcador(id: number, prop: PropEstiloVivo, valor: string) {
    let selectorObjetivo = "";
    setMarcadores((prev) =>
      prev.map((m) => {
        if (m.id !== id) return m;
        selectorObjetivo = m.selector;
        return {
          ...m,
          estilos_despues: { ...m.estilos_despues, [prop]: valor },
        };
      })
    );
    if (selectorObjetivo) {
      enviarMensajeIframe({
        tipo: "mapstudio:preview",
        selector: selectorObjetivo,
        css: { [prop]: valor },
      });
    }
  }

  function actualizarNotaMarcador(id: number, nota: string) {
    setMarcadores((prev) => prev.map((m) => (m.id === id ? { ...m, nota } : m)));
  }

  function eliminarMarcador(id: number) {
    setMarcadores((prev) => prev.filter((m) => m.id !== id));
  }

  async function manejarEnviarCambiosAlChat() {
    if (!sesionVivo) {
      setErrorVivo("Conecta primero una app en vivo.");
      return;
    }
    if (marcadores.length === 0) {
      setErrorVivo("Selecciona al menos un elemento en la app para generar CAMBIOS MAPA.");
      return;
    }

    const payload: MarcadorInspectorVivo[] = marcadores.map((m, idx) => {
      const estilosAntes: Record<string, string> = {};
      const estilosDespues: Record<string, string> = {};
      for (const campo of CAMPOS_ESTILO_VIVO) {
        const antes = m.estilos_antes[campo.clave].trim();
        const despues = m.estilos_despues[campo.clave].trim();
        if (antes) estilosAntes[campo.clave] = antes;
        if (despues) estilosDespues[campo.clave] = despues;
      }

      return {
        numero: idx + 1,
        selector: m.selector,
        texto_visible: m.texto_visible,
        ...(m.texto_nuevo !== m.texto_visible ? { texto_nuevo: m.texto_nuevo } : {}),
        ...(Object.keys(estilosAntes).length > 0 ? { estilos_antes: estilosAntes } : {}),
        ...(Object.keys(estilosDespues).length > 0 ? { estilos_despues: estilosDespues } : {}),
        ...(m.origen ? { origen: m.origen } : {}),
        ...(m.componente ? { componente: m.componente } : {}),
        ...(m.nota.trim() ? { nota: m.nota.trim() } : {}),
      };
    });

    setEnviandoCambios(true);
    setErrorVivo(null);
    setAvisoVivo(null);
    try {
      const res = await generarCambiosMapa(sesionVivo.url_app, payload);
      if (!res.ok) {
        setErrorVivo(res.error);
        return;
      }
      setUltimoBloqueCambios(res.datos.cambios_mapa);
      try {
        await navigator.clipboard.writeText(res.datos.cambios_mapa);
        setAvisoVivo(
          `CAMBIOS MAPA (${res.datos.total} marcador(es)) · Copiado para Antigravity / Claude`
        );
      } catch {
        setAvisoVivo(
          `Bloque CAMBIOS MAPA generado (${res.datos.total} marcador(es)).`
        );
      }
    } finally {
      setEnviandoCambios(false);
    }
  }

  return (
    <div style={{ display: "grid", gap: "16px" }}>
      <Paso
        numero={1}
        titulo="Conectar app local en vivo"
        ayuda="Abre tu app local a través del proxy de Map_Studio para inspeccionar elementos y previsualizar cambios en tiempo real."
      >
        <form
          onSubmit={(e) => void manejarConectarApp(e)}
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: "10px",
            alignItems: "flex-end",
          }}
        >
          <label className="campo-grupo" style={{ flex: "1 1 280px", margin: 0 }}>
            <span className="campo-etiqueta">URL de la app local</span>
            <input
              type="url"
              className="campo-entrada"
              value={urlApp}
              onChange={(e) => setUrlApp(e.target.value)}
              placeholder="http://127.0.0.1:5173"
              required
            />
          </label>

          <button
            type="submit"
            className="boton-primario"
            disabled={conectandoVivo}
          >
            {conectandoVivo ? (
              <>
                <Loader2 size={15} className="icono-girando" />
                <span>Conectando…</span>
              </>
            ) : (
              <>
                <Globe size={15} />
                <span>Conectar app</span>
              </>
            )}
          </button>

          {sesionVivo && (
            <>
              <button
                type="button"
                className={modoInspeccion ? "boton-primario" : "boton-secundario"}
                aria-pressed={modoInspeccion}
                onClick={() => setModoInspeccion((activo) => !activo)}
              >
                <Crosshair size={15} />
                <span>Modo inspección (#{marcadores.length + 1})</span>
              </button>

              <div style={{ display: "flex", gap: "6px" }}>
                <button
                  type="button"
                  className={
                    viewportVivo === "escritorio" ? "boton-primario" : "boton-secundario"
                  }
                  aria-pressed={viewportVivo === "escritorio"}
                  onClick={() => setViewportVivo("escritorio")}
                  title="Vista escritorio (1280px)"
                >
                  <Monitor size={15} />
                  <span>1280px</span>
                </button>
                <button
                  type="button"
                  className={
                    viewportVivo === "movil" ? "boton-primario" : "boton-secundario"
                  }
                  aria-pressed={viewportVivo === "movil"}
                  onClick={() => setViewportVivo("movil")}
                  title="Vista móvil (375px)"
                >
                  <Smartphone size={15} />
                  <span>375px</span>
                </button>
                <button
                  type="button"
                  className="boton-secundario"
                  onClick={() => {
                    if (iframeRef.current && sesionVivo) {
                      iframeRef.current.src = sesionVivo.url_proxy;
                    }
                  }}
                  title="Recargar vista previa"
                  aria-label="Recargar vista previa"
                >
                  <RefreshCw size={15} />
                </button>
              </div>
            </>
          )}
        </form>

        {errorVivo && (
          <div style={{ marginTop: "10px" }}>
            <Aviso tipo="alerta">{errorVivo}</Aviso>
          </div>
        )}
        {avisoVivo && !errorVivo && (
          <div style={{ marginTop: "10px" }}>
            <Aviso tipo="exito">{avisoVivo}</Aviso>
          </div>
        )}
      </Paso>

      {sesionVivo && (
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: "16px",
            alignItems: "flex-start",
          }}
        >
          {/* Lienzo Iframe */}
          <div
            style={{
              flex: "1 1 560px",
              minWidth: 0,
              display: "grid",
              gap: "8px",
              justifyItems: viewportVivo === "movil" ? "center" : "stretch",
              padding: "12px",
              borderRadius: "12px",
              border: "1px solid color-mix(in srgb, var(--color-pizarra) 24%, transparent)",
              backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 35%, transparent)",
            }}
          >
            <div
              style={{
                width: "100%",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                fontSize: "12px",
                opacity: 0.8,
              }}
            >
              <span>
                {modoInspeccion
                  ? "Haz clic en cualquier elemento para crear un marcador #n"
                  : "Modo navegación libre (inspección pausada)"}
              </span>
              <span>{viewportVivo === "movil" ? "375px" : "1280px"}</span>
            </div>

            <iframe
              ref={iframeRef}
              src={sesionVivo.url_proxy}
              title="Inspector visual en vivo"
              onLoad={manejarCargaIframe}
              style={{
                width: viewportVivo === "movil" ? "375px" : "100%",
                maxWidth: viewportVivo === "movil" ? "375px" : "1280px",
                height: "680px",
                border: "1px solid color-mix(in srgb, var(--color-pizarra) 30%, transparent)",
                borderRadius: "10px",
                backgroundColor: "var(--color-blanco)",
              }}
            />
          </div>

          {/* Panel lateral de marcadores */}
          <aside
            style={{
              flex: "0 1 380px",
              width: "100%",
              maxWidth: "420px",
              display: "grid",
              gap: "12px",
              padding: "14px",
              borderRadius: "12px",
              border: "1px solid color-mix(in srgb, var(--color-pizarra) 24%, transparent)",
              backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 35%, transparent)",
            }}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: "8px",
              }}
            >
              <strong style={{ fontSize: "14px" }}>
                Marcadores ({marcadores.length})
              </strong>
              {marcadores.length > 0 && (
                <button
                  type="button"
                  className="boton-secundario"
                  onClick={() => setMarcadores([])}
                  style={{ padding: "4px 8px", fontSize: "12px" }}
                >
                  <RotateCcw size={13} />
                  <span>Limpiar</span>
                </button>
              )}
            </div>

            {marcadores.length === 0 ? (
              <Ayuda>
                Activa <strong>Modo inspección (#n)</strong> y haz clic sobre un elemento
                en la app para editar su texto, estilos en vivo y anotar cambios.
              </Ayuda>
            ) : (
              <div
                style={{
                  display: "grid",
                  gap: "12px",
                  maxHeight: "560px",
                  overflowY: "auto",
                  paddingRight: "2px",
                }}
              >
                {marcadores.map((m, idx) => (
                  <article
                    key={m.id}
                    style={{
                      display: "grid",
                      gap: "10px",
                      padding: "12px",
                      borderRadius: "10px",
                      border: "1px solid color-mix(in srgb, var(--color-pizarra) 24%, transparent)",
                      backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 55%, transparent)",
                    }}
                  >
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: "8px",
                      }}
                    >
                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: "8px",
                          minWidth: 0,
                        }}
                      >
                        <span
                          style={{
                            display: "inline-flex",
                            alignItems: "center",
                            justifyContent: "center",
                            padding: "2px 8px",
                            borderRadius: "999px",
                            fontSize: "12px",
                            fontWeight: 700,
                            backgroundColor: "color-mix(in srgb, var(--color-acento-primario) 24%, transparent)",
                            color: "var(--color-acento-suave)",
                          }}
                        >
                          #{idx + 1}
                        </span>
                        {m.componente && (
                          <strong
                            style={{
                              fontSize: "13px",
                              overflow: "hidden",
                              textOverflow: "ellipsis",
                              whiteSpace: "nowrap",
                            }}
                            title={m.componente}
                          >
                            {m.componente}
                          </strong>
                        )}
                      </div>
                      <button
                        type="button"
                        className="boton-secundario"
                        onClick={() => eliminarMarcador(m.id)}
                        aria-label={`Eliminar marcador #${idx + 1}`}
                        style={{ padding: "4px 6px" }}
                      >
                        <Trash2 size={13} />
                      </button>
                    </div>

                    <div style={{ display: "grid", gap: "4px", fontSize: "11px", opacity: 0.82 }}>
                      <code
                        style={{
                          wordBreak: "break-all",
                          padding: "4px 6px",
                          borderRadius: "6px",
                          backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 65%, transparent)",
                        }}
                      >
                        {m.selector}
                      </code>
                      {(m.origen || m.dimensiones) && (
                        <div
                          style={{
                            display: "flex",
                            flexWrap: "wrap",
                            justifyContent: "space-between",
                            gap: "6px",
                          }}
                        >
                          {m.origen && <span title={m.origen}>{m.origen}</span>}
                          {m.dimensiones && (
                            <span>
                              {Math.round(m.dimensiones.width)}×
                              {Math.round(m.dimensiones.height)}px
                            </span>
                          )}
                        </div>
                      )}
                    </div>

                    <label className="campo-grupo" style={{ margin: 0 }}>
                      <span className="campo-etiqueta">Texto visible (en vivo)</span>
                      <input
                        type="text"
                        className="campo-entrada"
                        value={m.texto_nuevo}
                        onChange={(e) => actualizarTextoMarcador(m.id, e.target.value)}
                        placeholder="Texto del elemento"
                      />
                    </label>

                    <div
                      style={{
                        display: "grid",
                        gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
                        gap: "8px",
                      }}
                    >
                      {CAMPOS_ESTILO_VIVO.map((campo) => (
                        <label key={campo.clave} className="campo-grupo" style={{ margin: 0 }}>
                          <span className="campo-etiqueta">{campo.etiqueta}</span>
                          <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                            {campo.esColor && (
                              <input
                                type="color"
                                value={normalizarHexColor(
                                  m.estilos_despues[campo.clave],
                                  campo.clave === "color" ? COLORES_CAMPO_DEFECTO.color : COLORES_CAMPO_DEFECTO.fondo
                                )}
                                onChange={(e) =>
                                  actualizarEstiloMarcador(m.id, campo.clave, e.target.value)
                                }
                                aria-label={`${campo.etiqueta} marcador #${idx + 1}`}
                                style={{
                                  width: "30px",
                                  height: "30px",
                                  padding: "1px",
                                  border: "none",
                                  borderRadius: "6px",
                                  cursor: "pointer",
                                  background: "transparent",
                                  flexShrink: 0,
                                }}
                              />
                            )}
                            <input
                              type="text"
                              className="campo-entrada"
                              value={m.estilos_despues[campo.clave]}
                              onChange={(e) =>
                                actualizarEstiloMarcador(m.id, campo.clave, e.target.value)
                              }
                              placeholder={campo.placeholder}
                            />
                          </div>
                        </label>
                      ))}
                    </div>

                    <label className="campo-grupo" style={{ margin: 0 }}>
                      <span className="campo-etiqueta">Qué cambiar</span>
                      <textarea
                        className="campo-entrada"
                        rows={2}
                        value={m.nota}
                        onChange={(e) => actualizarNotaMarcador(m.id, e.target.value)}
                        placeholder="Ej. Aumentar contraste y alinear a la izquierda"
                      />
                    </label>
                  </article>
                ))}
              </div>
            )}

            <button
              type="button"
              className="boton-primario"
              disabled={marcadores.length === 0 || enviandoCambios}
              onClick={() => void manejarEnviarCambiosAlChat()}
              style={{ width: "100%", justifyContent: "center" }}
            >
              {enviandoCambios ? (
                <>
                  <Loader2 size={15} className="icono-girando" />
                  <span>Generando CAMBIOS MAPA…</span>
                </>
              ) : (
                <>
                  <Copy size={15} />
                  <span>Copiar CAMBIOS MAPA para IA</span>
                </>
              )}
            </button>

            {ultimoBloqueCambios && (
              <pre
                style={{
                  margin: 0,
                  padding: "10px",
                  fontSize: "11px",
                  whiteSpace: "pre-wrap",
                  borderRadius: "8px",
                  backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 75%, transparent)",
                  maxHeight: "180px",
                  overflowY: "auto",
                }}
              >
                {ultimoBloqueCambios}
              </pre>
            )}
          </aside>
        </div>
      )}
    </div>
  );
}
