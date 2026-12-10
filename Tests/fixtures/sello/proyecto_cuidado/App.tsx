import { useState } from "react";
import "./tokens.css";

interface Props {
  cargando?: boolean;
  error?: string | null;
  elementos?: string[];
}

export function ProyectoCuidado({ cargando = false, error = null, elementos = [] }: Props) {
  const [seleccionado, setSeleccionado] = useState<string | null>(null);

  return (
    <main className="panel-cuidado">
      <header>
        <h1 className="titulo-cuidado">Registro de telemetria</h1>
        <p className="subtitulo-cuidado">Lecturas verificadas del entorno de pruebas.</p>
      </header>

      <img src="/diagrama.svg" alt="Diagrama de arquitectura del sistema" />

      {cargando && <p className="nota-cuidado">Cargando lecturas...</p>}
      {error && (
        <p role="alert" className="nota-cuidado">
          {error}
        </p>
      )}
      {!cargando && !error && elementos.length === 0 && (
        <p className="nota-cuidado">Sin lecturas disponibles (vacio).</p>
      )}

      {elementos.map((item) => (
        <button
          key={item}
          type="button"
          className="accion-cuidado"
          onClick={() => setSeleccionado(item)}
        >
          {item} {seleccionado === item ? "(activo)" : ""}
        </button>
      ))}
    </main>
  );
}
