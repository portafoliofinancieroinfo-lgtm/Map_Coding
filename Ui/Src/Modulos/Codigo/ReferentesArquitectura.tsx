import { useEffect, useState, type FormEvent } from "react";
import { Award, FolderTree, Layers, Loader2, Plus, Stethoscope, Trash2 } from "lucide-react";
import {
  compararArquitecturasCodigo,
  crearReferenteArquitectura,
  diagnosticarEstructuraProyecto,
  eliminarReferenteArquitectura,
  listarReferentesArquitectura,
} from "../../Base/api";
import { Aviso, Paso } from "../../Base/componentes";
import type {
  EscenarioArquitectura,
  ReferenteArquitectura,
  RespuestaCompararArquitecturas,
  RespuestaDiagnosticoEstructura,
  TipoProyectoArquitectura,
} from "../../Base/tipos";

const TIPOS_PROYECTO: Array<{ id: TipoProyectoArquitectura; etiqueta: string }> = [
  { id: "api_backend", etiqueta: "API / Backend" },
  { id: "frontend_spa", etiqueta: "Frontend SPA" },
  { id: "fullstack_local", etiqueta: "Fullstack Local" },
  { id: "automatizacion_cli", etiqueta: "Automatización / CLI" },
];

type FiltroTipoProyecto = TipoProyectoArquitectura | "todas";

const ESCENARIOS: Array<{ id: EscenarioArquitectura; etiqueta: string }> = [
  { id: "equilibrado", etiqueta: "Equilibrado (recomendado)" },
  { id: "mvp_rapido", etiqueta: "MVP rápido" },
  { id: "alta_complejidad", etiqueta: "Alta complejidad / dominio" },
  { id: "equipo_grande", etiqueta: "Equipo grande / escala" },
];

function etiquetaTipo(tipo: string): string {
  return TIPOS_PROYECTO.find((t) => t.id === tipo)?.etiqueta ?? tipo;
}

