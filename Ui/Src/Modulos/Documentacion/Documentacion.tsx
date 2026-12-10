import { useEffect, useState } from "react";
import { BookOpen, RefreshCw } from "lucide-react";
import { obtenerArchivosDocumentacion } from "../../Base/api";
import type { ArchivoDocumentacion } from "../../Base/tipos";
import { MarkdownChat } from "../Asistente/-markdown";
import { Auditoria } from "../Auditoria/Auditoria";

// Referencias externas de documentacion: estandares y guias abiertas, no dependen del backend.
const REFERENCIAS_DOC: Array<{ nombre: string; url: string; aporta: string }> = [
  { nombre: "Diátaxis", url: "https://diataxis.fr", aporta: "Separar tutoriales, guías, referencia y explicación." },
  { nombre: "Keep a Changelog", url: "https://keepachangelog.com", aporta: "Formato estándar del historial de cambios." },
  { nombre: "OpenAPI", url: "https://spec.openapis.org/oas/latest.html", aporta: "Contrato formal de los endpoints de la API." },
  { nombre: "ADR (Architecture Decision Records)", url: "https://adr.github.io", aporta: "Registrar decisiones de arquitectura y su porqué." },
  { nombre: "Write the Docs", url: "https://www.writethedocs.org/guide/", aporta: "Buenas prácticas de redacción técnica." },
];

export function Documentacion() {
  const [archivos, setArchivos] = useState<ArchivoDocumentacion[]>([]);
  const [activo, setActivo] = useState<string>("1_PROGRAMA.md");
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tabDoc, setTabDoc] = useState<"manual" | "auditoria" | "referencias">("manual");

  async function cargarDocs() {
    setCargando(true);
    setError(null);
    try {
      const res = await obtenerArchivosDocumentacion();
      if (!res.ok) {
        setError(res.error);
        return;
      }
      setArchivos(res.datos);
      if (res.datos.length > 0 && !res.datos.some((a) => a.nombre === activo)) {
        setActivo(res.datos[0].nombre);
      }
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    void cargarDocs();
  }, []);

  const docActual = archivos.find((a) => a.nombre === activo) ?? archivos[0] ?? null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      <div className="grupo-chips">
        <button
          type="button"
          className={`chip-formato ${tabDoc === "manual" ? "activo" : ""}`}
          onClick={() => setTabDoc("manual")}
        >
          Manual y Contratos
        </button>
        <button
          type="button"
          className={`chip-formato ${tabDoc === "auditoria" ? "activo" : ""}`}
          onClick={() => setTabDoc("auditoria")}
        >
          Auto-Auditoría y Cohesión
        </button>
        <button
          type="button"
          className={`chip-formato ${tabDoc === "referencias" ? "activo" : ""}`}
          onClick={() => setTabDoc("referencias")}
        >
          Referencias externas
        </button>
      </div>

      {tabDoc === "manual" ? (
        <div className="panel-oscuro" style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
              <BookOpen size={16} />
              <strong>Documentación viva del estudio</strong>
              {archivos.map((doc) => (
                <button
                  key={doc.nombre}
                  type="button"
                  className={`chip-formato ${activo === doc.nombre ? "activo" : ""}`}
                  onClick={() => setActivo(doc.nombre)}
                >
                  {doc.nombre}
                </button>
              ))}
            </div>
            <button
              type="button"
              className="boton-secundario"
              disabled={cargando}
              onClick={() => void cargarDocs()}
            >
              <RefreshCw size={14} />
              <span>{cargando ? "Cargando..." : "Recargar"}</span>
            </button>
          </div>

          {error && <div className="aviso aviso-alerta">{error}</div>}

          {docActual ? (
            <div style={{ maxHeight: "68vh", overflowY: "auto", paddingRight: 6 }}>
              <div className="celda-mono" style={{ fontSize: 12, marginBottom: 8, opacity: 0.75 }}>
                {docActual.ruta}
              </div>
              <MarkdownChat texto={docActual.contenido} />
            </div>
          ) : (
            !cargando && <p className="ayuda-campo">No hay archivos markdown en Documentacion/.</p>
          )}
        </div>
      ) : tabDoc === "referencias" ? (
        <div className="panel-oscuro" style={{ padding: 16, display: "flex", flexDirection: "column", gap: 10 }}>
          <strong>Referencias externas de documentación</strong>
          {REFERENCIAS_DOC.map((r) => (
            <div key={r.url}>
              <a href={r.url} target="_blank" rel="noopener noreferrer">{r.nombre}</a>
              <p className="ayuda-campo">{r.aporta}</p>
            </div>
          ))}
        </div>
      ) : (
        <Auditoria />
      )}
    </div>
  );
}
