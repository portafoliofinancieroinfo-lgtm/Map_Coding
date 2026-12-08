import {
  Download,
  Monitor,
  RectangleVertical,
  Smartphone,
  Square,
} from "lucide-react";
import type { FormatoPieza, VariantePieza } from "../../Base/tipos";

interface PropsBarraFormatos {
  formato: FormatoPieza;
  variante: VariantePieza;
  onCambiarFormato: (formato: FormatoPieza) => void;
  onCambiarVariante: (variante: VariantePieza) => void;
  onExportar: () => void;
}

const FORMATOS: Array<{
  id: FormatoPieza;
  etiqueta: string;
  detalle: string;
  icono: typeof Square;
}> = [
  { id: "4:5", etiqueta: "4:5", detalle: "Instagram", icono: Square },
  { id: "9:16", etiqueta: "9:16", detalle: "TikTok / Reels", icono: Smartphone },
  { id: "16:9", etiqueta: "16:9", detalle: "YouTube", icono: Monitor },
  { id: "landing", etiqueta: "Landing", detalle: "Web Hero", icono: RectangleVertical },
];

export function BarraFormatos({
  formato,
  variante,
  onCambiarFormato,
  onCambiarVariante,
  onExportar,
}: PropsBarraFormatos) {
  return (
    <div className="barra-formatos">
      <div className="grupo-chips" role="group" aria-label="Selector de formato">
        {FORMATOS.map((item) => {
          const Icono = item.icono;
          const activo = formato === item.id;
          return (
            <button
              key={item.id}
              type="button"
              className={`chip-formato ${activo ? "activo" : ""}`}
              onClick={() => onCambiarFormato(item.id)}
            >
              <Icono size={14} />
              <span>{item.etiqueta}</span>
              <span style={{ opacity: 0.72, fontWeight: 400 }}>{item.detalle}</span>
            </button>
          );
        })}
      </div>

      <div className="grupo-chips">
        <button
          type="button"
          className={`chip-formato ${variante === "A" ? "activo" : ""}`}
          onClick={() => onCambiarVariante("A")}
        >
          Variante A
        </button>
        <button
          type="button"
          className={`chip-formato ${variante === "B" ? "activo" : ""}`}
          onClick={() => onCambiarVariante("B")}
        >
          Variante B
        </button>
        <button type="button" className="boton-primario" onClick={onExportar}>
          <Download size={15} />
          <span>Exportar JSON</span>
        </button>
      </div>
    </div>
  );
}
