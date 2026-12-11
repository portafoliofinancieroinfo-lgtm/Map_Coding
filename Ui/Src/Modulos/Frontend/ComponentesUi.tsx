import { useState } from "react";
import { BookOpen, Globe, Layers } from "lucide-react";
import { CatalogoVivoPanel } from "./CatalogoVivoPanel";
import { InspectorVivoPanel } from "./InspectorVivoPanel";
import { PlaygroundUiPanel } from "./PlaygroundUiPanel";

export { CatalogoVivoPanel, InspectorVivoPanel, PlaygroundUiPanel };

type ModoVistaComponentes = "playground" | "vivo" | "catalogo";

export function ComponentesUi() {
  const [vistaModo, setVistaModo] = useState<ModoVistaComponentes>("playground");
  const [proxyActivoUrl, setProxyActivoUrl] = useState<string | null>(null);
  const [proyectoCatalogo, setProyectoCatalogo] = useState<string | null>(null);

  return (
    <div className="e-f0080e">
      <div
        className="e-7f0ce8"
      >
        <div className="grupo-chips" role="tablist" aria-label="Modo de Componentes UI">
          <button
            type="button"
            role="tab"
            aria-selected={vistaModo === "playground"}
            className={`chip-formato ${vistaModo === "playground" ? "activo" : ""}`}
            onClick={() => setVistaModo("playground")}
          >
            <Layers size={14} className="e-2cdf81" />
            Playground
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={vistaModo === "vivo"}
            className={`chip-formato ${vistaModo === "vivo" ? "activo" : ""}`}
            onClick={() => setVistaModo("vivo")}
          >
            <Globe size={14} className="e-2cdf81" />
            App en vivo
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={vistaModo === "catalogo"}
            className={`chip-formato ${vistaModo === "catalogo" ? "activo" : ""}`}
            onClick={() => setVistaModo("catalogo")}
          >
            <BookOpen size={14} className="e-2cdf81" />
            Catalogo vivo
          </button>
        </div>

        {vistaModo === "vivo" && proxyActivoUrl && (
          <span className="e-13ee06">
            Proxy activo: <code>{proxyActivoUrl}</code>
          </span>
        )}
        {vistaModo === "catalogo" && proyectoCatalogo && (
          <span className="e-13ee06">
            Proyecto: <code>{proyectoCatalogo}</code>
          </span>
        )}
      </div>

      {vistaModo === "catalogo" ? (
        <CatalogoVivoPanel alCambiarProyecto={setProyectoCatalogo} />
      ) : vistaModo === "vivo" ? (
        <InspectorVivoPanel alCambiarProxy={setProxyActivoUrl} />
      ) : (
        <PlaygroundUiPanel />
      )}
    </div>
  );
}
