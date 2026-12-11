import { useState, type FormEvent } from "react";
import {
  Check,
  Copy,
  FolderOpen,
  Layout,
  Loader2,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import {
  elegirCarpetaSistema,
  obtenerPuntajeProyecto,
  proponerFrontendsInteractivos,
} from "../../Base/api";
import { Avanzado, Aviso } from "../../Base/componentes";
import { SelloExoneracion } from "../../Base/SelloExoneracion";
import type {
  ContextoAppDiseno,
  EjeAlcanceProyecto,
  EstadoIa,
  RespuestaProponerFrontends,
  RespuestaPuntajeProyecto,
} from "../../Base/tipos";
import { Auditoria } from "../Auditoria/Auditoria";
import { Codigo } from "../Codigo/Codigo";

type FiltroEjePisa = "todos" | "seguridad" | "documentacion" | "front" | "back";
type FiltroEstadoPisa = "todas" | "reprobadas" | "aprobadas";

const PATRONES_OBJETIVO: Array<{ id: string; etiqueta: string }> = [
  { id: "monolito_modular", etiqueta: "Monolito Modular" },
  { id: "screaming", etiqueta: "Screaming Architecture" },
  { id: "vertical_slice", etiqueta: "Vertical Slice" },
  { id: "fsd", etiqueta: "Feature-Sliced Design (FSD)" },
  { id: "hexagonal", etiqueta: "Hexagonal / Ports & Adapters" },
  { id: "capas_clasicas", etiqueta: "Capas Clásicas" },
  { id: "catalogo_docs", etiqueta: "Catálogo Documental (Docs-first)" },
  { id: "app_ligera", etiqueta: "App Ligera" },
];

const CONTEXTOS_DISENO: Array<{ id: ContextoAppDiseno; etiqueta: string }> = [
  { id: "general", etiqueta: "General" },
  { id: "saas_dashboard", etiqueta: "SaaS / Dashboard" },
  { id: "herramienta_dev", etiqueta: "Herramienta Dev" },
  { id: "landing_editorial", etiqueta: "Landing Editorial" },
  { id: "ecommerce", etiqueta: "E-commerce" },
  { id: "fintech", etiqueta: "Fintech" },
];

const EJES_DISPONIBLES: Array<{ id: EjeAlcanceProyecto; etiqueta: string }> = [
  { id: "documentacion", etiqueta: "Documentación" },
  { id: "front", etiqueta: "Front" },
  { id: "back", etiqueta: "Back" },
];

export function Analisis({
  estadoIa = { conectada: false, clientes: [] },
}: {
  estadoIa?: EstadoIa;
}) {
  const [rutaApp, setRutaApp] = useState("");
  const [patronObjetivo, setPatronObjetivo] = useState("monolito_modular");
  const [contextoApp, setContextoApp] = useState<ContextoAppDiseno>("herramienta_dev");
  const [alcance, setAlcance] = useState<EjeAlcanceProyecto[]>([
    "documentacion",
    "front",
    "back",
  ]);

  const [eligiendoCarpeta, setEligiendoCarpeta] = useState(false);
  const [evaluando, setEvaluando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [resultado, setResultado] = useState<RespuestaPuntajeProyecto | null>(null);
  const [copiadoIa, setCopiadoIa] = useState(false);

  const [filtroEjePisa, setFiltroEjePisa] = useState<FiltroEjePisa>("todos");
  const [filtroEstadoPisa, setFiltroEstadoPisa] = useState<FiltroEstadoPisa>("todas");

  const [proponiendoFrontends, setProponiendoFrontends] = useState(false);
  const [errorFrontends, setErrorFrontends] = useState<string | null>(null);
  const [propuestasFront, setPropuestasFront] = useState<RespuestaProponerFrontends | null>(null);
  const [propuestaActivaId, setPropuestaActivaId] = useState<string | null>(null);

  function alternarEje(eje: EjeAlcanceProyecto) {
    setAlcance((prev) => {
      if (prev.includes(eje)) {
        if (prev.length === 1) return prev;
        return prev.filter((item) => item !== eje);
      }
      return [...prev, eje];
    });
  }

  async function manejarElegirCarpeta() {
    setEligiendoCarpeta(true);
    setError(null);
    try {
      const res = await elegirCarpetaSistema(rutaApp);
      if (!res.ok) {
        setError(res.error);
        return;
      }
      if (!res.datos.cancelado && res.datos.ruta) {
        setRutaApp(res.datos.ruta);
      }
    } finally {
      setEligiendoCarpeta(false);
    }
  }

  async function recargarEvaluacion() {
    const res = await obtenerPuntajeProyecto({
      ruta_app: rutaApp.trim() || undefined,
      patron_objetivo: patronObjetivo,
      contexto_app: contextoApp,
      alcance,
    });
    if (res.ok) {
      setResultado(res.datos);
    }
  }

  async function manejarEvaluar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    setEvaluando(true);
    setError(null);
    setCopiadoIa(false);
    try {
      const res = await obtenerPuntajeProyecto({
        ruta_app: rutaApp.trim() || undefined,
        patron_objetivo: patronObjetivo,
        contexto_app: contextoApp,
        alcance,
      });
      if (!res.ok) {
        setError(res.error);
        return;
      }
      setResultado(res.datos);
    } finally {
      setEvaluando(false);
    }
  }

  async function manejarCopiarInformeIa() {
    if (!resultado?.texto_para_ia) return;
    try {
      await navigator.clipboard.writeText(resultado.texto_para_ia);
      setCopiadoIa(true);
      window.setTimeout(() => setCopiadoIa(false), 2200);
    } catch {
      setError("No se pudo copiar al portapapeles.");
    }
  }

  async function manejarProponerFrontends() {
    setProponiendoFrontends(true);
    setErrorFrontends(null);
    try {
      const res = await proponerFrontendsInteractivos({
        ruta_app: rutaApp.trim() || undefined,
        contexto_app: contextoApp,
      });
      if (!res.ok) {
        setErrorFrontends(res.error);
        return;
      }
      setPropuestasFront(res.datos);
      setPropuestaActivaId(res.datos.propuestas[0]?.id ?? null);
    } finally {
      setProponiendoFrontends(false);
    }
  }

  const docRes = resultado?.desglose.documentacion_y_estructura;
  const frontRes = resultado?.desglose.front;
  const backRes = resultado?.desglose.back;
  const origRes = resultado?.desglose.originalidad;
  const puntajeOrig = resultado?.puntaje_originalidad ?? origRes?.puntaje;
  const disenoRec = frontRes?.diseno_recomendado;
  const compRec = frontRes?.componentes_recomendados;
  const cartoRes = backRes?.cartografia_resumen;
  const examenPisa = resultado?.examen_pisa;
  const preguntasPisaFiltradas = (examenPisa?.preguntas ?? []).filter((q) => {
    if (filtroEjePisa !== "todos" && q.eje !== filtroEjePisa) return false;
    if (filtroEstadoPisa === "aprobadas" && !q.aprobado) return false;
    if (filtroEstadoPisa === "reprobadas" && q.aprobado) return false;
    return true;
  });
  const propuestaActiva =
    propuestasFront?.propuestas.find((p) => p.id === propuestaActivaId) ??
    propuestasFront?.propuestas[0] ??
    null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      <div>
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <form
            className="panel-oscuro"
            style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12 }}
            onSubmit={manejarEvaluar}
          >
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="analisis-ruta-app">
                Carpeta de la aplicación (vacío = proyecto actual)
              </label>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                <input
                  id="analisis-ruta-app"
                  className="campo-entrada"
                  style={{ flex: 1, minWidth: 240 }}
                  placeholder="C:\Proyectos\MiAplicacion (vacío = Map_Coding)"
                  value={rutaApp}
                  onChange={(e) => setRutaApp(e.target.value)}
                />
                <button
                  type="button"
                  className="boton-secundario"
                  disabled={eligiendoCarpeta || evaluando}
                  onClick={() => void manejarElegirCarpeta()}
                >
                  {eligiendoCarpeta ? (
                    <Loader2 size={14} className="icono-girando" />
                  ) : (
                    <FolderOpen size={14} />
                  )}
                  <span>Elegir carpeta</span>
                </button>
              </div>
            </div>

            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
                gap: 10,
              }}
            >
              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="analisis-patron">
                  Patrón objetivo
                </label>
                <select
                  id="analisis-patron"
                  className="campo-select"
                  value={patronObjetivo}
                  disabled={evaluando}
                  onChange={(e) => setPatronObjetivo(e.target.value)}
                >
                  {PATRONES_OBJETIVO.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.etiqueta}
                    </option>
                  ))}
                </select>
              </div>

              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="analisis-contexto">
                  Contexto de diseño
                </label>
                <select
                  id="analisis-contexto"
                  className="campo-select"
                  value={contextoApp}
                  disabled={evaluando}
                  onChange={(e) => setContextoApp(e.target.value as ContextoAppDiseno)}
                >
                  {CONTEXTOS_DISENO.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.etiqueta}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: 12,
                flexWrap: "wrap",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                <span className="campo-etiqueta" style={{ margin: 0 }}>
                  Ejes a analizar:
                </span>
                {EJES_DISPONIBLES.map((eje) => {
                  const activo = alcance.includes(eje.id);
                  return (
                    <label
                      key={eje.id}
                      className={`chip-formato ${activo ? "activo" : ""}`}
                      style={{ cursor: "pointer" }}
                    >
                      <input
                        type="checkbox"
                        checked={activo}
                        onChange={() => alternarEje(eje.id)}
                        style={{ marginRight: 6 }}
                      />
                      <span>{eje.etiqueta}</span>
                    </label>
                  );
                })}
              </div>

              <button type="submit" className="boton-primario" disabled={evaluando}>
                {evaluando ? (
                  <Loader2 size={14} className="icono-girando" />
                ) : (
                  <Sparkles size={14} />
                )}
                <span>{evaluando ? "Analizando…" : "Analizar proyecto"}</span>
              </button>
            </div>
          </form>

          {error && <Aviso tipo="alerta">{error}</Aviso>}

          {resultado && (
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div
                className="panel-oscuro"
                style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12 }}
              >
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 10,
                    flexWrap: "wrap",
                  }}
                >
                  <div>
                    <strong style={{ fontSize: 16 }}>Scorecard 0–100</strong>
                    <p className="ayuda-campo" style={{ margin: "2px 0 0", wordBreak: "break-all" }}>
                      {resultado.ruta_app} · Alcance: {resultado.alcance.join(", ")}
                    </p>
                  </div>

                  {resultado.texto_para_ia && (
                    <button
                      type="button"
                      className="boton-primario"
                      onClick={() => void manejarCopiarInformeIa()}
                    >
                      {copiadoIa ? <Check size={14} /> : <Copy size={14} />}
                      <span>
                        {copiadoIa ? "¡Informe copiado!" : "Copiar informe completo para IA"}
                      </span>
                    </button>
                  )}
                </div>

                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
                    gap: 10,
                  }}
                >
                  <div className="ref-tarjeta" style={{ padding: 12 }}>
                    <span className="ayuda-campo" style={{ margin: 0 }}>
                      Puntaje Global
                    </span>
                    <strong style={{ fontSize: 26 }}>{resultado.puntaje_global}/100</strong>
                  </div>

                  {resultado.puntaje_documentacion_y_estructura !== null && (
                    <div className="ref-tarjeta" style={{ padding: 12 }}>
                      <span className="ayuda-campo" style={{ margin: 0 }}>
                        Documentación y Estructura
                      </span>
                      <strong style={{ fontSize: 22 }}>
                        {resultado.puntaje_documentacion_y_estructura}/100
                      </strong>
                    </div>
                  )}

                  {resultado.puntaje_front !== null && (
                    <div className="ref-tarjeta" style={{ padding: 12 }}>
                      <span className="ayuda-campo" style={{ margin: 0 }}>
                        Front
                      </span>
                      <strong style={{ fontSize: 22 }}>{resultado.puntaje_front}/100</strong>
                    </div>
                  )}

                  {resultado.puntaje_back !== null && (
                    <div className="ref-tarjeta" style={{ padding: 12 }}>
                      <span className="ayuda-campo" style={{ margin: 0 }}>
                        Back
                      </span>
                      <strong style={{ fontSize: 22 }}>{resultado.puntaje_back}/100</strong>
                    </div>
                  )}

                  <div className="ref-tarjeta" style={{ padding: 12 }}>
                    <span className="ayuda-campo" style={{ margin: 0 }}>
                      Seguridad (OWASP)
                    </span>
                    <strong style={{ fontSize: 22 }}>{resultado.puntaje_seguridad}/100</strong>
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap", fontSize: 11, opacity: 0.85 }}>
                      <span>Docs: {resultado.seguridad_por_pilar.documentacion}</span>
                      <span>· Front: {resultado.seguridad_por_pilar.front}</span>
                      <span>· Back: {resultado.seguridad_por_pilar.back}</span>
                    </div>
                  </div>

                  <div className="ref-tarjeta sello-tarjeta" style={{ padding: 12 }}>
                    <span className="ayuda-campo" style={{ margin: 0 }}>
                      Originalidad (Sello)
                    </span>
                    <strong style={{ fontSize: 22 }}>
                      {typeof puntajeOrig === "number" ? `${puntajeOrig}/100` : "--"}
                    </strong>
                    <span className="ayuda-campo" style={{ margin: 0, fontSize: 11 }}>
                      {origRes
                        ? `${origRes.total_hallazgos} hallazgo(s)`
                        : "Sin evaluar"}
                    </span>
                  </div>
                </div>

                <div>
                  <strong style={{ fontSize: 14 }}>
                    Mejoras priorizadas ({resultado.mejoras_priorizadas.length})
                  </strong>
                  {resultado.mejoras_priorizadas.length === 0 ? (
                    <p className="ayuda-campo">Sin hallazgos críticos en los ejes analizados.</p>
                  ) : (
                    <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 6 }}>
                      {resultado.mejoras_priorizadas.map((m, idx) => (
                        <div
                          key={`${m.eje}-${idx}`}
                          className="aviso aviso-info"
                          style={{
                            justifyContent: "space-between",
                            alignItems: "center",
                            gap: 10,
                          }}
                        >
                          <div>
                            <span className="etiqueta-item" style={{ marginRight: 6 }}>
                              {m.eje}
                            </span>
                            <strong>{m.titulo}</strong>
                            <p className="ayuda-campo" style={{ margin: "2px 0 0" }}>
                              {m.detalle}
                            </p>
                          </div>
                          <span className="etiqueta-item">+{m.impacto_puntos} pts</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {docRes && (
                <div
                  className="panel-oscuro"
                  style={{ padding: 16, display: "flex", flexDirection: "column", gap: 10 }}
                >
                  <strong>
                    Eje Documentación y Estructura ({docRes.puntaje}/100 · {docRes.patron_objetivo})
                  </strong>
                  <div className="etiqueta-lista">
                    <span className="etiqueta-item">
                      Organización: {docRes.puntaje_organizacion}/100
                    </span>
                    <span className="etiqueta-item">
                      Documentación: {docRes.puntaje_documentacion}/100
                    </span>
                  </div>

                  <div>
                    <strong style={{ fontSize: 13 }}>
                      Carpetas faltantes ({docRes.carpetas_faltantes.length})
                    </strong>
                    {docRes.carpetas_faltantes.length === 0 ? (
                      <p className="ayuda-campo">Ninguna carpeta faltante.</p>
                    ) : (
                      <div className="etiqueta-lista" style={{ marginTop: 4 }}>
                        {docRes.carpetas_faltantes.map((c) => (
                          <span key={c} className="etiqueta-item">
                            {c}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  <div>
                    <strong style={{ fontSize: 13 }}>
                      Documentación faltante ({docRes.documentacion_faltante.length})
                    </strong>
                    {docRes.documentacion_faltante.length === 0 ? (
                      <p className="ayuda-campo">Ningún documento estándar faltante.</p>
                    ) : (
                      <div className="etiqueta-lista" style={{ marginTop: 4 }}>
                        {docRes.documentacion_faltante.map((d) => (
                          <span key={d} className="etiqueta-item">
                            {d}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  <div>
                    <strong style={{ fontSize: 13 }}>
                      Movimientos sugeridos ({docRes.movimientos_sugeridos.length})
                    </strong>
                    {docRes.movimientos_sugeridos.length === 0 ? (
                      <p className="ayuda-campo">Sin movimientos sugeridos.</p>
                    ) : (
                      <ul style={{ margin: "4px 0 0 18px", padding: 0, fontSize: 13 }}>
                        {docRes.movimientos_sugeridos.map((m, idx) => (
                          <li key={idx}>{m}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>
              )}

              {frontRes && (
                <div
                  className="panel-oscuro"
                  style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12 }}
                >
                  <strong>Eje Front ({frontRes.puntaje}/100)</strong>
                  <div className="etiqueta-lista">
                    <span className="etiqueta-item">
                      Checks UI: {frontRes.checks_ok}/{frontRes.total_checks}
                    </span>
                    <span className="etiqueta-item">
                      Contraste WCAG AA: {frontRes.contraste_wcag_ok ? "OK" : "Revisar"}
                    </span>
                    {compRec && (
                      <>
                        <span className="etiqueta-item">
                          Compartidos: {compRec.usos_compartidos}
                        </span>
                        <span className="etiqueta-item">
                          Etiquetas crudas: {compRec.total_crudas}
                        </span>
                        <span className="etiqueta-item">
                          Duplicados: {compRec.duplicados.length}
                        </span>
                      </>
                    )}
                  </div>

                  {compRec && compRec.sugerencias.length > 0 && (
                    <div>
                      <strong style={{ fontSize: 13 }}>Sugerencias de componentes</strong>
                      <ul style={{ margin: "4px 0 0 18px", padding: 0, fontSize: 13 }}>
                        {compRec.sugerencias.map((sug, idx) => (
                          <li key={idx}>{sug}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {disenoRec && (
                    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                        <strong style={{ fontSize: 13 }}>Diseño interpolado con paleta WCAG</strong>
                        <span className="etiqueta-item">
                          Referentes usados: {disenoRec.referentes_usados}
                        </span>
                        <span className="etiqueta-item">
                          WCAG Oscuro: {disenoRec.paleta_optima.contraste_oscuro_wcag}:1
                        </span>
                        <span className="etiqueta-item">
                          WCAG Claro: {disenoRec.paleta_optima.contraste_claro_wcag}:1
                        </span>
                      </div>

                      <div
                        style={{
                          display: "grid",
                          gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
                          gap: 8,
                        }}
                      >
                        {(
                          [
                            ["fondo_oscuro", disenoRec.paleta_optima.fondo_oscuro],
                            ["fondo_claro", disenoRec.paleta_optima.fondo_claro],
                            ["superficie", disenoRec.paleta_optima.superficie],
                            ["texto_sobre_oscuro", disenoRec.paleta_optima.texto_sobre_oscuro],
                            ["texto_sobre_claro", disenoRec.paleta_optima.texto_sobre_claro],
                            ["primario", disenoRec.paleta_optima.primario],
                            ["acento", disenoRec.paleta_optima.acento],
                          ] as const
                        ).map(([clave, hex]) => (
                          <div
                            key={clave}
                            className="ref-tarjeta"
                            style={{ padding: 8, flexDirection: "row", alignItems: "center", gap: 8 }}
                          >
                            <span
                              className="muestra-color"
                              style={{
                                backgroundColor: hex,
                                width: 20,
                                height: 20,
                                borderRadius: 4,
                                flexShrink: 0,
                              }}
                              title={hex}
                            />
                            <span style={{ fontSize: 12 }}>
                              <strong>{clave}</strong>
                              <br />
                              <code className="celda-mono">{hex}</code>
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {backRes && (
                <div
                  className="panel-oscuro"
                  style={{ padding: 16, display: "flex", flexDirection: "column", gap: 10 }}
                >
                  <strong>
                    Eje Back — Cartografía Front ↔ API ↔ Back ↔ SQL ({backRes.puntaje}/100)
                  </strong>
                  <div className="etiqueta-lista">
                    <span className="etiqueta-item">
                      Endpoints Back: {cartoRes?.total_endpoints_back ?? backRes.total_endpoints_back}
                    </span>
                    <span className="etiqueta-item">
                      Conectadas: {cartoRes?.conectadas ?? backRes.conectadas}
                    </span>
                    <span className="etiqueta-item">
                      Sin consumidor: {cartoRes?.sin_consumidor ?? backRes.sin_consumidor}
                    </span>
                    <span className="etiqueta-item">
                      Sin handler: {cartoRes?.sin_handler ?? backRes.sin_handler}
                    </span>
                    <span className="etiqueta-item">
                      Esquemas SQL: {cartoRes?.total_esquemas_sql ?? backRes.total_esquemas_sql}
                    </span>
                    {cartoRes && (
                      <span className="etiqueta-item">
                        Archivos Front: {cartoRes.total_front}
                      </span>
                    )}
                  </div>
                </div>
              )}

              {origRes && (
                <div className="panel-oscuro sello-bloque">
                  <div className="sello-cabecera">
                    <strong>
                      Eje Originalidad — Sello ({typeof puntajeOrig === "number" ? `${puntajeOrig}/100` : "--"})
                    </strong>
                    <span className="etiqueta-item">
                      Hallazgos: {origRes.total_hallazgos}
                    </span>
                  </div>

                  <div className="sello-desglose">
                    <span className="sello-nivel">
                      Piso: {origRes.desglose.piso ?? 0}
                    </span>
                    <span className="sello-nivel">
                      Reflejo: {origRes.desglose.reflejo ?? 0}
                    </span>
                    <span className="sello-nivel">
                      Acabado: {origRes.desglose.acabado ?? 0}
                    </span>
                  </div>

                  {origRes.hallazgos.length === 0 ? (
                    <p className="ayuda-campo" style={{ margin: 0 }}>
                      Sin hallazgos de originalidad pendientes.
                    </p>
                  ) : (
                    <div className="sello-lista">
                      {origRes.hallazgos.map((h, idx) => (
                        <div key={`${h.id}-${h.archivo}-${h.linea}-${idx}`} className="sello-hallazgo">
                          <div className="sello-hallazgo-top">
                            <span className="etiqueta-item">{h.id}</span>
                            <span className="sello-nivel-badge">{h.nivel}</span>
                            <code className="sello-ubicacion">
                              {h.archivo}:{h.linea}
                            </code>
                          </div>
                          {h.como_arreglar && (
                            <p className="sello-arreglar">{h.como_arreglar}</p>
                          )}
                          <SelloExoneracion
                            hallazgo={h}
                            proyecto={rutaApp.trim() || undefined}
                            onExonerado={() => void recargarEvaluacion()}
                          />
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {examenPisa && (
                <div
                  className="panel-oscuro"
                  style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12 }}
                >
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: 10,
                      flexWrap: "wrap",
                    }}
                  >
                    <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                      <ShieldAlert size={16} />
                      <strong style={{ fontSize: 15 }}>
                        Examen PISA ({examenPisa.aprobadas}/{examenPisa.total_preguntas} criterios aprobados ·{" "}
                        {examenPisa.puntaje_pisa}/100)
                      </strong>
                    </div>
                    <span className="etiqueta-item">
                      Reprobadas: {examenPisa.reprobadas}
                    </span>
                  </div>

                  <div style={{ display: "flex", justifyContent: "space-between", gap: 10, flexWrap: "wrap" }}>
                    <div className="grupo-chips" role="group" aria-label="Filtrar Examen PISA por eje">
                      {(
                        [
                          ["todos", "Todos los ejes"],
                          ["seguridad", "Seguridad"],
                          ["documentacion", "Documentación"],
                          ["front", "Front"],
                          ["back", "Back"],
                        ] as Array<[FiltroEjePisa, string]>
                      ).map(([id, etiqueta]) => (
                        <button
                          key={id}
                          type="button"
                          className={`chip-formato ${filtroEjePisa === id ? "activo" : ""}`}
                          onClick={() => setFiltroEjePisa(id)}
                        >
                          {etiqueta}
                        </button>
                      ))}
                    </div>

                    <div className="grupo-chips" role="group" aria-label="Filtrar Examen PISA por estado">
                      {(
                        [
                          ["todas", "Todas"],
                          ["reprobadas", `Reprobadas (${examenPisa.reprobadas})`],
                          ["aprobadas", `Aprobadas (${examenPisa.aprobadas})`],
                        ] as Array<[FiltroEstadoPisa, string]>
                      ).map(([id, etiqueta]) => (
                        <button
                          key={id}
                          type="button"
                          className={`chip-formato ${filtroEstadoPisa === id ? "activo" : ""}`}
                          onClick={() => setFiltroEstadoPisa(id)}
                        >
                          {etiqueta}
                        </button>
                      ))}
                    </div>
                  </div>

                  {preguntasPisaFiltradas.length === 0 ? (
                    <Aviso tipo="info">No hay criterios que coincidan con los filtros seleccionados.</Aviso>
                  ) : (
                    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                      {preguntasPisaFiltradas.map((q) => (
                        <div
                          key={q.id}
                          className="ref-tarjeta"
                          style={{
                            padding: 12,
                            gap: 6,
                            borderColor: q.aprobado ? "color-mix(in srgb, var(--color-ok) 35%, transparent)" : "color-mix(in srgb, var(--color-rosado) 45%, transparent)",
                          }}
                        >
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                            <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                              <span className="etiqueta-item">
                                {q.aprobado ? "Aprobada" : "Reprobada"}
                              </span>
                              <span className="etiqueta-item">{q.eje}</span>
                              {q.eje === "seguridad" && (
                                <span className="etiqueta-item">pilar: {q.pilar_asociado}</span>
                              )}
                            </div>
                            <span className="etiqueta-item">{q.peso} pts</span>
                          </div>

                          <strong style={{ fontSize: 14 }}>{q.pregunta}</strong>

                          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 8, fontSize: 12 }}>
                            <p className="ayuda-campo" style={{ margin: 0 }}>
                              <strong>Esto SÍ:</strong> {q.que_si}
                            </p>
                            <p className="ayuda-campo" style={{ margin: 0 }}>
                              <strong>Esto NO:</strong> {q.que_no}
                            </p>
                          </div>

                          {q.evidencia.length > 0 && (
                            <div className="etiqueta-lista" style={{ marginTop: 2 }}>
                              {q.evidencia.map((ev, idx) => (
                                <code key={`${q.id}-ev-${idx}`} className="etiqueta-item">
                                  {ev}
                                </code>
                              ))}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          <div
            className="panel-oscuro"
            style={{ padding: 16, display: "flex", flexDirection: "column", gap: 12 }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <div>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <Layout size={16} />
                  <strong style={{ fontSize: 15 }}>Propuesta de Frontends Interactivos</strong>
                </div>
                <p className="ayuda-campo" style={{ margin: "2px 0 0" }}>
                  Genera 3 propuestas visuales (Dark Pro, Editorial Claro y Bento Modular) basadas en tus referentes reales e inspecciónalas en vivo.
                </p>
              </div>
              <button
                type="button"
                className="boton-primario"
                disabled={proponiendoFrontends}
                onClick={() => void manejarProponerFrontends()}
              >
                {proponiendoFrontends ? (
                  <Loader2 size={14} className="icono-girando" />
                ) : (
                  <Sparkles size={14} />
                )}
                <span>{proponiendoFrontends ? "Generando…" : "Proponer 3 frontends"}</span>
              </button>
            </div>

            {errorFrontends && <Aviso tipo="alerta">{errorFrontends}</Aviso>}

            {propuestasFront && (
              <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                <div className="grupo-chips" role="tablist" aria-label="Propuestas de Frontend">
                  {propuestasFront.propuestas.map((prop) => (
                    <button
                      key={prop.id}
                      type="button"
                      role="tab"
                      aria-selected={propuestaActiva?.id === prop.id}
                      className={`chip-formato ${propuestaActiva?.id === prop.id ? "activo" : ""}`}
                      onClick={() => setPropuestaActivaId(prop.id)}
                    >
                      {prop.nombre}
                    </button>
                  ))}
                </div>

                {propuestaActiva && (
                  <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                      <p className="ayuda-campo" style={{ margin: 0 }}>
                        {propuestaActiva.descripcion}
                      </p>
                      <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                        {Object.entries(propuestaActiva.paleta).map(([clave, hex]) => (
                          <span
                            key={clave}
                            className="muestra-color"
                            style={{
                              backgroundColor: hex,
                              width: 18,
                              height: 18,
                              borderRadius: 4,
                              display: "inline-block",
                              border: "1px solid color-mix(in srgb, var(--color-blanco) 20%, transparent)",
                            }}
                            title={`${clave}: ${hex}`}
                          />
                        ))}
                      </div>
                    </div>

                    <div className="ref-grid">
                      {propuestaActiva.pantallas.map((pant, idx) => (
                        <div key={`${pant.nombre}-${idx}`} className="ref-tarjeta" style={{ padding: 12, gap: 6 }}>
                          <strong style={{ fontSize: 13 }}>{pant.nombre}</strong>
                          <div style={{ fontSize: 12 }}>
                            <span className="ayuda-campo">Botones:</span>{" "}
                            <span className="etiqueta-lista" style={{ display: "inline-flex", marginLeft: 4 }}>
                              {pant.botones.map((b) => (
                                <span key={b} className="etiqueta-item">
                                  {b}
                                </span>
                              ))}
                            </span>
                          </div>
                          <div style={{ fontSize: 12 }}>
                            <span className="ayuda-campo">Componentes:</span>{" "}
                            <span className="etiqueta-lista" style={{ display: "inline-flex", marginLeft: 4 }}>
                              {pant.componentes.map((c) => (
                                <span key={c} className="etiqueta-item">
                                  {c}
                                </span>
                              ))}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>

                    <iframe
                      srcDoc={propuestaActiva.html_preview}
                      sandbox=""
                      title={`Vista previa de ${propuestaActiva.nombre}`}
                      style={{
                        width: "100%",
                        height: 420,
                        border: "1px solid color-mix(in srgb, var(--color-pizarra) 25%, transparent)",
                        borderRadius: 10,
                        backgroundColor: "var(--color-blanco)",
                      }}
                    />
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      <Avanzado resumen="Herramientas detalladas (Auditoría UI Playwright, Explorador de archivos y Generador)">
        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <Auditoria />
          <Codigo estadoIa={estadoIa} />
        </div>
      </Avanzado>
    </div>
  );
}
