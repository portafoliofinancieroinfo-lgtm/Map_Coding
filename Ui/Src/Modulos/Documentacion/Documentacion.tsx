import { useEffect, useState } from "react";
import { BookOpen, Check, Copy, Loader2, RefreshCw, Sparkles } from "lucide-react";
import {
  diagnosticarEstructuraProyecto,
  obtenerArchivosDocumentacion,
  obtenerEstandaresDocumentacion,
  obtenerPuntajeProyecto,
} from "../../Base/api";
import type {
  ArchivoDocumentacion,
  ContextoAppDiseno,
  EstandarDocumentacion,
  RespuestaDiagnosticoEstructura,
  RespuestaPuntajeProyecto,
} from "../../Base/tipos";
import { MarkdownChat } from "./MarkdownDoc";
import { Auditoria } from "../Auditoria/Auditoria";

const PATRONES_ARQUITECTURA: Array<{ id: string; etiqueta: string }> = [
  { id: "monolito_modular", etiqueta: "Monolito Modular" },
  { id: "screaming", etiqueta: "Screaming Architecture" },
  { id: "vertical_slice", etiqueta: "Vertical Slice" },
  { id: "fsd", etiqueta: "Feature-Sliced Design (FSD)" },
  { id: "hexagonal", etiqueta: "Hexagonal / Ports & Adapters" },
  { id: "capas_clasicas", etiqueta: "Capas Clásicas" },
];

