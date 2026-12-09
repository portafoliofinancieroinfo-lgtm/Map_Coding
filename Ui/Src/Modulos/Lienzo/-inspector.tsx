import {
  AlertCircle,
  AlertTriangle,
  Bot,
  CheckCircle2,
  Contrast,
  ImageDown,
  Layers,
  Loader2,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { elegirModeloRedaccion } from "../../Base/api";
import type {
  EscalaDispositivoExportacion,
  EstadoOllama,
  RespuestaValidarMarca,
  TipoImagenExportacion,
} from "../../Base/api";
import { CLAVES_COLOR, coloresPorDefecto } from "../../Base/colores";
import { PanelMotoresIA } from "./PanelMotoresIA";
import type { ArquetipoEstetico, PiezaActiva } from "../../Base/tipos";

interface PropsInspector {
  pieza: PiezaActiva;
  onActualizar: (parcial: Partial<PiezaActiva>) => void;
  tipoImagen: TipoImagenExportacion;
  onCambiarTipoImagen: (tipo: TipoImagenExportacion) => void;
  escala: EscalaDispositivoExportacion;
  onCambiarEscala: (escala: EscalaDispositivoExportacion) => void;
  exportando: boolean;
  onExportarRender: () => void;
  errorExportacion: string | null;
  estadoOllama: EstadoOllama | null;
  temaIA: string;
  onCambiarTemaIA: (tema: string) => void;
  generandoCopy: boolean;
  onGenerarCopyIA: () => void;
  iterandoIA: boolean;
  onIterarPiezaIA: () => void;
  intentosIteracion: number | null;
  validandoMarca: boolean;
  onValidarMarca: () => void;
  validacionMarca: RespuestaValidarMarca | null;
  errorIA: string | null;
  onRefrescarEstadoIA: () => void;
}

const ARQUETIPOS: Array<{ id: ArquetipoEstetico; nombre: string }> = [
  { id: "m13-fusion", nombre: "M13 Fusion" },
  { id: "questrade-editorial", nombre: "Questrade Editorial" },
  { id: "zero-bento", nombre: "Zero Bento" },
  { id: "kit-101-redes", nombre: "101 Kit Redes" },
];

export function InspectorLienzo({
  pieza,
  onActualizar,
  tipoImagen,
  onCambiarTipoImagen,
  escala,
  onCambiarEscala,
  exportando,
  onExportarRender,
  errorExportacion,
  estadoOllama,
  temaIA,
  onCambiarTemaIA,
  generandoCopy,
  onGenerarCopyIA,
  iterandoIA,
  onIterarPiezaIA,
  intentosIteracion,
  validandoMarca,
  onValidarMarca,
  validacionMarca,
  errorIA,
  onRefrescarEstadoIA,
}: PropsInspector) {
  const ollamaConectado = Boolean(estadoOllama?.disponible);
  const modelosDetectados = estadoOllama?.modelos_instalados ?? [];

  return (
    <aside className="panel-oscuro" aria-label="Inspector de pieza">
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          paddingBottom: "12px",
          borderBottom: "var(--borde-oscuro)",
          marginBottom: "16px",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <Layers size={16} color="#7090E8" />
          <strong style={{ fontSize: "14px" }}>Inspector de pieza</strong>
        </div>
        <span
          style={{
            fontFamily: "var(--fuente-mono)",
            fontSize: "11px",
            color: "var(--color-acento-creativo)",
          }}
        >
          {pieza.formato.toUpperCase()} / {pieza.variante}
        </span>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-arquetipo">
            Arquetipo estetico
          </label>
          <select
            id="inspector-arquetipo"
            className="campo-select"
            value={pieza.arquetipo}
            onChange={(evento) =>
              onActualizar({ arquetipo: evento.target.value as ArquetipoEstetico })
            }
          >
            {ARQUETIPOS.map((arq) => (
              <option key={arq.id} value={arq.id}>
                {arq.nombre}
              </option>
            ))}
          </select>
        </div>

        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-etiqueta">
            Etiqueta superior
          </label>
          <input
            id="inspector-etiqueta"
            className="campo-entrada"
            value={pieza.etiqueta}
            onChange={(evento) => onActualizar({ etiqueta: evento.target.value })}
          />
        </div>

        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-titular">
            Titular display (Zero)
          </label>
          <textarea
            id="inspector-titular"
            className="campo-area"
            rows={3}
            value={pieza.titular}
            onChange={(evento) => onActualizar({ titular: evento.target.value })}
          />
        </div>

        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-subtitulo">
            Subtitulo
          </label>
          <textarea
            id="inspector-subtitulo"
            className="campo-area"
            rows={3}
            value={pieza.subtitulo}
            onChange={(evento) => onActualizar({ subtitulo: evento.target.value })}
          />
        </div>

        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-cta">
            Texto de accion (CTA)
          </label>
          <input
            id="inspector-cta"
            className="campo-entrada"
            value={pieza.cta}
            onChange={(evento) => onActualizar({ cta: evento.target.value })}
          />
        </div>

        <button
          type="button"
          className="boton-secundario"
          onClick={() => onActualizar({ contraste_claro: !pieza.contraste_claro })}
        >
          <Contrast size={15} />
          <span>
            {pieza.contraste_claro
              ? "Cambiar a fondo profundo M13"
              : "Alternar contraste claro Questrade"}
          </span>
        </button>

        <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <strong style={{ fontSize: "13px" }}>Colores</strong>
            {pieza.colores && Object.keys(pieza.colores).length > 0 && (
              <button
                type="button"
                className="boton-secundario"
                style={{ fontSize: "11px", padding: "3px 8px" }}
                onClick={() => onActualizar({ colores: undefined })}
              >
                Restablecer
              </button>
            )}
          </div>
          <div className="selector-colores">
            {CLAVES_COLOR.map(({ clave, nombre }) => (
              <label key={clave}>
                <input
                  type="color"
                  aria-label={`Color de ${nombre.toLowerCase()}`}
                  value={(pieza.colores?.[clave] ?? coloresPorDefecto(pieza.contraste_claro)[clave]).toLowerCase()}
                  onChange={(evento) =>
                    onActualizar({
                      colores: { ...pieza.colores, [clave]: evento.target.value.toUpperCase() },
                    })
                  }
                />
                {nombre}
              </label>
            ))}
          </div>
        </div>

        <div
          style={{
            paddingTop: "12px",
            borderTop: "var(--borde-oscuro)",
            display: "flex",
            flexDirection: "column",
            gap: "10px",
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
            <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
              <Bot size={15} color="#F9AFED" />
              <strong style={{ fontSize: "13px" }}>Asistente IA (Ollama)</strong>
            </div>
            <span
              className={`pildora-estado ${ollamaConectado ? "en-linea" : "offline"}`}
              title={
                modelosDetectados.length > 0
                  ? `Modelos: ${modelosDetectados.join(", ")}`
                  : estadoOllama?.error ?? "Sin conexion con Ollama"
              }
            >
              {ollamaConectado
                ? `Conectado (${modelosDetectados.length})`
                : "Offline"}
            </span>
          </div>

          <PanelMotoresIA onMotorIniciado={onRefrescarEstadoIA} />

          {ollamaConectado && modelosDetectados.length > 0 && (
            <div
              style={{
                fontFamily: "var(--fuente-mono)",
                fontSize: "11px",
                color: "var(--color-texto-frio)",
                overflow: "hidden",
                textOverflow: "ellipsis",
                whiteSpace: "nowrap",
              }}
            >
              Modelo: {elegirModeloRedaccion(modelosDetectados)}
            </div>
          )}

          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="inspector-tema-ia">
              Tema o idea
            </label>
            <input
              id="inspector-tema-ia"
              className="campo-entrada"
              placeholder="Ej. Automatiza tus piezas 4:5 en local"
              value={temaIA}
              disabled={generandoCopy || iterandoIA}
              onChange={(evento) => onCambiarTemaIA(evento.target.value)}
            />
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px" }}>
            <button
              type="button"
              className="boton-primario"
              disabled={validandoMarca || generandoCopy || iterandoIA || !temaIA.trim()}
              onClick={onGenerarCopyIA}
              style={{ justifyContent: "center", fontSize: "12px", padding: "8px 10px" }}
            >
              {generandoCopy ? <Loader2 size={14} /> : <Sparkles size={14} />}
              <span>{generandoCopy ? "Generando..." : "Generar Copy IA"}</span>
            </button>

            <button
              type="button"
              className="boton-primario"
              disabled={validandoMarca || generandoCopy || iterandoIA || !temaIA.trim()}
              onClick={onIterarPiezaIA}
              style={{ justifyContent: "center", fontSize: "12px", padding: "8px 10px" }}
            >
              {iterandoIA ? <Loader2 size={14} /> : <RefreshCw size={14} />}
              <span>{iterandoIA ? "Iterando..." : "Auto-iterar IA"}</span>
            </button>
          </div>

          <button
            type="button"
            className="boton-secundario"
            disabled={validandoMarca || generandoCopy || iterandoIA}
            onClick={onValidarMarca}
            style={{ width: "100%", justifyContent: "center", fontSize: "12px", padding: "8px 10px" }}
          >
            {validandoMarca ? <Loader2 size={14} /> : <ShieldCheck size={14} />}
            <span>{validandoMarca ? "Validando..." : "Validar Marca"}</span>
          </button>

          {errorIA && (
            <div
              role="alert"
              style={{
                padding: "8px 10px",
                borderRadius: "var(--radio-control)",
                border: "1px solid rgba(249, 175, 237, 0.45)",
                background: "rgba(249, 175, 237, 0.12)",
                display: "flex",
                alignItems: "flex-start",
                gap: "8px",
                fontSize: "12px",
                color: "#F9AFED",
              }}
            >
              <AlertCircle size={14} style={{ flexShrink: 0, marginTop: "1px" }} />
              <span>{errorIA}</span>
            </div>
          )}

          {validacionMarca && (
            <div
              style={{
                padding: "8px 10px",
                borderRadius: "var(--radio-control)",
                border: validacionMarca.valido
                  ? "1px solid rgba(112, 232, 168, 0.4)"
                  : "1px solid rgba(249, 175, 237, 0.45)",
                background: validacionMarca.valido
                  ? "rgba(32, 111, 227, 0.14)"
                  : "rgba(249, 175, 237, 0.1)",
                display: "flex",
                flexDirection: "column",
                gap: "6px",
                fontSize: "12px",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                {validacionMarca.valido ? (
                  <CheckCircle2 size={14} color="#70E8A8" />
                ) : (
                  <AlertTriangle size={14} color="#F9AFED" />
                )}
                <strong>
                  {validacionMarca.valido
                    ? "Copy valido segun reglas de marca"
                    : "Alertas de marca"}
                </strong>
              </div>

              {intentosIteracion !== null && (
                <div
                  style={{
                    fontFamily: "var(--fuente-mono)",
                    fontSize: "11px",
                    color: "var(--color-acento-creativo)",
                  }}
                >
                  Auto-iterado en {intentosIteracion}{" "}
                  {intentosIteracion === 1 ? "intento" : "intentos"}
                </div>
              )}

              {!validacionMarca.valido && validacionMarca.alertas.length > 0 && (
                <ul
                  style={{
                    margin: 0,
                    paddingLeft: "16px",
                    display: "flex",
                    flexDirection: "column",
                    gap: "3px",
                    color: "var(--color-texto-frio)",
                  }}
                >
                  {validacionMarca.alertas.map((alerta, indice) => (
                    <li key={`${indice}-${alerta}`}>{alerta}</li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>

        <div
          style={{
            paddingTop: "12px",
            borderTop: "var(--borde-oscuro)",
            display: "flex",
            flexDirection: "column",
            gap: "12px",
          }}
        >
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="inspector-tipo-imagen">
                Formato imagen
              </label>
              <select
                id="inspector-tipo-imagen"
                className="campo-select"
                value={tipoImagen}
                disabled={exportando}
                onChange={(evento) =>
                  onCambiarTipoImagen(evento.target.value as TipoImagenExportacion)
                }
              >
                <option value="png">PNG</option>
                <option value="webp">WebP</option>
              </select>
            </div>

            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="inspector-escala">
                Escala
              </label>
              <select
                id="inspector-escala"
                className="campo-select"
                value={escala}
                disabled={exportando}
                onChange={(evento) =>
                  onCambiarEscala(
                    Number(evento.target.value) === 2 ? 2 : 1
                  )
                }
              >
                <option value={1}>1x</option>
                <option value={2}>2x</option>
              </select>
            </div>
          </div>

          <button
            type="button"
            className="boton-primario"
            disabled={exportando}
            onClick={onExportarRender}
            style={{ width: "100%", justifyContent: "center" }}
          >
            {exportando ? <Loader2 size={15} /> : <ImageDown size={15} />}
            <span>{exportando ? "Exportando..." : "Exportar"}</span>
          </button>

          {errorExportacion && (
            <div
              role="alert"
              style={{
                padding: "10px 12px",
                borderRadius: "var(--radio-control)",
                border: "1px solid rgba(249, 175, 237, 0.45)",
                background: "rgba(249, 175, 237, 0.12)",
                display: "flex",
                alignItems: "flex-start",
                gap: "8px",
                fontSize: "12px",
                color: "#F9AFED",
              }}
            >
              <AlertCircle size={15} style={{ flexShrink: 0, marginTop: "1px" }} />
              <span>{errorExportacion}</span>
            </div>
          )}
        </div>

        <div
          style={{
            padding: "10px 12px",
            borderRadius: "var(--radio-control)",
            border: "var(--borde-oscuro)",
            background: "rgba(32, 111, 227, 0.08)",
            display: "flex",
            alignItems: "center",
            gap: "8px",
            fontSize: "12px",
            color: "var(--color-texto-frio)",
          }}
        >
          <Sparkles size={14} color="#F9AFED" />
          <span>
            Variante {pieza.variante} activa. Tokens M13 + Questrade listos para exportar.
          </span>
        </div>
      </div>
    </aside>
  );
}
