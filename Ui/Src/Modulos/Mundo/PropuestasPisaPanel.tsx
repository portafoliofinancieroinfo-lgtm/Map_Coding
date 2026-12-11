import { useCallback, useEffect, useState } from "react";
import { Check, ClipboardCopy, RefreshCw, X } from "lucide-react";
import { listarPropuestasPisa } from "../../Base/api";
import { Aviso } from "../../Base/componentes";
import type { CambioPerfilPisa, DecisionPisa, PropuestaPisa } from "../../Base/tipos";

function mostrar(valor: unknown): string {
  return typeof valor === "string" ? valor : JSON.stringify(valor);
}

/** Explicacion en lenguaje simple del cambio: sale de la propia propuesta (variables.* o preguntas.*). */
function explicacionDe(propuesta: PropuestaPisa, cambio: CambioPerfilPisa): string {
  if (cambio.clave === "contexto") return propuesta.perfil.contexto?.explicacion_simple ?? "";
  const [grupo, nombre] = cambio.clave.split(".");
  const tabla = grupo === "variables" ? propuesta.perfil.variables : propuesta.perfil.preguntas;
  return tabla?.[nombre]?.explicacion_simple ?? "";
}

export function textoDecisiones(
  propuestas: PropuestaPisa[],
  decisiones: Record<number, DecisionPisa>
): string {
  const decididas = propuestas.filter((p) => decisiones[p.id]);
  const pendientes = propuestas.filter((p) => !decisiones[p.id]).map((p) => p.id);
  const lineas = [
    "DECISIONES PERFIL PISA (copiado desde Map_Coding)",
    "Aplica cada decision con pisa_propuestas_aplicar (id, decision, huella). Eso escribe o descarta la propuesta y la borra. No decidas por mi.",
    "",
  ];
  for (const p of decididas) {
    lineas.push(`- id: ${p.id} | huella: ${p.huella} | decision: ${decisiones[p.id]}`);
    lineas.push(`  proyecto: ${p.proyecto_ruta}`);
    for (const c of p.cambios) {
      lineas.push(`  cambio: ${c.clave}: ${mostrar(c.antes)} -> ${mostrar(c.despues)}`);
    }
  }
  if (pendientes.length > 0) {
    lineas.push("", `Sin decidir (no tocar): ${pendientes.join(", ")}`);
  }
  return lineas.join("\n");
}

export function PropuestasPisaPanel({ rutaApp = "" }: { rutaApp: string }) {
  const [propuestas, setPropuestas] = useState<PropuestaPisa[]>([]);
  const [decisiones, setDecisiones] = useState<Record<number, DecisionPisa>>({});
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [copiado, setCopiado] = useState(false);

  const cargar = useCallback(async () => {
    setCargando(true);
    setError(null);
    const res = await listarPropuestasPisa(rutaApp.trim() || undefined);
    if (res.ok) {
      setPropuestas(res.datos);
      const vigentes = new Set(res.datos.map((p) => p.id));
      setDecisiones((prev) =>
        Object.fromEntries(Object.entries(prev).filter(([id]) => vigentes.has(Number(id))))
      );
    } else {
      setPropuestas([]);
      setError(res.error);
    }
    setCargando(false);
  }, [rutaApp]);

  useEffect(() => {
    void cargar();
  }, [cargar]);

  function decidir(id: number, decision: DecisionPisa) {
    setCopiado(false);
    setDecisiones((prev) => {
      const siguiente = { ...prev };
      if (siguiente[id] === decision) delete siguiente[id];
      else siguiente[id] = decision;
      return siguiente;
    });
  }

  async function copiarDecisiones() {
    try {
      await navigator.clipboard.writeText(textoDecisiones(propuestas, decisiones));
      setCopiado(true);
    } catch {
      setError("No se pudo copiar al portapapeles.");
    }
  }

  const hayDecisiones = Object.keys(decisiones).length > 0;

  return (
    <section className="mundo-lista-panel" aria-label="Propuestas PISA">
      <p className="mundo-nota-lectura">
        <span>
          Marca Aprobar o Rechazar en cada propuesta. Esto no cambia nada por si solo: pulsa
          Copiar decisiones para IA y pega el texto en el chat para que se apliquen y se borren.
        </span>
      </p>
      <div className="mundo-registro-acciones">
        <button type="button" className="boton-secundario" disabled={cargando} onClick={() => void cargar()}>
          <RefreshCw size={14} aria-hidden="true" />
          <span>{cargando ? "Actualizando…" : "Actualizar propuestas"}</span>
        </button>
        <button
          type="button"
          className="boton-secundario"
          disabled={!hayDecisiones}
          onClick={() => void copiarDecisiones()}
        >
          <ClipboardCopy size={14} aria-hidden="true" />
          <span>{copiado ? "Copiado" : "Copiar decisiones para IA"}</span>
        </button>
      </div>

      {error && <Aviso tipo="alerta">{error}</Aviso>}

      {cargando ? (
        <p className="mundo-estado-vacio">Cargando propuestas…</p>
      ) : propuestas.length === 0 ? (
        <p className="mundo-estado-vacio">No hay propuestas pendientes del perfil PISA.</p>
      ) : (
        <div className="mundo-lista">
          {propuestas.map((p) => {
            const decision = decisiones[p.id];
            return (
              <article key={p.id} className="mundo-registro-tarjeta">
                <div className="mundo-registro-cabecera">
                  <div className="mundo-registro-titular">
                    <h3 className="mundo-registro-titulo">Propuesta #{p.id}</h3>
                    <span className="mundo-registro-fecha">{p.proyecto_ruta}</span>
                  </div>
                  <div className="mundo-registro-acciones">
                    <button
                      type="button"
                      className={`chip-formato ${decision === "aprobada" ? "activo" : ""}`}
                      aria-pressed={decision === "aprobada"}
                      onClick={() => decidir(p.id, "aprobada")}
                    >
                      <Check size={13} aria-hidden="true" />
                      <span>Aprobar</span>
                    </button>
                    <button
                      type="button"
                      className={`chip-formato ${decision === "rechazada" ? "activo" : ""}`}
                      aria-pressed={decision === "rechazada"}
                      onClick={() => decidir(p.id, "rechazada")}
                    >
                      <X size={13} aria-hidden="true" />
                      <span>Rechazar</span>
                    </button>
                  </div>
                </div>
                {p.cambios.map((c) => (
                  <div key={c.clave} className="mundo-registro-detalle">
                    <strong>{c.clave}</strong>: {mostrar(c.antes)} → {mostrar(c.despues)}
                    {explicacionDe(p, c) && <p>{explicacionDe(p, c)}</p>}
                  </div>
                ))}
                <div className="mundo-registro-metas">
                  <span className="mundo-meta-pildora">huella {p.huella}</span>
                  {decision && <span className="mundo-meta-pildora">Tu decision: {decision}</span>}
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
