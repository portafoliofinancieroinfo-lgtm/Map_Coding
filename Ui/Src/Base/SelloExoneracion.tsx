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
    className="etiqueta-item e-82c490"
    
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
    <div className="e-fe7b49">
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
          className="e-16f74e"
        >
          <label className="campo-grupo e-116966">
            <span className="campo-etiqueta e-11a508">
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

          <div className="e-6d830a">
            <button
       type="button"
       className="boton-secundario e-16dc5a"
       
       onClick={() => setAbierto(false)}
       disabled={guardando}
      >
              Cancelar
            </button>
            <button
       type="submit"
       className="boton-primario e-884e19"
       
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
