import { useEffect, useRef, useState, type ChangeEvent, type KeyboardEvent } from "react";
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  ClipboardList,
  Clock,
  Cpu,
  FileCheck2,
  FilePenLine,
  FolderGit2,
  FolderOpen,
  History,
  Loader2,
  MessageSquarePlus,
  Network,
  Paperclip,
  Play,
  ScanSearch,
  Send,
  Settings,
  ShieldCheck,
  Sparkles,
  Trash2,
  User,
  Wand2,
  X,
  XCircle,
  Zap,
} from "lucide-react";
import {
  consultarAsistenteEstudio,
  consumirChatStream,
  elegirCarpetaSistema,
  eliminarConversacionChat,
  eliminarTodasConversacionesChat,
  listarConversacionesChat,
  listarModelosOllama,
  obtenerConversacionChat,
  refinarPromptChat,
  responderConfirmacionChat,
  validarCarpetaSistema,
  verificarRespuestaChat,
} from "../../Base/api";
import {
  guardarModeloOllama,
  guardarProveedorIA,
  guardarRutaProyecto,
  leerModeloOllama,
  leerProveedorIA,
  leerRutaProyecto,
  suscribirProveedorIA,
} from "../../Base/preferencias";
import type {
  BorradorChat,
  ConversacionChat,
  ModeloOllamaInfo,
  ModoAsistente,
  ProveedorCodigo,
  RespuestaRefinarPrompt,
  RespuestaVerificarCruzada,
} from "../../Base/tipos";
import { MarkdownChat } from "./-markdown";
import { MotoresMcp } from "./MotoresMcp";

interface ConfirmacionPendienteUI {
  id: string;
  nombre: string;
  argumentos: Record<string, unknown>;
  diff?: string;
  ruta?: string;
}

interface MensajeChat {
  id: string;
  autor: "usuario" | "asistente";
  texto: string;
  hora: string;
  ok?: boolean;
  accion?: string;
  datos?: Record<string, unknown> | null;
  sugerencias?: string[];
  error?: boolean;
  herramientas?: Array<{ nombre: string; argumentos: Record<string, unknown>; resultado: Record<string, unknown> }>;
  verificacion?: RespuestaVerificarCruzada | null;
}

const ACCIONES_RAPIDAS: Array<{
  etiqueta: string;
  comando: string;
  icono: typeof ScanSearch;
  destacada?: boolean;
}> = [
  {
    etiqueta: "Auto_Mejora (App o sí misma)",
    comando: "/auto_mejora",
    icono: Wand2,
    destacada: true,
  },
  {
    etiqueta: "Analizar app automáticamente",
    comando: "/auto",
    icono: ScanSearch,
  },
  {
    etiqueta: "Ejecutar Auto-Auditoría",
    comando: "/auditar",
    icono: ShieldCheck,
  },
  {
    etiqueta: "Lanzar Modo /swarm (/agent-model)",
    comando: "/swarm",
    icono: Network,
  },
  {
    etiqueta: "Estado de Ollama, Gemini, Claude y MCP",
    comando: "/proveedores",
    icono: Cpu,
  },
];

const ETIQUETA_ACCION: Record<string, string> = {
  auto_mejora: "Auto_Mejora",
  auto_analizar: "Auto-análisis",
  auditar: "Auto-Auditoría",
  agente: "Agente SSE",
  plan: "Plan Mode",
  swarm: "Modo /swarm",
  generar: "Generador de apps",
  proveedores: "Motores IA & MCP",
  consulta: "Consulta técnica",
  bienvenida: "Asistente Todo-en-Uno",
};

