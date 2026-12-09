import { useState } from "react";
import {
  CheckCircle2,
  Clock,
  Play,
  ShieldCheck,
  Sparkles,
  XCircle,
} from "lucide-react";
import { ejecutarAutoAuditoria } from "../../Base/api";
import { Aviso, Paso } from "../../Base/componentes";
import type { ProveedorCodigo, RespuestaAuditoria } from "../../Base/tipos";

function clasePuntaje(puntaje: number): string {
  if (puntaje >= 80) return "puntaje-alto";
  if (puntaje >= 50) return "puntaje-medio";
  return "puntaje-bajo";
}

export function Auditoria() {
  const [rutaApp, setRutaApp] = useState("");
  const [incluirUi, setIncluirUi] = useState(true);
  const [analizarConIa, setAnalizarConIa] = useState(false);
  const [proveedor, setProveedor] = useState<ProveedorCodigo>("ollama");
  const [ejecutando, setEjecutando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [resultado, setResultado] = useState<RespuestaAuditoria | null>(null);

  async function manejarEjecutar() {
    setEjecutando(true);
    setError(null);
    try {
      const res = await ejecutarAutoAuditoria({
        incluir_ui: incluirUi,
        analizar_con_ia: analizarConIa,
        proveedor: analizarConIa ? proveedor : undefined,
        ruta_app: rutaApp.trim() || undefined,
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

  const totalChecks = resultado?.checks.length ?? 0;
  const checksOk = resultado?.checks.filter((c) => c.ok).length ?? 0;

  return (
    <div className="modulo-columna">
      <Paso
        numero={1}
        titulo="Auto-Auditoría del Estudio"
        ayuda="Verifica tests backend, fronteras de arquitectura, salud de SQLite y compilación de la interfaz en un solo clic."
      >
        <div className="auditoria-opciones">
          <div className="campo-grupo" style={{ maxWidth: 420, marginBottom: 8 }}>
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
            La auditoría puede tardar entre unos segundos y un minuto si incluye build UI.
          </span>
          <button
            type="button"
            className="boton-primario"
            disabled={ejecutando}
            onClick={() => void manejarEjecutar()}
          >
            <Play size={14} />
            <span>{ejecutando ? "Ejecutando auditoría..." : "Ejecutar Auto-Auditoría"}</span>
          </button>
        </div>

        {error && <Aviso tipo="alerta">{error}</Aviso>}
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
    </div>
  );
}
