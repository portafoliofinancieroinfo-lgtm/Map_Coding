import { Monitor, RectangleVertical, Smartphone, Square } from "lucide-react";
import { Ayuda, Paso } from "../../Base/componentes";
import type { FormatoPieza } from "../../Base/tipos";

interface PropsBarraFormatos {
  formato: FormatoPieza;
  onCambiarFormato: (formato: FormatoPieza) => void;
}

const DESTINOS: Array<{
  id: FormatoPieza;
  nombre: string;
  pista: string;
  icono: typeof Square;
}> = [
  { id: "4:5", nombre: "Instagram", pista: "Imagen vertical (4:5)", icono: Square },
  { id: "9:16", nombre: "TikTok y Reels", pista: "Pantalla completa de móvil (9:16)", icono: Smartphone },
  { id: "16:9", nombre: "YouTube", pista: "Imagen horizontal (16:9)", icono: Monitor },
  { id: "landing", nombre: "Página web", pista: "Portada de una web", icono: RectangleVertical },
];

export function nombreDestino(formato: FormatoPieza): string {
  return DESTINOS.find((d) => d.id === formato)?.nombre ?? formato;
}

/** Paso 1: elegir dónde se publicará. */
export function BarraFormatos({ formato, onCambiarFormato }: PropsBarraFormatos) {
  return (
    <Paso numero={1} titulo="¿Dónde vas a publicarlo?" ayuda="Ajustamos el tamaño de la imagen por ti.">
      <div className="destinos" role="group" aria-label="Dónde vas a publicarlo">
        {DESTINOS.map(({ id, nombre, pista, icono: Icono }) => (
          <button
            key={id}
            type="button"
            className="destino"
            aria-pressed={formato === id}
            onClick={() => onCambiarFormato(id)}
          >
            <Icono size={20} aria-hidden="true" />
            <strong>{nombre}</strong>
            <small>{pista}</small>
          </button>
        ))}
      </div>
      <Ayuda>Puedes cambiarlo cuando quieras; tu texto se conserva.</Ayuda>
    </Paso>
  );
}
