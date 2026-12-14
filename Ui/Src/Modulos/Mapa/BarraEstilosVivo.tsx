import { Palette, RefreshCw } from "lucide-react";
import type { PropuestaEstiloLocal } from "../../Base/tipos";

interface BarraEstilosVivoProps {
  propuestas: PropuestaEstiloLocal[];
  slugPreview: string | null;
  cargando: boolean;
  aplicando: boolean;
  hayIframeActivo: boolean;
  onSeleccionar: (propuesta: PropuestaEstiloLocal | null) => void;
  onAplicar: (slug: string) => void;
  onRecargar: () => void;
}

export function BarraEstilosVivo({
  propuestas,
  slugPreview,
  cargando,
  aplicando,
  hayIframeActivo,
  onSeleccionar,
  onAplicar,
  onRecargar,
}: BarraEstilosVivoProps) {
  return (
    <div className="mapa-controles-grupo" role="group" aria-label="Estilos visuales en vivo">
      <span className="mapa-pildora">
        <Palette size={12} />
        <span>Estilos:</span>
      </span>

      <button
        type="button"
        className={`mapa-chip ${slugPreview === null ? "activo" : ""}`}
        onClick={() => onSeleccionar(null)}
        disabled={!hayIframeActivo && slugPreview === null}
      >
        <span>Original</span>
      </button>

      {propuestas.map((prop) => {
        const seleccionado = slugPreview === prop.slug;
        const colorPrimario = prop.colores?.primario || "#206FE3";
        return (
          <button
            key={prop.slug}
            type="button"
            className={`mapa-chip ${seleccionado ? "activo" : ""}`}
            onClick={() => onSeleccionar(prop)}
            title={prop.descripcion || `${prop.nombre} (${prop.modo})`}
          >
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: "50%",
                backgroundColor: colorPrimario,
                display: "inline-block",
              }}
            />
            <span>
              {prop.nombre}
              {prop.activa ? " (activa)" : ""}
            </span>
          </button>
        );
      })}

      {propuestas.length === 0 && !cargando && (
        <span className="mapa-pildora">Sin propuestas en .map/propuestas/</span>
      )}

      {slugPreview !== null && (
        <button
          type="button"
          className="boton-primario"
          disabled={aplicando}
          onClick={() => onAplicar(slugPreview)}
        >
          <span>{aplicando ? "Aplicando..." : "Aplicar en .map"}</span>
        </button>
      )}

      <button
        type="button"
        className="boton-secundario"
        disabled={cargando}
        onClick={onRecargar}
        title="Recargar propuestas de .map/propuestas/"
        aria-label="Recargar propuestas de estilos"
      >
        <RefreshCw size={13} />
      </button>
    </div>
  );
}
