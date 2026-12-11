import { useState, type FormEvent } from "react";
import { AlertTriangle, ArrowRight, Layers, Network, Sparkles } from "lucide-react";
import { autoAnalizarApp } from "../../Base/api";
import { Avanzado, Aviso, Ayuda, Paso } from "../../Base/componentes";
import type { RespuestaAutoAnalisis } from "../../Base/tipos";

function claseImpacto(impacto: string): string {
  const normalizado = impacto.trim().toLowerCase();
  if (normalizado.includes("alto") || normalizado.includes("crit")) return "impacto-alto";
  if (normalizado.includes("medi")) return "impacto-medio";
  if (normalizado.includes("baj")) return "impacto-bajo";
  return "";
}

export function AutoAnalisisPanel() {
  const [rutaAuto, setRutaAuto] = useState("");
  const [analizandoAuto, setAnalizandoAuto] = useState(false);
  const [errorAuto, setErrorAuto] = useState<string | null>(null);
  const [resultadoAuto, setResultadoAuto] = useState<RespuestaAutoAnalisis | null>(null);
  const [avisoCopiado, setAvisoCopiado] = useState<string | null>(null);

  async function manejarAutoAnalizar(evento: FormEvent) {
    evento.preventDefault();
    setAnalizandoAuto(true);
    setErrorAuto(null);
    setResultadoAuto(null);
    setAvisoCopiado(null);
    try {
      const res = await autoAnalizarApp({
        ruta_app: rutaAuto || undefined,
      });
      if (!res.ok) {
        setErrorAuto(res.error);
      } else {
        setResultadoAuto(res.datos);
      }
    } finally {
      setAnalizandoAuto(false);
    }
  }

  async function pasarAlcanceASwarm() {
    if (!resultadoAuto) return;
    const fasesTexto = resultadoAuto.alcance
      .map((fase) => `${fase.fase}: ${fase.objetivo}`)
      .join(" | ");
    const objetivoCompuesto = fasesTexto
      ? `Evolucionar ${resultadoAuto.nombre_app} ejecutando el alcance detectado: ${fasesTexto}`
      : `Mejorar y completar faltantes de ${resultadoAuto.nombre_app}`;

    const rutaDestinoSwarm = resultadoAuto.ruta_app || rutaAuto;
    const texto = rutaDestinoSwarm
      ? `/swarm ${objetivoCompuesto}\nProyecto: ${rutaDestinoSwarm}`
      : `/swarm ${objetivoCompuesto}`;
    try {
      await navigator.clipboard.writeText(texto);
      setAvisoCopiado("Copiado para Antigravity / Claude");
    } catch {
      setAvisoCopiado("No se pudo acceder al portapapeles del navegador.");
    }
  }

  return (
    <Paso
      numero={1}
      titulo="Modo Automático: Diagnóstico y Alcance de Aplicación"
      ayuda="Inspecciona este Map_Studio o cualquier repositorio local para detectar su stack, qué piezas faltan, posibles mejoras y un alcance por fases listo para /swarm."
    >
      <form className="paso-cuerpo" onSubmit={(e) => void manejarAutoAnalizar(e)}>
        <div className="campo-grupo">
          <label className="campo-etiqueta" htmlFor="auto-ruta">
            Ruta del proyecto (vacío = analiza este Map_Studio)
          </label>
          <input
            id="auto-ruta"
            className="campo-entrada"
            value={rutaAuto}
            onChange={(e) => setRutaAuto(e.target.value)}
            placeholder="Ej. C:\Proyectos\MiApp (dejar vacío para Map_Studio)"
          />
        </div>

        <div className="barra-acciones-linea">
          <button type="submit" className="boton-primario" disabled={analizandoAuto}>
            <Sparkles size={15} />
            <span>
              {analizandoAuto ? "Analizando aplicación..." : "Analizar App Automáticamente"}
            </span>
          </button>
        </div>
      </form>

      {errorAuto && <Aviso tipo="alerta">{errorAuto}</Aviso>}
      {avisoCopiado && <Aviso tipo="exito">{avisoCopiado}</Aviso>}

      {resultadoAuto && (
        <div className="panel-resultado">
          <div className="cta-swarm-banner">
            <div className="campo-grupo">
              <strong>
                {resultadoAuto.nombre_app} ({resultadoAuto.ruta_app})
              </strong>
              <span className="ayuda-campo">
                {resultadoAuto.stack.length} tecnologías · {resultadoAuto.faltantes.length}{" "}
                faltantes · {resultadoAuto.mejoras.length} mejoras ·{" "}
                {resultadoAuto.alcance.length} fases de alcance
              </span>
            </div>
            <button
              type="button"
              className="boton-primario"
              onClick={() => void pasarAlcanceASwarm()}
            >
              <Network size={15} />
              <span>Copiar alcance /swarm para IA</span>
              <ArrowRight size={15} />
            </button>
          </div>

          <div className="auto-resumen-grid">
            <div className="tarjeta-diagnostico">
              <span className="campo-etiqueta">Stack detectado</span>
              {resultadoAuto.stack.length > 0 ? (
                <div className="etiqueta-lista">
                  {resultadoAuto.stack.map((tech) => (
                    <span key={tech} className="etiqueta-item">
                      {tech}
                    </span>
                  ))}
                </div>
              ) : (
                <Ayuda>No se detectó stack explícito en el directorio.</Ayuda>
              )}

              {resultadoAuto.archivos_clave.length > 0 && (
                <Avanzado resumen={`Archivos clave (${resultadoAuto.archivos_clave.length})`}>
                  <ul className="lista-archivos">
                    {resultadoAuto.archivos_clave.map((archivo) => (
                      <li key={archivo}>{archivo}</li>
                    ))}
                  </ul>
                </Avanzado>
              )}
            </div>

            <div className="tarjeta-diagnostico">
              <span className="campo-etiqueta">
                Lo que falta ({resultadoAuto.faltantes.length})
              </span>
              {resultadoAuto.faltantes.length > 0 ? (
                <div className="lista-faltantes">
                  {resultadoAuto.faltantes.map((faltante) => (
                    <div key={faltante} className="badge-faltante">
                      <AlertTriangle size={15} />
                      <span>{faltante}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <Aviso tipo="exito">
                  No se detectaron faltantes críticos en la estructura base.
                </Aviso>
              )}
            </div>
          </div>

          <div className="campo-grupo">
            <span className="campo-etiqueta">
              Posibles mejoras ({resultadoAuto.mejoras.length})
            </span>
            {resultadoAuto.mejoras.length > 0 ? (
              <div className="grid-mejoras">
                {resultadoAuto.mejoras.map((mejora, idx) => (
                  <article key={`${mejora.titulo}-${idx}`} className="tarjeta-mejora">
                    <div className="tarjeta-mejora-cabecera">
                      <strong>{mejora.titulo}</strong>
                      <span className={`badge-impacto ${claseImpacto(mejora.impacto)}`}>
                        {mejora.impacto}
                      </span>
                    </div>
                    <p className="ayuda-campo">{mejora.detalle}</p>
                  </article>
                ))}
              </div>
            ) : (
              <Ayuda>Sin mejoras adicionales sugeridas por el escáner.</Ayuda>
            )}
          </div>

          <div className="campo-grupo">
            <span className="campo-etiqueta">
              <Layers size={12} style={{ verticalAlign: "middle", marginRight: 6 }} />
              Alcance estructurado por fases ({resultadoAuto.alcance.length})
            </span>
            {resultadoAuto.alcance.length > 0 ? (
              <div className="lista-fases">
                {resultadoAuto.alcance.map((fase, idx) => (
                  <article key={`${fase.fase}-${idx}`} className="tarjeta-fase">
                    <div className="tarjeta-fase-cabecera">
                      <strong>{fase.fase}</strong>
                      <span className="etiqueta-item">Rol sugerido: {fase.rol_sugerido}</span>
                    </div>
                    <p className="ayuda-campo">{fase.objetivo}</p>
                    {fase.entregables.length > 0 && (
                      <div className="etiqueta-lista">
                        {fase.entregables.map((entregable) => (
                          <span key={entregable} className="etiqueta-item">
                            {entregable}
                          </span>
                        ))}
                      </div>
                    )}
                  </article>
                ))}
              </div>
            ) : (
              <Ayuda>No se generaron fases de alcance.</Ayuda>
            )}
          </div>

          {resultadoAuto.resumen_ia && (
            <div className="campo-grupo">
              <span className="campo-etiqueta">Resumen enriquecido por IA</span>
              <pre className="bloque-codigo bloque-texto">{resultadoAuto.resumen_ia}</pre>
            </div>
          )}
        </div>
      )}
    </Paso>
  );
}
