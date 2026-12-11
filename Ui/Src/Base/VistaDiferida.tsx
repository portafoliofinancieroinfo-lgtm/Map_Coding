import { Suspense, useState, type ReactNode } from "react";

/** Monta su contenido (y descarga su chunk) la primera vez que se activa; despues lo mantiene oculto para conservar el estado. */
export function VistaDiferida({ activa, children }: { activa: boolean; children: ReactNode }) {
  const [montada, setMontada] = useState(activa);
  if (activa && !montada) setMontada(true);
  return (
    <div hidden={!activa}>
      {montada && (
        <Suspense fallback={<p className="mundo-estado-vacio">Cargando…</p>}>{children}</Suspense>
      )}
    </div>
  );
}
