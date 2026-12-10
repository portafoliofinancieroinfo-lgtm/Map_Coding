import { useState } from "react";
import {
  CheckCircle2,
  Clock,
  Copy,
  Layers,
  MonitorSmartphone,
  Palette,
  Play,
  ScanSearch,
  ShieldCheck,
  Sparkles,
  Trash2,
  XCircle,
} from "lucide-react";
import { ejecutarAuditoriaUi, ejecutarAutoAuditoria } from "../../Base/api";
import { Aviso, Paso } from "../../Base/componentes";
import type {
  ProveedorCodigo,
  RespuestaAuditoria,
  RespuestaAuditoriaUi,
} from "../../Base/tipos";

function clasePuntaje(puntaje: number): string {
  if (puntaje >= 80) return "puntaje-alto";
  if (puntaje >= 50) return "puntaje-medio";
  return "puntaje-bajo";
}

function formatearPorcentaje(valor: number): string {
  const normalizado = valor <= 1 ? valor * 100 : valor;
  return `${Math.round(normalizado)}%`;
}

export function Auditoria() {
  const [rutaApp, setRutaApp] = useState("");
  const [urlApp, setUrlApp] = useState("");
  const [incluirUi, setIncluirUi] = useState(true);
  const [incluirUiProfunda, setIncluirUiProfunda] = useState(false);
  const [analizarConIa, setAnalizarConIa] = useState(false);
  const [proveedor, setProveedor] = useState<ProveedorCodigo>("ollama");
  const [ejecutando, setEjecutando] = useState(false);
  const [ejecutandoUi, setEjecutandoUi] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [errorUi, setErrorUi] = useState<string | null>(null);
  const [resultado, setResultado] = useState<RespuestaAuditoria | null>(null);
  const [resultadoUi, setResultadoUi] = useState<RespuestaAuditoriaUi | null>(null);

  const ocupado = ejecutando || ejecutandoUi;

  async function manejarEjecutar() {
    setEjecutando(true);
    setError(null);
    try {
      const res = await ejecutarAutoAuditoria({
        incluir_ui: incluirUi,
        incluir_ui_profunda: incluirUiProfunda,
        analizar_con_ia: analizarConIa,
        proveedor: analizarConIa ? proveedor : undefined,
        ruta_app: rutaApp.trim() || undefined,
        url_app: urlApp.trim() || undefined,
      });
      if (!res.ok) {
        setError(res.error);
      } else {
        setResultado(res.datos);
      }
    } finally {
      setEjecutando(false);
    }
  }

  async function manejarAuditarUiDetalle() {
    setEjecutandoUi(true);
    setErrorUi(null);
    try {
      const urlLimpia = urlApp.trim();
      const res = await ejecutarAuditoriaUi({
        ruta_app: rutaApp.trim() || undefined,
        url_app: urlLimpia || undefined,
        incluir_proporciones: Boolean(urlLimpia) || incluirUiProfunda,
      });
      if (!res.ok) {
        setErrorUi(res.error);
      } else {
        setResultadoUi(res.datos);
      }
    } finally {
      setEjecutandoUi(false);
    }
  }

  const totalChecks = resultado?.checks.length ?? 0;
  const checksOk = resultado?.checks.filter((c) => c.ok).length ?? 0;

  const totalChecksUi = resultadoUi?.checks.length ?? 0;
  const checksUiOk = resultadoUi?.checks.filter((c) => c.ok).length ?? 0;
  const etiquetasCrudasLista = resultadoUi
    ? Object.entries(resultadoUi.usos_componentes.etiquetas_crudas).sort((a, b) => b[1] - a[1])
    : [];
  const reglasGlobalesLista = resultadoUi
    ? Object.entries(resultadoUi.paridad_estilos.reglas_globales_etiquetas)
    : [];

  return (
    <div className="modulo-columna">
      <Paso
        numero={1}
        titulo="Auto-Auditoría del Estudio"
        ayuda="Verifica tests backend, fronteras de arquitectura, salud de SQLite, compilación de la interfaz y auditoría técnica de UI."
      >
        <div className="auditoria-opciones">
          <div className="auditoria-campos-grid">
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="audit-ruta-app">
                Ruta de proyecto (opcional, vacío = Map_Studio)
              </label>
              <input
                id="audit-ruta-app"
                className="campo-entrada"
                value={rutaApp}
                onChange={(e) => setRutaApp(e.target.value)}
                placeholder="Ej. C:\Proyectos\OtraApp"
              />
            </div>

            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="audit-url-app">
                URL local para proporciones responsive (opcional)
              </label>
              <input
                id="audit-url-app"
                className="campo-entrada"
                value={urlApp}
                onChange={(e) => setUrlApp(e.target.value)}
                placeholder="Ej. http://127.0.0.1:5173 o http://localhost:3000"
              />
            </div>
          </div>

          <label className="opcion-checkbox">
            <input
              type="checkbox"
              checked={incluirUi}
              onChange={(e) => setIncluirUi(e.target.checked)}
            />
            <span>Incluir build UI (TypeScript + Vite)</span>
          </label>

          <label className="opcion-checkbox">
            <input
              type="checkbox"
              checked={incluirUiProfunda}
              onChange={(e) => setIncluirUiProfunda(e.target.checked)}
            />
            <span>
              Auditoría UI profunda (CSS muerto, duplicados, paridad, proporciones)
            </span>
          </label>

          <label className="opcion-checkbox">
            <input
              type="checkbox"
              checked={analizarConIa}
              onChange={(e) => setAnalizarConIa(e.target.checked)}
            />
            <span>Incluir diagnóstico IA con recomendaciones</span>
          </label>

          {analizarConIa && (
            <div className="campo-grupo" style={{ maxWidth: 260 }}>
              <label className="campo-etiqueta" htmlFor="audit-proveedor">
                Proveedor IA para diagnóstico
              </label>
              <select
                id="audit-proveedor"
                className="campo-select"
                value={proveedor}
                onChange={(e) => setProveedor(e.target.value as ProveedorCodigo)}
              >
                <option value="ollama">Ollama Local</option>
                <option value="gemini">Gemini</option>
                <option value="claude">Claude</option>
              </select>
            </div>
          )}
        </div>

        <div className="barra-acciones-linea">
          <span className="ayuda-campo">
            La auditoría puede tardar entre unos segundos y un minuto si incluye build UI o proporciones headless.
          </span>
          <div className="auditoria-acciones-grupo">
            <button
              type="button"
              className="boton-secundario"
              disabled={ocupado}
              onClick={() => void manejarAuditarUiDetalle()}
            >
              <ScanSearch size={14} />
              <span>{ejecutandoUi ? "Auditando UI..." : "Auditar UI en detalle"}</span>
            </button>
            <button
              type="button"
              className="boton-primario"
              disabled={ocupado}
              onClick={() => void manejarEjecutar()}
            >
              <Play size={14} />
              <span>{ejecutando ? "Ejecutando auditoría..." : "Ejecutar Auto-Auditoría"}</span>
            </button>
          </div>
        </div>

        {error && <Aviso tipo="alerta">{error}</Aviso>}
        {errorUi && <Aviso tipo="alerta">{errorUi}</Aviso>}
      </Paso>

      {resultado && (
        <>
          <section className="panel-oscuro auditoria-resumen" aria-label="Resumen de puntaje">
            <div className={`puntaje-circulo ${clasePuntaje(resultado.puntaje)}`}>
              <span className="puntaje-valor">{resultado.puntaje}</span>
              <span className="puntaje-base">/ 100</span>
            </div>

            <div className="auditoria-resumen-info">
              <div className="barra-acciones-linea">
                <h2 className="paso-titulo" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <ShieldCheck size={18} />
                  <span>
                    {resultado.ok ? "Estudio saludable" : "Se detectaron puntos a revisar"}
                  </span>
                </h2>
                <span className="etiqueta-item">
                  {checksOk} / {totalChecks} checks aprobados
                </span>
              </div>

              <div className="barra-vram" aria-label={`Puntaje ${resultado.puntaje} de 100`}>
                <div
                  className="barra-vram-relleno"
                  style={{ width: `${Math.max(0, Math.min(100, resultado.puntaje))}%` }}
                />
              </div>

              {resultado.timestamp && (
                <p className="ayuda-campo">Ejecutado: {resultado.timestamp}</p>
              )}
            </div>
          </section>

          <Paso
            numero={2}
            titulo="Resultado de Checks"
            ayuda="Despliega cualquier verificación para inspeccionar el detalle completo de salida."
          >
            <div className="lista-checks">
              {resultado.checks.map((check) => (
                <details
                  key={check.nombre}
                  className={`check-item ${check.ok ? "check-ok" : "check-error"}`}
                >
                  <summary className="check-cabecera">
                    <span className="check-estado-nombre">
                      {check.ok ? (
                        <CheckCircle2 size={16} className="icono-check-ok" />
                      ) : (
                        <XCircle size={16} className="icono-check-error" />
                      )}
                      <span>{check.nombre}</span>
                    </span>
                    <span className="check-duracion">
                      <Clock size={12} />
                      <span>{Math.round(check.duracion_ms)} ms</span>
                    </span>
                  </summary>
                  <div className="check-detalle">
                    <pre className="bloque-codigo bloque-texto">
                      {check.detalle || "Sin detalle adicional."}
                    </pre>
                  </div>
                </details>
              ))}
            </div>
          </Paso>

          {resultado.resumen_ia && (
            <section className="panel-oscuro paso-cuerpo" aria-label="Recomendaciones IA">
              <h2 className="paso-titulo" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <Sparkles size={16} />
                <span>Recomendaciones de la IA</span>
              </h2>
              <pre className="bloque-codigo bloque-texto">{resultado.resumen_ia}</pre>
            </section>
          )}
        </>
      )}

      {resultadoUi && (
        <Paso
          numero={resultado ? 3 : 2}
          titulo="Auditoría Técnica de UI en Detalle"
          ayuda={`Proyecto: ${resultadoUi.ruta_app || "Map_Studio"}${resultadoUi.url_app ? ` · URL: ${resultadoUi.url_app}` : ""}${resultadoUi.timestamp ? ` · ${resultadoUi.timestamp}` : ""}`}
        >
          <div className="mapa-resumen-grid">
            <div
              className={`mapa-metrica ${
                resultadoUi.ok ? "metrica-exito" : "metrica-aviso"
              }`}
            >
              <span className="mapa-metrica-valor">
                {checksUiOk}/{totalChecksUi}
              </span>
              <span className="mapa-metrica-etiqueta">Checks UI aprobados</span>
            </div>
            <div
              className={`mapa-metrica ${
                resultadoUi.css_muerto.total_muertos === 0
                  ? "metrica-exito"
                  : "metrica-aviso"
              }`}
            >
              <span className="mapa-metrica-valor">
                {resultadoUi.css_muerto.total_muertos}
              </span>
              <span className="mapa-metrica-etiqueta">
                Selectores CSS muertos ({resultadoUi.css_muerto.archivos_css} CSS)
              </span>
            </div>
            <div
              className={`mapa-metrica ${
                resultadoUi.duplicados_jsx.total_duplicados === 0
                  ? "metrica-exito"
                  : "metrica-aviso"
              }`}
            >
              <span className="mapa-metrica-valor">
                {resultadoUi.duplicados_jsx.total_duplicados}
              </span>
              <span className="mapa-metrica-etiqueta">Duplicados JSX</span>
            </div>
            <div
              className={`mapa-metrica ${
                resultadoUi.paridad_estilos.ok ? "metrica-exito" : "metrica-alerta"
              }`}
            >
              <span className="mapa-metrica-valor">
                {resultadoUi.paridad_estilos.ok ? "OK" : resultadoUi.paridad_estilos.asimetrias.length}
              </span>
              <span className="mapa-metrica-etiqueta">
                {resultadoUi.paridad_estilos.ok ? "Paridad de estilos" : "Asimetrías de estilos"}
              </span>
            </div>
            <div className="mapa-metrica">
              <span className="mapa-metrica-valor">
                {resultadoUi.usos_componentes.usos_compartidos} / {resultadoUi.usos_componentes.total_crudas}
              </span>
              <span className="mapa-metrica-etiqueta">Compartidos vs HTML crudo</span>
            </div>
          </div>

          <div className="auditoria-ui-grid">
            {/* Tarjeta: CSS muerto */}
            <article className="tarjeta-diagnostico">
              <div className="tarjeta-mejora-cabecera">
                <strong style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                  <Trash2 size={15} />
                  <span>CSS muerto</span>
                </strong>
                <span
                  className={`badge-impacto ${
                    resultadoUi.css_muerto.total_muertos === 0 ? "impacto-bajo" : "impacto-medio"
                  }`}
                >
                  {resultadoUi.css_muerto.total_muertos} de {resultadoUi.css_muerto.total_definidos}
                </span>
              </div>
              <p className="ayuda-campo">
                Archivos CSS analizados: {resultadoUi.css_muerto.archivos_css} · Clases muertas:{" "}
                {resultadoUi.css_muerto.clases_muertas.length} · IDs muertos:{" "}
                {resultadoUi.css_muerto.ids_muertos.length}
              </p>
              {resultadoUi.css_muerto.total_muertos === 0 ? (
                <p className="ayuda-campo">No se detectaron selectores CSS sin uso.</p>
              ) : (
                <div className="auditoria-lista-hallazgos">
                  {resultadoUi.css_muerto.clases_muertas.slice(0, 40).map((item) => (
                    <div
                      key={`clase-${item.archivo}-${item.nombre}`}
                      className="auditoria-hallazgo-fila"
                    >
                      <span className="celda-mono">.{item.nombre}</span>
                      <span className="ayuda-campo">{item.archivo}</span>
                    </div>
                  ))}
                  {resultadoUi.css_muerto.ids_muertos.slice(0, 40).map((item) => (
                    <div
                      key={`id-${item.archivo}-${item.nombre}`}
                      className="auditoria-hallazgo-fila"
                    >
                      <span className="celda-mono">#{item.nombre}</span>
                      <span className="ayuda-campo">{item.archivo}</span>
                    </div>
                  ))}
                </div>
              )}
            </article>

            {/* Tarjeta: Duplicados JSX */}
            <article className="tarjeta-diagnostico">
              <div className="tarjeta-mejora-cabecera">
                <strong style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                  <Copy size={15} />
                  <span>Duplicados JSX</span>
                </strong>
                <span
                  className={`badge-impacto ${
                    resultadoUi.duplicados_jsx.total_duplicados === 0
                      ? "impacto-bajo"
                      : "impacto-medio"
                  }`}
                >
                  {resultadoUi.duplicados_jsx.total_duplicados} hallazgos
                </span>
              </div>
              {resultadoUi.duplicados_jsx.total_duplicados === 0 ? (
                <p className="ayuda-campo">
                  Sin nombres de componentes repetidos ni similitud estructural alta.
                </p>
              ) : (
                <div className="auditoria-lista-hallazgos">
                  {resultadoUi.duplicados_jsx.nombres_repetidos.map((rep) => (
                    <div key={`rep-${rep.nombre}`} className="auditoria-hallazgo-fila">
                      <strong>{rep.nombre}</strong>
                      <span className="celda-mono">{rep.archivos.join(", ")}</span>
                    </div>
                  ))}
                  {resultadoUi.duplicados_jsx.similitud_estructural.map((sim, idx) => (
                    <div
                      key={`sim-${sim.archivo_a}-${sim.archivo_b}-${idx}`}
                      className="auditoria-hallazgo-fila"
                    >
                      <span className="celda-mono">
                        {sim.archivo_a} ↔ {sim.archivo_b}
                      </span>
                      <span className="etiqueta-item">
                        {formatearPorcentaje(sim.similitud)}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </article>

            {/* Tarjeta: Paridad de estilos */}
            <article className="tarjeta-diagnostico">
              <div className="tarjeta-mejora-cabecera">
                <strong style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                  <Palette size={15} />
                  <span>Paridad de estilos</span>
                </strong>
                <span
                  className={`badge-impacto ${
                    resultadoUi.paridad_estilos.ok ? "impacto-bajo" : "impacto-alto"
                  }`}
                >
                  {resultadoUi.paridad_estilos.ok ? "Consistente" : "Con asimetrías"}
                </span>
              </div>

              <div className="etiqueta-lista">
                {resultadoUi.paridad_estilos.fuentes_detectadas.length > 0 ? (
                  resultadoUi.paridad_estilos.fuentes_detectadas.map((fuente) => (
                    <span key={fuente} className="etiqueta-item">
                      {fuente}
                    </span>
                  ))
                ) : (
                  <span className="ayuda-campo">Sin fuentes personalizadas detectadas.</span>
                )}
              </div>

              {reglasGlobalesLista.length > 0 && (
                <div className="auditoria-lista-hallazgos">
                  {reglasGlobalesLista.map(([etiqueta, archivos]) => (
                    <div key={etiqueta} className="auditoria-hallazgo-fila">
                      <span className="celda-mono">{etiqueta}</span>
                      <span className="ayuda-campo">{archivos.join(", ")}</span>
                    </div>
                  ))}
                </div>
              )}

              {resultadoUi.paridad_estilos.asimetrias.length > 0 ? (
                <div className="lista-faltantes">
                  {resultadoUi.paridad_estilos.asimetrias.map((asimetria, idx) => (
                    <div key={idx} className="badge-faltante">
                      <XCircle size={14} />
                      <span>{asimetria}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="ayuda-campo">Sin asimetrías globales detectadas.</p>
              )}
            </article>

            {/* Tarjeta: Usos de componentes vs HTML crudo */}
            <article className="tarjeta-diagnostico">
              <div className="tarjeta-mejora-cabecera">
                <strong style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                  <Layers size={15} />
                  <span>Componentes vs HTML crudo</span>
                </strong>
                <span className="etiqueta-item">
                  {resultadoUi.usos_componentes.usos_compartidos} compartidos ·{" "}
                  {resultadoUi.usos_componentes.total_crudas} crudas
                </span>
              </div>

              <div>
                <p className="campo-etiqueta" style={{ marginBottom: 6 }}>
                  Componentes compartidos detectados
                </p>
                <div className="etiqueta-lista">
                  {resultadoUi.usos_componentes.componentes_compartidos_detectados.length > 0 ? (
                    resultadoUi.usos_componentes.componentes_compartidos_detectados.map((comp) => (
                      <span key={comp} className="etiqueta-item">
                        {comp}
                      </span>
                    ))
                  ) : (
                    <span className="ayuda-campo">Ninguno detectado.</span>
                  )}
                </div>
              </div>

              <div>
                <p className="campo-etiqueta" style={{ marginBottom: 6 }}>
                  Etiquetas HTML crudas
                </p>
                {etiquetasCrudasLista.length > 0 ? (
                  <div className="etiqueta-lista">
                    {etiquetasCrudasLista.map(([etiqueta, conteo]) => (
                      <span key={etiqueta} className="etiqueta-item">
                        &lt;{etiqueta}&gt;: {conteo}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="ayuda-campo">Sin etiquetas HTML crudas contabilizadas.</p>
                )}
              </div>
            </article>
          </div>

          {/* Tarjeta: Proporciones responsive por viewport */}
          <article className="tarjeta-diagnostico">
            <div className="tarjeta-mejora-cabecera">
              <strong style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <MonitorSmartphone size={15} />
                <span>Proporciones responsive por viewport</span>
              </strong>
              <span
                className={`badge-impacto ${
                  resultadoUi.proporciones_responsive.ejecutado
                    ? "impacto-bajo"
                    : "impacto-medio"
                }`}
              >
                {resultadoUi.proporciones_responsive.ejecutado
                  ? `${resultadoUi.proporciones_responsive.viewports.length} viewports`
                  : resultadoUi.proporciones_responsive.disponible
                    ? "No ejecutado"
                    : "No disponible"}
              </span>
            </div>

            {resultadoUi.proporciones_responsive.motivo && (
              <p className="ayuda-campo">{resultadoUi.proporciones_responsive.motivo}</p>
            )}

            {resultadoUi.proporciones_responsive.viewports.length > 0 ? (
              <div className="contenedor-tabla-swarm">
                <table className="tabla-swarm">
                  <thead>
                    <tr>
                      <th>Viewport</th>
                      <th>Desborde horizontal</th>
                      <th>scrollWidth / innerWidth</th>
                      <th>Zonas recortadas</th>
                    </tr>
                  </thead>
                  <tbody>
                    {resultadoUi.proporciones_responsive.viewports.map((vp) => (
                      <tr key={vp.viewport}>
                        <td className="celda-mono">{vp.viewport}</td>
                        <td>
                          {vp.desborde_horizontal ? (
                            <span className="badge-impacto impacto-alto">Sí</span>
                          ) : (
                            <span className="badge-impacto impacto-bajo">No</span>
                          )}
                        </td>
                        <td className="celda-mono">
                          {vp.scroll_width}px / {vp.inner_width}px
                        </td>
                        <td className="celda-mono">{vp.zonas_recortadas}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              !resultadoUi.proporciones_responsive.motivo && (
                <p className="ayuda-campo">
                  Indica una URL local (p. ej. http://127.0.0.1:5173) para auditar proporciones responsive en navegador headless.
                </p>
              )
            )}
          </article>

          {resultadoUi.checks.length > 0 && (
            <div className="lista-checks">
              {resultadoUi.checks.map((check) => (
                <details
                  key={`ui-${check.nombre}`}
                  className={`check-item ${check.ok ? "check-ok" : "check-error"}`}
                >
                  <summary className="check-cabecera">
                    <span className="check-estado-nombre">
                      {check.ok ? (
                        <CheckCircle2 size={16} className="icono-check-ok" />
                      ) : (
                        <XCircle size={16} className="icono-check-error" />
                      )}
                      <span>{check.nombre}</span>
                    </span>
                    <span className="check-duracion">
                      <Clock size={12} />
                      <span>{Math.round(check.duracion_ms)} ms</span>
                    </span>
                  </summary>
                  <div className="check-detalle">
                    <pre className="bloque-codigo bloque-texto">
                      {check.detalle || "Sin detalle adicional."}
                    </pre>
                  </div>
                </details>
              ))}
            </div>
          )}
        </Paso>
      )}
    </div>
  );
}
