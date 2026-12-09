import { ExternalLink, FileJson, ImageDown, Loader2, RefreshCw, ShieldCheck, Sparkles } from "lucide-react";
import { elegirModeloRedaccion } from "../../Base/api";
import type {
  EscalaDispositivoExportacion,
  EstadoOllama,
  RespuestaExportarRender,
  RespuestaValidarMarca,
  TipoImagenExportacion,
} from "../../Base/api";
import { Avanzado, Aviso, Ayuda, Paso } from "../../Base/componentes";
import { CLAVES_COLOR, coloresPorDefecto } from "../../Base/colores";
import { PanelMotoresIA } from "./PanelMotoresIA";
import { BarraFormatos, nombreDestino } from "./-barra-formatos";
import type { ArquetipoEstetico, FormatoPieza, PiezaActiva, VariantePieza } from "../../Base/tipos";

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
  ultimaExportacion: RespuestaExportarRender | null;
  onExportarArchivoPieza: () => void;
  mensajeExportacion: string | null;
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

const ESTILOS: Array<{ id: ArquetipoEstetico; nombre: string }> = [
  { id: "m13-fusion", nombre: "Fusión oscura" },
  { id: "questrade-editorial", nombre: "Editorial clara" },
  { id: "zero-bento", nombre: "Bloques modernos" },
  { id: "kit-101-redes", nombre: "Kit para redes" },
];

