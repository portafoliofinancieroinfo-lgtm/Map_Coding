import { useEffect, useState, type FormEvent } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  Check,
  CheckCircle2,
  Clock,
  Code2,
  Copy,
  Cpu,
  FolderGit2,
  FolderTree,
  Layers,
  Network,
  Play,
  RefreshCw,
  Rocket,
  ScanSearch,
  Sparkles,
  Terminal,
  XCircle,
} from "lucide-react";
import {
  autoAnalizarApp,
  consultarIaCodigo,
  ejecutarSwarmCodigo,
  generarAppEstructurada,
  obtenerArquetiposApp,
  obtenerProveedoresCodigo,
  planificarSwarmCodigo,
} from "../../Base/api";
import { Avanzado, Aviso, Ayuda, Paso } from "../../Base/componentes";
import {
  guardarProveedorIA,
  leerProveedorIA,
  suscribirProveedorIA,
} from "../../Base/preferencias";
import type {
  ArquetipoApp,
  FaseAlcanceApp,
  ProveedorCodigo,
  RespuestaAutoAnalisis,
  RespuestaConsultarCodigo,
  RespuestaEjecutarSwarm,
  RespuestaGenerarApp,
  RespuestaProveedoresCodigo,
  TareaSwarmPlan,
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
type SubPestanaCodigo = "motores" | "automatico" | "swarm";

function claseImpacto(impacto: string): string {
  const normalizado = impacto.trim().toLowerCase();
  if (normalizado.includes("alto") || normalizado.includes("crit")) return "impacto-alto";
  if (normalizado.includes("medi")) return "impacto-medio";
  if (normalizado.includes("baj")) return "impacto-bajo";
  return "";
}

function esEstadoWorkerExitoso(estado: string): boolean {
  const normalizado = estado.trim().toLowerCase();
  return (
    normalizado === "ok" ||
    normalizado === "completado" ||
    normalizado === "done" ||
    normalizado === "planificado" ||
    normalizado === "simulado"
  );
}

export function Codigo() {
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

  // Agente de codigo
  const [promptCodigo, setPromptCodigo] = useState("");
  const [sistemaCodigo, setSistemaCodigo] = useState("");
  const [modeloCodigo, setModeloCodigo] = useState("");
  const [consultando, setConsultando] = useState(false);
  const [errorConsulta, setErrorConsulta] = useState<string | null>(null);
  const [resultadoConsulta, setResultadoConsulta] = useState<RespuestaConsultarCodigo | null>(null);
  const [copiadoRespuesta, setCopiadoRespuesta] = useState(false);

  // Modo Automatico
  const [rutaAuto, setRutaAuto] = useState("");
  const [usarIaAuto, setUsarIaAuto] = useState(false);
  const [analizandoAuto, setAnalizandoAuto] = useState(false);
  const [errorAuto, setErrorAuto] = useState<string | null>(null);
  const [resultadoAuto, setResultadoAuto] = useState<RespuestaAutoAnalisis | null>(null);

  // Modo /swarm (/agent-model)
  const [objetivoSwarm, setObjetivoSwarm] = useState("");
  const [rutaSwarm, setRutaSwarm] = useState("");
  const [alcanceSwarm, setAlcanceSwarm] = useState<FaseAlcanceApp[]>([]);
  const [ejecutarIaSwarm, setEjecutarIaSwarm] = useState(false);
  const [planificandoSwarm, setPlanificandoSwarm] = useState(false);
  const [ejecutandoSwarm, setEjecutandoSwarm] = useState(false);
  const [errorSwarm, setErrorSwarm] = useState<string | null>(null);
  const [planSwarm, setPlanSwarm] = useState<TareaSwarmPlan[]>([]);
  const [resultadoSwarm, setResultadoSwarm] = useState<RespuestaEjecutarSwarm | null>(null);
  const [copiadoResumenSwarm, setCopiadoResumenSwarm] = useState(false);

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

  async function manejarConsultarCodigo(evento: FormEvent) {
    evento.preventDefault();
    if (!promptCodigo.trim()) {
      setErrorConsulta("Escribe una consulta o instrucción para el agente de código.");
      return;
    }
    setConsultando(true);
    setErrorConsulta(null);
    setResultadoConsulta(null);
    try {
      const res = await consultarIaCodigo({
        proveedor: proveedorActivo,
        prompt: promptCodigo,
        modelo: modeloCodigo || undefined,
        sistema: sistemaCodigo || undefined,
      });
      if (!res.ok) {
        setErrorConsulta(res.error);
      } else if (!res.datos.ok && res.datos.error) {
        setErrorConsulta(res.datos.error);
        setResultadoConsulta(res.datos);
      } else {
        setResultadoConsulta(res.datos);
      }
    } finally {
      setConsultando(false);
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

  async function ejecutarPlanificacionSwarm(
    objetivo: string,
    ruta?: string,
    alcance?: FaseAlcanceApp[]
  ) {
    if (!objetivo.trim()) {
      setErrorSwarm("Describe el objetivo técnico antes de planificar el Swarm.");
      return;
    }
    setPlanificandoSwarm(true);
    setErrorSwarm(null);
    setResultadoSwarm(null);
    try {
      const res = await planificarSwarmCodigo({
        objetivo,
        ruta_app: ruta || undefined,
        alcance: alcance && alcance.length > 0 ? alcance : undefined,
      });
      if (!res.ok) {
        setErrorSwarm(res.error);
      } else {
        setPlanSwarm(res.datos.plan);
      }
    } finally {
      setPlanificandoSwarm(false);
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
    setObjetivoSwarm(objetivoCompuesto);
    setRutaSwarm(rutaDestinoSwarm);
    setAlcanceSwarm(resultadoAuto.alcance);
    setPlanSwarm([]);
    setResultadoSwarm(null);
    setErrorSwarm(null);
    setSubPestana("swarm");
    void ejecutarPlanificacionSwarm(objetivoCompuesto, rutaDestinoSwarm, resultadoAuto.alcance);
  }

  async function manejarLanzarSwarm() {
    if (!objetivoSwarm.trim()) {
      setErrorSwarm("Escribe un objetivo para lanzar el Swarm en paralelo.");
      return;
    }
    setEjecutandoSwarm(true);
    setErrorSwarm(null);
    setResultadoSwarm(null);
    try {
      const res = await ejecutarSwarmCodigo({
        objetivo: objetivoSwarm,
        ruta_app: rutaSwarm || undefined,
        plan: planSwarm.length > 0 ? planSwarm : undefined,
        ejecutar_ia: ejecutarIaSwarm,
      });
      if (!res.ok) {
        setErrorSwarm(res.error);
      } else {
        setResultadoSwarm(res.datos);
      }
    } finally {
      setEjecutandoSwarm(false);
    }
  }

  return (
    <div className="modulo-columna">
      <div className="subtabs-codigo" role="tablist" aria-label="Modos de Código y Swarm">
        <button
          type="button"
          role="tab"
          aria-selected={subPestana === "motores"}
          className={`subtab-boton ${subPestana === "motores" ? "activo" : ""}`}
          onClick={() => setSubPestana("motores")}
        >
          <Cpu size={18} />
          <span className="subtab-texto">
            <strong>1. Motores, MCP y Generador</strong>
            <small>Ollama, Gemini, Claude, scaffolds y agente</small>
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
            <strong>2. Modo Automático</strong>
            <small>Diagnóstico de app, faltantes, mejoras y alcance</small>
          </span>
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={subPestana === "swarm"}
          className={`subtab-boton ${subPestana === "swarm" ? "activo" : ""}`}
          onClick={() => setSubPestana("swarm")}
        >
          <Network size={18} />
          <span className="subtab-texto">
            <strong>3. Modo /swarm (/agent-model)</strong>
            <small>Planificación multi-modelo y ejecución en paralelo</small>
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

          <Paso
            numero={3}
            titulo="Agente de Código"
            ayuda="Consulta dudas de arquitectura, refactors o fragmentos de código al motor seleccionado."
          >
            <form className="paso-cuerpo" onSubmit={(e) => void manejarConsultarCodigo(e)}>
              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="agente-prompt">
                  Consulta para {proveedorActivo}
                </label>
                <textarea
                  id="agente-prompt"
                  className="campo-area"
                  rows={4}
                  value={promptCodigo}
                  onChange={(e) => setPromptCodigo(e.target.value)}
                  placeholder="Ej. Diseña los endpoints REST y el esquema SQLite para un módulo de facturación modular..."
                />
              </div>

              <Avanzado resumen="Contexto de sistema y modelo">
                <div className="formulario-grid">
                  <div className="campo-grupo">
                    <label className="campo-etiqueta" htmlFor="agente-modelo">
                      Modelo (opcional)
                    </label>
                    <input
                      id="agente-modelo"
                      className="campo-entrada"
                      value={modeloCodigo}
                      onChange={(e) => setModeloCodigo(e.target.value)}
                      placeholder="Por defecto del proveedor"
                    />
                  </div>
                  <div className="campo-grupo">
                    <label className="campo-etiqueta" htmlFor="agente-sistema">
                      Instrucción de sistema (opcional)
                    </label>
                    <input
                      id="agente-sistema"
                      className="campo-entrada"
                      value={sistemaCodigo}
                      onChange={(e) => setSistemaCodigo(e.target.value)}
                      placeholder="Ej. Responde con código TypeScript estricto y conciso"
                    />
                  </div>
                </div>
              </Avanzado>

              <div className="barra-acciones-linea">
                <span className="ayuda-campo">
                  Se enviará a <strong>{proveedorActivo}</strong>.
                </span>
                <button type="submit" className="boton-primario" disabled={consultando}>
                  <Play size={14} />
                  <span>{consultando ? "Consultando..." : "Consultar agente"}</span>
                </button>
              </div>
            </form>

            {errorConsulta && <Aviso tipo="alerta">{errorConsulta}</Aviso>}

            {resultadoConsulta && resultadoConsulta.respuesta && (
              <div className="panel-resultado">
                <div className="barra-acciones-linea">
                  <div className="etiqueta-lista">
                    <span className="etiqueta-item">Proveedor: {resultadoConsulta.proveedor}</span>
                    {resultadoConsulta.modelo && (
                      <span className="etiqueta-item">Modelo: {resultadoConsulta.modelo}</span>
                    )}
                  </div>
                  <button
                    type="button"
                    className="boton-secundario"
                    onClick={() =>
                      void copiarTexto(resultadoConsulta.respuesta, setCopiadoRespuesta)
                    }
                  >
                    {copiadoRespuesta ? <Check size={14} /> : <Copy size={14} />}
                    <span>{copiadoRespuesta ? "Copiado" : "Copiar respuesta"}</span>
                  </button>
                </div>
                <pre className="bloque-codigo bloque-texto">{resultadoConsulta.respuesta}</pre>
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

      {subPestana === "swarm" && (
        <>
          <Paso
            numero={1}
            titulo="Modo /swarm (/agent-model): Orquestación Multi-Modelo"
            ayuda="Define un objetivo técnico (o tráelo desde Modo Automático), planifica qué modelo/proveedor atiende cada subtarea y ejecuta los workers en paralelo."
          >
            <div className="paso-cuerpo">
              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="swarm-objetivo">
                  Objetivo del Swarm
                </label>
                <textarea
                  id="swarm-objetivo"
                  className="campo-area"
                  rows={3}
                  value={objetivoSwarm}
                  onChange={(e) => setObjetivoSwarm(e.target.value)}
                  placeholder="Ej. Implementar autenticación JWT en backend, vistas de login en React y suite de tests de integración..."
                />
              </div>

              <div className="campo-grupo">
                <label className="campo-etiqueta" htmlFor="swarm-ruta">
                  Ruta del proyecto (opcional, vacío = Map_Studio)
                </label>
                <input
                  id="swarm-ruta"
                  className="campo-entrada"
                  value={rutaSwarm}
                  onChange={(e) => setRutaSwarm(e.target.value)}
                  placeholder="Ej. C:\Proyectos\MiApp"
                />
              </div>

              {alcanceSwarm.length > 0 && (
                <Aviso tipo="info">
                  Alcance importado desde Modo Automático: <strong>{alcanceSwarm.length}</strong>{" "}
                  fases listas para asignar a workers.
                </Aviso>
              )}

              <div className="barra-acciones-linea">
                <label className="opcion-checkbox">
                  <input
                    type="checkbox"
                    checked={ejecutarIaSwarm}
                    onChange={(e) => setEjecutarIaSwarm(e.target.checked)}
                  />
                  <span>
                    Ejecución IA real (desactivado = solo plan / simulación rápida sin coste)
                  </span>
                </label>

                <div className="grupo-chips">
                  <button
                    type="button"
                    className="boton-secundario"
                    disabled={planificandoSwarm || ejecutandoSwarm}
                    onClick={() =>
                      void ejecutarPlanificacionSwarm(objetivoSwarm, rutaSwarm, alcanceSwarm)
                    }
                  >
                    <Network size={14} />
                    <span>
                      {planificandoSwarm ? "Planificando..." : "Planificar (/agent-model)"}
                    </span>
                  </button>

                  <button
                    type="button"
                    className="boton-primario"
                    disabled={ejecutandoSwarm || planificandoSwarm}
                    onClick={() => void manejarLanzarSwarm()}
                  >
                    <Rocket size={14} />
                    <span>
                      {ejecutandoSwarm ? "Ejecutando Swarm..." : "Lanzar Swarm en Paralelo"}
                    </span>
                  </button>
                </div>
              </div>
            </div>

            {errorSwarm && <Aviso tipo="alerta">{errorSwarm}</Aviso>}

            {planSwarm.length > 0 && (
              <div className="panel-resultado">
                <div className="barra-acciones-linea">
                  <span className="campo-etiqueta">
                    Tabla de asignación /agent-model ({planSwarm.length} subtareas)
                  </span>
                  {ejecutandoSwarm && (
                    <span className="pildora-estado en-linea">Ejecutando workers en paralelo...</span>
                  )}
                </div>

                <div className="contenedor-tabla-swarm">
                  <table className="tabla-swarm">
                    <thead>
                      <tr>
                        <th>Subtarea</th>
                        <th>Rol</th>
                        <th>Proveedor / Modelo</th>
                        <th>Motivo</th>
                        <th>Archivos</th>
                      </tr>
                    </thead>
                    <tbody>
                      {planSwarm.map((tarea) => (
                        <tr key={tarea.id}>
                          <td>
                            <strong>{tarea.titulo}</strong>
                            {tarea.depende_de.length > 0 && (
                              <div className="celda-mono">
                                Depende de: {tarea.depende_de.join(", ")}
                              </div>
                            )}
                          </td>
                          <td>
                            <span className="etiqueta-item">{tarea.rol}</span>
                          </td>
                          <td>
                            <div>
                              <strong>{tarea.proveedor}</strong>
                            </div>
                            <div className="celda-mono">{tarea.modelo_sugerido}</div>
                          </td>
                          <td>{tarea.motivo}</td>
                          <td className="celda-mono">
                            {tarea.archivos_objetivo.length > 0
                              ? tarea.archivos_objetivo.join(", ")
                              : "—"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </Paso>

          {resultadoSwarm && (
            <Paso
              numero={2}
              titulo="Resultados por Worker y Resumen Integrado"
              ayuda="Cada worker reporta el proveedor que lo ejecutó, su duración y la salida detallada."
            >
              <Aviso tipo={resultadoSwarm.ok ? "exito" : "alerta"}>
                Swarm finalizado: <strong>{resultadoSwarm.completados}</strong> de{" "}
                <strong>{resultadoSwarm.total_workers}</strong> workers completados para "
                {resultadoSwarm.objetivo}".
              </Aviso>

              <div className="lista-checks">
                {resultadoSwarm.resultados.map((worker) => {
                  const ok = !worker.error && esEstadoWorkerExitoso(worker.estado);
                  return (
                    <details
                      key={worker.id}
                      className={`check-item ${ok ? "check-ok" : "check-error"}`}
                    >
                      <summary className="check-cabecera">
                        <span className="check-estado-nombre">
                          {ok ? (
                            <CheckCircle2 size={16} className="icono-check-ok" />
                          ) : (
                            <XCircle size={16} className="icono-check-error" />
                          )}
                          <span>{worker.titulo}</span>
                          <span className="etiqueta-item">{worker.rol}</span>
                          <span className="etiqueta-item">{worker.proveedor}</span>
                        </span>
                        <span className="check-duracion">
                          <span
                            className={`pildora-estado ${ok ? "disponible" : "offline"}`}
                          >
                            {worker.estado}
                          </span>
                          <Clock size={12} />
                          <span>{worker.duracion_ms} ms</span>
                        </span>
                      </summary>

                      <div className="check-detalle">
                        {worker.error && <Aviso tipo="alerta">{worker.error}</Aviso>}
                        <pre className="bloque-codigo bloque-texto">
                          {worker.resultado || "Sin salida reportada por el worker."}
                        </pre>
                      </div>
                    </details>
                  );
                })}
              </div>

              {resultadoSwarm.resumen_integrado && (
                <div className="panel-resultado">
                  <div className="barra-acciones-linea">
                    <span className="campo-etiqueta">Resumen integrado del Swarm</span>
                    <button
                      type="button"
                      className="boton-secundario"
                      onClick={() =>
                        void copiarTexto(
                          resultadoSwarm.resumen_integrado,
                          setCopiadoResumenSwarm
                        )
                      }
                    >
                      {copiadoResumenSwarm ? <Check size={14} /> : <Copy size={14} />}
                      <span>{copiadoResumenSwarm ? "Resumen copiado" : "Copiar resumen"}</span>
                    </button>
                  </div>
                  <pre className="bloque-codigo bloque-texto">
                    {resultadoSwarm.resumen_integrado}
                  </pre>
                </div>
              )}
            </Paso>
          )}
        </>
      )}
    </div>
  );
}