const CONTEXTOS_PROYECTO: Array<{ id: ContextoAppDiseno; etiqueta: string }> = [
  { id: "general", etiqueta: "General" },
  { id: "saas_dashboard", etiqueta: "SaaS / Dashboard" },
  { id: "herramienta_dev", etiqueta: "Herramienta Dev" },
  { id: "landing_editorial", etiqueta: "Landing Editorial" },
  { id: "ecommerce", etiqueta: "E-commerce" },
  { id: "fintech", etiqueta: "Fintech" },
];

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
  const [tabDoc, setTabDoc] = useState<"manual" | "scorecard" | "auditoria" | "referencias">("manual");

  const [rutaApp, setRutaApp] = useState("");
  const [patronObjetivo, setPatronObjetivo] = useState("monolito_modular");
  const [contextoApp, setContextoApp] = useState<ContextoAppDiseno>("general");
  const [evaluando, setEvaluando] = useState(false);
  const [errorScorecard, setErrorScorecard] = useState<string | null>(null);
  const [puntaje, setPuntaje] = useState<RespuestaPuntajeProyecto | null>(null);
  const [diagnostico, setDiagnostico] = useState<RespuestaDiagnosticoEstructura | null>(null);
  const [estandares, setEstandares] = useState<EstandarDocumentacion[]>([]);
  const [copiadoId, setCopiadoId] = useState<string | null>(null);
  const [planCopiado, setPlanCopiado] = useState(false);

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

  async function cargarScorecardYEstructura() {
    setEvaluando(true);
    setErrorScorecard(null);
    try {
      const [resEst, resPuntaje, resDiag] = await Promise.all([
        estandares.length > 0
          ? Promise.resolve({ ok: true as const, datos: estandares })
          : obtenerEstandaresDocumentacion(),
        obtenerPuntajeProyecto({
          ruta_app: rutaApp.trim() || undefined,
          patron_objetivo: patronObjetivo,
          contexto_app: contextoApp,
        }),
        diagnosticarEstructuraProyecto({
          ruta_app: rutaApp.trim() || undefined,
          patron_objetivo: patronObjetivo,
        }),
      ]);
      if (resEst.ok) setEstandares(resEst.datos);
      if (!resPuntaje.ok) {
        setErrorScorecard(resPuntaje.error);
      } else {
        setPuntaje(resPuntaje.datos);
      }
      if (!resDiag.ok) {
        setErrorScorecard(resDiag.error);
      } else {
        setDiagnostico(resDiag.datos);
      }
    } finally {
      setEvaluando(false);
    }
  }

  useEffect(() => {
    if (tabDoc === "scorecard" && !puntaje && !evaluando) {
      void cargarScorecardYEstructura();
    }
  }, [tabDoc]);

  async function copiarPlantilla(est: EstandarDocumentacion) {
    try {
      await navigator.clipboard.writeText(est.plantilla_base);
      setCopiadoId(est.id);
      window.setTimeout(() => setCopiadoId(null), 1800);
    } catch {
      // Sin portapapeles
    }
  }

  async function copiarPlanParaIa() {
    if (!diagnostico && !puntaje) return;
    const lineas: string[] = [
      `# Plan de mejora estructural y documental (${diagnostico?.ruta_app ?? puntaje?.ruta_app ?? "Map_Coding"})`,
      `Patrón objetivo: ${diagnostico?.patron_objetivo ?? patronObjetivo}`,
    ];
    if (puntaje) {
      lineas.push(
        `Puntaje global: ${puntaje.puntaje_global}/100 (Doc/Est: ${puntaje.puntaje_documentacion_y_estructura}, Front: ${puntaje.puntaje_front}, Back: ${puntaje.puntaje_back})`
      );
    }
    if (diagnostico) {
      lineas.push(
        "",
        "## Carpetas faltantes",
        ...(diagnostico.carpetas_faltantes.length > 0
          ? diagnostico.carpetas_faltantes.map((c) => `- ${c}`)
          : ["- Ninguna"]),
        "",
        "## Documentación faltante",
        ...(diagnostico.documentacion_faltante.length > 0
          ? diagnostico.documentacion_faltante.map((d) => `- ${d}`)
          : ["- Ninguna"]),
        "",
        "## Movimientos sugeridos",
        ...(diagnostico.movimientos_sugeridos.length > 0
          ? diagnostico.movimientos_sugeridos.map((m) => `- ${m}`)
          : ["- Ninguno"])
      );
    }
    if (puntaje && puntaje.mejoras_priorizadas.length > 0) {
      lineas.push(
        "",
        "## Mejoras priorizadas",
        ...puntaje.mejoras_priorizadas.map(
          (m) => `- [${m.eje}] (+${m.impacto_puntos} pts) ${m.titulo}: ${m.detalle}`
        )
      );
    }
    try {
      await navigator.clipboard.writeText(lineas.join("\n"));
      setPlanCopiado(true);
      window.setTimeout(() => setPlanCopiado(false), 1800);
    } catch {
      // Sin portapapeles
    }
  }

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
          className={`chip-formato ${tabDoc === "scorecard" ? "activo" : ""}`}
          onClick={() => setTabDoc("scorecard")}
        >
          Scorecard y Estructura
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
      ) : tabDoc === "scorecard" ? (
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="panel-oscuro" style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <strong>Scorecard 0–100 y Diagnóstico Estructural</strong>
              <button
                type="button"
                className="boton-primario"
                disabled={evaluando}
                onClick={() => void cargarScorecardYEstructura()}
              >
                {evaluando ? <Loader2 size={14} className="icono-girando" /> : <Sparkles size={14} />}
                <span>{evaluando ? "Evaluando…" : "Evaluar proyecto"}</span>
              </button>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 10 }}>
              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="doc-ruta-app">
                  Ruta del proyecto (vacío = Map_Coding)
                </label>
                <input
                  id="doc-ruta-app"
                  className="campo-entrada"
                  placeholder="Vacío = Map_Coding"
                  value={rutaApp}
                  onChange={(e) => setRutaApp(e.target.value)}
                />
              </div>
              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="doc-patron">
                  Patrón objetivo
                </label>
                <select
                  id="doc-patron"
                  className="campo-select"
                  value={patronObjetivo}
                  onChange={(e) => setPatronObjetivo(e.target.value)}
                >
                  {PATRONES_ARQUITECTURA.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.etiqueta}
                    </option>
                  ))}
                </select>
              </div>
              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="doc-contexto">
                  Contexto de la app
                </label>
                <select
                  id="doc-contexto"
                  className="campo-select"
                  value={contextoApp}
                  onChange={(e) => setContextoApp(e.target.value as ContextoAppDiseno)}
                >
                  {CONTEXTOS_PROYECTO.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.etiqueta}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {errorScorecard && <div className="aviso aviso-alerta">{errorScorecard}</div>}

            {puntaje && (
              <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 10 }}>
                  <div className="ref-tarjeta" style={{ padding: 12 }}>
                    <span className="ayuda-campo" style={{ margin: 0 }}>Puntaje Global</span>
                    <strong style={{ fontSize: 24 }}>{puntaje.puntaje_global}/100</strong>
                  </div>
                  <div className="ref-tarjeta" style={{ padding: 12 }}>
                    <span className="ayuda-campo" style={{ margin: 0 }}>Documentación y Estructura</span>
                    <strong style={{ fontSize: 20 }}>{puntaje.puntaje_documentacion_y_estructura}/100</strong>
                  </div>
                  <div className="ref-tarjeta" style={{ padding: 12 }}>
                    <span className="ayuda-campo" style={{ margin: 0 }}>Front</span>
                    <strong style={{ fontSize: 20 }}>{puntaje.puntaje_front}/100</strong>
                  </div>
                  <div className="ref-tarjeta" style={{ padding: 12 }}>
                    <span className="ayuda-campo" style={{ margin: 0 }}>Back</span>
                    <strong style={{ fontSize: 20 }}>{puntaje.puntaje_back}/100</strong>
                  </div>
                </div>

                <div>
                  <strong style={{ fontSize: 13 }}>
                    Mejoras priorizadas ({puntaje.mejoras_priorizadas.length})
                  </strong>
                  {puntaje.mejoras_priorizadas.length === 0 ? (
                    <p className="ayuda-campo">Sin mejoras pendientes.</p>
                  ) : (
                    <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 6 }}>
                      {puntaje.mejoras_priorizadas.map((m, idx) => (
                        <div
                          key={`${m.eje}-${idx}`}
                          className="aviso aviso-info"
                          style={{ justifyContent: "space-between", alignItems: "center", gap: 10 }}
                        >
                          <div>
                            <span className="etiqueta-item" style={{ marginRight: 6 }}>{m.eje}</span>
                            <strong>{m.titulo}</strong>
                            <p className="ayuda-campo" style={{ margin: "2px 0 0" }}>{m.detalle}</p>
                          </div>
                          <span className="etiqueta-item">+{m.impacto_puntos} pts</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>

          {diagnostico && (
            <div className="panel-oscuro" style={{ padding: 16, display: "flex", flexDirection: "column", gap: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                <strong>Diagnóstico estructural ({diagnostico.patron_objetivo})</strong>
                <button
                  type="button"
                  className="boton-secundario"
                  onClick={() => void copiarPlanParaIa()}
                >
                  {planCopiado ? <Check size={14} /> : <Copy size={14} />}
                  <span>{planCopiado ? "Plan copiado" : "Copiar plan para IA"}</span>
                </button>
              </div>
              <div className="etiqueta-lista">
                <span className="etiqueta-item">Organización: {diagnostico.puntaje_organizacion}/100</span>
                <span className="etiqueta-item">Documentación: {diagnostico.puntaje_documentacion}/100</span>
                <span className="etiqueta-item">Total: {diagnostico.puntaje_documentacion_y_estructura}/100</span>
              </div>
              <div>
                <strong style={{ fontSize: 13 }}>Carpetas faltantes ({diagnostico.carpetas_faltantes.length})</strong>
                {diagnostico.carpetas_faltantes.length === 0 ? (
                  <p className="ayuda-campo">Ninguna carpeta faltante.</p>
                ) : (
                  <div className="etiqueta-lista" style={{ marginTop: 4 }}>
                    {diagnostico.carpetas_faltantes.map((c) => (
                      <span key={c} className="etiqueta-item">{c}</span>
                    ))}
                  </div>
                )}
              </div>
              <div>
                <strong style={{ fontSize: 13 }}>Documentación faltante ({diagnostico.documentacion_faltante.length})</strong>
                {diagnostico.documentacion_faltante.length === 0 ? (
                  <p className="ayuda-campo">Ningún documento estándar faltante.</p>
                ) : (
                  <div className="etiqueta-lista" style={{ marginTop: 4 }}>
                    {diagnostico.documentacion_faltante.map((d) => (
                      <span key={d} className="etiqueta-item">{d}</span>
                    ))}
                  </div>
                )}
              </div>
              <div>
                <strong style={{ fontSize: 13 }}>Movimientos sugeridos ({diagnostico.movimientos_sugeridos.length})</strong>
                {diagnostico.movimientos_sugeridos.length === 0 ? (
                  <p className="ayuda-campo">Sin movimientos sugeridos.</p>
                ) : (
                  <ul style={{ margin: "4px 0 0 18px", padding: 0, fontSize: 13 }}>
                    {diagnostico.movimientos_sugeridos.map((m, idx) => (
                      <li key={idx}>{m}</li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          )}

          <div className="panel-oscuro" style={{ padding: 16, display: "flex", flexDirection: "column", gap: 10 }}>
            <strong>Estándares de Documentación</strong>
            {estandares.length === 0 ? (
              <p className="ayuda-campo">Cargando estándares…</p>
            ) : (
              <div className="ref-grid">
                {estandares.map((est) => (
                  <article key={est.id} className="ref-tarjeta" style={{ padding: 12 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                      <strong>{est.nombre}</strong>
                      <button
                        type="button"
                        className="boton-secundario"
                        style={{ padding: "4px 8px" }}
                        onClick={() => void copiarPlantilla(est)}
                      >
                        {copiadoId === est.id ? <Check size={13} /> : <Copy size={13} />}
                        <span>{copiadoId === est.id ? "Copiado" : "Copiar plantilla"}</span>
                      </button>
                    </div>
                    <code className="celda-mono" style={{ fontSize: 12 }}>{est.ruta_esperada}</code>
                    <p className="ayuda-campo" style={{ margin: 0 }}>{est.proposito}</p>
                  </article>
                ))}
              </div>
            )}
          </div>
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
