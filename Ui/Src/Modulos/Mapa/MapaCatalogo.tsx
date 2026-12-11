import { Layers } from "lucide-react";
import type { PiezaCatalogoVivo } from "../../Base/tipos";
import { construirPreviewHtml } from "./MapaTipos";

interface PropsMapaCatalogo {
  piezasFiltradas: PiezaCatalogoVivo[];
  piezaSeleccionadaId: string;
  onSeleccionarPieza: (pieza: PiezaCatalogoVivo) => void;
}

export function MapaCatalogo({
  piezasFiltradas,
  piezaSeleccionadaId,
  onSeleccionarPieza,
}: PropsMapaCatalogo) {
  if (piezasFiltradas.length === 0) {
    return (
      <div className="mapa-vacio">
        <Layers size={34} />
        <h3>Catalogo vivo vacio</h3>
        <p>
          Pulsa <strong>Indexar proyecto</strong> para sincronizar objetos y pantallas desde
          el codigo fuente hacia la grilla visual.
        </p>
      </div>
    );
  }

  return (
    <div className="mapa-catalogo-grilla">
      {piezasFiltradas.map((pieza) => (
        <article
          key={pieza.id}
          className={`mapa-pieza-tarjeta ${
            piezaSeleccionadaId === pieza.id ? "activa" : ""
          }`}
          onClick={() => onSeleccionarPieza(pieza)}
        >
          <div className="mapa-pieza-cabecera">
            <h3 className="mapa-pieza-titulo" title={pieza.nombre}>
              {pieza.nombre}
            </h3>
            <span className={`mapa-estado-badge ${pieza.estado}`}>
              {pieza.estado}
            </span>
          </div>
          <div className="mapa-pieza-meta" title={pieza.archivo_origen}>
            {pieza.tipo} · {pieza.grupo} · {pieza.archivo_origen || "sin origen"}
          </div>
          <div className="mapa-pieza-preview">
            <iframe
              title={`Preview ${pieza.nombre}`}
              className="mapa-pieza-iframe"
              sandbox=""
              srcDoc={construirPreviewHtml(pieza)}
            />
          </div>
        </article>
      ))}
    </div>
  );
}
