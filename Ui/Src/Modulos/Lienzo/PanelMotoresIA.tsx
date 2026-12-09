import { Loader2, Play } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { iniciarMotorIA, obtenerMotoresIA, type MotorIA } from "../../Base/api";
import { Ayuda, Aviso } from "../../Base/componentes";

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
      setAviso(resultado.error ?? "No se pudo encender. Inténtalo de nuevo en un momento.");
    } else if (resultado.resultado === "iniciando") {
      setAviso(`${motor.nombre} se está encendiendo. Espera unos segundos y vuelve a intentarlo.`);
    }
    await cargar();
    onMotorIniciado();
    setIniciando(null);
  }

  return (
    <div className="lienzo-lista">
      <strong style={{ fontSize: "13px" }}>Asistente de IA</strong>
      <Ayuda>Se enciende solo cuando lo necesitas; aquí puedes encenderlo ya.</Ayuda>
      {errorCarga && (
        <Aviso tipo="alerta">
          No se pudo comprobar el asistente de IA ({errorCarga}). Revisa que Map Studio esté funcionando e inténtalo de nuevo.
        </Aviso>
      )}
      {!errorCarga && motores.length === 0 && <Ayuda>No hay ningún asistente instalado todavía.</Ayuda>}
      {motores.map((motor) => (
        <div key={motor.id} className="lienzo-fila">
          <span style={{ fontSize: "13px" }}>{motor.nombre}</span>
          <span style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <span className={`pildora-estado ${motor.activo ? "en-linea" : "offline"}`}>
              {motor.activo ? "Encendido" : motor.instalado ? "Apagado" : "No instalado"}
            </span>
            {!motor.activo && motor.instalado && (
              <button
                type="button"
                className="boton-secundario"
                disabled={iniciando !== null}
                onClick={() => void iniciar(motor)}
              >
                {iniciando === motor.id ? <Loader2 size={14} /> : <Play size={14} />}
                <span>{iniciando === motor.id ? "Encendiendo…" : "Encender ahora"}</span>
              </button>
            )}
          </span>
        </div>
      ))}
      {aviso && <Aviso tipo="info">{aviso}</Aviso>}
    </div>
  );
}