export function ReferentesArquitectura() {
  const [referentes, setReferentes] = useState<ReferenteArquitectura[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [tipoActivo, setTipoActivo] = useState<FiltroTipoProyecto>("todas");
  const [escenario, setEscenario] = useState<EscenarioArquitectura>("equilibrado");
  const [comparacion, setComparacion] = useState<RespuestaCompararArquitecturas | null>(null);
  const [comparando, setComparando] = useState(false);

  const [rutaAppDiag, setRutaAppDiag] = useState("");
  const [diagnosticando, setDiagnosticando] = useState(false);
  const [errorDiagnostico, setErrorDiagnostico] = useState<string | null>(null);
  const [diagnostico, setDiagnostico] = useState<RespuestaDiagnosticoEstructura | null>(null);

  // Formulario nuevo referente (solo estructura y criterios)
  const [nombre, setNombre] = useState("");
  const [tipoNuevo, setTipoNuevo] = useState<TipoProyectoArquitectura>("api_backend");
  const [patron, setPatron] = useState("");
  const [estructuraTexto, setEstructuraTexto] = useState("");
  const [capasTexto, setCapasTexto] = useState("");
  const [patronesTexto, setPatronesTexto] = useState("");
  const [ventajasTexto, setVentajasTexto] = useState("");
  const [desventajasTexto, setDesventajasTexto] = useState("");
  const [cuandoUsar, setCuandoUsar] = useState("");
  const [guardando, setGuardando] = useState(false);

  async function cargarTodo(tipo: FiltroTipoProyecto, esc: EscenarioArquitectura) {
    setCargando(true);
    setComparando(true);
    setError(null);
    const tipoComparar: TipoProyectoArquitectura = tipo === "todas" ? "api_backend" : tipo;
    try {
      const [resLista, resComp] = await Promise.all([
        listarReferentesArquitectura(),
        compararArquitecturasCodigo(tipoComparar, esc),
      ]);
      if (resLista.ok) setReferentes(resLista.datos);
      else setError(resLista.error);

      if (resComp.ok) setComparacion(resComp.datos);
      else setError(resComp.error);
    } finally {
      setCargando(false);
      setComparando(false);
    }
  }

  useEffect(() => {
    void cargarTodo(tipoActivo, escenario);
  }, [tipoActivo, escenario]);

  async function manejarCrear(e: FormEvent) {
    e.preventDefault();
    if (!nombre.trim() || !patron.trim() || guardando) return;
    setGuardando(true);
    setError(null);
    const partir = (txt: string) =>
      txt
        .split(/[\n,]+/)
        .map((s) => s.trim())
        .filter(Boolean);
    try {
      const res = await crearReferenteArquitectura({
        nombre: nombre.trim(),
        tipo_proyecto: tipoNuevo,
        patron: patron.trim(),
        estructura: estructuraTexto
          .split("\n")
          .map((s) => s.trim())
          .filter(Boolean),
        capas: partir(capasTexto),
        patrones: partir(patronesTexto),
        ventajas: partir(ventajasTexto),
        desventajas: partir(desventajasTexto),
        cuando_usar: cuandoUsar.trim(),
      });
      if (!res.ok) {
        setError(res.error);
        return;
      }
      setNombre("");
      setPatron("");
      setEstructuraTexto("");
      setCapasTexto("");
      setPatronesTexto("");
      setVentajasTexto("");
      setDesventajasTexto("");
      setCuandoUsar("");
      await cargarTodo(tipoActivo, escenario);
    } finally {
      setGuardando(false);
    }
  }

  async function manejarEliminar(id: number) {
    const res = await eliminarReferenteArquitectura(id);
    if (!res.ok) {
      setError(res.error);
      return;
    }
    await cargarTodo(tipoActivo, escenario);
  }

  const tarjetasVisibles =
    tipoActivo === "todas"
      ? referentes
      : referentes.filter((r) => r.tipo_proyecto === tipoActivo);

  async function manejarDiagnosticarEstructura() {
    const patronObjetivo =
      comparacion?.recomendada?.patron ?? tarjetasVisibles[0]?.patron ?? "monolito_modular";
    setDiagnosticando(true);
    setErrorDiagnostico(null);
    try {
      const res = await diagnosticarEstructuraProyecto({
        ruta_app: rutaAppDiag.trim() || undefined,
        patron_objetivo: patronObjetivo,
      });
      if (!res.ok) {
        setErrorDiagnostico(res.error);
        return;
      }
      setDiagnostico(res.datos);
    } finally {
      setDiagnosticando(false);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <Paso
        numero={1}
        titulo="Elige y compara la arquitectura ideal para tu proyecto"
        ayuda="Selecciona el tipo de aplicación y cómo va a crecer para recibir una recomendación clara y revisar si tus carpetas cumplen el estándar."
      >
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <div className="grupo-chips">
            <button
              type="button"
              className={`chip-formato ${tipoActivo === "todas" ? "activo" : ""}`}
              onClick={() => setTipoActivo("todas")}
            >
              <Layers size={13} />
              <span>Todas ({referentes.length})</span>
            </button>
            {TIPOS_PROYECTO.map((t) => (
              <button
                key={t.id}
                type="button"
                className={`chip-formato ${tipoActivo === t.id ? "activo" : ""}`}
                onClick={() => setTipoActivo(t.id)}
              >
                <Layers size={13} />
                <span>{t.etiqueta}</span>
              </button>
            ))}
          </div>

          <div className="campo-grupo" style={{ maxWidth: 320 }}>
            <label className="campo-etiqueta" htmlFor="arq-escenario">
              Escenario del proyecto
            </label>
            <select
              id="arq-escenario"
              className="campo-select"
              value={escenario}
              onChange={(e) => setEscenario(e.target.value as EscenarioArquitectura)}
            >
              {ESCENARIOS.map((esc) => (
                <option key={esc.id} value={esc.id}>
                  {esc.etiqueta}
                </option>
              ))}
            </select>
          </div>
        </div>

        {comparando && (
          <Aviso tipo="info">
            <Loader2 size={14} className="icono-girando" /> Comparando arquitecturas…
          </Aviso>
        )}

        {comparacion?.recomendada && (
          <div
            className="ref-tarjeta"
            style={{ borderColor: "var(--acento, var(--color-azul-vivo))", marginTop: 8 }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
              <Award size={16} color="var(--color-rosa)" />
              <strong>Recomendada para {etiquetaTipo(comparacion.tipo_proyecto)}:</strong>
              <span className="etiqueta-item">{comparacion.recomendada.nombre}</span>
            </div>
            <p style={{ margin: 0 }}>{comparacion.motivo_recomendacion}</p>
          </div>
        )}

        <div className="barra-acciones-linea" style={{ marginTop: 10, flexWrap: "wrap", alignItems: "flex-end" }}>
          <div className="campo-grupo" style={{ minWidth: 240, flex: 1 }}>
            <label className="campo-etiqueta" htmlFor="arq-ruta-diag">
              Ruta del proyecto a diagnosticar (opcional)
            </label>
            <input
              id="arq-ruta-diag"
              className="campo-entrada"
              placeholder="Vacío = Map_Coding"
              value={rutaAppDiag}
              onChange={(e) => setRutaAppDiag(e.target.value)}
            />
          </div>
          <button
            type="button"
            className="boton-secundario"
            disabled={diagnosticando}
            onClick={() => void manejarDiagnosticarEstructura()}
          >
            {diagnosticando ? <Loader2 size={14} className="icono-girando" /> : <Stethoscope size={14} />}
            <span>{diagnosticando ? "Diagnosticando…" : "Diagnosticar estructura de proyecto"}</span>
          </button>
        </div>

        {errorDiagnostico && <Aviso tipo="alerta">{errorDiagnostico}</Aviso>}

        {diagnostico && (
          <div className="panel-oscuro" style={{ padding: 12, marginTop: 8, display: "flex", flexDirection: "column", gap: 8 }}>
            <div className="etiqueta-lista">
              <span className="etiqueta-item">Patrón: {diagnostico.patron_objetivo}</span>
              <span className="etiqueta-item">
                Puntaje estructura + docs: {diagnostico.puntaje_documentacion_y_estructura}/100
              </span>
            </div>
            <div>
              <strong style={{ fontSize: 13 }}>
                Carpetas faltantes ({diagnostico.carpetas_faltantes.length})
              </strong>
              {diagnostico.carpetas_faltantes.length === 0 ? (
                <p className="ayuda-campo">Todas las carpetas esperadas están presentes.</p>
              ) : (
                <div className="etiqueta-lista" style={{ marginTop: 4 }}>
                  {diagnostico.carpetas_faltantes.map((c) => (
                    <span key={c} className="etiqueta-item">
                      {c}
                    </span>
                  ))}
                </div>
              )}
            </div>
            <div>
              <strong style={{ fontSize: 13 }}>
                Medición de carpetas ({diagnostico.medicion.archivos_total} archivos)
              </strong>
              <div style={{ overflowX: "auto", marginTop: 4 }}>
                <table className="tabla-swarm">
                  <thead>
                    <tr>
                      <th>Carpeta</th>
                      <th>Archivos</th>
                      <th>Peso</th>
                      <th>Profundidad</th>
                      <th>Estado</th>
                    </tr>
                  </thead>
                  <tbody>
                    {diagnostico.carpetas_medidas.map((c) => (
                      <tr key={c.carpeta}>
                        <td>{c.carpeta}</td>
                        <td>{c.archivos}</td>
                        <td>{c.peso}</td>
                        <td>{c.profundidad}</td>
                        <td>{c.estado}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="ayuda-campo">
                Raíz: {diagnostico.raiz.sueltos.length} archivos sueltos (máx. {diagnostico.raiz.umbral_sueltos}),{" "}
                {diagnostico.carpetas_duplicadas.length} familias de carpetas duplicadas,{" "}
                {diagnostico.carpetas_huerfanas.length} carpetas sin referencias,{" "}
                {diagnostico.carpetas_vacias.length} vacías. Penalización por medición:{" "}
                {diagnostico.penalizacion_medicion} puntos.
                {diagnostico.medicion.truncado ? " La medición se cortó por tamaño del proyecto." : ""}
              </p>
            </div>
            <div>
              <strong style={{ fontSize: 13 }}>
                Movimientos sugeridos ({diagnostico.movimientos_sugeridos.length})
              </strong>
              {diagnostico.movimientos_sugeridos.length === 0 ? (
                <p className="ayuda-campo">No se sugieren movimientos estructurales.</p>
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
      </Paso>

      <Paso
        numero={2}
        titulo={`Arquitecturas de referencia (${tarjetasVisibles.length})`}
        ayuda="Cada tarjeta muestra cómo organizar las carpetas, su Scorecard de calidad, reglas de seguridad e interconexión entre Front, Back y Documentación."
      >
        {error && <Aviso tipo="alerta">{error}</Aviso>}
        {cargando ? (
          <Aviso tipo="info">Cargando referentes de arquitectura…</Aviso>
        ) : tarjetasVisibles.length === 0 ? (
          <Aviso tipo="info">No hay referentes registrados para este tipo de proyecto.</Aviso>
        ) : (
          <div className="ref-grid">
            {tarjetasVisibles.map((ref) => {
              const esRecomendada = comparacion?.recomendada?.id === ref.id;
              return (
                <article
                  key={ref.id}
                  className="ref-tarjeta"
                  style={{ borderColor: esRecomendada ? "var(--color-rosa)" : undefined }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                    <span className="etiqueta-item">{etiquetaTipo(ref.tipo_proyecto)}</span>
                    <div style={{ display: "flex", gap: 6, alignItems: "center", flexWrap: "wrap" }}>
                      {ref.scorecard && (
                        <span className="etiqueta-item">
                          Scorecard: {ref.scorecard.puntaje_base}/100
                        </span>
                      )}
                      {esRecomendada && <span className="etiqueta-item">Recomendada</span>}
                      {!ref.es_base && (
                        <button
                          type="button"
                          className="boton-secundario"
                          style={{ padding: "4px 8px" }}
                          aria-label={`Eliminar ${ref.nombre}`}
                          onClick={() => void manejarEliminar(ref.id)}
                        >
                          <Trash2 size={13} />
                        </button>
                      )}
                    </div>
                  </div>

                  <div>
                    <h3 style={{ margin: 0, fontSize: 16 }}>{ref.nombre}</h3>
                    <span className="celda-mono" style={{ fontSize: 12 }}>
                      Patrón: {ref.patron}
                    </span>
                  </div>

                  {ref.estructura.length > 0 && (
                    <div>
                      <span className="campo-etiqueta">
                        <FolderTree size={12} /> Estructura de carpetas
                      </span>
                      <pre className="bloque-codigo" style={{ marginTop: 6, fontSize: 12 }}>
                        <code>{ref.estructura.join("\n")}</code>
                      </pre>
                    </div>
                  )}

                  {ref.capas.length > 0 && (
                    <div>
                      <span className="campo-etiqueta">Capas</span>
                      <div className="etiqueta-lista" style={{ marginTop: 4 }}>
                        {ref.capas.map((c) => (
                          <span key={c} className="etiqueta-item">
                            {c}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {ref.patrones.length > 0 && (
                    <div>
                      <span className="campo-etiqueta">Patrones</span>
                      <div className="etiqueta-lista" style={{ marginTop: 4 }}>
                        {ref.patrones.map((p) => (
                          <span key={p} className="etiqueta-item">
                            {p}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {ref.ventajas.length > 0 && (
                    <div>
                      <span className="campo-etiqueta">Ventajas</span>
                      <ul style={{ margin: "4px 0 0 18px", padding: 0, fontSize: 13 }}>
                        {ref.ventajas.map((v, i) => (
                          <li key={i}>{v}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {ref.desventajas.length > 0 && (
                    <div>
                      <span className="campo-etiqueta">Contras</span>
                      <ul style={{ margin: "4px 0 0 18px", padding: 0, fontSize: 13 }}>
                        {ref.desventajas.map((d, i) => (
                          <li key={i}>{d}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {ref.scorecard && ref.scorecard.criterios.length > 0 && (
                    <div>
                      <span className="campo-etiqueta">Scorecard ({ref.scorecard.puntaje_base}/100)</span>
                      <ul style={{ margin: "4px 0 0 18px", padding: 0, fontSize: 12 }}>
                        {ref.scorecard.criterios.map((c, i) => (
                          <li key={i}>{c}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {ref.seguridad && ref.seguridad.length > 0 && (
                    <div>
                      <span className="campo-etiqueta">Seguridad</span>
                      <ul style={{ margin: "4px 0 0 18px", padding: 0, fontSize: 12 }}>
                        {ref.seguridad.map((regla, i) => (
                          <li key={i}>{regla}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {ref.interconexiones && (
                    <div>
                      <span className="campo-etiqueta">Interconexiones Front / Back / Docs</span>
                      <div style={{ display: "flex", flexDirection: "column", gap: 3, marginTop: 4, fontSize: 12 }}>
                        {ref.interconexiones.front && (
                          <span className="ayuda-campo" style={{ margin: 0 }}>
                            <strong>Front:</strong> {ref.interconexiones.front}
                          </span>
                        )}
                        {ref.interconexiones.back && (
                          <span className="ayuda-campo" style={{ margin: 0 }}>
                            <strong>Back:</strong> {ref.interconexiones.back}
                          </span>
                        )}
                        {ref.interconexiones.documentacion && (
                          <span className="ayuda-campo" style={{ margin: 0 }}>
                            <strong>Documentación:</strong> {ref.interconexiones.documentacion}
                          </span>
                        )}
                      </div>
                    </div>
                  )}

                  {ref.cuando_usar && (
                    <p className="ayuda-campo" style={{ marginTop: "auto" }}>
                      <strong>Cuándo usar:</strong> {ref.cuando_usar}
                    </p>
                  )}
                </article>
              );
            })}
          </div>
        )}
      </Paso>

      <Paso
        numero={3}
        titulo="Registrar nueva arquitectura de referencia"
        ayuda="Guarda solo estructura de carpetas, capas, patrones y criterios (no pegues código fuente completo)."
      >
        <form onSubmit={(e) => void manejarCrear(e)} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 10 }}>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="arq-nombre">
                Nombre
              </label>
              <input
                id="arq-nombre"
                className="campo-entrada"
                placeholder="Clean Architecture Ligera"
                value={nombre}
                onChange={(e) => setNombre(e.target.value)}
              />
            </div>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="arq-tipo">
                Tipo de proyecto
              </label>
              <select
                id="arq-tipo"
                className="campo-select"
                value={tipoNuevo}
                onChange={(e) => setTipoNuevo(e.target.value as TipoProyectoArquitectura)}
              >
                {TIPOS_PROYECTO.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.etiqueta}
                  </option>
                ))}
              </select>
            </div>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="arq-patron">
                Identificador de patrón
              </label>
              <input
                id="arq-patron"
                className="campo-entrada"
                placeholder="clean_ligera"
                value={patron}
                onChange={(e) => setPatron(e.target.value)}
              />
            </div>
          </div>

          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="arq-estructura">
              Estructura de carpetas (una por línea)
            </label>
            <textarea
              id="arq-estructura"
              className="campo-area"
              rows={3}
              placeholder={"domain/\napplication/\nadapters/\ntests/"}
              value={estructuraTexto}
              onChange={(e) => setEstructuraTexto(e.target.value)}
            />
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 10 }}>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="arq-capas">
                Capas (separadas por coma)
              </label>
              <input
                id="arq-capas"
                className="campo-entrada"
                placeholder="Dominio, Aplicacion, Infraestructura"
                value={capasTexto}
                onChange={(e) => setCapasTexto(e.target.value)}
              />
            </div>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="arq-patrones">
                Patrones (separados por coma)
              </label>
              <input
                id="arq-patrones"
                className="campo-entrada"
                placeholder="Repository, UseCase"
                value={patronesTexto}
                onChange={(e) => setPatronesTexto(e.target.value)}
              />
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 10 }}>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="arq-ventajas">
                Ventajas (separadas por coma)
              </label>
              <input
                id="arq-ventajas"
                className="campo-entrada"
                value={ventajasTexto}
                onChange={(e) => setVentajasTexto(e.target.value)}
              />
            </div>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="arq-desventajas">
                Contras (separadas por coma)
              </label>
              <input
                id="arq-desventajas"
                className="campo-entrada"
                value={desventajasTexto}
                onChange={(e) => setDesventajasTexto(e.target.value)}
              />
            </div>
          </div>

          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="arq-cuando">
              Cuándo usar esta arquitectura
            </label>
            <input
              id="arq-cuando"
              className="campo-entrada"
              placeholder="Criterio concreto para elegirla frente a otras opciones"
              value={cuandoUsar}
              onChange={(e) => setCuandoUsar(e.target.value)}
            />
          </div>

          <div>
            <button
              type="submit"
              className="boton-primario"
              disabled={guardando || !nombre.trim() || !patron.trim()}
            >
              <Plus size={15} />
              <span>{guardando ? "Guardando…" : "Guardar referente de arquitectura"}</span>
            </button>
          </div>
        </form>
      </Paso>
    </div>
  );
}
