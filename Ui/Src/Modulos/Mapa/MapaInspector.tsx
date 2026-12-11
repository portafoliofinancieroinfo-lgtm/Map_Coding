import { Check, ClipboardCopy, RefreshCw, ShieldCheck, Trash2 } from "lucide-react";
import { SelloExoneracion } from "../../Base/SelloExoneracion";
import type {
  ConexionMapaProyecto,
  MarcadorInspectorVivo,
  RespuestaMapaProyecto,
  ResultadoSello,
} from "../../Base/tipos";
import type { PropuestaPantalla } from "./MapaTipos";

interface PropsMapaInspector {
  rutaApp: string;
  marcadores: MarcadorInspectorVivo[];
  indiceMarcadorActivo: number;
  marcadorActivo: MarcadorInspectorVivo | null;
  rutaOrigenActiva: string;
  conexionesRelacionadas: ConexionMapaProyecto[];
  mapa: RespuestaMapaProyecto | null;
  sello: ResultadoSello | null;
  cargandoSello: boolean;
  propuestas: PropuestaPantalla[];
  propuestaActiva: PropuestaPantalla | null;
  copiadoReciente: "cambios" | "contexto" | null;
  onLimpiarMarcadores: () => void;
  onSeleccionarMarcador: (idx: number, origen?: string) => void;
  onEliminarMarcador: (idx: number) => void;
  onActualizarMarcadorActivo: (
    parcial: Partial<MarcadorInspectorVivo>,
    cssPreview?: Record<string, string>,
    textoPreview?: string
  ) => void;
  onActualizarEstiloMarcador: (
    prop: "color" | "backgroundColor" | "fontSize" | "padding",
    valor: string
  ) => void;
  onEvaluarSello: () => void;
  onClickHallazgoSello: (archivo: string, linea: number) => void;
  onAbrirPropuesta: (propuesta: PropuestaPantalla) => void;
  onCopiarCambiosMapa: () => void;
  onCopiarContextoMapa: () => void;
}

