import { useState } from "react";
import { Cpu, FolderTree, ScanSearch } from "lucide-react";
import type { EstadoIa } from "../../Base/tipos";
import { AutoAnalisisPanel } from "./AutoAnalisisPanel";
import { ExploradorCodigoPanel } from "./ExploradorCodigoPanel";
import { GeneradorAppPanel } from "./GeneradorAppPanel";

export { AutoAnalisisPanel, ExploradorCodigoPanel, GeneradorAppPanel };

type SubPestanaCodigo = "motores" | "automatico" | "explorador";

export function Codigo({
  estadoIa = { conectada: false, clientes: [] },
}: {
  estadoIa?: EstadoIa;
}) {
  const [subPestana, setSubPestana] = useState<SubPestanaCodigo>("motores");

  return (
    <div className="modulo-columna">
      <div className="subtabs-codigo" role="tablist" aria-label="Modos de Backend y Código">
        <button
          type="button"
          role="tab"
          aria-selected={subPestana === "motores"}
          className={`subtab-boton ${subPestana === "motores" ? "activo" : ""}`}
          onClick={() => setSubPestana("motores")}
        >
          <Cpu size={18} />
          <span className="subtab-texto">
            <strong>1. Generador de Apps</strong>
            <small>Scaffolds estructurados, motores IA y MCP</small>
          </span>
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={subPestana === "automatico"}
          className={`subtab-boton ${subPestana === "automatico" ? "activo" : ""}`}
          onClick={() => setSubPestana("automatico")}
        >
          <ScanSearch size={18} />
          <span className="subtab-texto">
            <strong>2. Inspector Automático</strong>
            <small>Diagnóstico de app, faltantes, mejoras y alcance</small>
          </span>
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={subPestana === "explorador"}
          className={`subtab-boton ${subPestana === "explorador" ? "activo" : ""}`}
          onClick={() => setSubPestana("explorador")}
        >
          <FolderTree size={18} />
          <span className="subtab-texto">
            <strong>3. Explorador de Código</strong>
            <small>Árbol, visor y mapa Front ↔ API ↔ Back ↔ SQL</small>
          </span>
        </button>
      </div>

      {subPestana === "motores" && <GeneradorAppPanel estadoIa={estadoIa} />}
      {subPestana === "automatico" && <AutoAnalisisPanel />}
      {subPestana === "explorador" && <ExploradorCodigoPanel />}
    </div>
  );
}
