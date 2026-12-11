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
    <div style={{ display: "grid", gap: "20px" }}>
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "12px",
        }}
      >
        <div className="grupo-chips" role="tablist" aria-label="Modo de Componentes UI">
          <button
            type="button"
            role="tab"
            aria-selected={vistaModo === "playground"}
            className={`chip-formato ${vistaModo === "playground" ? "activo" : ""}`}
            onClick={() => setVistaModo("playground")}
          >
            <Layers size={14} style={{ marginRight: "6px", verticalAlign: "-2px" }} />
            Playground
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={vistaModo === "vivo"}
            className={`chip-formato ${vistaModo === "vivo" ? "activo" : ""}`}
            onClick={() => setVistaModo("vivo")}
          >
            <Globe size={14} style={{ marginRight: "6px", verticalAlign: "-2px" }} />
            App en vivo
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={vistaModo === "catalogo"}
            className={`chip-formato ${vistaModo === "catalogo" ? "activo" : ""}`}
            onClick={() => setVistaModo("catalogo")}
          >
            <BookOpen size={14} style={{ marginRight: "6px", verticalAlign: "-2px" }} />
            Catalogo vivo
          </button>
        </div>

        {vistaModo === "vivo" && proxyActivoUrl && (
          <span style={{ fontSize: "12px", opacity: 0.78 }}>
            Proxy activo: <code>{proxyActivoUrl}</code>
          </span>
        )}
        {vistaModo === "catalogo" && proyectoCatalogo && (
          <span style={{ fontSize: "12px", opacity: 0.78 }}>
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
