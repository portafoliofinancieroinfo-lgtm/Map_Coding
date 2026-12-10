import type { EstadoIa } from "./tipos";

export function IndicadorIa({ estado }: { estado: EstadoIa }) {
  const nombreCliente = estado.conectada ? estado.clientes[0]?.cliente : undefined;
  const conectada = Boolean(nombreCliente);

  return (
    <div className="indicador-ia" role="status" aria-live="polite">
      <span
        className={`indicador-ia-punto ${conectada ? "ok" : "neutro"}`}
        aria-hidden="true"
      />
      <span className="indicador-ia-texto">
        {conectada ? `IA conectada: ${nombreCliente}` : "Sin IA, modo visor"}
      </span>
    </div>
  );
}
