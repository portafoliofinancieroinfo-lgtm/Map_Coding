import { useState, type FormEvent } from "react";
import { CheckCircle2, ShieldAlert } from "lucide-react";
import { registrarDecisionMundo } from "./api";
import { Aviso } from "./componentes";
import type { HallazgoSello } from "./tipos";

interface PropsSelloExoneracion {
  hallazgo: HallazgoSello;
  proyecto?: string;
  onExonerado?: () => void;
}

export function SelloExoneracion({
  hallazgo,
  proyecto,
  onExonerado,
}: PropsSelloExoneracion) {
  const [abierto, setAbierto] = useState(false);
  const [motivo, setMotivo] = useState("");
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState(false);

  const esReglaPiso =
    hallazgo.nivel.toLowerCase() === "piso" || /^P0[1-9]$/i.test(hallazgo.id);

  if (!esReglaPiso && !hallazgo.exonerada) {
    return null;
  }

  if (hallazgo.exonerada || exito) {
    return (
      <span
        className="etiqueta-item"
        style={{
          display: "inline-flex",
          alignItems: "center",
          gap: 4,
          marginTop: 6,
          color: "var(--color-ok-claro)",
        }}
      >
        <CheckCircle2 size={12} />
        <span>Exonerada</span>
      </span>
    );
  }

  const motivoLimpio = motivo.trim();
  const faltanChars = Math.max(0, 20 - motivoLimpio.length);

  async function manejarGuardar(ev: FormEvent) {
    ev.preventDefault();
    if (motivoLimpio.length < 20) {
      setError("El motivo de exoneración debe tener al menos 20 caracteres.");
      return;
    }
    setGuardando(true);
    setError(null);
    try {
      const res = await registrarDecisionMundo({
        proyecto: proyecto?.trim() || undefined,
        regla_id: hallazgo.id,
        titulo: `Exonerar ${hallazgo.id}`,
        decision: motivoLimpio,
      });
      if (!res.ok) {
        setError(res.error);
        return;
      }
      setExito(true);
      setAbierto(false);
      setMotivo("");
      onExonerado?.();
    } finally {
      setGuardando(false);
    }
  }

  return (
    <div style={{ marginTop: 6 }}>
      {!abierto ? (
        <button
          type="button"
          className="mapa-chip"
          onClick={() => {
            setError(null);
            setAbierto(true);
          }}
        >
          <ShieldAlert size={12} />
          <span>Exonerar {hallazgo.id}</span>
        </button>
      ) : (
        <form
          onSubmit={(ev) => void manejarGuardar(ev)}
          style={{
            display: "grid",
            gap: 6,
            marginTop: 6,
            padding: 8,
            borderRadius: 8,
            border: "1px solid color-mix(in srgb, var(--color-pizarra) 24%, transparent)",
            backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 55%, transparent)",
          }}
        >
          <label className="campo-grupo" style={{ margin: 0 }}>
            <span className="campo-etiqueta" style={{ fontSize: 11 }}>
              Motivo de exoneración para {hallazgo.id} ({motivoLimpio.length}/20 mín.)
            </span>
            <textarea
              className="campo-entrada"
              rows={2}
              value={motivo}
              onChange={(ev) => setMotivo(ev.target.value)}
              placeholder="Explica por qué se exonera esta regla de piso (mínimo 20 caracteres)..."
              disabled={guardando}
            />
          </label>

          {error && <Aviso tipo="alerta">{error}</Aviso>}

          <div style={{ display: "flex", gap: 6, justifyContent: "flex-end" }}>
            <button
              type="button"
              className="boton-secundario"
              style={{ padding: "4px 8px", fontSize: 11 }}
              onClick={() => setAbierto(false)}
              disabled={guardando}
            >
              Cancelar
            </button>
            <button
              type="submit"
              className="boton-primario"
              style={{ padding: "4px 10px", fontSize: 11 }}
              disabled={guardando || faltanChars > 0}
            >
              {guardando ? "Guardando..." : "Confirmar exoneración"}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