export function MapaInspector({
  rutaApp,
  marcadores,
  indiceMarcadorActivo,
  marcadorActivo,
  rutaOrigenActiva,
  conexionesRelacionadas,
  mapa,
  sello,
  cargandoSello,
  propuestas,
  propuestaActiva,
  copiadoReciente,
  onLimpiarMarcadores,
  onSeleccionarMarcador,
  onEliminarMarcador,
  onActualizarMarcadorActivo,
  onActualizarEstiloMarcador,
  onEvaluarSello,
  onClickHallazgoSello,
  onAbrirPropuesta,
  onCopiarCambiosMapa,
  onCopiarContextoMapa,
}: PropsMapaInspector) {
  return (
    <aside className="mapa-inspector" aria-label="Inspector y Modo Desarrollador">
      <div className="mapa-inspector-titulo">
        <h2>Inspector & Modo Dev</h2>
        {marcadores.length > 0 && (
          <button
            type="button"
            className="mapa-chip"
            onClick={onLimpiarMarcadores}
          >
            <Trash2 size={12} />
            <span>Limpiar</span>
          </button>
        )}
      </div>

      <div className="mapa-caja-origen">
        <strong>{marcadorActivo?.componente || "Origen activo"}</strong>
        <code>{rutaOrigenActiva || "Selecciona un archivo o marca un elemento"}</code>
        {marcadorActivo?.selector && (
          <code>Selector: {marcadorActivo.selector}</code>
        )}
      </div>

      <div>
        <div className="campo-etiqueta" style={{ marginBottom: 6 }}>
          Marcadores ({marcadores.length})
        </div>
        {marcadores.length > 0 ? (
          <div className="mapa-marcadores-lista">
            {marcadores.map((item, idx) => (
              <div
                key={`${item.selector ?? "sel"}-${idx}`}
                className={`mapa-marcador-item ${idx === indiceMarcadorActivo ? "activo" : ""}`}
                onClick={() => onSeleccionarMarcador(idx, item.origen)}
              >
                <span className="mapa-marcador-num">#{item.numero ?? idx + 1}</span>
                <div className="mapa-marcador-info">
                  <div>{item.componente || item.texto_visible || item.selector}</div>
                  <small>{item.origen || item.selector}</small>
                </div>
                <button
                  type="button"
                  className="mapa-chip"
                  aria-label={`Eliminar marcador ${idx + 1}`}
                  onClick={(ev) => {
                    ev.stopPropagation();
                    onEliminarMarcador(idx);
                  }}
                >
                  ×
                </button>
              </div>
            ))}
          </div>
        ) : (
          <p className="ayuda-campo" style={{ margin: 0 }}>
            Activa <strong>Marcar #n</strong> y haz clic sobre la app en vivo para capturar elementos.
          </p>
        )}
      </div>

      {marcadorActivo && (
        <div className="mapa-editor-grid">
          <div className="campo-etiqueta">Edicion en vivo (#{marcadorActivo.numero})</div>
          <div className="mapa-editor-fila">
            <label htmlFor="mapa-txt">Texto</label>
            <input
              id="mapa-txt"
              type="text"
              className="mapa-input"
              value={marcadorActivo.texto_nuevo ?? ""}
              onChange={(ev) => {
                const val = ev.target.value;
                onActualizarMarcadorActivo({ texto_nuevo: val }, undefined, val);
              }}
            />
          </div>
          <div className="mapa-editor-fila">
            <label htmlFor="mapa-color">color</label>
            <input
              id="mapa-color"
              type="text"
              className="mapa-input"
              value={marcadorActivo.estilos_despues?.color ?? ""}
              onChange={(ev) => onActualizarEstiloMarcador("color", ev.target.value)}
            />
          </div>
          <div className="mapa-editor-fila">
            <label htmlFor="mapa-bg">background</label>
            <input
              id="mapa-bg"
              type="text"
              className="mapa-input"
              value={marcadorActivo.estilos_despues?.backgroundColor ?? ""}
              onChange={(ev) => onActualizarEstiloMarcador("backgroundColor", ev.target.value)}
            />
          </div>
          <div className="mapa-editor-fila">
            <label htmlFor="mapa-fs">fontSize</label>
            <input
              id="mapa-fs"
              type="text"
              className="mapa-input"
              value={marcadorActivo.estilos_despues?.fontSize ?? ""}
              onChange={(ev) => onActualizarEstiloMarcador("fontSize", ev.target.value)}
            />
          </div>
          <div className="mapa-editor-fila">
            <label htmlFor="mapa-pad">padding</label>
            <input
              id="mapa-pad"
              type="text"
              className="mapa-input"
              value={marcadorActivo.estilos_despues?.padding ?? ""}
              onChange={(ev) => onActualizarEstiloMarcador("padding", ev.target.value)}
            />
          </div>
          <textarea
            className="mapa-textarea"
            placeholder="Nota para el agente (ej. alinear boton y usar token primario)"
            value={marcadorActivo.nota ?? ""}
            onChange={(ev) => onActualizarMarcadorActivo({ nota: ev.target.value })}
            aria-label="Nota del marcador"
          />
        </div>
      )}

      <div>
        <div className="campo-etiqueta" style={{ marginBottom: 6 }}>
          API y Handlers Backend ({conexionesRelacionadas.length})
        </div>
        {conexionesRelacionadas.length > 0 ? (
          <ul className="mapa-lista-codigo">
            {conexionesRelacionadas.map((conn) => (
              <li key={conn.ruta} className="mapa-codigo-item">
                <strong>{conn.metodos_back.join("/") || "API"}</strong> {conn.ruta}
                {conn.endpoints_back.map((ep) => (
                  <div key={`${ep.archivo}:${ep.linea}`}>
                    {ep.archivo}:{ep.linea} ({ep.funcion})
                  </div>
                ))}
              </li>
            ))}
          </ul>
        ) : (
          <p className="ayuda-campo" style={{ margin: 0 }}>
            {mapa
              ? "No hay endpoints cruzados para el origen actual."
              : "Indexa el proyecto para cruzar rutas API y handlers archivo:linea."}
          </p>
        )}
      </div>

      <div className="sello-tarjeta-inspector">
        <div className="sello-cabecera">
          <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <ShieldCheck size={14} />
            <strong>Sello de originalidad</strong>
          </div>
          <button
            type="button"
            className="mapa-chip"
            onClick={onEvaluarSello}
            disabled={cargandoSello}
          >
            <RefreshCw size={12} className={cargandoSello ? "girar" : undefined} />
            <span>{cargandoSello ? "Evaluando..." : "Evaluar Sello"}</span>
          </button>
        </div>

        {sello ? (
          <>
            <div className="sello-puntaje-fila">
              <strong className="sello-puntaje-valor">{sello.puntaje}/100</strong>
              <span className="ayuda-campo" style={{ margin: 0 }}>
                {sello.total_hallazgos} hallazgo(s)
              </span>
            </div>

            <div className="sello-desglose">
              <span className="sello-nivel">Piso: {sello.desglose.piso ?? 0}</span>
              <span className="sello-nivel">Reflejo: {sello.desglose.reflejo ?? 0}</span>
              <span className="sello-nivel">Acabado: {sello.desglose.acabado ?? 0}</span>
            </div>

            {sello.hallazgos.length === 0 ? (
              <p className="ayuda-campo" style={{ margin: 0 }}>
                Sin hallazgos de originalidad.
              </p>
            ) : (
              <div className="sello-lista">
                {sello.hallazgos.map((h, idx) => (
                  <div key={`${h.id}-${h.archivo}-${h.linea}-${idx}`} className="sello-hallazgo">
                    <div className="sello-hallazgo-top">
                      <span className="etiqueta-item">{h.id}</span>
                      <span className="sello-nivel-badge">{h.nivel}</span>
                    </div>
                    <button
                      type="button"
                      className="sello-ruta-btn"
                      title="Seleccionar en mapa y copiar archivo:linea"
                      onClick={() => onClickHallazgoSello(h.archivo, h.linea)}
                    >
                      {h.archivo}:{h.linea}
                    </button>
                    {h.como_arreglar && (
                      <p className="sello-arreglar">{h.como_arreglar}</p>
                    )}
                    <SelloExoneracion
                      hallazgo={h}
                      proyecto={rutaApp.trim() || undefined}
                      onExonerado={onEvaluarSello}
                    />
                  </div>
                ))}
              </div>
            )}
          </>
        ) : (
          <p className="ayuda-campo" style={{ margin: 0 }}>
            Pulsa <strong>Evaluar Sello</strong> o actualiza el mapa para medir originalidad sin IA.
          </p>
        )}
      </div>

      <div className="mapa-propuestas-tarjeta">
        <div className="sello-cabecera">
          <strong>Propuestas de pantalla</strong>
          <span className="etiqueta-item">{propuestas.length}</span>
        </div>
        {propuestas.length > 0 ? (
          <div className="mapa-propuestas-lista">
            {propuestas.map((propuesta) => (
              <div
                key={propuesta.id}
                className={`mapa-propuesta-item ${
                  propuestaActiva?.id === propuesta.id ? "activa" : ""
                }`}
              >
                <div className="mapa-propuesta-cabecera">
                  <strong>{propuesta.nombre}</strong>
                  <span className="sello-nivel-badge">{propuesta.estado}</span>
                </div>
                <div className="mapa-propuesta-origen">{propuesta.origen_archivo}</div>
                <button
                  type="button"
                  className="mapa-chip"
                  onClick={() => onAbrirPropuesta(propuesta)}
                >
                  Abrir propuesta
                </button>
              </div>
            ))}
          </div>
        ) : (
          <p className="ayuda-campo" style={{ margin: 0 }}>
            Sin propuestas guardadas en <code>mundo_propuestas</code>.
          </p>
        )}
      </div>

      <div className="mapa-acciones-portapapeles">
        <button
          type="button"
          className="boton-primario"
          onClick={onCopiarCambiosMapa}
        >
          {copiadoReciente === "cambios" ? <Check size={14} /> : <ClipboardCopy size={14} />}
          <span>
            {copiadoReciente === "cambios" ? "CAMBIOS MAPA copiado" : "Copiar CAMBIOS MAPA"}
          </span>
        </button>
        <button
          type="button"
          className="boton-secundario"
          onClick={onCopiarContextoMapa}
        >
          {copiadoReciente === "contexto" ? <Check size={14} /> : <ClipboardCopy size={14} />}
          <span>
            {copiadoReciente === "contexto" ? "CONTEXTO MAPA copiado" : "Copiar CONTEXTO MAPA"}
          </span>
        </button>
      </div>
    </aside>
  );
}
