import { useEffect, useState, type FormEvent } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Cpu,
  FileCode2,
  Folder,
  FolderGit2,
  FolderTree,
  Layers,
  Network,
  ScanSearch,
  Sparkles,
} from "lucide-react";
import {
  autoAnalizarApp,
  explorarProyectoCodigo,
  generarAppEstructurada,
  leerArchivoProyectoCodigo,
  obtenerArquetiposApp,
} from "../../Base/api";
import { Avanzado, Aviso, Ayuda, Paso } from "../../Base/componentes";
import {
  leerProveedorIA,
  suscribirProveedorIA,
} from "../../Base/preferencias";
import type {
  ArquetipoApp,
  BorradorChat,
  EntradaArbolProyecto,
  ProveedorCodigo,
  RespuestaAutoAnalisis,
  RespuestaGenerarApp,
  RespuestaLeerArchivo,
} from "../../Base/tipos";

type SubPestanaCodigo = "motores" | "automatico" | "explorador";

function claseImpacto(impacto: string): string {
  const normalizado = impacto.trim().toLowerCase();
  if (normalizado.includes("alto") || normalizado.includes("crit")) return "impacto-alto";
  if (normalizado.includes("medi")) return "impacto-medio";
  if (normalizado.includes("baj")) return "impacto-bajo";
  return "";
}

interface PropsCodigo {
  onEnviarAlChat?: (borrador: BorradorChat) => void;
}

