import type { ReactNode } from "react";

/** Bloque numerado de una tarea guiada: un paso, una decision, una explicacion corta. */
export function Paso(props: {
  numero: number;
  titulo: string;
  ayuda?: string;
  children: ReactNode;
}) {
  return (
    <section className="paso" aria-labelledby={`paso-${props.numero}-titulo`}>
      <header className="paso-cabecera">
        <span className="paso-numero" aria-hidden="true">
          {props.numero}
        </span>
        <div>
          <h2 className="paso-titulo" id={`paso-${props.numero}-titulo`}>
            {props.titulo}
          </h2>
          {props.ayuda && <p className="paso-ayuda">{props.ayuda}</p>}
        </div>
      </header>
      <div className="paso-cuerpo">{props.children}</div>
    </section>
  );
}

/** Lo tecnico o poco usado queda plegado: quien no lo necesita no lo ve. */
export function Avanzado(props: { resumen?: string; children: ReactNode }) {
  return (
    <details className="avanzado">
      <summary>{props.resumen ?? "Opciones avanzadas"}</summary>
      <div className="avanzado-cuerpo">{props.children}</div>
    </details>
  );
}

/** Mensaje de estado en lenguaje llano; "alerta" se anuncia a lectores de pantalla. */
export function Aviso(props: {
  tipo: "info" | "alerta" | "exito";
  children: ReactNode;
}) {
  return (
    <div
      className={`aviso aviso-${props.tipo}`}
      role={props.tipo === "alerta" ? "alert" : "status"}
    >
      {props.children}
    </div>
  );
}

/** Texto de apoyo pequeno bajo un campo. */
export function Ayuda(props: { children: ReactNode }) {
  return <p className="ayuda-campo">{props.children}</p>;
}
