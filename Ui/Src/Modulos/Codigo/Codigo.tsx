import { useEffect, useState, type FormEvent } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  Check,
  Code2,
  Copy,
  Cpu,
  FolderGit2,
  FolderTree,
  Layers,
  Network,
  RefreshCw,
  ScanSearch,
  Sparkles,
  Terminal,
} from "lucide-react";
import {
  autoAnalizarApp,
  generarAppEstructurada,
  obtenerArquetiposApp,
  obtenerProveedoresCodigo,
} from "../../Base/api";
import { Avanzado, Aviso, Ayuda, Paso } from "../../Base/componentes";
import {
  guardarProveedorIA,
  leerProveedorIA,
  suscribirProveedorIA,
} from "../../Base/preferencias";
import type {
  ArquetipoApp,
  BorradorChat,
  ProveedorCodigo,
  RespuestaAutoAnalisis,
  RespuestaGenerarApp,
  RespuestaProveedoresCodigo,
} from "../../Base/tipos";

const PROVEEDORES_META: Array<{
  id: ProveedorCodigo;
  nombre: string;
  subtitulo: string;
}> = [
  { id: "ollama", nombre: "Ollama Local", subtitulo: "Modelo local sin coste en tu equipo" },
  { id: "gemini", nombre: "Gemini", subtitulo: "Google Gemini CLI o API REST" },
  { id: "claude", nombre: "Claude", subtitulo: "Anthropic Claude CLI o API REST" },
];