export function Codigo({ onEnviarAlChat }: PropsCodigo) {
  const [subPestana, setSubPestana] = useState<SubPestanaCodigo>("motores");

  const [arquetipos, setArquetipos] = useState<ArquetipoApp[]>([]);
  const [proveedorActivo, setProveedorActivo] = useState<ProveedorCodigo>(() =>
    leerProveedorIA()
  );

  // Generador de apps
  const [nombreApp, setNombreApp] = useState("MiApp");
  const [rutaDestino, setRutaDestino] = useState("C:\\Proyectos\\MiApp");
  const [arquetipo, setArquetipo] = useState("fullstack-modular");
  const [descripcionApp, setDescripcionApp] = useState("");
  const [modeloGenerador, setModeloGenerador] = useState("");
  const [generando, setGenerando] = useState(false);
  const [errorGenerador, setErrorGenerador] = useState<string | null>(null);
  const [resultadoGenerador, setResultadoGenerador] = useState<RespuestaGenerarApp | null>(null);

  // Modo Automatico
  const [rutaAuto, setRutaAuto] = useState("");
  const [usarIaAuto, setUsarIaAuto] = useState(false);
  const [analizandoAuto, setAnalizandoAuto] = useState(false);
  const [errorAuto, setErrorAuto] = useState<string | null>(null);
  const [resultadoAuto, setResultadoAuto] = useState<RespuestaAutoAnalisis | null>(null);

  // Explorador de codigo
  const [rutaExplorar, setRutaExplorar] = useState("");
  const [explorando, setExplorando] = useState(false);
  const [errorExplorar, setErrorExplorar] = useState<string | null>(null);
  const [entradasArbol, setEntradasArbol] = useState<EntradaArbolProyecto[]>([]);
  const [archivoAbierto, setArchivoAbierto] = useState<RespuestaLeerArchivo | null>(null);

  async function manejarExplorar() {
    setExplorando(true);
    setErrorExplorar(null);
    const res = await explorarProyectoCodigo(rutaExplorar || undefined, 3);
    setExplorando(false);
    if (!res.ok) {
      setErrorExplorar(res.error);
      return;
    }
    setEntradasArbol(res.datos.entradas);
  }

  async function manejarAbrirArchivo(rel: string) {
    setErrorExplorar(null);
    const res = await leerArchivoProyectoCodigo(rel, rutaExplorar || undefined);
    if (!res.ok) {
      setErrorExplorar(res.error);
      return;
    }
    setArchivoAbierto(res.datos);
  }

  async function cargarDatosCodigo() {
    const resArq = await obtenerArquetiposApp();
    if (resArq.ok) {
      setArquetipos(resArq.datos);
      if (resArq.datos.length > 0 && !resArq.datos.some((a) => a.codigo === arquetipo)) {
        setArquetipo(resArq.datos[0].codigo);
      }
    }
  }

  useEffect(() => {
    void cargarDatosCodigo();
  }, []);

  useEffect(() => {
    return suscribirProveedorIA(setProveedorActivo);
  }, []);

  const arquetipoSeleccionado = arquetipos.find((a) => a.codigo === arquetipo) ?? null;

  async function manejarGenerarApp(evento: FormEvent) {
    evento.preventDefault();
    if (!nombreApp.trim() || !rutaDestino.trim()) {
      setErrorGenerador("Indica el nombre de la aplicación y la ruta de destino.");
      return;
    }
    setGenerando(true);
    setErrorGenerador(null);
    setResultadoGenerador(null);
    try {
      const res = await generarAppEstructurada({
        nombre: nombreApp,
        ruta_destino: rutaDestino,
        arquetipo,
        descripcion: descripcionApp,
        proveedor: proveedorActivo,
        modelo: modeloGenerador || undefined,
      });
      if (!res.ok) {
        setErrorGenerador(res.error);
      } else {
        setResultadoGenerador(res.datos);
      }
    } finally {
      setGenerando(false);
    }
  }

  async function manejarAutoAnalizar(evento: FormEvent) {
    evento.preventDefault();
    setAnalizandoAuto(true);
    setErrorAuto(null);
    setResultadoAuto(null);
    try {
      const res = await autoAnalizarApp({
        ruta_app: rutaAuto || undefined,
        proveedor: proveedorActivo,
        usar_ia: usarIaAuto,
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

  function pasarAlcanceASwarm() {
    if (!resultadoAuto) return;
    const fasesTexto = resultadoAuto.alcance
      .map((fase) => `${fase.fase}: ${fase.objetivo}`)
      .join(" | ");
    const objetivoCompuesto = fasesTexto
      ? `Evolucionar ${resultadoAuto.nombre_app} ejecutando el alcance detectado: ${fasesTexto}`
      : `Mejorar y completar faltantes de ${resultadoAuto.nombre_app}`;

    const rutaDestinoSwarm = resultadoAuto.ruta_app || rutaAuto;
    onEnviarAlChat?.({
      objetivo: `/swarm ${objetivoCompuesto}`,
      ruta_app: rutaDestinoSwarm || undefined,
      modo: "swarm",
    });
  }

  return (
    <div className="modulo-columna">
      <div className="subtabs-codigo" role="tablist" aria-label="Modos de Backend y Código">
        <button
          type="button"
          role="tab"
          aria-selected={subPestana === "motores"}
          className={`subtab-boton ${subPestana === "motores" ? "activo" : ""}`}
          onClick={() => setSubPestana("motores")}
        >
          <Cpu size={18} />
          <span className="subtab-texto">
            <strong>1. Generador de Apps</strong>
            <small>Scaffolds estructurados, motores IA y MCP</small>
          </span>
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={subPestana === "automatico"}
          className={`subtab-boton ${subPestana === "automatico" ? "activo" : ""}`}
          onClick={() => setSubPestana("automatico")}
        >
          <ScanSearch size={18} />
          <span className="subtab-texto">
            <strong>2. Inspector Automático</strong>
            <small>Diagnóstico de app, faltantes, mejoras y alcance</small>
          </span>
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={subPestana === "explorador"}
          className={`subtab-boton ${subPestana === "explorador" ? "activo" : ""}`}
          onClick={() => setSubPestana("explorador")}
        >
          <FolderTree size={18} />
          <span className="subtab-texto">
            <strong>3. Explorador de Código</strong>
            <small>Árbol de archivos y visor seguro en solo lectura</small>
          </span>
        </button>
      </div>

      {subPestana === "motores" && (
        <>
          <Paso
            numero={1}
            titulo="Generador de Apps Estructuradas"
            ayuda="Crea una estructura modular limpia en disco y enriquécela con arquitectura generada por el motor IA seleccionado."
          >
            <form className="formulario-grid" onSubmit={(e) => void manejarGenerarApp(e)}>
              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="gen-nombre">
                  Nombre del proyecto
                </label>
                <input
                  id="gen-nombre"
                  className="campo-entrada"
                  value={nombreApp}
                  onChange={(e) => setNombreApp(e.target.value)}
                  placeholder="Ej. GestorClientes"
                  required
                />
              </div>

              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="gen-ruta">
                  Ruta de destino
                </label>
                <input
                  id="gen-ruta"
                  className="campo-entrada"
                  value={rutaDestino}
                  onChange={(e) => setRutaDestino(e.target.value)}
                  placeholder="C:\Proyectos\MiApp"
                  required
                />
              </div>

              <div className="campo-grupo campo-ancho-completo">
                <label className="campo-etiqueta" htmlFor="gen-arquetipo">
                  Arquetipo de arquitectura
                </label>
                <select
                  id="gen-arquetipo"
                  className="campo-select"
                  value={arquetipo}
                  onChange={(e) => setArquetipo(e.target.value)}
                >
                  {arquetipos.length > 0 ? (
                    arquetipos.map((item) => (
                      <option key={item.codigo} value={item.codigo}>
                        {item.nombre} ({item.codigo})
                      </option>
                    ))
                  ) : (
                    <>
                      <option value="fullstack-modular">Fullstack Modular (fullstack-modular)</option>
                      <option value="api-fastapi-modular">API FastAPI Modular (api-fastapi-modular)</option>
                      <option value="landing-react-ts">Landing React + TS (landing-react-ts)</option>
                    </>
                  )}
                </select>
                {arquetipoSeleccionado && (
                  <>
                    <Ayuda>{arquetipoSeleccionado.descripcion}</Ayuda>
                    {arquetipoSeleccionado.carpetas.length > 0 && (
                      <div className="etiqueta-lista">
                        {arquetipoSeleccionado.carpetas.map((carpeta) => (
                          <span key={carpeta} className="etiqueta-item">
                            {carpeta}
                          </span>
                        ))}
                      </div>
                    )}
                  </>
                )}
              </div>

              <div className="campo-grupo campo-ancho-completo">
                <label className="campo-etiqueta" htmlFor="gen-desc">
                  Descripción de la aplicación
                </label>
                <textarea
                  id="gen-desc"
                  className="campo-area"
                  rows={3}
                  value={descripcionApp}
                  onChange={(e) => setDescripcionApp(e.target.value)}
                  placeholder="Describe el dominio, entidades principales y qué problema resuelve tu app..."
                />
              </div>

              <div className="campo-ancho-completo">
                <Avanzado resumen="Opciones avanzadas del generador">
                  <div className="campo-grupo">
                    <label className="campo-etiqueta" htmlFor="gen-modelo">
                      Modelo específico (opcional)
                    </label>
                    <input
                      id="gen-modelo"
                      className="campo-entrada"
                      value={modeloGenerador}
                      onChange={(e) => setModeloGenerador(e.target.value)}
                      placeholder="Dejar vacío para usar el modelo por defecto del proveedor"
                    />
                  </div>
                </Avanzado>
              </div>

              <div className="campo-ancho-completo barra-acciones-linea">
                <span className="ayuda-campo">
                  Motor activo: <strong>{proveedorActivo}</strong>
                </span>
                <button type="submit" className="boton-primario" disabled={generando}>
                  <FolderGit2 size={15} />
                  <span>{generando ? "Generando estructura..." : "Generar aplicación"}</span>
                </button>
              </div>
            </form>

            {errorGenerador && <Aviso tipo="alerta">{errorGenerador}</Aviso>}

            {resultadoGenerador && (
              <div className="panel-resultado">
                <Aviso tipo="exito">
                  Proyecto creado en <strong>{resultadoGenerador.ruta_proyecto}</strong> usando{" "}
                  <strong>{resultadoGenerador.proveedor_usado}</strong> ({resultadoGenerador.arquetipo}).
                </Aviso>

                {resultadoGenerador.archivos_creados.length > 0 && (
                  <div className="campo-grupo">
                    <span className="campo-etiqueta">
                      <FolderTree size={12} style={{ verticalAlign: "middle", marginRight: 6 }} />
                      Archivos creados ({resultadoGenerador.archivos_creados.length})
                    </span>
                    <ul className="lista-archivos">
                      {resultadoGenerador.archivos_creados.map((archivo) => (
                        <li key={archivo}>{archivo}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {resultadoGenerador.resumen_ia && (
                  <div className="campo-grupo">
                    <span className="campo-etiqueta">Resumen arquitectónico de la IA</span>
                    <pre className="bloque-codigo bloque-texto">{resultadoGenerador.resumen_ia}</pre>
                  </div>
                )}
              </div>
            )}
          </Paso>
        </>
      )}

      {subPestana === "automatico" && (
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
              <label className="opcion-checkbox">
                <input
                  type="checkbox"
                  checked={usarIaAuto}
                  onChange={(e) => setUsarIaAuto(e.target.checked)}
                />
                <span>
                  Enriquecer con IA (motor activo: <strong>{proveedorActivo}</strong>)
                </span>
              </label>

              <button type="submit" className="boton-primario" disabled={analizandoAuto}>
                <Sparkles size={15} />
                <span>
                  {analizandoAuto ? "Analizando aplicación..." : "Analizar App Automáticamente"}
                </span>
              </button>
            </div>
          </form>

          {errorAuto && <Aviso tipo="alerta">{errorAuto}</Aviso>}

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
                  onClick={pasarAlcanceASwarm}
                >
                  <Network size={15} />
                  <span>Pasar alcance al Modo /swarm</span>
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
      )}

      {subPestana === "explorador" && (
        <Paso
          numero={1}
          titulo="Explorador de Proyecto (Solo Lectura)"
          ayuda="Lista archivos de Map_Studio o de cualquier proyecto local y visualiza su código de forma segura."
        >
          <div className="barra-acciones-linea">
            <input
              className="campo-entrada"
              style={{ flex: 1 }}
              value={rutaExplorar}
              onChange={(e) => setRutaExplorar(e.target.value)}
              placeholder="Ruta del proyecto (vacío = Map_Studio)"
            />
            <button
              type="button"
              className="boton-primario"
              disabled={explorando}
              onClick={() => void manejarExplorar()}
            >
              <FolderTree size={14} />
              <span>{explorando ? "Cargando..." : "Cargar árbol"}</span>
            </button>
          </div>

          {errorExplorar && <Aviso tipo="alerta">{errorExplorar}</Aviso>}

          {entradasArbol.length > 0 && (
            <div style={{ display: "grid", gridTemplateColumns: "minmax(240px, 1fr) 2fr", gap: 12 }}>
              <div className="panel-oscuro" style={{ maxHeight: 420, overflowY: "auto", padding: 10 }}>
                {entradasArbol.map((item) => (
                  <div key={item.ruta} style={{ paddingLeft: (item.nivel - 1) * 12, marginBottom: 4 }}>
                    {item.tipo === "dir" ? (
                      <span className="ayuda-campo" style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                        <Folder size={13} /> {item.ruta.split("/").pop()}
                      </span>
                    ) : (
                      <button
                        type="button"
                        className="boton-secundario"
                        style={{ padding: "3px 8px", fontSize: 12, width: "100%", justifyContent: "flex-start" }}
                        onClick={() => void manejarAbrirArchivo(item.ruta)}
                      >
                        <FileCode2 size={12} />
                        <span>{item.ruta.split("/").pop()}</span>
                      </button>
                    )}
                  </div>
                ))}
              </div>

              <div className="panel-oscuro" style={{ maxHeight: 420, overflowY: "auto", padding: 10 }}>
                {archivoAbierto ? (
                  <>
                    <div className="barra-acciones-linea">
                      <code className="celda-mono">{archivoAbierto.ruta}</code>
                      <span className="etiqueta-item">{archivoAbierto.tamano_bytes} bytes</span>
                    </div>
                    <pre className="bloque-codigo">{archivoAbierto.contenido}</pre>
                  </>
                ) : (
                  <Ayuda>Selecciona un archivo del árbol para ver su contenido.</Ayuda>
                )}
              </div>
            </div>
          )}
        </Paso>
      )}
    </div>
  );
}