export function InspectorLienzo(p: PropsInspector) {
  const { pieza, onActualizar } = p;
  const ocupadoIA = p.generandoCopy || p.iterandoIA || p.validandoMarca;
  const hayTema = p.temaIA.trim().length > 0;
  const modelos = p.estadoOllama?.modelos_instalados ?? [];
  const personalizados = pieza.colores && Object.keys(pieza.colores).length > 0;

  function conConfirmacion(accion: () => void) {
    // La IA reemplaza el texto escrito: se pide confirmación para no perderlo sin querer.
    if (window.confirm("La IA reemplazará el mensaje que tienes ahora. ¿Quieres continuar?")) accion();
  }

  return (
    <aside className="lienzo-pasos" aria-label="Pasos para crear tu publicación">
      <BarraFormatos
        formato={pieza.formato}
        onCambiarFormato={(formato: FormatoPieza) => onActualizar({ formato })}
      />

      <Paso numero={2} titulo="Escribe tu mensaje" ayuda="Lo que escribas aparece al instante en la vista previa.">
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-titular">Titular</label>
          <textarea id="inspector-titular" className="campo-area" rows={2} value={pieza.titular}
            onChange={(e) => onActualizar({ titular: e.target.value })} />
          <Ayuda>La frase grande. Lo mejor es que sea corta y clara.</Ayuda>
        </div>
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-subtitulo">Subtítulo</label>
          <textarea id="inspector-subtitulo" className="campo-area" rows={2} value={pieza.subtitulo}
            onChange={(e) => onActualizar({ subtitulo: e.target.value })} />
          <Ayuda>Una explicación breve debajo del titular.</Ayuda>
        </div>
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-cta">Texto del botón</label>
          <input id="inspector-cta" className="campo-entrada" value={pieza.cta}
            onChange={(e) => onActualizar({ cta: e.target.value })} />
          <Ayuda>Lo que quieres que haga la gente. Por ejemplo: «Escríbenos».</Ayuda>
        </div>

        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-tema-ia">¿De qué trata tu publicación?</label>
          <input id="inspector-tema-ia" className="campo-entrada" value={p.temaIA}
            placeholder="Ej.: Descuento de verano en mi tienda" disabled={ocupadoIA}
            onChange={(e) => p.onCambiarTemaIA(e.target.value)} />
          <Ayuda>Cuéntalo con tus palabras y la IA escribirá el mensaje por ti.</Ayuda>
        </div>
        <div className="lienzo-acciones">
          <button type="button" className="boton-primario" disabled={ocupadoIA || !hayTema}
            onClick={() => conConfirmacion(p.onGenerarCopyIA)}>
            {p.generandoCopy ? <Loader2 size={15} /> : <Sparkles size={15} />}
            <span>{p.generandoCopy ? "Escribiendo tu mensaje…" : "Pídele ayuda a la IA"}</span>
          </button>
          {!hayTema && <Ayuda>Escribe primero de qué trata tu publicación.</Ayuda>}
        </div>
        {p.errorIA && (
          <Aviso tipo="alerta">
            No se pudo pedir ayuda a la IA ({p.errorIA}). Revisa que el asistente esté encendido (en «Opciones avanzadas») e inténtalo de nuevo.
          </Aviso>
        )}
      </Paso>

      <Paso numero={3} titulo="Elige los colores" ayuda="No es obligatorio: ya tiene buenos colores.">
        <Avanzado resumen="Cambiar colores">
          <div className="selector-colores">
            {CLAVES_COLOR.map(({ clave, nombre }) => (
              <label key={clave}>
                <input type="color" aria-label={`Color de ${nombre.toLowerCase()}`}
                  value={(pieza.colores?.[clave] ?? coloresPorDefecto(pieza.contraste_claro)[clave]).toLowerCase()}
                  onChange={(e) => onActualizar({ colores: { ...pieza.colores, [clave]: e.target.value.toUpperCase() } })} />
                {nombre}
              </label>
            ))}
          </div>
          {personalizados ? (
            <button type="button" className="boton-secundario" onClick={() => {
              if (window.confirm("Se perderán los colores que elegiste. ¿Volver a los colores originales?"))
                onActualizar({ colores: undefined });
            }}>Volver a los colores originales</button>
          ) : (
            <Ayuda>Estás usando los colores originales.</Ayuda>
          )}
        </Avanzado>
      </Paso>

      <Paso numero={4} titulo="Descarga tu imagen" ayuda={`Se creará una imagen lista para ${nombreDestino(pieza.formato)}.`}>
        <button type="button" className="boton-primario boton-grande" disabled={p.exportando}
          aria-describedby="ayuda-descarga" onClick={p.onExportarRender}>
          {p.exportando ? <Loader2 size={18} /> : <ImageDown size={18} />}
          <span>{p.exportando ? "Creando tu imagen…" : "Descargar imagen"}</span>
        </button>
        <Ayuda>
          <span id="ayuda-descarga">
            {p.exportando ? "Esto puede tardar unos segundos. No cierres esta ventana." : "Tarda unos segundos."}
          </span>
        </Ayuda>
        {p.errorExportacion && (
          <Aviso tipo="alerta">
            No se pudo crear la imagen ({p.errorExportacion}). Revisa que Map Studio esté funcionando e inténtalo de nuevo.
          </Aviso>
        )}
        {p.ultimaExportacion && !p.exportando && (
          <Aviso tipo="exito">
            <strong>¡Listo! Tu imagen está creada.</strong>
            <div className="lienzo-resultado">
              <img src={p.ultimaExportacion.url_descarga} alt="Tu imagen terminada" decoding="async" />
              <div>
                <a href={p.ultimaExportacion.url_descarga} target="_blank" rel="noreferrer" className="boton-secundario"
                  style={{ textDecoration: "none" }}>
                  <ExternalLink size={14} /><span>Abrir imagen</span>
                </a>
                <Ayuda>Guardada en: {p.ultimaExportacion.ruta_salida}</Ayuda>
              </div>
            </div>
          </Aviso>
        )}
        {p.mensajeExportacion && <Aviso tipo="exito">{p.mensajeExportacion}</Aviso>}
      </Paso>

      <Avanzado resumen="Opciones avanzadas">
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-arquetipo">Estilo visual</label>
          <select id="inspector-arquetipo" className="campo-select" value={pieza.arquetipo}
            onChange={(e) => onActualizar({ arquetipo: e.target.value as ArquetipoEstetico })}>
            {ESTILOS.map((a) => <option key={a.id} value={a.id}>{a.nombre}</option>)}
          </select>
        </div>
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-etiqueta">Etiqueta pequeña de arriba</label>
          <input id="inspector-etiqueta" className="campo-entrada" value={pieza.etiqueta}
            onChange={(e) => onActualizar({ etiqueta: e.target.value })} />
        </div>
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-variante">Versión del diseño</label>
          <select id="inspector-variante" className="campo-select" value={pieza.variante}
            onChange={(e) => onActualizar({ variante: e.target.value as VariantePieza })}>
            <option value="A">Versión A (variante A)</option>
            <option value="B">Versión B (variante B)</option>
          </select>
        </div>
        <button type="button" className="boton-secundario"
          onClick={() => onActualizar({ contraste_claro: !pieza.contraste_claro })}>
          <span>{pieza.contraste_claro ? "Usar fondo oscuro" : "Usar fondo claro"}</span>
        </button>
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-tipo-imagen">Tipo de archivo</label>
          <select id="inspector-tipo-imagen" className="campo-select" value={p.tipoImagen} disabled={p.exportando}
            onChange={(e) => p.onCambiarTipoImagen(e.target.value as TipoImagenExportacion)}>
            <option value="png">PNG (máxima calidad)</option>
            <option value="webp">WebP (pesa menos)</option>
          </select>
        </div>
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="inspector-escala">Nitidez</label>
          <select id="inspector-escala" className="campo-select" value={p.escala} disabled={p.exportando}
            onChange={(e) => p.onCambiarEscala(Number(e.target.value) === 2 ? 2 : 1)}>
            <option value={1}>Normal</option>
            <option value={2}>Doble (más grande y pesada)</option>
          </select>
        </div>
        <button type="button" className="boton-secundario" onClick={p.onExportarArchivoPieza}>
          <FileJson size={14} /><span>Guardar los datos de la pieza (JSON)</span>
        </button>

        <p className="lienzo-subtitulo">Consejos para mejorar tu texto</p>
        <div className="lienzo-acciones">
          <button type="button" className="boton-secundario" disabled={ocupadoIA} onClick={p.onValidarMarca}>
            {p.validandoMarca ? <Loader2 size={14} /> : <ShieldCheck size={14} />}
            <span>{p.validandoMarca ? "Revisando…" : "Revisar mi texto"}</span>
          </button>
          <button type="button" className="boton-secundario" disabled={ocupadoIA || !hayTema}
            onClick={() => conConfirmacion(p.onIterarPiezaIA)}>
            {p.iterandoIA ? <Loader2 size={14} /> : <RefreshCw size={14} />}
            <span>{p.iterandoIA ? "Mejorando…" : "Mejorar con IA (hasta 3 intentos)"}</span>
          </button>
        </div>
        {!hayTema && <Ayuda>Para mejorar con IA, escribe antes de qué trata tu publicación en el paso 2.</Ayuda>}
        {p.validacionMarca && (
          p.validacionMarca.valido ? (
            <Aviso tipo="exito">Tu texto cumple todos los consejos.
              {p.intentosIteracion !== null && ` La IA lo mejoró en ${p.intentosIteracion} ${p.intentosIteracion === 1 ? "intento" : "intentos"}.`}
            </Aviso>
          ) : (
            <Aviso tipo="info">
              Podrías mejorar esto:
              <ul>{p.validacionMarca.alertas.map((a, i) => <li key={`${i}-${a}`}>{a}</li>)}</ul>
            </Aviso>
          )
        )}

        <p className="lienzo-subtitulo">Modelo de IA</p>
        <Ayuda>{modelos.length > 0 ? `En uso: ${elegirModeloRedaccion(modelos)}` : "Todavía no hay un modelo de IA disponible."}</Ayuda>
        <PanelMotoresIA onMotorIniciado={p.onRefrescarEstadoIA} />
      </Avanzado>
    </aside>
  );
}
