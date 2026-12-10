import { useState } from "react";
import "./estilos.css";

export function PlantillaGenerica() {
  const [enviado, setEnviado] = useState(false);

  const manejarEnvio = (e: React.FormEvent) => {
    e.preventDefault();
    setEnviado(true);
  };

  return (
    <main className="hero-generico">
      <span className="eyebrow">NUEVA PLATAFORMA</span>
      <h1>
        Lleva tu equipo <span className="texto-gradiente">al siguiente nivel</span>
      </h1>
      <p>Todo en un solo lugar. La solucion definitiva disenado para ti.</p>

      <section className="rejilla-tres">
        <article className="card-generica">
          <span>🚀</span>
          <h3>Velocidad</h3>
          <p>Potencia tu flujo diario sin complicaciones.</p>
        </article>
        <article className="card-generica">
          <span>✨</span>
          <h3>Automatizacion</h3>
          <p>Transforma tu manera de trabajar hoy.</p>
        </article>
        <article className="card-generica">
          <span>🔥</span>
          <h3>Analitica</h3>
          <p>Impulsa tu negocio con metricas claras.</p>
        </article>
      </section>

      <form onSubmit={manejarEnvio}>
        <input type="email" placeholder="tu@correo.com" />
        <button className="btn-primario" type="submit">
          Comenzar
        </button>
        {enviado && <p>Gracias por registrarte.</p>}
      </form>
    </main>
  );
}
