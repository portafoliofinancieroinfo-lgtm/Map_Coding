import { useCallback, useEffect, useState } from "react";
import { Bot, Check, Code2, Copy, Cpu, RefreshCw, Terminal, Wrench } from "lucide-react";
import { listarHerramientasMcp, obtenerProveedoresCodigo } from "../../Base/api";
import { Aviso, Paso } from "../../Base/componentes";
import {
  guardarProveedorIA,
  leerProveedorIA,
  suscribirProveedorIA,
} from "../../Base/preferencias";
import type {
  HerramientaMcp,
  ProveedorCodigo,
  RespuestaProveedoresCodigo,
} from "../../Base/tipos";
import { PanelMotoresIA } from "../Lienzo/PanelMotoresIA";

const PROVEEDORES_META: Array<{
  id: ProveedorCodigo;
  nombre: string;
  subtitulo: string;
}> = [
  { id: "ollama", nombre: "Ollama Local", subtitulo: "Modelo local sin coste en tu equipo" },
  { id: "gemini", nombre: "Gemini", subtitulo: "Google Gemini CLI o API REST" },
  { id: "claude", nombre: "Claude", subtitulo: "Anthropic Claude CLI o API REST" },
];

type ClienteMcp = "gemini_cli" | "claude_desktop";

export function MotoresMcp() {
  const [infoProveedores, setInfoProveedores] = useState<RespuestaProveedoresCodigo | null>(null);
  const [herramientasMcp, setHerramientasMcp] = useState<HerramientaMcp[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [proveedorActivo, setProveedorActivo] = useState<ProveedorCodigo>(() => leerProveedorIA());
  const [clienteMcp, setClienteMcp] = useState<ClienteMcp>("gemini_cli");
  const [copiadoMcp, setCopiadoMcp] = useState(false);

  const cargarTodo = useCallback(async () => {
    setCargando(true);
    setError(null);
    try {
      const [resProv, resMcp] = await Promise.all([
        obtenerProveedoresCodigo(),
        listarHerramientasMcp(),
      ]);
      if (resProv.ok) {
        setInfoProveedores(resProv.datos);
      } else {
        setError(resProv.error);
      }
      if (resMcp.ok) {
        setHerramientasMcp(resMcp.datos);
      }
    } finally {
      setCargando(false);
    }
  }, []);

  useEffect(() => {
    void cargarTodo();
  }, [cargarTodo]);

  useEffect(() => {
    return suscribirProveedorIA(setProveedorActivo);
  }, []);

  function cambiarProveedor(nuevo: ProveedorCodigo) {
    setProveedorActivo(nuevo);
    guardarProveedorIA(nuevo);
  }

  const jsonMcpActual = infoProveedores
    ? JSON.stringify(infoProveedores.snippets_mcp[clienteMcp] ?? {}, null, 2)
    : "";

  async function copiarJson() {
    if (!jsonMcpActual) return;
    try {
      await navigator.clipboard.writeText(jsonMcpActual);
      setCopiadoMcp(true);
      window.setTimeout(() => setCopiadoMcp(false), 1800);
    } catch {
      // Sin acceso al portapapeles
    }
  }

  return (
    <div className="modulo-columna">
      <Paso
        numero={1}
        titulo="Proveedores de Chat y Agentes"
        ayuda="Elige el motor por defecto para el Chat, /swarm y generación de código."
      >
        <div className="barra-acciones-linea">
          <div className="grupo-chips" role="group" aria-label="Proveedor IA activo">
            {PROVEEDORES_META.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`chip-formato ${proveedorActivo === item.id ? "activo" : ""}`}
                onClick={() => cambiarProveedor(item.id)}
              >
                <Cpu size={14} />
                <span>{item.nombre}</span>
              </button>
            ))}
          </div>

          <button
            type="button"
            className="boton-secundario"
            disabled={cargando}
            onClick={() => void cargarTodo()}
          >
            <RefreshCw size={14} />
            <span>{cargando ? "Comprobando..." : "Comprobar estado"}</span>
          </button>
        </div>

        {error && <Aviso tipo="alerta">{error}</Aviso>}

        <div className="grid-proveedores">
          {PROVEEDORES_META.map((meta) => {
            const estado = infoProveedores?.proveedores[meta.id];
            const activo = proveedorActivo === meta.id;
            return (
              <button
                key={meta.id}
                type="button"
                className={`tarjeta-proveedor ${activo ? "activo" : ""}`}
                onClick={() => cambiarProveedor(meta.id)}
              >
                <div className="tarjeta-proveedor-cabecera">
                  <span className="tarjeta-proveedor-titulo">
                    <Bot size={15} />
                    <span>{meta.nombre}</span>
                  </span>
                  <span
                    className={`pildora-estado ${
                      !estado ? "" : estado.disponible ? "disponible" : "offline"
                    }`}
                  >
                    {!estado ? "Sin datos" : estado.disponible ? "Disponible" : "No disponible"}
                  </span>
                </div>
                <p className="ayuda-campo">{meta.subtitulo}</p>
                {estado && (
                  <div className="tarjeta-proveedor-meta">
                    <span className="etiqueta-item">Modo: {estado.modo}</span>
                    {estado.detalle && <span className="ayuda-campo">{estado.detalle}</span>}
                  </div>
                )}
              </button>
            );
          })}
        </div>

        <PanelMotoresIA onMotorIniciado={() => void cargarTodo()} />
      </Paso>

      <Paso
        numero={2}
        titulo="Conexión MCP para Gemini CLI y Claude Desktop"
        ayuda="Copia el bloque JSON para conectar agentes externos con las herramientas de Map_Studio."
      >
        <div className="barra-acciones-linea">
          <div className="grupo-chips" role="tablist" aria-label="Cliente MCP">
            <button
              type="button"
              role="tab"
              aria-selected={clienteMcp === "gemini_cli"}
              className={`chip-formato ${clienteMcp === "gemini_cli" ? "activo" : ""}`}
              onClick={() => setClienteMcp("gemini_cli")}
            >
              <Terminal size={13} />
              <span>Gemini CLI</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={clienteMcp === "claude_desktop"}
              className={`chip-formato ${clienteMcp === "claude_desktop" ? "activo" : ""}`}
              onClick={() => setClienteMcp("claude_desktop")}
            >
              <Code2 size={13} />
              <span>Claude Desktop</span>
            </button>
          </div>

          <button
            type="button"
            className="boton-secundario"
            disabled={!jsonMcpActual}
            onClick={() => void copiarJson()}
          >
            {copiadoMcp ? <Check size={14} /> : <Copy size={14} />}
            <span>{copiadoMcp ? "JSON copiado" : "Copiar JSON"}</span>
          </button>
        </div>

        <pre className="bloque-codigo">
          <code>{jsonMcpActual || "Conecta el backend para obtener los snippets MCP."}</code>
        </pre>
      </Paso>

      <Paso
        numero={3}
        titulo={`Herramientas MCP registradas (${herramientasMcp.length})`}
        ayuda="Acciones que los clientes MCP externos pueden invocar sobre Map_Studio."
      >
        {herramientasMcp.length === 0 ? (
          <Aviso tipo="info">No hay herramientas MCP registradas o el servidor no respondió.</Aviso>
        ) : (
          <ul className="disenos-lista">
            {herramientasMcp.map((h) => (
              <li key={h.nombre} style={{ display: "flex", gap: 8, alignItems: "center" }}>
                <Wrench size={13} />
                <code>{h.nombre}</code>
                <span>{h.descripcion}</span>
              </li>
            ))}
          </ul>
        )}
      </Paso>
    </div>
  );
}