type ClienteMcp = "gemini_cli" | "claude_desktop";
type SubPestanaCodigo = "motores" | "automatico";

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

  const [infoProveedores, setInfoProveedores] = useState<RespuestaProveedoresCodigo | null>(null);
  const [arquetipos, setArquetipos] = useState<ArquetipoApp[]>([]);
  const [cargandoEstado, setCargandoEstado] = useState(true);
  const [errorEstado, setErrorEstado] = useState<string | null>(null);

  const [proveedorActivo, setProveedorActivo] = useState<ProveedorCodigo>(() =>
    leerProveedorIA()
  );
  const [clienteMcp, setClienteMcp] = useState<ClienteMcp>("gemini_cli");

  function cambiarProveedorActivo(nuevo: ProveedorCodigo) {
    setProveedorActivo(nuevo);
    guardarProveedorIA(nuevo);
  }
  const [copiadoMcp, setCopiadoMcp] = useState(false);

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

  async function cargarDatosCodigo() {
    setCargandoEstado(true);
    setErrorEstado(null);
    try {
      const [resProv, resArq] = await Promise.all([
        obtenerProveedoresCodigo(),
        obtenerArquetiposApp(),
      ]);
      if (resProv.ok) {
        setInfoProveedores(resProv.datos);
      } else {
        setErrorEstado(resProv.error);
      }
      if (resArq.ok) {
        setArquetipos(resArq.datos);
        if (resArq.datos.length > 0 && !resArq.datos.some((a) => a.codigo === arquetipo)) {
          setArquetipo(resArq.datos[0].codigo);
        }
      } else if (!resProv.ok) {
        setErrorEstado(resProv.error);
      }
    } finally {
      setCargandoEstado(false);
    }
  }

  useEffect(() => {
    void cargarDatosCodigo();
  }, []);

  useEffect(() => {
    return suscribirProveedorIA(setProveedorActivo);
  }, []);

  const arquetipoSeleccionado = arquetipos.find((a) => a.codigo === arquetipo) ?? null;

  const jsonMcpActual = infoProveedores
    ? JSON.stringify(infoProveedores.snippets_mcp[clienteMcp] ?? {}, null, 2)
    : "";

  async function copiarTexto(texto: string, onMarcado: (v: boolean) => void) {
    try {
      await navigator.clipboard.writeText(texto);
      onMarcado(true);
      window.setTimeout(() => onMarcado(false), 2000);
    } catch {
      // Sin acceso al portapapeles en contextos restringidos
    }
  }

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
      </div>

      {subPestana === "motores" && (
        <>
          <Paso
            numero={1}
            titulo="Motores IA y Conexión MCP"
            ayuda="Selecciona el motor activo para generar proyectos y consultar código. También puedes copiar la configuración MCP para Gemini CLI o Claude Desktop."
          >
            <div className="barra-acciones-linea">
              <div className="grupo-chips" role="group" aria-label="Proveedor IA activo">
                {PROVEEDORES_META.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className={`chip-formato ${proveedorActivo === item.id ? "activo" : ""}`}
                    onClick={() => cambiarProveedorActivo(item.id)}
                  >
                    <Cpu size={14} />
                    <span>{item.nombre}</span>
                  </button>
                ))}
              </div>

              <button
                type="button"
                className="boton-secundario"
                disabled={cargandoEstado}
                onClick={() => void cargarDatosCodigo()}
              >
                <RefreshCw size={14} />
                <span>{cargandoEstado ? "Comprobando..." : "Comprobar motores"}</span>
              </button>
            </div>

            {errorEstado && <Aviso tipo="alerta">{errorEstado}</Aviso>}

            <div className="grid-proveedores">
              {PROVEEDORES_META.map((meta) => {
                const estado = infoProveedores?.proveedores[meta.id];
                const activo = proveedorActivo === meta.id;
                return (
                  <button
                    key={meta.id}
                    type="button"
                    className={`tarjeta-proveedor ${activo ? "activo" : ""}`}
                    onClick={() => cambiarProveedorActivo(meta.id)}
                  >
                    <div className="tarjeta-proveedor-cabecera">
                      <span className="tarjeta-proveedor-titulo">
                        <Bot size={15} />
                        <span>{meta.nombre}</span>
                      </span>
                      <span
                        className={`pildora-estado ${
                          !estado ? "" : estado.disponible ? "disponible" : "offline"
                        }`}
                      >
                        {!estado ? "Sin datos" : estado.disponible ? "Disponible" : "No disponible"}
                      </span>
                    </div>
                    <p className="ayuda-campo">{meta.subtitulo}</p>
                    {estado && (
                      <div className="tarjeta-proveedor-meta">
                        <span className="etiqueta-item">Modo: {estado.modo}</span>
                        {estado.detalle && <span className="ayuda-campo">{estado.detalle}</span>}
                      </div>
                    )}
                  </button>
                );
              })}
            </div>

            <Avanzado resumen="Configuración MCP lista para Gemini CLI y Claude Desktop">
              <div className="barra-acciones-linea">
                <div className="grupo-chips" role="tablist" aria-label="Cliente MCP">
                  <button
                    type="button"
                    role="tab"
                    aria-selected={clienteMcp === "gemini_cli"}
                    className={`chip-formato ${clienteMcp === "gemini_cli" ? "activo" : ""}`}
                    onClick={() => setClienteMcp("gemini_cli")}
                  >
                    <Terminal size={13} />
                    <span>Gemini CLI</span>
                  </button>
                  <button
                    type="button"
                    role="tab"
                    aria-selected={clienteMcp === "claude_desktop"}
                    className={`chip-formato ${clienteMcp === "claude_desktop" ? "activo" : ""}`}
                    onClick={() => setClienteMcp("claude_desktop")}
                  >
                    <Code2 size={13} />
                    <span>Claude Desktop</span>
                  </button>
                </div>

                <button
                  type="button"
                  className="boton-secundario"
                  disabled={!jsonMcpActual}
                  onClick={() => void copiarTexto(jsonMcpActual, setCopiadoMcp)}
                >
                  {copiadoMcp ? <Check size={14} /> : <Copy size={14} />}
                  <span>{copiadoMcp ? "JSON copiado" : "Copiar JSON"}</span>
                </button>
              </div>

              <pre className="bloque-codigo">
                <code>
                  {jsonMcpActual || "Conecta el backend para obtener los snippets MCP."}
                </code>
              </pre>
            </Avanzado>
          </Paso>

          <Paso
            numero={2}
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
    </div>
  );
}