function horaActual(): string {
  return new Date().toLocaleTimeString("es-ES", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function crearIdMensaje(): string {
  return `msg-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

function crearMensajeBienvenida(): MensajeChat {
  return {
    id: crearIdMensaje(),
    autor: "asistente",
    hora: horaActual(),
    ok: true,
    accion: "bienvenida",
    texto:
      "Listo para operar Map_Studio desde un solo chat. Puedes lanzar Auto_Mejora sobre cualquier app o sobre Map_Studio, analizar proyectos, ejecutar la auto-auditoría, lanzar agentes en modo /swarm (/agent-model), revisar motores IA/MCP o generar una app nueva.",
    datos: null,
    sugerencias: ["/auto_mejora", "/auto", "/auditar", "/swarm", "/proveedores"],
  };
}

function esObjeto(valor: unknown): valor is Record<string, unknown> {
  return Boolean(valor) && typeof valor === "object" && !Array.isArray(valor);
}

function listaTextos(valor: unknown): string[] {
  return Array.isArray(valor)
    ? valor.filter((item): item is string => typeof item === "string")
    : [];
}

function textoDe(valor: unknown): string {
  return typeof valor === "string" ? valor : "";
}

function numeroDe(valor: unknown): number | null {
  return typeof valor === "number" && Number.isFinite(valor) ? valor : null;
}

function clasePuntaje(puntaje: number): string {
  if (puntaje >= 80) return "puntaje-alto";
  if (puntaje >= 50) return "puntaje-medio";
  return "puntaje-bajo";
}

function claseImpacto(impacto: string): string {
  const normalizado = impacto.toLowerCase();
  if (normalizado.includes("alt")) return "impacto-alto";
  if (normalizado.includes("med")) return "impacto-medio";
  return "impacto-bajo";
}

function BloqueDatosAsistente({
  accion,
  datos,
  enviando = false,
  onEjecutarPlan,
}: {
  accion: string;
  datos: Record<string, unknown>;
  enviando?: boolean;
  onEjecutarPlan?: (objetivo: string) => void;
}) {
  if (accion === "auto_mejora") {
    const esPropia = Boolean(datos.es_propia);
    const analisis = esObjeto(datos.analisis) ? datos.analisis : null;
    const auditoria = esObjeto(datos.auditoria) ? datos.auditoria : null;
    const swarmObj = esObjeto(datos.swarm) ? datos.swarm : null;

    const nombreApp =
      textoDe(datos.nombre_app) ||
      (analisis ? textoDe(analisis.nombre_app) : "") ||
      (esPropia ? "Map_Studio" : "App externa");
    const rutaAppAnalisis = analisis ? textoDe(analisis.ruta_app) : "";

    const puntajeAuditoria = auditoria ? numeroDe(auditoria.puntaje) : null;
    const checksAuditoria =
      auditoria && Array.isArray(auditoria.checks)
        ? auditoria.checks.filter(esObjeto)
        : [];
    const checksAprobados = checksAuditoria.filter((c) => Boolean(c.ok)).length;

    const faltantes = analisis ? listaTextos(analisis.faltantes) : [];
    const mejoras =
      analisis && Array.isArray(analisis.mejoras)
        ? analisis.mejoras.filter(esObjeto)
        : [];

    const ejecucion =
      swarmObj && esObjeto(swarmObj.ejecucion) ? swarmObj.ejecucion : swarmObj;
    const planAnidado =
      swarmObj && esObjeto(swarmObj.plan) ? swarmObj.plan : null;

    const resultados =
      ejecucion && Array.isArray(ejecucion.resultados)
        ? ejecucion.resultados.filter(esObjeto)
        : [];
    const tareasPlan =
      swarmObj && Array.isArray(swarmObj.plan)
        ? swarmObj.plan.filter(esObjeto)
        : planAnidado && Array.isArray(planAnidado.plan)
          ? planAnidado.plan.filter(esObjeto)
          : [];

    const totalWorkers =
      (ejecucion ? numeroDe(ejecucion.total_workers) : null) ??
      (resultados.length > 0 ? resultados.length : tareasPlan.length);
    const completados = ejecucion ? numeroDe(ejecucion.completados) : null;

    const archivosSet = new Set<string>([
      ...(ejecucion ? listaTextos(ejecucion.archivos_escritos) : []),
      ...(swarmObj ? listaTextos(swarmObj.archivos_escritos) : []),
      ...listaTextos(datos.archivos_escritos),
    ]);
    for (const worker of resultados) {
      for (const archivo of listaTextos(worker.archivos_escritos)) {
        archivosSet.add(archivo);
      }
    }
    const archivosEscritos = Array.from(archivosSet);

    const fueSimulado =
      Boolean(swarmObj?.simulado) ||
      Boolean(ejecucion?.simulado) ||
      swarmObj?.ejecutar_ia === false ||
      ejecucion?.ejecutar_ia === false ||
      resultados.some((worker) => {
        const st = textoDe(worker.estado).toLowerCase();
        return st.includes("simul") || st.includes("plan");
      });
    const mostrarBotonSwarmReal =
      Boolean(onEjecutarPlan) && (tareasPlan.length > 0 || fueSimulado);

    return (
      <div className="chat-datos-bloque">
        <div className="chat-datos-cabecera">
          <span className="chat-datos-titulo">
            <Wand2 size={14} />
            <span>{nombreApp}</span>
          </span>
          <div className="chat-meta-derecha">
            <span
              className={`chat-badge-ambito ${esPropia ? "es-propia" : "es-externa"}`}
            >
              {esPropia ? "Mejora propia (Map_Studio)" : "Mejora de app externa"}
            </span>
            {puntajeAuditoria !== null && (
              <span
                className={`chat-puntaje-pill ${clasePuntaje(puntajeAuditoria)}`}
              >
                Auditoría {puntajeAuditoria}/100
                {checksAuditoria.length > 0
                  ? ` · ${checksAprobados}/${checksAuditoria.length}`
                  : ""}
              </span>
            )}
          </div>
        </div>

        {rutaAppAnalisis && <span className="celda-mono">{rutaAppAnalisis}</span>}

        {faltantes.length > 0 && (
          <div className="chat-subseccion">
            <p className="campo-etiqueta">
              Faltantes detectados ({faltantes.length})
            </p>
            <div className="lista-faltantes">
              {faltantes.slice(0, 6).map((faltante, idx) => (
                <div key={`${faltante}-${idx}`} className="badge-faltante">
                  <AlertTriangle size={14} />
                  <span>{faltante}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {mejoras.length > 0 && (
          <div className="chat-subseccion">
            <p className="campo-etiqueta">
              Mejoras detectadas ({mejoras.length})
            </p>
            <div className="chat-grid-compacto">
              {mejoras.slice(0, 4).map((mejora, idx) => {
                const titulo = textoDe(mejora.titulo) || `Mejora ${idx + 1}`;
                const impacto = textoDe(mejora.impacto) || "medio";
                const detalle = textoDe(mejora.detalle);
                return (
                  <div key={`${titulo}-${idx}`} className="tarjeta-mejora">
                    <div className="tarjeta-mejora-cabecera">
                      <strong>{titulo}</strong>
                      <span className={`badge-impacto ${claseImpacto(impacto)}`}>
                        {impacto}
                      </span>
                    </div>
                    {detalle && <p className="tarjeta-kanban-desc">{detalle}</p>}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {(resultados.length > 0 || tareasPlan.length > 0) && (
          <div className="chat-subseccion">
            <div className="chat-datos-cabecera">
              <p className="campo-etiqueta">
                {resultados.length > 0
                  ? "Resultados /swarm"
                  : "Plan de Auto_Mejora (/agent-model)"}
              </p>
              <span className="etiqueta-item">
                {completados !== null
                  ? `${completados}/${totalWorkers} workers`
                  : `${totalWorkers} ${totalWorkers === 1 ? "worker" : "workers"}`}
              </span>
            </div>

            {resultados.length > 0 ? (
              <div className="contenedor-tabla-swarm">
                <table className="tabla-swarm">
                  <thead>
                    <tr>
                      <th>Worker</th>
                      <th>Rol</th>
                      <th>Proveedor / Modelo</th>
                      <th>Estado</th>
                      <th>Tiempo</th>
                    </tr>
                  </thead>
                  <tbody>
                    {resultados.map((worker, idx) => {
                      const id = textoDe(worker.id) || `w-${idx + 1}`;
                      const titulo = textoDe(worker.titulo) || id;
                      const rol = textoDe(worker.rol) || "-";
                      const prov = textoDe(worker.proveedor) || "-";
                      const modelo =
                        textoDe(worker.modelo) || textoDe(worker.modelo_sugerido);
                      const estado = textoDe(worker.estado) || "ok";
                      const duracion = numeroDe(worker.duracion_ms);
                      const esOk =
                        estado.toLowerCase().includes("complet") ||
                        estado.toLowerCase().includes("ok") ||
                        estado.toLowerCase().includes("plan") ||
                        estado.toLowerCase().includes("simul");
                      return (
                        <tr key={`${id}-${idx}`}>
                          <td>
                            <strong>{titulo}</strong>
                            <div className="celda-mono">{id}</div>
                          </td>
                          <td>{rol}</td>
                          <td className="celda-mono">
                            <div>{prov}</div>
                            {modelo && (
                              <div className="chat-plan-motivo">{modelo}</div>
                            )}
                          </td>
                          <td>
                            <span
                              className={`pildora-estado ${esOk ? "disponible" : "offline"}`}
                            >
                              {estado}
                            </span>
                          </td>
                          <td className="celda-mono">
                            {duracion !== null ? `${duracion} ms` : "-"}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="contenedor-tabla-swarm">
                <table className="tabla-swarm">
                  <thead>
                    <tr>
                      <th>Worker</th>
                      <th>Rol</th>
                      <th>Proveedor</th>
                      <th>Modelo / Versión</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tareasPlan.map((tarea, idx) => {
                      const id = textoDe(tarea.id) || `t-${idx + 1}`;
                      const titulo = textoDe(tarea.titulo) || id;
                      const motivo = textoDe(tarea.motivo);
                      return (
                        <tr key={`${id}-${idx}`}>
                          <td>
                            <strong>{titulo}</strong>
                            <div className="celda-mono">{id}</div>
                            {motivo && (
                              <div className="chat-plan-motivo">{motivo}</div>
                            )}
                          </td>
                          <td>{textoDe(tarea.rol) || "-"}</td>
                          <td className="celda-mono">
                            {textoDe(tarea.proveedor) || "-"}
                          </td>
                          <td className="celda-mono">
                            {textoDe(tarea.modelo_sugerido) || "-"}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {archivosEscritos.length > 0 && (
          <div className="chat-subseccion chat-archivos-escritos">
            <p className="campo-etiqueta chat-archivos-titulo">
              <FileCheck2 size={14} />
              <span>Archivos escritos ({archivosEscritos.length})</span>
            </p>
            <ul className="lista-archivos">
              {archivosEscritos.map((archivo) => (
                <li key={archivo} className="celda-mono">
                  {archivo}
                </li>
              ))}
            </ul>
          </div>
        )}

        {mostrarBotonSwarmReal && onEjecutarPlan && (
          <div className="chat-plan-acciones">
            <button
              type="button"
              className="boton-primario chat-boton-ejecutar-plan"
              disabled={enviando}
              onClick={() => onEjecutarPlan("/auto_mejora")}
            >
              <Play size={14} />
              <span>Ejecutar Auto_Mejora con /swarm</span>
            </button>
          </div>
        )}
      </div>
    );
  }

  if (accion === "auditar") {
    const puntaje = numeroDe(datos.puntaje);
    const checks = Array.isArray(datos.checks)
      ? datos.checks.filter(esObjeto)
      : [];
    const aprobados = checks.filter((c) => Boolean(c.ok)).length;

    return (
      <div className="chat-datos-bloque">
        <div className="chat-datos-cabecera">
          <span className="chat-datos-titulo">
            <ShieldCheck size={14} />
            <span>Resultado de Auto-Auditoría</span>
          </span>
          {puntaje !== null && (
            <span className={`chat-puntaje-pill ${clasePuntaje(puntaje)}`}>
              {puntaje}/100 · {aprobados}/{checks.length} checks
            </span>
          )}
        </div>

        {checks.length > 0 && (
          <div className="chat-checks-lista">
            {checks.map((check, idx) => {
              const ok = Boolean(check.ok);
              const nombre = textoDe(check.nombre) || `Check ${idx + 1}`;
              const detalle = textoDe(check.detalle);
              const duracion = numeroDe(check.duracion_ms);
              return (
                <details
                  key={`${nombre}-${idx}`}
                  className={`check-item ${ok ? "check-ok" : "check-error"}`}
                >
                  <summary className="check-cabecera chat-check-cabecera">
                    <span className="check-estado-nombre">
                      {ok ? (
                        <CheckCircle2 size={14} className="icono-check-ok" />
                      ) : (
                        <XCircle size={14} className="icono-check-error" />
                      )}
                      <span>{nombre}</span>
                    </span>
                    {duracion !== null && (
                      <span className="check-duracion">
                        <Clock size={12} />
                        <span>{duracion} ms</span>
                      </span>
                    )}
                  </summary>
                  {detalle && (
                    <div className="check-detalle">
                      <pre className="bloque-codigo bloque-texto">{detalle}</pre>
                    </div>
                  )}
                </details>
              );
            })}
          </div>
        )}
      </div>
    );
  }

  if (accion === "auto_analizar") {
    const nombreApp = textoDe(datos.nombre_app);
    const rutaApp = textoDe(datos.ruta_app);
    const stack = listaTextos(datos.stack);
    const faltantes = listaTextos(datos.faltantes);
    const mejoras = Array.isArray(datos.mejoras)
      ? datos.mejoras.filter(esObjeto)
      : [];
    const alcance = Array.isArray(datos.alcance)
      ? datos.alcance.filter(esObjeto)
      : [];

    return (
      <div className="chat-datos-bloque">
        <div className="chat-datos-cabecera">
          <span className="chat-datos-titulo">
            <ScanSearch size={14} />
            <span>{nombreApp || "Diagnóstico de proyecto"}</span>
          </span>
          {rutaApp && <span className="celda-mono">{rutaApp}</span>}
        </div>

        {stack.length > 0 && (
          <div className="etiqueta-lista">
            {stack.map((item) => (
              <span key={item} className="etiqueta-item">
                {item}
              </span>
            ))}
          </div>
        )}

        {faltantes.length > 0 && (
          <div className="chat-subseccion">
            <p className="campo-etiqueta">Faltantes detectados ({faltantes.length})</p>
            <div className="lista-faltantes">
              {faltantes.slice(0, 6).map((faltante, idx) => (
                <div key={`${faltante}-${idx}`} className="badge-faltante">
                  <AlertTriangle size={14} />
                  <span>{faltante}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {mejoras.length > 0 && (
          <div className="chat-subseccion">
            <p className="campo-etiqueta">Mejoras sugeridas ({mejoras.length})</p>
            <div className="chat-grid-compacto">
              {mejoras.slice(0, 4).map((mejora, idx) => {
                const titulo = textoDe(mejora.titulo) || `Mejora ${idx + 1}`;
                const impacto = textoDe(mejora.impacto) || "medio";
                const detalle = textoDe(mejora.detalle);
                return (
                  <div key={`${titulo}-${idx}`} className="tarjeta-mejora">
                    <div className="tarjeta-mejora-cabecera">
                      <strong>{titulo}</strong>
                      <span className={`badge-impacto ${claseImpacto(impacto)}`}>
                        {impacto}
                      </span>
                    </div>
                    {detalle && <p className="tarjeta-kanban-desc">{detalle}</p>}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {alcance.length > 0 && (
          <div className="chat-subseccion">
            <p className="campo-etiqueta">Alcance por fases ({alcance.length})</p>
            <div className="lista-fases">
              {alcance.slice(0, 4).map((fase, idx) => {
                const nombreFase = textoDe(fase.fase) || `Fase ${idx + 1}`;
                const objetivo = textoDe(fase.objetivo);
                const rol = textoDe(fase.rol_sugerido);
                return (
                  <div key={`${nombreFase}-${idx}`} className="tarjeta-fase">
                    <div className="tarjeta-fase-cabecera">
                      <strong>{nombreFase}</strong>
                      {rol && <span className="etiqueta-item">{rol}</span>}
                    </div>
                    {objetivo && <p className="tarjeta-kanban-desc">{objetivo}</p>}
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>
    );
  }

  if (accion === "plan") {
    const planObj = esObjeto(datos.plan) ? datos.plan : null;
    const tareasPlan = Array.isArray(datos.plan)
      ? datos.plan.filter(esObjeto)
      : planObj && Array.isArray(planObj.plan)
        ? planObj.plan.filter(esObjeto)
        : [];
    const objetivo = textoDe(datos.objetivo) || (planObj ? textoDe(planObj.objetivo) : "");
    const rutaObjetivo =
      textoDe(datos.ruta_app) || (planObj ? textoDe(planObj.ruta_app) : "");

    return (
      <div className="chat-datos-bloque">
        <div className="chat-datos-cabecera">
          <span className="chat-datos-titulo">
            <ClipboardList size={14} />
            <span>Plan Mode (/agent-model)</span>
          </span>
          <div className="chat-meta-derecha">
            {rutaObjetivo && <span className="celda-mono">{rutaObjetivo}</span>}
            <span className="etiqueta-item">
              {tareasPlan.length} {tareasPlan.length === 1 ? "subtarea" : "subtareas"}
            </span>
          </div>
        </div>

        {tareasPlan.length > 0 && (
          <div className="contenedor-tabla-swarm">
            <table className="tabla-swarm">
              <thead>
                <tr>
                  <th>Subtarea / Worker</th>
                  <th>Rol</th>
                  <th>Proveedor</th>
                  <th>Modelo / Versión</th>
                </tr>
              </thead>
              <tbody>
                {tareasPlan.map((tarea, idx) => {
                  const id = textoDe(tarea.id) || `t-${idx + 1}`;
                  const titulo = textoDe(tarea.titulo) || id;
                  const motivo = textoDe(tarea.motivo);
                  return (
                    <tr key={`${id}-${idx}`}>
                      <td>
                        <strong>{titulo}</strong>
                        <div className="celda-mono">{id}</div>
                        {motivo && <div className="chat-plan-motivo">{motivo}</div>}
                      </td>
                      <td>{textoDe(tarea.rol) || "-"}</td>
                      <td className="celda-mono">{textoDe(tarea.proveedor) || "-"}</td>
                      <td className="celda-mono">
                        {textoDe(tarea.modelo_sugerido) || "-"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {onEjecutarPlan && (
          <div className="chat-plan-acciones">
            <button
              type="button"
              className="boton-primario chat-boton-ejecutar-plan"
              disabled={enviando}
              onClick={() => onEjecutarPlan(objetivo || "/swarm")}
            >
              <Play size={14} />
              <span>Ejecutar este Plan con /swarm</span>
            </button>
          </div>
        )}
      </div>
    );
  }

  if (accion === "swarm") {
    const ejecucion = esObjeto(datos.ejecucion) ? datos.ejecucion : datos;
    const planObj = esObjeto(datos.plan) ? datos.plan : null;

    const resultados = Array.isArray(ejecucion.resultados)
      ? ejecucion.resultados.filter(esObjeto)
      : [];
    const tareasPlan = Array.isArray(datos.plan)
      ? datos.plan.filter(esObjeto)
      : planObj && Array.isArray(planObj.plan)
        ? planObj.plan.filter(esObjeto)
        : [];

    const totalWorkers =
      numeroDe(ejecucion.total_workers) ??
      (resultados.length > 0 ? resultados.length : tareasPlan.length);
    const completados = numeroDe(ejecucion.completados);

    const archivosSet = new Set<string>([
      ...listaTextos(ejecucion.archivos_escritos),
      ...listaTextos(datos.archivos_escritos),
    ]);
    for (const worker of resultados) {
      for (const archivo of listaTextos(worker.archivos_escritos)) {
        archivosSet.add(archivo);
      }
    }
    const archivosEscritos = Array.from(archivosSet);

    return (
      <div className="chat-datos-bloque">
        <div className="chat-datos-cabecera">
          <span className="chat-datos-titulo">
            <Network size={14} />
            <span>Orquestación /swarm (/agent-model)</span>
          </span>
          <span className="etiqueta-item">
            {completados !== null
              ? `${completados}/${totalWorkers} workers`
              : `${totalWorkers} workers`}
          </span>
        </div>

        {resultados.length > 0 && (
          <div className="contenedor-tabla-swarm">
            <table className="tabla-swarm">
              <thead>
                <tr>
                  <th>Worker</th>
                  <th>Rol</th>
                  <th>Proveedor / Modelo</th>
                  <th>Estado</th>
                  <th>Tiempo</th>
                </tr>
              </thead>
              <tbody>
                {resultados.map((worker, idx) => {
                  const id = textoDe(worker.id) || `w-${idx + 1}`;
                  const titulo = textoDe(worker.titulo) || id;
                  const rol = textoDe(worker.rol) || "-";
                  const prov = textoDe(worker.proveedor) || "-";
                  const modelo =
                    textoDe(worker.modelo) || textoDe(worker.modelo_sugerido);
                  const estado = textoDe(worker.estado) || "ok";
                  const duracion = numeroDe(worker.duracion_ms);
                  const esOk =
                    estado.toLowerCase().includes("complet") ||
                    estado.toLowerCase().includes("ok") ||
                    estado.toLowerCase().includes("plan") ||
                    estado.toLowerCase().includes("simul");
                  return (
                    <tr key={`${id}-${idx}`}>
                      <td>
                        <strong>{titulo}</strong>
                        <div className="celda-mono">{id}</div>
                      </td>
                      <td>{rol}</td>
                      <td className="celda-mono">
                        <div>{prov}</div>
                        {modelo && <div className="chat-plan-motivo">{modelo}</div>}
                      </td>
                      <td>
                        <span
                          className={`pildora-estado ${esOk ? "disponible" : "offline"}`}
                        >
                          {estado}
                        </span>
                      </td>
                      <td className="celda-mono">
                        {duracion !== null ? `${duracion} ms` : "-"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {resultados.length === 0 && tareasPlan.length > 0 && (
          <div className="contenedor-tabla-swarm">
            <table className="tabla-swarm">
              <thead>
                <tr>
                  <th>Worker</th>
                  <th>Rol</th>
                  <th>Proveedor</th>
                  <th>Modelo sugerido</th>
                </tr>
              </thead>
              <tbody>
                {tareasPlan.map((tarea, idx) => {
                  const id = textoDe(tarea.id) || `t-${idx + 1}`;
                  const titulo = textoDe(tarea.titulo) || id;
                  return (
                    <tr key={`${id}-${idx}`}>
                      <td>
                        <strong>{titulo}</strong>
                        <div className="celda-mono">{id}</div>
                      </td>
                      <td>{textoDe(tarea.rol) || "-"}</td>
                      <td className="celda-mono">{textoDe(tarea.proveedor) || "-"}</td>
                      <td className="celda-mono">
                        {textoDe(tarea.modelo_sugerido) || "-"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {archivosEscritos.length > 0 && (
          <div className="chat-subseccion chat-archivos-escritos">
            <p className="campo-etiqueta chat-archivos-titulo">
              <FileCheck2 size={14} />
              <span>Archivos escritos ({archivosEscritos.length})</span>
            </p>
            <ul className="lista-archivos">
              {archivosEscritos.map((archivo) => (
                <li key={archivo} className="celda-mono">
                  {archivo}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    );
  }

  if (accion === "proveedores") {
    const mapaProveedores = esObjeto(datos.proveedores) ? datos.proveedores : datos;
    const nombres = ["ollama", "gemini", "claude"].filter((clave) =>
      esObjeto(mapaProveedores[clave])
    );
    const tieneMcp = esObjeto(datos.snippets_mcp);

    if (nombres.length === 0 && !tieneMcp) return null;

    return (
      <div className="chat-datos-bloque">
        <div className="chat-datos-cabecera">
          <span className="chat-datos-titulo">
            <Cpu size={14} />
            <span>Estado de Motores IA y MCP</span>
          </span>
          {tieneMcp && <span className="etiqueta-item">Snippets MCP listos</span>}
        </div>

        {nombres.length > 0 && (
          <div className="grid-proveedores">
            {nombres.map((clave) => {
              const info = mapaProveedores[clave] as Record<string, unknown>;
              const disponible = Boolean(info.disponible);
              const modo = textoDe(info.modo);
              const detalle = textoDe(info.detalle);
              return (
                <div key={clave} className="tarjeta-diagnostico">
                  <div className="tarjeta-proveedor-cabecera">
                    <strong style={{ textTransform: "capitalize" }}>{clave}</strong>
                    <span
                      className={`pildora-estado ${disponible ? "disponible" : "offline"}`}
                    >
                      {disponible ? "Disponible" : "No detectado"}
                    </span>
                  </div>
                  {modo && <span className="celda-mono">{modo}</span>}
                  {detalle && <p className="tarjeta-kanban-desc">{detalle}</p>}
                </div>
              );
            })}
          </div>
        )}
      </div>
    );
  }

  if (accion === "generar") {
    const rutaProyecto = textoDe(datos.ruta_proyecto);
    const arquetipo = textoDe(datos.arquetipo);
    const proveedorUsado = textoDe(datos.proveedor_usado);
    const archivos = listaTextos(datos.archivos_creados);

    if (!rutaProyecto && archivos.length === 0) return null;

    return (
      <div className="chat-datos-bloque">
        <div className="chat-datos-cabecera">
          <span className="chat-datos-titulo">
            <FolderGit2 size={14} />
            <span>Proyecto generado</span>
          </span>
          {arquetipo && <span className="etiqueta-item">{arquetipo}</span>}
        </div>

        <div className="etiqueta-lista">
          {rutaProyecto && <span className="celda-mono">{rutaProyecto}</span>}
          {proveedorUsado && (
            <span className="etiqueta-item">Motor: {proveedorUsado}</span>
          )}
        </div>

        {archivos.length > 0 && (
          <ul className="lista-archivos">
            {archivos.map((archivo) => (
              <li key={archivo}>{archivo}</li>
            ))}
          </ul>
        )}
      </div>
    );
  }

  return null;
}

interface PropsAsistente {
  borradorInicial?: BorradorChat | null;
  onBorradorConsumido?: () => void;
}

export function Asistente({ borradorInicial, onBorradorConsumido }: PropsAsistente) {
  const [proveedor, setProveedor] = useState<ProveedorCodigo>(() => leerProveedorIA());
  const [modeloOllama, setModeloOllama] = useState<string>(() => leerModeloOllama());
  const [modelosOllama, setModelosOllama] = useState<ModeloOllamaInfo[]>([]);
  const [motivoModelo, setMotivoModelo] = useState<string>("");
  const [rutaApp, setRutaApp] = useState<string>(() => leerRutaProyecto());
  const [errorRuta, setErrorRuta] = useState<string | null>(null);
  const [eligiendoCarpeta, setEligiendoCarpeta] = useState(false);
  const [usarHerramientas, setUsarHerramientas] = useState(true);
  const [planificarPrimero, setPlanificarPrimero] = useState(false);
  const [usarSwarm, setUsarSwarm] = useState(false);
  const [borrandoConvId, setBorrandoConvId] = useState<number | "todas" | null>(null);
  const [aplicarArchivos, setAplicarArchivos] = useState(false);
  const [entrada, setEntrada] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [mensajes, setMensajes] = useState<MensajeChat[]>(() => [
    crearMensajeBienvenida(),
  ]);
  const [conversaciones, setConversaciones] = useState<ConversacionChat[]>([]);
  const [conversacionId, setConversacionId] = useState<number | null>(null);
  const [sistemaPrompt, setSistemaPrompt] = useState("");
  const [mostrarAjustes, setMostrarAjustes] = useState(false);
  const [adjunto, setAdjunto] = useState<{ nombre: string; contenido: string } | null>(null);
  const [confirmacionPendiente, setConfirmacionPendiente] = useState<ConfirmacionPendienteUI | null>(null);
  const [refinando, setRefinando] = useState(false);
  const [planRefinado, setPlanRefinado] = useState<RespuestaRefinarPrompt | null>(null);
  const [promptEditado, setPromptEditado] = useState("");
  const [verificandoId, setVerificandoId] = useState<string | null>(null);

  const finHiloRef = useRef<HTMLDivElement | null>(null);
  const inputArchivoRef = useRef<HTMLInputElement | null>(null);
  const tieneRutaObjetivo = rutaApp.trim().length > 0;

  async function refrescarConversaciones() {
    const res = await listarConversacionesChat();
    if (res.ok) {
      setConversaciones(res.datos);
    }
  }

  async function refrescarModelosOllama() {
    const res = await listarModelosOllama();
    if (res.ok) {
      setModelosOllama(res.datos);
    }
  }

  useEffect(() => {
    void refrescarConversaciones();
    void refrescarModelosOllama();
  }, []);

  async function manejarElegirCarpeta() {
    if (eligiendoCarpeta || enviando) return;
    setEligiendoCarpeta(true);
    setErrorRuta(null);
    try {
      const res = await elegirCarpetaSistema(rutaApp);
      if (!res.ok) {
        setErrorRuta(res.error);
        return;
      }
      if (res.datos.cancelado) return;
      if (!res.datos.existe) {
        setErrorRuta(`La carpeta elegida no existe: ${res.datos.ruta}`);
        return;
      }
      setRutaApp(res.datos.ruta);
      guardarRutaProyecto(res.datos.ruta);
    } finally {
      setEligiendoCarpeta(false);
    }
  }

  function limpiarRutaProyecto() {
    setRutaApp("");
    setErrorRuta(null);
    guardarRutaProyecto("");
  }

  function cambiarModeloOllama(nuevo: string) {
    setModeloOllama(nuevo);
    guardarModeloOllama(nuevo);
    if (nuevo === "auto") {
      setMotivoModelo("");
    } else {
      setMotivoModelo(`Modelo elegido manualmente (${nuevo}).`);
    }
  }

  const valorSelectorModelo =
    proveedor === "ollama"
      ? modeloOllama === "auto"
        ? "auto"
        : `ollama:${modeloOllama}`
      : proveedor;

  function manejarSelectorModeloUnificado(valor: string) {
    if (valor === "auto") {
      cambiarProveedor("ollama");
      cambiarModeloOllama("auto");
      return;
    }
    if (valor.startsWith("ollama:")) {
      cambiarProveedor("ollama");
      cambiarModeloOllama(valor.slice(7));
      return;
    }
    if (valor === "gemini" || valor === "claude") {
      cambiarProveedor(valor);
      setMotivoModelo(`Proveedor seleccionado: ${valor === "gemini" ? "Gemini (Nube)" : "Claude (Nube)"}.`);
    }
  }

  async function cargarConversacion(id: number) {
    if (enviando) return;
    const res = await obtenerConversacionChat(id);
    if (!res.ok) {
      setErrorRuta(res.error);
      return;
    }
    const conv = res.datos;
    setConversacionId(conv.id);
    const rutaConv = conv.ruta_app || "";
    setRutaApp(rutaConv);
    guardarRutaProyecto(rutaConv);
    setErrorRuta(null);
    setSistemaPrompt(conv.sistema_prompt || "");
    if (conv.mensajes.length === 0) {
      setMensajes([crearMensajeBienvenida()]);
    } else {
      setMensajes(
        conv.mensajes.map((m) => ({
          id: `db-${m.id}`,
          autor: m.autor,
          texto: m.texto,
          hora: m.creado_en.slice(11, 16) || horaActual(),
          ok: true,
          accion: m.accion || undefined,
          datos: m.datos && Object.keys(m.datos).length > 0 ? m.datos : null,
        }))
      );
    }
  }

  async function borrarConversacionActual(id: number) {
    if (borrandoConvId !== null) return;
    setBorrandoConvId(id);
    setErrorRuta(null);
    try {
      const res = await eliminarConversacionChat(id);
      if (!res.ok) {
        setErrorRuta(`No se pudo eliminar del historial: ${res.error}`);
        return;
      }
      setConversaciones((prev) => prev.filter((c) => c.id !== id));
      if (conversacionId === id) {
        limpiarChat();
      }
      await refrescarConversaciones();
    } finally {
      setBorrandoConvId(null);
    }
  }

  async function vaciarHistorialChat() {
    if (borrandoConvId !== null || conversaciones.length === 0) return;
    if (!window.confirm(`¿Borrar las ${conversaciones.length} conversaciones del historial?`)) {
      return;
    }
    setBorrandoConvId("todas");
    setErrorRuta(null);
    try {
      const res = await eliminarTodasConversacionesChat();
      if (!res.ok) {
        setErrorRuta(`No se pudo vaciar el historial: ${res.error}`);
        return;
      }
      setConversaciones([]);
      limpiarChat();
    } finally {
      setBorrandoConvId(null);
    }
  }

  function manejarAdjunto(evento: ChangeEvent<HTMLInputElement>) {
    const archivo = evento.target.files?.[0];
    if (!archivo) return;
    const lector = new FileReader();
    lector.onload = () => {
      const contenido = typeof lector.result === "string" ? lector.result.slice(0, 65536) : "";
      setAdjunto({ nombre: archivo.name, contenido });
    };
    lector.readAsText(archivo);
    evento.target.value = "";
  }

  useEffect(() => {
    if (!borradorInicial) return;
    setEntrada(borradorInicial.objetivo);
    if (borradorInicial.ruta_app !== undefined) {
      setRutaApp(borradorInicial.ruta_app);
      guardarRutaProyecto(borradorInicial.ruta_app);
      setErrorRuta(null);
    }
    if (borradorInicial.modo) {
      setPlanificarPrimero(borradorInicial.modo === "plan");
      setUsarSwarm(borradorInicial.modo === "swarm");
      setUsarHerramientas(borradorInicial.modo === "agente" || borradorInicial.modo === "auto");
    }
    onBorradorConsumido?.();
  }, [borradorInicial, onBorradorConsumido]);

  useEffect(() => {
    return suscribirProveedorIA(setProveedor);
  }, []);

  function cambiarProveedor(nuevo: ProveedorCodigo) {
    setProveedor(nuevo);
    guardarProveedorIA(nuevo);
  }

  useEffect(() => {
    finHiloRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [mensajes, enviando]);

  async function enviarMensaje(
    textoBruto?: string,
    opciones?: {
      modoForzado?: ModoAsistente;
      ejecutarSwarmIaForzado?: boolean;
      aplicarArchivosForzado?: boolean;
    }
  ) {
    const mensajeLimpio = (textoBruto ?? entrada).trim();
    if (!mensajeLimpio || enviando) return;

    const rutaLimpia = rutaApp.trim();
    if (rutaLimpia) {
      const val = await validarCarpetaSistema(rutaLimpia);
      if (!val.ok || !val.datos.valida) {
        setErrorRuta(val.ok ? (val.datos.error || "La carpeta seleccionada no existe.") : val.error);
        return;
      }
      setErrorRuta(null);
    }

    if (planificarPrimero && !usarSwarm && textoBruto === undefined && !opciones?.modoForzado) {
      await manejarRefinarPrompt();
      return;
    }

    const modoCalculado: ModoAsistente = usarSwarm
      ? planificarPrimero
        ? "plan"
        : "swarm"
      : usarHerramientas
        ? "agente"
        : "auto";
    const modoEfectivo = opciones?.modoForzado ?? modoCalculado;
    const ejecutarSwarmIaEfectivo =
      opciones?.ejecutarSwarmIaForzado ?? modoEfectivo === "swarm";
    const aplicarArchivosEfectivo =
      opciones?.aplicarArchivosForzado ??
      (modoEfectivo === "swarm" && tieneRutaObjetivo && aplicarArchivos);
    const esComandoSlash = /^\/(auto|auto_mejora|automejora|auditar|plan|swarm|agent-model|mcp|proveedores)\b/i.test(
      mensajeLimpio
    );
    const usarStreamAgente =
      !esComandoSlash &&
      (modoEfectivo === "agente" || (modoEfectivo === "auto" && proveedor === "ollama" && usarHerramientas));

    const mensajeUsuario: MensajeChat = {
      id: crearIdMensaje(),
      autor: "usuario",
      texto: mensajeLimpio,
      hora: horaActual(),
    };

    setMensajes((previos) => [...previos, mensajeUsuario]);
    if (textoBruto === undefined) {
      setEntrada("");
    }
    setEnviando(true);

    try {
      if (usarStreamAgente) {
        const idAsistente = crearIdMensaje();
        setMensajes((previos) => [
          ...previos,
          {
            id: idAsistente,
            autor: "asistente",
            texto: "",
            hora: horaActual(),
            ok: true,
            accion: "agente",
            herramientas: [],
          },
        ]);

        const resStream = await consumirChatStream(
          {
            mensaje: adjunto
              ? `${mensajeLimpio}\n\n[Archivo adjunto ${adjunto.nombre}]:\n${adjunto.contenido}`
              : mensajeLimpio,
            ...(conversacionId !== null ? { conversacion_id: conversacionId } : {}),
            proveedor,
            ...(proveedor === "ollama" ? { modelo: modeloOllama } : {}),
            ...(rutaLimpia ? { ruta_app: rutaLimpia } : {}),
            ...(sistemaPrompt.trim() ? { sistema_prompt: sistemaPrompt.trim() } : {}),
          },
          (ev) => {
            if (ev.tipo === "inicio") {
              setConversacionId(ev.conversacion_id);
              if (ev.motivo_modelo) {
                setMotivoModelo(ev.motivo_modelo);
              }
            } else if (ev.tipo === "texto") {
              setMensajes((prev) =>
                prev.map((m) => (m.id === idAsistente ? { ...m, texto: m.texto + ev.dato } : m))
              );
            } else if (ev.tipo === "herramienta") {
              setMensajes((prev) =>
                prev.map((m) =>
                  m.id === idAsistente
                    ? {
                        ...m,
                        herramientas: [
                          ...(m.herramientas ?? []),
                          { nombre: ev.nombre, argumentos: ev.argumentos, resultado: ev.resultado },
                        ],
                      }
                    : m
                )
              );
            } else if (ev.tipo === "pedir_confirmacion") {
              setConfirmacionPendiente({
                id: ev.id,
                nombre: ev.nombre,
                argumentos: ev.argumentos,
                diff: ev.diff,
                ruta: ev.ruta,
              });
            } else if (ev.tipo === "error") {
              setMensajes((prev) =>
                prev.map((m) =>
                  m.id === idAsistente
                    ? { ...m, texto: m.texto || ev.error, ok: false, error: true }
                    : m
                )
              );
            } else if (ev.tipo === "fin") {
              setConversacionId(ev.conversacion_id);
              setConfirmacionPendiente(null);
              void refrescarConversaciones();
            }
          }
        );
        if (adjunto) setAdjunto(null);
        if (!resStream.ok) {
          setMensajes((prev) =>
            prev.map((m) =>
              m.id === idAsistente ? { ...m, texto: resStream.error, ok: false, error: true } : m
            )
          );
        }
        return;
      }

      const modoAsistente =
        modoEfectivo === "agente" ? (planificarPrimero ? "plan" : "auto") : modoEfectivo;

      const resultado = await consultarAsistenteEstudio({
        mensaje: mensajeLimpio,
        ...(rutaLimpia ? { ruta_app: rutaLimpia } : {}),
        proveedor,
        ...(proveedor === "ollama" ? { modelo: modeloOllama } : {}),
        modo: modoAsistente,
        ejecutar_swarm_ia: ejecutarSwarmIaEfectivo,
        ...(aplicarArchivosEfectivo ? { aplicar_archivos: true } : {}),
        ...(conversacionId !== null ? { conversacion_id: conversacionId } : {}),
        ...(sistemaPrompt.trim() ? { sistema_prompt: sistemaPrompt.trim() } : {}),
        ...(adjunto ? { adjunto_nombre: adjunto.nombre, adjunto_contenido: adjunto.contenido } : {}),
      });
      if (adjunto) setAdjunto(null);

      if (!resultado.ok) {
        setMensajes((previos) => [
          ...previos,
          {
            id: crearIdMensaje(),
            autor: "asistente",
            texto: resultado.error,
            hora: horaActual(),
            ok: false,
            accion: "consulta",
            datos: null,
            sugerencias: ["/proveedores", "/auditar"],
            error: true,
          },
        ]);
        return;
      }

      const resp = resultado.datos;
      if (resp.motivo_modelo) {
        setMotivoModelo(resp.motivo_modelo);
      }
      if (resp.conversacion_id !== undefined) {
        setConversacionId(resp.conversacion_id);
        void refrescarConversaciones();
      }
      setMensajes((previos) => [
        ...previos,
        {
          id: crearIdMensaje(),
          autor: "asistente",
          texto:
            resp.respuesta ||
            (resp.ok
              ? "Acción completada correctamente."
              : "No se pudo completar la acción solicitada."),
          hora: horaActual(),
          ok: resp.ok,
          accion: resp.accion,
          datos: resp.datos,
          sugerencias: resp.sugerencias,
          error: !resp.ok,
        },
      ]);
    } finally {
      setEnviando(false);
    }
  }

  function ejecutarPlanConSwarm(objetivo: string) {
    if (enviando) return;
    setPlanificarPrimero(false);
    setUsarSwarm(true);
    void enviarMensaje(objetivo, {
      modoForzado: "swarm",
      ejecutarSwarmIaForzado: true,
    });
  }

  function manejarTeclaCaja(evento: KeyboardEvent<HTMLTextAreaElement>) {
    if (evento.key === "Enter" && !evento.shiftKey) {
      evento.preventDefault();
      void enviarMensaje();
    }
  }

  function limpiarChat() {
    if (enviando) return;
    setConversacionId(null);
    setMensajes([crearMensajeBienvenida()]);
    setEntrada("");
    setAdjunto(null);
    setPlanRefinado(null);
  }

  async function manejarRefinarPrompt() {
    const limpio = entrada.trim();
    if (!limpio || enviando || refinando) return;
    setRefinando(true);
    setErrorRuta(null);
    try {
      const res = await refinarPromptChat({
        prompt: limpio,
        ruta_app: rutaApp.trim() || undefined,
      });
      if (!res.ok) {
        setErrorRuta(res.error);
        return;
      }
      setPlanRefinado(res.datos);
      setPromptEditado(res.datos.prompt_refinado);
    } finally {
      setRefinando(false);
    }
  }

  async function manejarVerificarMensaje(msgId: string, respuestaTexto: string) {
    if (verificandoId || !respuestaTexto.trim()) return;
    const idx = mensajes.findIndex((m) => m.id === msgId);
    let promptPrevio = "Consulta en chat";
    for (let i = idx - 1; i >= 0; i -= 1) {
      if (mensajes[i].autor === "usuario") {
        promptPrevio = mensajes[i].texto;
        break;
      }
    }
    setVerificandoId(msgId);
    try {
      const res = await verificarRespuestaChat({
        prompt: promptPrevio,
        respuesta: respuestaTexto,
        proveedor_origen: proveedor,
      });
      const verificacion: RespuestaVerificarCruzada = res.ok
        ? res.datos
        : { ok: false, verificador: "nube", veredicto: "error", error: res.error };
      setMensajes((prev) =>
        prev.map((m) => (m.id === msgId ? { ...m, verificacion } : m))
      );
    } finally {
      setVerificandoId(null);
    }
  }

  return (
    <div className="chat-contenedor panel-oscuro">
      <div className="chat-barra-superior">
        <div className="chat-controles-config">
          <label className="chat-control-inline">
            <span className="campo-etiqueta">Modelo IA</span>
            <select
              className="campo-select chat-select-proveedor"
              value={valorSelectorModelo}
              disabled={enviando}
              onChange={(e) => manejarSelectorModeloUnificado(e.target.value)}
            >
              <option value="auto">Automático (según tarea)</option>
              {modelosOllama.map((m) => (
                <option key={m.nombre} value={`ollama:${m.nombre}`}>
                  Ollama · {m.nombre}
                </option>
              ))}
              <option value="gemini">Gemini (Nube)</option>
              <option value="claude">Claude (Nube)</option>
            </select>
          </label>

          <div className="chat-control-inline chat-control-ruta">
            <span className="campo-etiqueta">Proyecto objetivo</span>
            <div style={{ display: "flex", gap: 6, alignItems: "center", flexWrap: "wrap" }}>
              <button
                type="button"
                className="boton-secundario"
                disabled={enviando || eligiendoCarpeta}
                onClick={() => void manejarElegirCarpeta()}
              >
                <FolderOpen size={14} />
                <span>{eligiendoCarpeta ? "Abriendo..." : "Elegir carpeta"}</span>
              </button>
              <span className="celda-mono" style={{ fontSize: 12 }}>
                {rutaApp.trim() || "Map_Studio (actual)"}
              </span>
              {tieneRutaObjetivo && (
                <button
                  type="button"
                  className="boton-secundario"
                  style={{ padding: "3px 6px" }}
                  title="Volver al proyecto Map_Studio"
                  aria-label="Limpiar carpeta seleccionada"
                  disabled={enviando}
                  onClick={limpiarRutaProyecto}
                >
                  <X size={12} />
                </button>
              )}
            </div>
          </div>

          <div className="chat-control-inline">
            <span className="campo-etiqueta">Opciones combinables</span>
            <div className="chat-modos-fila">
              <div
                className="chat-modos-grupo"
                role="group"
                aria-label="Opciones combinables del chat"
              >
                <button
                  type="button"
                  className={`chat-modo-pill modo-agente ${usarHerramientas ? "activo" : ""}`}
                  aria-pressed={usarHerramientas}
                  title="Permite leer/editar archivos con diff y confirmación"
                  disabled={enviando}
                  onClick={() => setUsarHerramientas((v) => !v)}
                >
                  <Zap size={13} />
                  <span>Herramientas / Diff</span>
                </button>
                <button
                  type="button"
                  className={`chat-modo-pill modo-plan ${planificarPrimero ? "activo" : ""}`}
                  aria-pressed={planificarPrimero}
                  title="Refina el prompt y arma un plan seco antes de ejecutar"
                  disabled={enviando}
                  onClick={() => setPlanificarPrimero((v) => !v)}
                >
                  <ClipboardList size={13} />
                  <span>Planificar primero</span>
                </button>
                <button
                  type="button"
                  className={`chat-modo-pill modo-swarm ${usarSwarm ? "activo" : ""}`}
                  aria-pressed={usarSwarm}
                  title="Divide la tarea en múltiples agentes (/swarm)"
                  disabled={enviando}
                  onClick={() => setUsarSwarm((v) => !v)}
                >
                  <Network size={13} />
                  <span>Multi-agente /swarm</span>
                </button>
              </div>

              {usarSwarm && tieneRutaObjetivo && (
                <button
                  type="button"
                  className={`chat-toggle-archivos ${aplicarArchivos ? "activo" : ""}`}
                  aria-pressed={aplicarArchivos}
                  title="Permite que los workers escriban archivos reales dentro de la ruta objetivo"
                  disabled={enviando}
                  onClick={() => setAplicarArchivos((prev) => !prev)}
                >
                  <FilePenLine size={13} />
                  <span>Escribir archivos</span>
                </button>
              )}
            </div>
          </div>
        </div>

        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          <button
            type="button"
            className={`boton-secundario ${mostrarAjustes ? "activo" : ""}`}
            disabled={enviando}
            onClick={() => setMostrarAjustes((v) => !v)}
          >
            <Settings size={14} />
            <span>Ajustes</span>
          </button>
          <button
            type="button"
            className="boton-secundario"
            disabled={enviando}
            onClick={limpiarChat}
          >
            <MessageSquarePlus size={14} />
            <span>Nuevo chat</span>
          </button>
        </div>
      </div>

      {(motivoModelo || errorRuta) && (
        <div
          style={{
            padding: "6px 14px",
            borderBottom: "var(--borde-oscuro)",
            display: "flex",
            justifyContent: "space-between",
            gap: 12,
            flexWrap: "wrap",
            fontSize: 12,
          }}
        >
          {motivoModelo && <span className="ayuda-campo" style={{ margin: 0 }}>{motivoModelo}</span>}
          {errorRuta && (
            <span role="alert" style={{ color: "#f87171", fontWeight: 500 }}>
              {errorRuta}
            </span>
          )}
        </div>
      )}

      {conversaciones.length > 0 && (
        <div
          className="chat-chips-rapidos"
          aria-label="Historial de conversaciones"
          style={{ padding: "8px 14px", borderBottom: "var(--borde-oscuro)" }}
        >
          <span className="etiqueta-item" style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
            <History size={12} /> Historial:
          </span>
          {conversaciones.slice(0, 8).map((conv) => (
            <span
              key={conv.id}
              style={{ display: "inline-flex", alignItems: "center", gap: 4 }}
            >
              <button
                type="button"
                className={`chip-accion-rapida ${conversacionId === conv.id ? "destacada" : ""}`}
                onClick={() => void cargarConversacion(conv.id)}
              >
                <span>{conv.titulo.slice(0, 32)}</span>
              </button>
              <button
                type="button"
                className="boton-secundario"
                style={{ padding: "3px 6px" }}
                title="Eliminar conversación"
                aria-label={`Eliminar ${conv.titulo}`}
                disabled={borrandoConvId !== null}
                onClick={() => void borrarConversacionActual(conv.id)}
              >
                <Trash2 size={12} />
              </button>
            </span>
          ))}
          <button
            type="button"
            className="boton-secundario"
            style={{ padding: "3px 8px", marginLeft: "auto" }}
            disabled={borrandoConvId !== null || enviando}
            onClick={() => void vaciarHistorialChat()}
          >
            <Trash2 size={12} />
            <span>{borrandoConvId === "todas" ? "Vaciando…" : "Vaciar historial"}</span>
          </button>
        </div>
      )}

      {mostrarAjustes && (
        <div
          style={{
            padding: "12px 14px",
            borderBottom: "var(--borde-oscuro)",
            display: "flex",
            flexDirection: "column",
            gap: 12,
            maxHeight: "55vh",
            overflowY: "auto",
          }}
        >
          <div>
            <label className="campo-etiqueta" htmlFor="chat-sistema-prompt">
              Instrucción de sistema / Skill para esta conversación
            </label>
            <input
              id="chat-sistema-prompt"
              type="text"
              className="campo-entrada"
              value={sistemaPrompt}
              placeholder="Ej. Responde como arquitecto Python/React estricto, sin dependencias extra."
              onChange={(e) => setSistemaPrompt(e.target.value)}
            />
          </div>
          <MotoresMcp />
        </div>
      )}

      <div className="chat-hilo" role="log" aria-live="polite" aria-label="Conversación del chat automático">
        {mensajes.map((msg) => {
          const esUsuario = msg.autor === "usuario";
          const etiquetaAccion = msg.accion
            ? ETIQUETA_ACCION[msg.accion] ?? msg.accion
            : null;

          return (
            <article
              key={msg.id}
              className={`chat-mensaje ${esUsuario ? "es-usuario" : "es-asistente"}`}
            >
              <div className="chat-avatar" aria-hidden="true">
                {esUsuario ? <User size={15} /> : <Bot size={15} />}
              </div>

              <div
                className={`chat-burbuja ${esUsuario ? "burbuja-usuario" : "burbuja-asistente"} ${
                  msg.error ? "burbuja-error" : ""
                }`}
              >
                <div className="chat-burbuja-meta">
                  <strong>{esUsuario ? "Tú" : "Map_Studio"}</strong>
                  <div className="chat-meta-derecha">
                    {!esUsuario && etiquetaAccion && (
                      <span className="etiqueta-item chat-badge-accion">
                        {etiquetaAccion}
                      </span>
                    )}
                    <span className="chat-hora">{msg.hora}</span>
                  </div>
                </div>

                {esUsuario ? (
                  <p className="chat-texto bloque-texto">{msg.texto}</p>
                ) : (
                  <MarkdownChat texto={msg.texto} />
                )}

                {!esUsuario && msg.herramientas && msg.herramientas.length > 0 && (
                  <div className="chat-subseccion" style={{ marginTop: 8 }}>
                    {msg.herramientas.map((h, i) => (
                      <details key={`${h.nombre}-${i}`} className={`check-item ${h.resultado.ok !== false ? "check-ok" : "check-error"}`}>
                        <summary className="check-cabecera">
                          <span className="check-estado-nombre">
                            <code>{h.nombre}</code>
                            <span className="etiqueta-item">
                              {h.resultado.ok !== false ? "Ejecutada" : "Error"}
                            </span>
                          </span>
                        </summary>
                        <div className="check-detalle">
                          <pre className="bloque-codigo bloque-texto">
                            {JSON.stringify({ argumentos: h.argumentos, resultado: h.resultado }, null, 2)}
                          </pre>
                        </div>
                      </details>
                    ))}
                  </div>
                )}

                {!esUsuario && msg.accion && msg.datos && (
                  <BloqueDatosAsistente
                    accion={msg.accion}
                    datos={msg.datos}
                    enviando={enviando}
                    onEjecutarPlan={ejecutarPlanConSwarm}
                  />
                )}

                {!esUsuario && msg.sugerencias && msg.sugerencias.length > 0 && (
                  <div className="chat-sugerencias">
                    {msg.sugerencias.map((sugerencia) => (
                      <button
                        key={sugerencia}
                        type="button"
                        className="chip-sugerencia"
                        disabled={enviando}
                        onClick={() => void enviarMensaje(sugerencia)}
                      >
                        <Sparkles size={12} />
                        <span>{sugerencia}</span>
                      </button>
                    ))}
                  </div>
                )}

                {!esUsuario && msg.accion !== "bienvenida" && msg.texto.trim() && (
                  <div style={{ marginTop: 8, display: "flex", flexDirection: "column", gap: 6 }}>
                    <div>
                      <button
                        type="button"
                        className="boton-secundario"
                        style={{ padding: "4px 8px", fontSize: 12 }}
                        disabled={verificandoId !== null}
                        onClick={() => void manejarVerificarMensaje(msg.id, msg.texto)}
                      >
                        <ShieldCheck size={12} />
                        <span>
                          {verificandoId === msg.id ? "Verificando en nube…" : "Verificar en nube"}
                        </span>
                      </button>
                    </div>
                    {msg.verificacion && (
                      <div
                        className={`aviso ${msg.verificacion.ok ? "aviso-info" : "aviso-alerta"}`}
                        style={{ fontSize: 12 }}
                      >
                        <strong>
                          Verificación ({msg.verificacion.verificador} · {msg.verificacion.veredicto}):
                        </strong>{" "}
                        {msg.verificacion.ok
                          ? msg.verificacion.analisis
                          : msg.verificacion.error}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </article>
          );
        })}

        {confirmacionPendiente && (
          <div className="chat-mensaje es-asistente">
            <div className="chat-avatar" aria-hidden="true">
              <ShieldCheck size={15} />
            </div>
            <div className="chat-burbuja burbuja-asistente" role="alertdialog" aria-label="Confirmar acción del agente">
              <p className="chat-texto" style={{ margin: "0 0 8px" }}>
                El agente solicita permiso para ejecutar <code>{confirmacionPendiente.nombre}</code>
                {confirmacionPendiente.ruta ? (
                  <>
                    {" "}
                    sobre <code>{confirmacionPendiente.ruta}</code>
                  </>
                ) : null}
                :
              </p>
              {confirmacionPendiente.diff ? (
                <pre
                  className="bloque-codigo"
                  style={{ marginBottom: 10, maxHeight: 260, overflowY: "auto", fontSize: 12 }}
                >
                  {confirmacionPendiente.diff.split("\n").map((linea, idx) => {
                    const color = linea.startsWith("+") && !linea.startsWith("+++")
                      ? "#4ade80"
                      : linea.startsWith("-") && !linea.startsWith("---")
                        ? "#f87171"
                        : linea.startsWith("@@")
                          ? "#60a5fa"
                          : "inherit";
                    return (
                      <div key={idx} style={{ color }}>
                        {linea || " "}
                      </div>
                    );
                  })}
                </pre>
              ) : (
                <pre className="bloque-codigo" style={{ marginBottom: 10 }}>
                  {JSON.stringify(confirmacionPendiente.argumentos, null, 2)}
                </pre>
              )}
              <div style={{ display: "flex", gap: 8 }}>
                <button
                  type="button"
                  className="boton-primario"
                  onClick={async () => {
                    const id = confirmacionPendiente.id;
                    setConfirmacionPendiente(null);
                    await responderConfirmacionChat(id, true);
                  }}
                >
                  <CheckCircle2 size={14} />
                  <span>{confirmacionPendiente.diff ? "Aplicar cambio" : "Aprobar"}</span>
                </button>
                <button
                  type="button"
                  className="boton-secundario"
                  onClick={async () => {
                    const id = confirmacionPendiente.id;
                    setConfirmacionPendiente(null);
                    await responderConfirmacionChat(id, false);
                  }}
                >
                  <XCircle size={14} />
                  <span>Rechazar</span>
                </button>
              </div>
            </div>
          </div>
        )}

        {enviando && (
          <div className="chat-mensaje es-asistente">
            <div className="chat-avatar" aria-hidden="true">
              <Bot size={15} />
            </div>
            <div className="chat-burbuja burbuja-asistente chat-burbuja-cargando">
              <Loader2 size={15} className="icono-girando" />
              <span>
                {planificarPrimero
                  ? "Refinando / planeando..."
                  : usarSwarm
                    ? "Ejecutando Modo /swarm en paralelo..."
                    : `Ejecutando solicitud con ${proveedor}...`}
              </span>
            </div>
          </div>
        )}

        <div ref={finHiloRef} />
      </div>

      <div className="chat-pie">
        {planRefinado && (
          <div
            className="ref-tarjeta"
            style={{ marginBottom: 10, padding: 12, borderColor: "var(--acento, #206FE3)" }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
              <strong>Prompt refinado y Plan a secas</strong>
              <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                <span className="etiqueta-item">
                  Riesgo {planRefinado.enrutamiento.nivel_riesgo} · Recomendado: {planRefinado.enrutamiento.proveedor_recomendado}
                </span>
                <button
                  type="button"
                  className="boton-secundario"
                  style={{ padding: "3px 6px" }}
                  aria-label="Cerrar plan refinado"
                  onClick={() => setPlanRefinado(null)}
                >
                  <X size={12} />
                </button>
              </div>
            </div>
            <p className="ayuda-campo" style={{ margin: "4px 0" }}>
              {planRefinado.enrutamiento.motivo}
            </p>
            <textarea
              className="campo-area"
              rows={3}
              value={promptEditado}
              onChange={(e) => setPromptEditado(e.target.value)}
            />
            {planRefinado.redundancias_detectadas.length > 0 && (
              <div style={{ fontSize: 12 }}>
                <strong>Repeticiones / sobrante:</strong> {planRefinado.redundancias_detectadas.join(" · ")}
              </div>
            )}
            {planRefinado.preguntas.length > 0 && (
              <div style={{ fontSize: 12 }}>
                <strong>Preguntas antes de ejecutar:</strong>
                <ul style={{ margin: "4px 0 0 18px", padding: 0 }}>
                  {planRefinado.preguntas.map((q, i) => (
                    <li key={i}>{q}</li>
                  ))}
                </ul>
              </div>
            )}
            {planRefinado.plan_seco.length > 0 && (
              <div style={{ fontSize: 12 }}>
                <strong>Plan a secas (sin ejecutar):</strong>
                <ol style={{ margin: "4px 0 0 18px", padding: 0 }}>
                  {planRefinado.plan_seco.map((p, i) => (
                    <li key={i}>{p}</li>
                  ))}
                </ol>
              </div>
            )}
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 6 }}>
              <button
                type="button"
                className="boton-primario"
                disabled={enviando || !promptEditado.trim()}
                onClick={() => {
                  const provRec = planRefinado.enrutamiento.proveedor_recomendado;
                  if (provRec === "ollama" || provRec === "gemini" || provRec === "claude") {
                    cambiarProveedor(provRec);
                  }
                  const texto = promptEditado;
                  setPlanRefinado(null);
                  void enviarMensaje(texto);
                }}
              >
                <Play size={14} />
                <span>Ejecutar con {planRefinado.enrutamiento.proveedor_recomendado}</span>
              </button>
              <button
                type="button"
                className="boton-secundario"
                onClick={() => {
                  setEntrada(promptEditado);
                  setPlanRefinado(null);
                }}
              >
                <span>Copiar al cuadro de texto</span>
              </button>
            </div>
          </div>
        )}

        <div className="chat-chips-rapidos" aria-label="Acciones rápidas de 1 clic">
          {ACCIONES_RAPIDAS.map((accion) => {
            const Icono = accion.icono;
            return (
              <button
                key={accion.comando}
                type="button"
                className={`chip-accion-rapida ${accion.destacada ? "destacada" : ""}`}
                disabled={enviando}
                onClick={() => void enviarMensaje(accion.comando)}
              >
                <Icono size={13} />
                <span>{accion.etiqueta}</span>
                <span className="celda-mono">{accion.comando}</span>
              </button>
            );
          })}
        </div>

        <form
          className="chat-caja-envio"
          onSubmit={(e) => {
            e.preventDefault();
            void enviarMensaje();
          }}
        >
          <input
            ref={inputArchivoRef}
            type="file"
            accept=".py,.ts,.tsx,.js,.jsx,.json,.md,.css,.html,.txt,.sql"
            style={{ display: "none" }}
            onChange={manejarAdjunto}
          />
          <button
            type="button"
            className="boton-secundario"
            title="Adjuntar archivo de código o texto (máx 64 KB)"
            disabled={enviando}
            onClick={() => inputArchivoRef.current?.click()}
          >
            <Paperclip size={15} />
          </button>
          {adjunto && (
            <span className="etiqueta-item" style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
              <span>{adjunto.nombre}</span>
              <button
                type="button"
                aria-label="Quitar adjunto"
                onClick={() => setAdjunto(null)}
                style={{ background: "none", border: "none", color: "inherit", cursor: "pointer", padding: 0 }}
              >
                <X size={12} />
              </button>
            </span>
          )}
          <textarea
            className="campo-area chat-textarea"
            rows={2}
            value={entrada}
            disabled={enviando}
            placeholder="Escribe una orden o comando (/auto_mejora, /auto, /auditar, /swarm, /proveedores)... Enter para enviar, Shift+Enter para salto de línea"
            onChange={(e) => setEntrada(e.target.value)}
            onKeyDown={manejarTeclaCaja}
          />
          <button
            type="button"
            className="boton-secundario"
            disabled={enviando || refinando || !entrada.trim()}
            onClick={() => void manejarRefinarPrompt()}
          >
            {refinando ? <Loader2 size={15} className="icono-girando" /> : <ClipboardList size={15} />}
            <span>{refinando ? "Refinando…" : "Refinar y planear"}</span>
          </button>
          <button
            type="submit"
            className="boton-primario chat-boton-enviar"
            disabled={enviando || !entrada.trim()}
          >
            {enviando ? (
              <>
                <Loader2 size={15} className="icono-girando" />
                <span>Ejecutando...</span>
              </>
            ) : (
              <>
                <Send size={15} />
                <span>Enviar</span>
              </>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}
