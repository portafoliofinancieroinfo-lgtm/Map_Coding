import { useEffect, useState } from "react";
import { ArrowLeft, BookOpen, Check, Copy, FileText, RefreshCw } from "lucide-react";
import {
  obtenerArchivosDocumentacion,
  obtenerEstandaresDocumentacion,
} from "../../Base/api";
import { Aviso } from "../../Base/componentes";
import type {
  ArchivoDocumentacion,
  EstandarDocumentacion,
} from "../../Base/tipos";
import { MarkdownChat } from "./MarkdownDoc";

type TabDocumentacion = "repositorio" | "manual";

export function Documentacion() {
  const [tabDoc, setTabDoc] = useState<TabDocumentacion>("repositorio");

  // Repositorio de referencias documentales y estructurales
  const [estandares, setEstandares] = useState<EstandarDocumentacion[]>([]);
  const [cargandoEstandares, setCargandoEstandares] = useState(true);
  const [errorEstandares, setErrorEstandares] = useState<string | null>(null);
  const [estandarActivoId, setEstandarActivoId] = useState<string | null>(null);
  const [copiadoId, setCopiadoId] = useState<string | null>(null);

  // Manual vivo secundario (1_PROGRAMA.md y ADRs)
  const [archivos, setArchivos] = useState<ArchivoDocumentacion[]>([]);
  const [activo, setActivo] = useState<string>("1_PROGRAMA.md");
  const [cargandoDocs, setCargandoDocs] = useState(false);
  const [errorDocs, setErrorDocs] = useState<string | null>(null);

  async function cargarEstandares() {
    setCargandoEstandares(true);
    setErrorEstandares(null);
    try {
      const res = await obtenerEstandaresDocumentacion();
      if (!res.ok) {
        setErrorEstandares(res.error);
        return;
      }
      setEstandares(res.datos);
    } finally {
      setCargandoEstandares(false);
    }
  }

  async function cargarDocs() {
    setCargandoDocs(true);
    setErrorDocs(null);
    try {
      const res = await obtenerArchivosDocumentacion();
      if (!res.ok) {
        setErrorDocs(res.error);
        return;
      }
      setArchivos(res.datos);
      if (res.datos.length > 0 && !res.datos.some((a) => a.nombre === activo)) {
        setActivo(res.datos[0].nombre);
      }
    } finally {
      setCargandoDocs(false);
    }
  }

  useEffect(() => {
    void cargarEstandares();
  }, []);

  useEffect(() => {
    if (tabDoc === "manual" && archivos.length === 0 && !cargandoDocs) {
      void cargarDocs();
    }
  }, [tabDoc]);

  async function copiarPlantilla(est: EstandarDocumentacion) {
    try {
      await navigator.clipboard.writeText(est.plantilla_base);
      setCopiadoId(est.id);
      window.setTimeout(() => setCopiadoId(null), 1800);
    } catch {
      // Sin portapapeles disponible
    }
  }

  const estandarActivo =
    estandarActivoId !== null
      ? estandares.find((e) => e.id === estandarActivoId) ?? null
      : null;

  const docActual = archivos.find((a) => a.nombre === activo) ?? archivos[0] ?? null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      <div className="grupo-chips" role="tablist" aria-label="Secciones de Documentación">
        <button
          type="button"
          role="tab"
          aria-selected={tabDoc === "repositorio"}
          className={`chip-formato ${tabDoc === "repositorio" ? "activo" : ""}`}
          onClick={() => setTabDoc("repositorio")}
        >
          Referencias documentales ({estandares.length})
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tabDoc === "manual"}
          className={`chip-formato ${tabDoc === "manual" ? "activo" : ""}`}
          onClick={() => setTabDoc("manual")}
        >
          Manual vivo (1_PROGRAMA.md y ADRs)
        </button>
      </div>

      {tabDoc === "repositorio" ? (
        estandarActivo ? (
          <div className="panel-oscuro" style={{ padding: 16, display: "flex", flexDirection: "column", gap: 14 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <button
                type="button"
                className="boton-secundario"
                onClick={() => setEstandarActivoId(null)}
              >
                <ArrowLeft size={14} />
                <span>Volver a las referencias</span>
              </button>

              <button
                type="button"
                className="boton-primario"
                onClick={() => void copiarPlantilla(estandarActivo)}
              >
                {copiadoId === estandarActivo.id ? <Check size={14} /> : <Copy size={14} />}
                <span>{copiadoId === estandarActivo.id ? "Plantilla copiada" : "Copiar plantilla"}</span>
              </button>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <FileText size={18} />
              <h2 style={{ margin: 0, fontSize: 18 }}>{estandarActivo.nombre}</h2>
              <code className="etiqueta-item">{estandarActivo.ruta_esperada}</code>
              {estandarActivo.scorecard && (
                <span className="etiqueta-item">
                  Scorecard: +{estandarActivo.scorecard.puntaje_referencia} pts
                </span>
              )}
            </div>

            <p className="ayuda-campo" style={{ margin: 0 }}>
              {estandarActivo.proposito}
            </p>

            {estandarActivo.scorecard && (
              <div className="ref-tarjeta" style={{ padding: 12, gap: 8 }}>
                <strong style={{ fontSize: 13 }}>Criterios del Scorecard</strong>
                {estandarActivo.scorecard.criterios.length > 0 && (
                  <ul style={{ margin: "0 0 0 18px", padding: 0, fontSize: 13 }}>
                    {estandarActivo.scorecard.criterios.map((c, idx) => (
                      <li key={idx}>{c}</li>
                    ))}
                  </ul>
                )}
                {estandarActivo.scorecard.impacto_si_falta && (
                  <p className="ayuda-campo" style={{ margin: 0 }}>
                    <strong>Impacto si falta:</strong> {estandarActivo.scorecard.impacto_si_falta}
                  </p>
                )}
              </div>
            )}

            {estandarActivo.seguridad && estandarActivo.seguridad.length > 0 && (
              <div className="ref-tarjeta" style={{ padding: 12, gap: 6 }}>
                <strong style={{ fontSize: 13 }}>Seguridad</strong>
                <ul style={{ margin: "0 0 0 18px", padding: 0, fontSize: 13 }}>
                  {estandarActivo.seguridad.map((regla, idx) => (
                    <li key={idx}>{regla}</li>
                  ))}
                </ul>
              </div>
            )}

            {estandarActivo.interconexiones && (
              <div className="ref-tarjeta" style={{ padding: 12, gap: 6 }}>
                <strong style={{ fontSize: 13 }}>Interconexiones Front / Back</strong>
                {estandarActivo.interconexiones.front && (
                  <p className="ayuda-campo" style={{ margin: 0 }}>
                    <strong>Front:</strong> {estandarActivo.interconexiones.front}
                  </p>
                )}
                {estandarActivo.interconexiones.back && (
                  <p className="ayuda-campo" style={{ margin: 0 }}>
                    <strong>Back:</strong> {estandarActivo.interconexiones.back}
                  </p>
                )}
                {estandarActivo.interconexiones.documentacion && (
                  <p className="ayuda-campo" style={{ margin: 0 }}>
                    <strong>Documentación:</strong> {estandarActivo.interconexiones.documentacion}
                  </p>
                )}
              </div>
            )}

            <div className="campo-grupo">
              <span className="campo-etiqueta">Plantilla completa</span>
              <pre className="bloque-codigo" style={{ margin: 0, maxHeight: "48vh", overflowY: "auto" }}>
                <code>{estandarActivo.plantilla_base}</code>
              </pre>
            </div>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <p className="ayuda-campo" style={{ margin: 0 }}>
                Repositorio de estándares documentales y estructurales. Haz clic en cualquier tarjeta para ver su plantilla completa.
              </p>
              <button
                type="button"
                className="boton-secundario"
                disabled={cargandoEstandares}
                onClick={() => void cargarEstandares()}
              >
                <RefreshCw size={14} />
                <span>{cargandoEstandares ? "Cargando…" : "Recargar"}</span>
              </button>
            </div>

            {errorEstandares && <Aviso tipo="alerta">{errorEstandares}</Aviso>}

            {cargandoEstandares ? (
              <Aviso tipo="info">Cargando referencias documentales…</Aviso>
            ) : estandares.length === 0 ? (
              <Aviso tipo="info">No hay estándares documentales disponibles.</Aviso>
            ) : (
              <div className="ref-grid">
                {estandares.map((est) => (
                  <article
                    key={est.id}
                    className="ref-tarjeta ref-tarjeta-interactiva"
                    tabIndex={0}
                    onClick={() => setEstandarActivoId(est.id)}
                    onKeyDown={(e) => {
                      if (e.target !== e.currentTarget) return;
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        setEstandarActivoId(est.id);
                      }
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                      <code className="etiqueta-item">{est.ruta_esperada}</code>
                      {est.scorecard && (
                        <span className="etiqueta-item">
                          Scorecard: +{est.scorecard.puntaje_referencia} pts
                        </span>
                      )}
                    </div>

                    <h3 style={{ margin: 0, fontSize: 16 }}>{est.nombre}</h3>
                    <p className="ayuda-campo" style={{ margin: 0 }}>{est.proposito}</p>

                    {est.scorecard && est.scorecard.criterios.length > 0 && (
                      <div className="campo-grupo">
                        <span className="campo-etiqueta">Criterios clave</span>
                        <ul style={{ margin: "2px 0 0 18px", padding: 0, fontSize: 12 }}>
                          {est.scorecard.criterios.slice(0, 3).map((c, idx) => (
                            <li key={idx}>{c}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {est.seguridad && est.seguridad.length > 0 && (
                      <div className="campo-grupo">
                        <span className="campo-etiqueta">Seguridad</span>
                        <ul style={{ margin: "2px 0 0 18px", padding: 0, fontSize: 12 }}>
                          {est.seguridad.slice(0, 2).map((regla, idx) => (
                            <li key={idx}>{regla}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {est.interconexiones && (
                      <div className="campo-grupo" style={{ marginTop: "auto" }}>
                        <span className="campo-etiqueta">Interconexiones</span>
                        <div style={{ display: "flex", flexDirection: "column", gap: 3, fontSize: 12 }}>
                          {est.interconexiones.front && (
                            <span className="ayuda-campo" style={{ margin: 0 }}>
                              <strong>Front:</strong> {est.interconexiones.front}
                            </span>
                          )}
                          {est.interconexiones.back && (
                            <span className="ayuda-campo" style={{ margin: 0 }}>
                              <strong>Back:</strong> {est.interconexiones.back}
                            </span>
                          )}
                        </div>
                      </div>
                    )}

                    <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 4 }}>
                      <button
                        type="button"
                        className="boton-secundario"
                        style={{ padding: "4px 10px" }}
                        onClick={(e) => {
                          e.stopPropagation();
                          void copiarPlantilla(est);
                        }}
                      >
                        {copiadoId === est.id ? <Check size={13} /> : <Copy size={13} />}
                        <span>{copiadoId === est.id ? "Copiado" : "Copiar plantilla"}</span>
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </div>
        )
      ) : (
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
              disabled={cargandoDocs}
              onClick={() => void cargarDocs()}
            >
              <RefreshCw size={14} />
              <span>{cargandoDocs ? "Cargando..." : "Recargar"}</span>
            </button>
          </div>

          {errorDocs && <div className="aviso aviso-alerta">{errorDocs}</div>}

          {docActual ? (
            <div style={{ maxHeight: "68vh", overflowY: "auto", paddingRight: 6 }}>
              <div className="celda-mono" style={{ fontSize: 12, marginBottom: 8, opacity: 0.75 }}>
                {docActual.ruta}
              </div>
              <MarkdownChat texto={docActual.contenido} />
            </div>
          ) : (
            !cargandoDocs && <p className="ayuda-campo">No hay archivos markdown en Documentacion/.</p>
          )}
        </div>
      )}
    </div>
  );
}
