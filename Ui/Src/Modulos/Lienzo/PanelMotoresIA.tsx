import { Loader2, Play } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { iniciarMotorIA, obtenerMotoresIA, type MotorIA } from "../../Base/api";

interface PropsPanelMotoresIA {
  /** Se llama cuando un motor termina de iniciarse para refrescar el estado de la IA. */
  onMotorIniciado: () => void;
}

export function PanelMotoresIA({ onMotorIniciado }: PropsPanelMotoresIA) {
  const [motores, setMotores] = useState<MotorIA[]>([]);
  const [iniciando, setIniciando] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const [errorCarga, setErrorCarga] = useState<string | null>(null);

  const cargar = useCallback(async () => {
    const resultado = await obtenerMotoresIA();
    if (resultado.ok) {
      setMotores(resultado.datos);
      setErrorCarga(null);
    } else {
      setErrorCarga(resultado.error);
    }
  }, []);

  useEffect(() => {
    void cargar();
  }, [cargar]);

  async function iniciar(motor: MotorIA) {
    setIniciando(motor.id);
    setAviso(null);
    const resultado = await iniciarMotorIA(motor.id);
    if (!resultado.ok) {
      setAviso(resultado.error ?? "No se pudo iniciar.");
    } else if (resultado.resultado === "iniciando") {
      setAviso(`${motor.nombre} sigue arrancando; vuelve a comprobar en unos segundos.`);
    }
    await cargar();
    onMotorIniciado();
    setIniciando(null);
  }

  if (errorCarga) {
    return (
      <span role="alert" style={{ fontSize: "11px", color: "#F9AFED" }}>
        No se pudo consultar los motores de IA: {errorCarga}
      </span>
    );
  }
  if (motores.length === 0) return null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
      {motores.map((motor) => (
        <div
          key={motor.id}
          style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "8px" }}
        >
          <span style={{ fontSize: "12px" }}>{motor.nombre}</span>
          <span style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span className={`pildora-estado ${motor.activo ? "en-linea" : "offline"}`}>
              {motor.activo ? "Activo" : motor.instalado ? "Detenido" : "No instalado"}
            </span>
            {!motor.activo && motor.instalado && (
              <button
                type="button"
                className="boton-secundario"
                disabled={iniciando !== null}
                onClick={() => void iniciar(motor)}
                style={{ fontSize: "11px", padding: "3px 8px" }}
              >
                {iniciando === motor.id ? <Loader2 size={12} /> : <Play size={12} />}
                <span>{iniciando === motor.id ? "Iniciando..." : "Iniciar"}</span>
              </button>
            )}
          </span>
        </div>
      ))}
      {aviso && (
        <span role="alert" style={{ fontSize: "11px", color: "var(--color-texto-frio)" }}>
          {aviso}
        </span>
      )}
    </div>
  );
}
