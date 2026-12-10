import { useEffect, useRef, useState, type ReactNode } from "react";
import { Check, Copy, PlugZap } from "lucide-react";
import type { EstadoIa } from "./tipos";

const COMANDO_MCP_RESPALDO = ".venv\\Scripts\\python.exe -m Api.mcp_stdio";

export function BloqueoModoIa({
  estado,
  children,
}: {
  estado: EstadoIa;
  children?: ReactNode;
}) {
  const [copiado, setCopiado] = useState(false);
  const [errorCopia, setErrorCopia] = useState<string | null>(null);
  const temporizadorRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (temporizadorRef.current !== null) {
        window.clearTimeout(temporizadorRef.current);
      }
    };
  }, []);

  if (estado.conectada) {
    return <>{children}</>;
  }

  const tieneConfigMcp = Boolean(
    estado.config_mcp && Object.keys(estado.config_mcp).length > 0
  );
  const textoConfig = tieneConfigMcp
    ? JSON.stringify(estado.config_mcp, null, 2)
    : COMANDO_MCP_RESPALDO;

  async function manejarCopiar() {
    setErrorCopia(null);
    try {
      await navigator.clipboard.writeText(textoConfig);
      setCopiado(true);
      if (temporizadorRef.current !== null) {
        window.clearTimeout(temporizadorRef.current);
      }
      temporizadorRef.current = window.setTimeout(() => {
        setCopiado(false);
        temporizadorRef.current = null;
      }, 2000);
    } catch {
      setErrorCopia("No se pudo copiar al portapapeles del navegador.");
    }
  }

  return (
    <div className="bloqueo-modo-ia" role="region" aria-label="Modo visor sin IA conectada">
      <div className="bloqueo-modo-ia-cabecera">
        <PlugZap size={18} aria-hidden="true" />
        <p className="bloqueo-modo-ia-titulo">
          Conecta Claude o Antigravity por MCP para activar esta funcion
        </p>
      </div>

      {tieneConfigMcp ? (
        <pre className="bloqueo-modo-ia-codigo">{textoConfig}</pre>
      ) : (
        <p className="bloqueo-modo-ia-instruccion">
          Inicia el servidor MCP por stdio con <code>{COMANDO_MCP_RESPALDO}</code> desde
          Claude o Antigravity para habilitar las acciones de escritura.
        </p>
      )}

      <div className="bloqueo-modo-ia-acciones">
        <button
          type="button"
          className="boton-secundario"
          onClick={() => void manejarCopiar()}
        >
          {copiado ? <Check size={14} /> : <Copy size={14} />}
          <span>{copiado ? "Copiado" : "Copiar configuracion MCP"}</span>
        </button>
        {errorCopia && <span className="bloqueo-modo-ia-error">{errorCopia}</span>}
      </div>
    </div>
  );
}
