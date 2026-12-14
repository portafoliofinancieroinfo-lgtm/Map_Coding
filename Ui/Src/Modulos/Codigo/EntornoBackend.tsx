import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Columns3,
  Copy,
  Cpu,
  Database,
  FolderOpen,
  GitMerge,
  Globe,
  KeyRound,
  RefreshCw,
  Scissors,
  Server,
  ShieldCheck,
  Sparkles,
  Table2,
  Terminal,
  Wrench,
  XCircle,
} from "lucide-react";
import {
  analizarLimpiezaApiBackend,
  auditarBasesDatosBackend,
  elegirCarpetaSistema,
  optimizarBaseDatosBackend,
} from "../../Base/api";
import { Aviso, Ayuda, Paso } from "../../Base/componentes";
import type {
  RespuestaAuditoriaBd,
  RespuestaLimpiarApi,
  RespuestaOptimizarBd,
} from "../../Base/tipos";

interface ColumnaSqlite {
  nombre: string;
  tipo?: string;
  pk?: boolean;
}

interface TablaSqlite {
  nombre: string;
  filas: number;
  columnas: Array<string | ColumnaSqlite>;
}

interface RespuestaBd {
  ruta_bd?: string;
  motor?: string;
  tamano_bytes?: number;
  tablas?: TablaSqlite[];
  total_tablas?: number;
}

interface EstadoHerramienta {
  nombre?: string;
  disponible: boolean;
  version?: string | null;
  ruta?: string | null;
}

interface EstadoVariableEnv {
  nombre: string;
  configurada: boolean;
}

interface RespuestaEntorno {
  python?: string | { version?: string; ejecutable?: string };
  so?: string | { sistema?: string; version?: string; arquitectura?: string };
  gpu_activa?: boolean | { disponible?: boolean; nombre?: string; detalle?: string };
  herramientas?: Record<string, boolean | EstadoHerramienta> | EstadoHerramienta[];
  variables_env?: Record<string, boolean> | EstadoVariableEnv[];
  variables?: Record<string, boolean> | EstadoVariableEnv[];
}

const HERRAMIENTAS_ESPERADAS = [
  "ffmpeg",
  "playwright",
  "node",
  "npm",
  "git",
] as const;

const VARIABLES_ENV_ESPERADAS = [
  "META_ACCESS_TOKEN",
  "META_PAGE_ID",
  "META_IG_USER_ID",
  "WA_PHONE_NUMBER_ID",
  "WA_DESTINO_DEFAULT",
  "YOUTUBE_ACCESS_TOKEN",
  "TIKTOK_ACCESS_TOKEN",
  "GEMINI_API_KEY",
  "ANTHROPIC_API_KEY",
  "N8N_WEBHOOK_URL",
] as const;

function formatearTamano(bytes?: number): string {
  if (typeof bytes !== "number" || Number.isNaN(bytes) || bytes < 0) return "";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function normalizarColumna(col: string | ColumnaSqlite): ColumnaSqlite {
  if (typeof col === "string") {
    return { nombre: col };
  }
  return col;
}

function normalizarHerramientas(
  entrada?: RespuestaEntorno["herramientas"]
): Array<{ nombre: string; disponible: boolean; version?: string | null }> {
  const mapa = new Map<string, { disponible: boolean; version?: string | null }>();

  for (const nombre of HERRAMIENTAS_ESPERADAS) {
    mapa.set(nombre, { disponible: false });
  }

  if (Array.isArray(entrada)) {
    for (const item of entrada) {
      if (item.nombre) {
        mapa.set(item.nombre, {
          disponible: Boolean(item.disponible),
          version: item.version,
        });
      }
    }
  } else if (entrada && typeof entrada === "object") {
    for (const [clave, valor] of Object.entries(entrada)) {
      if (typeof valor === "boolean") {
        mapa.set(clave, { disponible: valor });
      } else if (valor && typeof valor === "object") {
        mapa.set(valor.nombre || clave, {
          disponible: Boolean(valor.disponible),
          version: valor.version,
        });
      }
    }
  }

  return Array.from(mapa.entries()).map(([nombre, estado]) => ({
    nombre,
    disponible: estado.disponible,
    version: estado.version,
  }));
}

function normalizarVariablesEnv(
  entorno: RespuestaEntorno | null
): EstadoVariableEnv[] {
  const mapa = new Map<string, boolean>();
  for (const nombre of VARIABLES_ENV_ESPERADAS) {
    mapa.set(nombre, false);
  }

  const fuente = entorno?.variables_env ?? entorno?.variables;
  if (Array.isArray(fuente)) {
    for (const item of fuente) {
      if (item.nombre) {
        mapa.set(item.nombre, Boolean(item.configurada));
      }
    }
  } else if (fuente && typeof fuente === "object") {
    for (const [clave, valor] of Object.entries(fuente)) {
      mapa.set(clave, Boolean(valor));
    }
  }

  return Array.from(mapa.entries()).map(([nombre, configurada]) => ({
    nombre,
    configurada,
  }));
}

function textoPython(python: RespuestaEntorno["python"]): string {
  if (!python) return "No reportado";
  if (typeof python === "string") return python;
  return python.version || python.ejecutable || "Disponible";
}

function textoSo(so: RespuestaEntorno["so"]): string {
  if (!so) return "No reportado";
  if (typeof so === "string") return so;
  return [so.sistema, so.version, so.arquitectura].filter(Boolean).join(" ") || "Desconocido";
}

function estadoGpu(gpu: RespuestaEntorno["gpu_activa"]): {
  activa: boolean;
  detalle: string;
} {
  if (typeof gpu === "boolean") {
    return {
      activa: gpu,
      detalle: gpu ? "Activa" : "No detectada (CPU)",
    };
  }
  if (gpu && typeof gpu === "object") {
    const activa = Boolean(gpu.disponible);
    return {
      activa,
      detalle: gpu.nombre || gpu.detalle || (activa ? "Activa" : "No detectada (CPU)"),
    };
  }
  return { activa: false, detalle: "No reportada" };
}

export function EntornoBackend() {
  // 1. Inspector SQLite
  const [bd, setBd] = useState<RespuestaBd | null>(null);
  const [cargandoBd, setCargandoBd] = useState(false);
  const [errorBd, setErrorBd] = useState<string | null>(null);

  // 2. Auditoría, Poda/Fusión, Optimización y Referencias de BD
  const [rutaAuditoria, setRutaAuditoria] = useState("");
  const [auditoriaBd, setAuditoriaBd] = useState<RespuestaAuditoriaBd | null>(null);
  const [cargandoAuditoria, setCargandoAuditoria] = useState(false);
  const [errorAuditoria, setErrorAuditoria] = useState<string | null>(null);
  const [optimizandoRuta, setOptimizandoRuta] = useState<string | null>(null);
  const [confirmandoRuta, setConfirmandoRuta] = useState<string | null>(null);
  const [resultadoOptimizar, setResultadoOptimizar] = useState<RespuestaOptimizarBd | null>(null);
  const [errorOptimizar, setErrorOptimizar] = useState<string | null>(null);

  // 3. Limpiador de API (internas, SDKs, variables y externas)
  const [limpiezaApi, setLimpiezaApi] = useState<RespuestaLimpiarApi | null>(null);
  const [cargandoLimpiezaApi, setCargandoLimpiezaApi] = useState(false);
  const [errorLimpiezaApi, setErrorLimpiezaApi] = useState<string | null>(null);
  const [planApiCopiado, setPlanApiCopiado] = useState(false);

  // 4. Diagnóstico técnico de entorno
  const [entorno, setEntorno] = useState<RespuestaEntorno | null>(null);
  const [cargandoEntorno, setCargandoEntorno] = useState(false);
  const [errorEntorno, setErrorEntorno] = useState<string | null>(null);

  const cargarBd = useCallback(async () => {
    setCargandoBd(true);
    setErrorBd(null);
    try {
      const res = await fetch("/api/backend/bd");
      if (!res.ok) {
        throw new Error(`HTTP ${res.status} al consultar /api/backend/bd`);
      }
      const datos = (await res.json()) as RespuestaBd;
      setBd(datos);
    } catch (err) {
      setErrorBd(
        err instanceof Error
          ? err.message
          : "No se pudo obtener la inspección de SQLite."
      );
    } finally {
      setCargandoBd(false);
    }
  }, []);

  const cargarAuditoriaBd = useCallback(async (rutaObjetivo?: string) => {
    setCargandoAuditoria(true);
    setErrorAuditoria(null);
    const res = await auditarBasesDatosBackend(rutaObjetivo);
    if (res.ok) {
      setAuditoriaBd(res.datos);
    } else {
      setErrorAuditoria(res.error);
    }
    setCargandoAuditoria(false);
  }, []);

  const elegirCarpetaAuditoria = useCallback(async () => {
    const res = await elegirCarpetaSistema(rutaAuditoria);
    if (res.ok && res.datos.ruta) {
      setRutaAuditoria(res.datos.ruta);
      void cargarAuditoriaBd(res.datos.ruta);
    }
  }, [rutaAuditoria, cargarAuditoriaBd]);

  const ejecutarOptimizacion = useCallback(
    async (rutaBd: string, aplicar: boolean) => {
      setOptimizandoRuta(rutaBd);
      setErrorOptimizar(null);
      const res = await optimizarBaseDatosBackend(rutaBd, aplicar);
      if (res.ok) {
        setResultadoOptimizar(res.datos);
        if (aplicar) {
          setConfirmandoRuta(null);
          void cargarAuditoriaBd(rutaAuditoria);
          void cargarBd();
        }
      } else {
        setErrorOptimizar(res.error);
      }
      setOptimizandoRuta(null);
    },
    [cargarAuditoriaBd, cargarBd, rutaAuditoria]
  );

  const cargarLimpiezaApi = useCallback(async (rutaObjetivo?: string) => {
    setCargandoLimpiezaApi(true);
    setErrorLimpiezaApi(null);
    const res = await analizarLimpiezaApiBackend(rutaObjetivo);
    if (res.ok) {
      setLimpiezaApi(res.datos);
    } else {
      setErrorLimpiezaApi(res.error);
    }
    setCargandoLimpiezaApi(false);
  }, []);

  const copiarPlanLimpiezaApi = useCallback(async () => {
    if (!limpiezaApi?.texto_para_ia) return;
    try {
      await navigator.clipboard.writeText(limpiezaApi.texto_para_ia);
      setPlanApiCopiado(true);
      setTimeout(() => setPlanApiCopiado(false), 2000);
    } catch {
      setErrorLimpiezaApi("No se pudo copiar el plan al portapapeles.");
    }
  }, [limpiezaApi]);

  const cargarEntorno = useCallback(async () => {
    setCargandoEntorno(true);
    setErrorEntorno(null);
    try {
      const res = await fetch("/api/backend/entorno");
      if (!res.ok) {
        throw new Error(`HTTP ${res.status} al consultar /api/backend/entorno`);
      }
      const datos = (await res.json()) as RespuestaEntorno;
      setEntorno(datos);
    } catch (err) {
      setErrorEntorno(
        err instanceof Error
          ? err.message
          : "No se pudo obtener el diagnóstico del entorno."
      );
    } finally {
      setCargandoEntorno(false);
    }
  }, []);

  useEffect(() => {
    void cargarBd();
    void cargarAuditoriaBd();
    void cargarEntorno();
  }, [cargarBd, cargarAuditoriaBd, cargarEntorno]);

  const tablas = bd?.tablas ?? [];
  const herramientas = normalizarHerramientas(entorno?.herramientas);
  const variablesEnv = normalizarVariablesEnv(entorno);
  const gpu = estadoGpu(entorno?.gpu_activa);

  return (
    <div className="modulo-columna">
      {/* 1. Inspector SQLite */}
      <Paso
        numero={1}
        titulo="Inspector SQLite"
        ayuda="Estructura viva de las tablas locales, conteo de registros y columnas detectadas."
      >
        <div className="e-659e26">
          <div className="e-015a5e">
            <Database size={16} />
            <span className="ayuda-campo e-116966">
              {bd?.ruta_bd ? `Base: ${bd.ruta_bd}` : "Base de datos SQLite local"}
              {typeof bd?.tamano_bytes === "number"
                ? ` (${formatearTamano(bd.tamano_bytes)})`
                : ""}
            </span>
          </div>
          <button
            type="button"
            className="boton-secundario"
            onClick={() => void cargarBd()}
            disabled={cargandoBd}
          >
            <RefreshCw size={15} />
            {cargandoBd ? "Actualizando..." : "Actualizar tablas"}
          </button>
        </div>

        {errorBd && <Aviso tipo="alerta">{errorBd}</Aviso>}

        {!errorBd && tablas.length === 0 && !cargandoBd && (
          <Ayuda>No se encontraron tablas en la base de datos.</Ayuda>
        )}

        {tablas.length > 0 && (
          <div className="grid-mejoras">
            {tablas.map((tabla) => (
              <article key={tabla.nombre} className="tarjeta-mejora">
                <div className="tarjeta-mejora-cabecera">
                  <strong className="e-915275">
                    <Table2 size={15} />
                    {tabla.nombre}
                  </strong>
                  <span className="etiqueta-item">
                    {tabla.filas} {tabla.filas === 1 ? "fila" : "filas"}
                  </span>
                </div>
                <div className="e-b1d66d">
                  <Columns3 size={13} />
                  <span className="ayuda-campo e-116966">
                    Columnas ({tabla.columnas.length})
                  </span>
                </div>
                <div className="etiqueta-lista">
                  {tabla.columnas.map((colRaw, idx) => {
                    const col = normalizarColumna(colRaw);
                    return (
                      <span
                        key={`${tabla.nombre}-${col.nombre}-${idx}`}
                        className="etiqueta-item"
                      >
                        {col.nombre}
                        {col.tipo ? `: ${col.tipo}` : ""}
                      </span>
                    );
                  })}
                </div>
              </article>
            ))}
          </div>
        )}
      </Paso>

      {/* 2. Auditoría, Poda/Fusión, Optimización y Referencias de BD */}
      <Paso
        numero={2}
        titulo="Auditoría, Poda/Fusión, Optimización y Referencias de BD"
        ayuda="Verifica si el backend usa una sola BD consistente, detecta tablas duplicadas o huérfanas, propone un plan seguro de poda/fusión y optimiza SQLite con respaldo .bak."
      >
        <div className="campo-grupo">
          <label htmlFor="ruta-auditoria-bd" className="campo-etiqueta">
            Carpeta del proyecto a auditar (vacío = proyecto actual)
          </label>
          <div className="e-659e26">
            <input
              id="ruta-auditoria-bd"
              type="text"
              className="campo-entrada"
              value={rutaAuditoria}
              onChange={(e) => setRutaAuditoria(e.target.value)}
              placeholder="Ej. C:\Proyectos\MiApp (dejar vacío para Map_Coding)"
            />
            <button
              type="button"
              className="boton-secundario"
              onClick={() => void elegirCarpetaAuditoria()}
            >
              <FolderOpen size={15} />
              Elegir carpeta
            </button>
            <button
              type="button"
              className="boton-primario"
              onClick={() => void cargarAuditoriaBd(rutaAuditoria)}
              disabled={cargandoAuditoria}
            >
              <RefreshCw size={15} />
              {cargandoAuditoria ? "Auditando..." : "Auditar BD"}
            </button>
          </div>
        </div>

        {errorAuditoria && <Aviso tipo="alerta">{errorAuditoria}</Aviso>}

        {auditoriaBd && (
          <>
            <Aviso tipo={auditoriaBd.usa_bd_unica ? "exito" : "alerta"}>
              <strong>
                {auditoriaBd.usa_bd_unica
                  ? "Fuente Única de Verdad verificada"
                  : "Atención: múltiples bases de datos o rutas detectadas"}
              </strong>{" "}
              — {auditoriaBd.motivo_bd_unica}
            </Aviso>

            <div className="etiqueta-lista e-87c136">
              <span className="etiqueta-item">
                Archivos BD: {auditoriaBd.resumen.total_archivos_bd}
              </span>
              <span className="etiqueta-item">
                Archivos SQL: {auditoriaBd.resumen.total_archivos_sql}
              </span>
              <span className="etiqueta-item">
                Conexiones Back: {auditoriaBd.resumen.total_conexiones}
              </span>
              <span className="etiqueta-item">
                Duplicados: {auditoriaBd.resumen.total_duplicados}
              </span>
              <span className="etiqueta-item">
                Huérfanas: {auditoriaBd.resumen.total_huerfanas}
              </span>
              <span className="etiqueta-item">
                Índices *_id faltantes: {auditoriaBd.resumen.total_indices_faltantes}
              </span>
            </div>

            {/* Bases de datos detectadas + Optimizador SQLite */}
            {auditoriaBd.bases_datos.length > 0 && (
              <div className="campo-grupo e-87c136">
                <span className="campo-etiqueta e-915275">
                  <Wrench size={14} />
                  Bases de datos detectadas y Optimizador SQLite
                </span>
                <div className="grid-mejoras">
                  {auditoriaBd.bases_datos.map((archivoBd) => {
                    const enProceso = optimizandoRuta === archivoBd.ruta_absoluta;
                    const confirmando = confirmandoRuta === archivoBd.ruta_absoluta;
                    return (
                      <article key={archivoBd.ruta_relativa} className="tarjeta-mejora">
                        <div className="tarjeta-mejora-cabecera">
                          <strong className="e-915275">
                            <Database size={15} />
                            {archivoBd.ruta_relativa}
                          </strong>
                          <span className="etiqueta-item">{archivoBd.tamano_texto}</span>
                        </div>
                        <div className="etiqueta-lista">
                          <span className="etiqueta-item">
                            WAL: {archivoBd.salud.journal_mode ?? "desconocido"}
                          </span>
                          <span className="etiqueta-item">
                            Freelist: {archivoBd.salud.freelist_count}
                          </span>
                          <span className="etiqueta-item">
                            Integridad: {archivoBd.salud.integrity_check ?? "n/a"}
                          </span>
                          <span className="etiqueta-item">
                            Tablas: {archivoBd.tablas.length}
                          </span>
                        </div>
                        {archivoBd.salud.alertas.length > 0 && (
                          <p className="ayuda-campo">
                            {archivoBd.salud.alertas.join(" ")}
                          </p>
                        )}
                        <div className="grupo-chips">
                          <button
                            type="button"
                            className="boton-secundario"
                            disabled={enProceso || !archivoBd.es_sqlite_valido}
                            onClick={() =>
                              void ejecutarOptimizacion(archivoBd.ruta_absoluta, false)
                            }
                          >
                            <Sparkles size={14} />
                            {enProceso ? "Analizando..." : "Simular (Dry-run)"}
                          </button>
                          {!confirmando ? (
                            <button
                              type="button"
                              className="boton-primario"
                              disabled={enProceso || !archivoBd.es_sqlite_valido}
                              onClick={() => setConfirmandoRuta(archivoBd.ruta_absoluta)}
                            >
                              <ShieldCheck size={14} />
                              Aplicar optimización
                            </button>
                          ) : (
                            <>
                              <button
                                type="button"
                                className="boton-primario"
                                disabled={enProceso}
                                onClick={() =>
                                  void ejecutarOptimizacion(archivoBd.ruta_absoluta, true)
                                }
                              >
                                Confirmar (.bak + WAL + VACUUM)
                              </button>
                              <button
                                type="button"
                                className="boton-secundario"
                                disabled={enProceso}
                                onClick={() => setConfirmandoRuta(null)}
                              >
                                Cancelar
                              </button>
                            </>
                          )}
                        </div>
                      </article>
                    );
                  })}
                </div>
              </div>
            )}

            {errorOptimizar && <Aviso tipo="alerta">{errorOptimizar}</Aviso>}

            {resultadoOptimizar && (
              <Aviso tipo={resultadoOptimizar.aplicado ? "exito" : "info"}>
                <strong>
                  {resultadoOptimizar.aplicado
                    ? "Optimización aplicada"
                    : "Resultado Dry-run"}
                </strong>
                : {resultadoOptimizar.resumen}
                {resultadoOptimizar.respaldo
                  ? ` | Respaldo: ${resultadoOptimizar.respaldo}`
                  : ""}
                {resultadoOptimizar.acciones_propuestas.length > 0 && (
                  <div className="ayuda-campo">
                    Acciones: {resultadoOptimizar.acciones_propuestas.join(" · ")}
                  </div>
                )}
              </Aviso>
            )}

            {/* Duplicados y Huérfanas */}
            <div className="campo-grupo e-87c136">
              <span className="campo-etiqueta e-915275">
                <AlertTriangle size={14} />
                Tablas duplicadas ({auditoriaBd.tablas_duplicadas.length}) y huérfanas (
                {auditoriaBd.tablas_huerfanas.length})
              </span>
              {auditoriaBd.tablas_duplicadas.length === 0 &&
              auditoriaBd.tablas_huerfanas.length === 0 ? (
                <Ayuda>
                  No se detectaron tablas duplicadas ni huérfanas en este proyecto.
                </Ayuda>
              ) : (
                <div className="grid-mejoras">
                  {auditoriaBd.tablas_duplicadas.map((dup, idx) => (
                    <article
                      key={`dup-${dup.tipo}-${dup.tablas.join("-")}-${idx}`}
                      className="tarjeta-mejora"
                    >
                      <div className="tarjeta-mejora-cabecera">
                        <strong>{dup.tablas.join(" ↔ ")}</strong>
                        <span className="etiqueta-item">Duplicado ({dup.tipo})</span>
                      </div>
                      <p className="ayuda-campo">{dup.motivo}</p>
                      <div className="etiqueta-lista">
                        {dup.fuentes.map((f) => (
                          <span key={f} className="etiqueta-item">
                            {f}
                          </span>
                        ))}
                      </div>
                    </article>
                  ))}
                  {auditoriaBd.tablas_huerfanas.map((huerfana) => (
                    <article
                      key={`huerfana-${huerfana.nombre}`}
                      className="tarjeta-mejora"
                    >
                      <div className="tarjeta-mejora-cabecera">
                        <strong>{huerfana.nombre}</strong>
                        <span className="etiqueta-item">
                          Huérfana · {huerfana.filas} filas
                        </span>
                      </div>
                      <p className="ayuda-campo">{huerfana.motivo}</p>
                      <div className="etiqueta-lista">
                        {huerfana.fuentes.map((f) => (
                          <span key={f} className="etiqueta-item">
                            {f}
                          </span>
                        ))}
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </div>

            {/* Plan de poda y fusión segura */}
            <div className="campo-grupo e-87c136">
              <span className="campo-etiqueta e-915275">
                <GitMerge size={14} />
                Plan de poda y fusión segura ({auditoriaBd.plan_poda_fusion.length})
              </span>
              {auditoriaBd.plan_poda_fusion.length === 0 ? (
                <Ayuda>No hay acciones pendientes en el plan de poda/fusión.</Ayuda>
              ) : (
                <div className="grid-mejoras">
                  {auditoriaBd.plan_poda_fusion.map((accion) => (
                    <article key={accion.id} className="tarjeta-mejora">
                      <div className="tarjeta-mejora-cabecera">
                        <strong>
                          [{accion.id}] {accion.titulo}
                        </strong>
                        <span className="etiqueta-item">
                          Prioridad {accion.prioridad}
                        </span>
                      </div>
                      <p className="ayuda-campo">{accion.descripcion}</p>
                      <pre className="bloque-codigo">{accion.sql_sugerido}</pre>
                    </article>
                  ))}
                </div>
              )}
            </div>

            {/* Referencias curadas de buenas prácticas */}
            <div className="campo-grupo">
              <span className="campo-etiqueta e-915275">
                <BookOpen size={14} />
                Referencias de buenas prácticas de Bases de Datos
              </span>
              <div className="grid-mejoras">
                {auditoriaBd.referencias_buenas_practicas.map((ref) => (
                  <article key={ref.id} className="tarjeta-mejora">
                    <div className="tarjeta-mejora-cabecera">
                      <strong>{ref.titulo}</strong>
                      <span className="etiqueta-item">{ref.categoria}</span>
                    </div>
                    <p className="ayuda-campo">{ref.resumen}</p>
                    <p className="ayuda-campo">
                      <strong>Regla clave:</strong> {ref.regla_clave}
                    </p>
                    <pre className="bloque-codigo">{ref.ejemplo_sql_o_pragma}</pre>
                    <span className="ayuda-campo">{ref.fuente}</span>
                  </article>
                ))}
              </div>
            </div>
          </>
        )}
      </Paso>

      {/* 3. Limpiador de API */}
      <Paso
        numero={3}
        titulo="Limpiador de API"
        ayuda="Detecta rutas duplicadas, huérfanas, llamadas Front rotas, rutas legacy, SDKs o variables de API sin uso y APIs externas dispersas."
      >
        <div className="e-659e26">
          <div className="e-015a5e">
            <Scissors size={16} />
            <span className="ayuda-campo e-116966">
              {rutaAuditoria.trim()
                ? `Proyecto objetivo: ${rutaAuditoria.trim()}`
                : "Usa la carpeta seleccionada arriba o el proyecto actual (Map_Coding)"}
            </span>
          </div>
          <div className="grupo-chips">
            <button
              type="button"
              className="boton-primario"
              onClick={() => void cargarLimpiezaApi(rutaAuditoria)}
              disabled={cargandoLimpiezaApi}
            >
              <RefreshCw size={15} />
              {cargandoLimpiezaApi ? "Analizando APIs..." : "Analizar APIs"}
            </button>
            {limpiezaApi && (
              <button
                type="button"
                className="boton-secundario"
                onClick={() => void copiarPlanLimpiezaApi()}
              >
                <Copy size={15} />
                {planApiCopiado ? "Plan copiado" : "Copiar plan para IA"}
              </button>
            )}
          </div>
        </div>

        {errorLimpiezaApi && <Aviso tipo="alerta">{errorLimpiezaApi}</Aviso>}

        {!limpiezaApi && !cargandoLimpiezaApi && !errorLimpiezaApi && (
          <Ayuda>
            Pulsa «Analizar APIs» para auditar endpoints internos, SDKs instalados, variables de .env.example y URLs externas.
          </Ayuda>
        )}

        {limpiezaApi && (
          <>
            <Aviso
              tipo={
                limpiezaApi.puntaje_limpieza_api >= 85
                  ? "exito"
                  : limpiezaApi.puntaje_limpieza_api >= 60
                    ? "info"
                    : "alerta"
              }
            >
              <strong>Puntaje Limpiador de API: {limpiezaApi.puntaje_limpieza_api}/100</strong> —{" "}
              {limpiezaApi.resumen.total_endpoints_back} endpoints analizados ·{" "}
              {limpiezaApi.resumen.total_acciones_plan} acciones sugeridas (dry-run seguro).
            </Aviso>

            <div className="etiqueta-lista e-87c136">
              <span className="etiqueta-item">
                Duplicadas: {limpiezaApi.resumen.total_rutas_duplicadas}
              </span>
              <span className="etiqueta-item">
                Llamadas rotas: {limpiezaApi.resumen.total_llamadas_rotas}
              </span>
              <span className="etiqueta-item">
                Huérfanas: {limpiezaApi.resumen.total_endpoints_huerfanos} (
                {limpiezaApi.resumen.total_huerfanos_muertos} posibles muertas)
              </span>
              <span className="etiqueta-item">
                Legacy: {limpiezaApi.resumen.total_rutas_legacy}
              </span>
              <span className="etiqueta-item">
                SDKs sin uso: {limpiezaApi.resumen.total_sdks_sin_uso}
              </span>
              <span className="etiqueta-item">
                Variables API sin uso: {limpiezaApi.resumen.total_variables_api_sin_uso}
              </span>
              <span className="etiqueta-item">
                APIs externas dispersas: {limpiezaApi.resumen.total_apis_externas_dispersas}
              </span>
            </div>

            {/* Hallazgos internos: duplicadas, rotas, legacy y huérfanas */}
            <div className="campo-grupo e-87c136">
              <span className="campo-etiqueta e-915275">
                <AlertTriangle size={14} />
                APIs internas (duplicadas, rotas, legacy y huérfanas)
              </span>
              {limpiezaApi.rutas_duplicadas.length === 0 &&
              limpiezaApi.llamadas_rotas.length === 0 &&
              limpiezaApi.rutas_legacy.length === 0 &&
              limpiezaApi.endpoints_huerfanos.length === 0 ? (
                <Ayuda>Sin incidencias en endpoints internos.</Ayuda>
              ) : (
                <div className="grid-mejoras">
                  {limpiezaApi.rutas_duplicadas.map((dup) => (
                    <article
                      key={`api-dup-${dup.metodo}-${dup.ruta_normalizada}`}
                      className="tarjeta-mejora"
                    >
                      <div className="tarjeta-mejora-cabecera">
                        <strong>
                          {dup.metodo} {dup.ruta_normalizada}
                        </strong>
                        <span className="etiqueta-item">Duplicada ×{dup.cantidad}</span>
                      </div>
                      <p className="ayuda-campo">{dup.motivo}</p>
                      <div className="etiqueta-lista">
                        {dup.ocurrencias.map((oc) => (
                          <span key={oc.ubicacion} className="etiqueta-item">
                            {oc.ubicacion}
                          </span>
                        ))}
                      </div>
                    </article>
                  ))}
                  {limpiezaApi.llamadas_rotas.map((rota) => (
                    <article key={`api-rota-${rota.ruta}`} className="tarjeta-mejora">
                      <div className="tarjeta-mejora-cabecera">
                        <strong>{rota.ruta}</strong>
                        <span className="etiqueta-item">Llamada rota</span>
                      </div>
                      <p className="ayuda-campo">{rota.motivo}</p>
                      <div className="etiqueta-lista">
                        {rota.ubicaciones.map((ub) => (
                          <span key={ub} className="etiqueta-item">
                            {ub}
                          </span>
                        ))}
                      </div>
                    </article>
                  ))}
                  {limpiezaApi.rutas_legacy.map((leg) => (
                    <article
                      key={`api-legacy-${leg.metodo}-${leg.ubicacion}`}
                      className="tarjeta-mejora"
                    >
                      <div className="tarjeta-mejora-cabecera">
                        <strong>
                          {leg.metodo} {leg.ruta}
                        </strong>
                        <span className="etiqueta-item">Legacy</span>
                      </div>
                      <p className="ayuda-campo">{leg.motivo}</p>
                      <span className="etiqueta-item">{leg.ubicacion}</span>
                    </article>
                  ))}
                  {limpiezaApi.endpoints_huerfanos.slice(0, 8).map((huerf) => (
                    <article key={`api-huerf-${huerf.ruta}`} className="tarjeta-mejora">
                      <div className="tarjeta-mejora-cabecera">
                        <strong>{huerf.ruta}</strong>
                        <span className="etiqueta-item">
                          {huerf.tipo_huerfano === "cli_o_interno"
                            ? "Uso CLI/Interno"
                            : "Posible muerto"}
                        </span>
                      </div>
                      <p className="ayuda-campo">{huerf.motivo}</p>
                      <div className="etiqueta-lista">
                        {huerf.endpoints.map((ep) => (
                          <span key={`${ep.metodo}-${ep.ubicacion}`} className="etiqueta-item">
                            {ep.metodo} {ep.ubicacion}
                          </span>
                        ))}
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </div>

            {/* SDKs, variables de API y APIs externas dispersas */}
            <div className="campo-grupo e-87c136">
              <span className="campo-etiqueta e-915275">
                <Globe size={14} />
                SDKs, variables de API y URLs externas dispersas
              </span>
              {limpiezaApi.sdks_sin_uso.length === 0 &&
              limpiezaApi.variables_api_sin_uso.length === 0 &&
              limpiezaApi.apis_externas_dispersas.length === 0 ? (
                <Ayuda>
                  No se detectaron SDKs sin uso, variables API huérfanas ni llamadas externas dispersas.
                </Ayuda>
              ) : (
                <div className="grid-mejoras">
                  {limpiezaApi.sdks_sin_uso.map((sdk) => (
                    <article key={`sdk-sin-${sdk.ubicacion}-${sdk.paquete}`} className="tarjeta-mejora">
                      <div className="tarjeta-mejora-cabecera">
                        <strong>{sdk.paquete}</strong>
                        <span className="etiqueta-item">
                          SDK sin uso ({sdk.ecosistema})
                        </span>
                      </div>
                      <p className="ayuda-campo">{sdk.motivo}</p>
                      {sdk.comando_desinstalar && (
                        <pre className="bloque-codigo">{sdk.comando_desinstalar}</pre>
                      )}
                    </article>
                  ))}
                  {limpiezaApi.variables_api_sin_uso.map((v) => (
                    <article key={`var-sin-${v.variable}`} className="tarjeta-mejora">
                      <div className="tarjeta-mejora-cabecera">
                        <strong>{v.variable}</strong>
                        <span className="etiqueta-item">Variable sin uso</span>
                      </div>
                      <p className="ayuda-campo">{v.motivo}</p>
                      <span className="etiqueta-item">{v.ubicacion}</span>
                    </article>
                  ))}
                  {limpiezaApi.apis_externas_dispersas.map((ext) => (
                    <article key={`ext-disp-${ext.dominio}`} className="tarjeta-mejora">
                      <div className="tarjeta-mejora-cabecera">
                        <strong>{ext.dominio}</strong>
                        <span className="etiqueta-item">
                          {ext.total_archivos} archivos · {ext.total_ocurrencias} usos
                        </span>
                      </div>
                      <p className="ayuda-campo">{ext.motivo}</p>
                      <div className="etiqueta-lista">
                        {ext.ubicaciones.slice(0, 5).map((ub) => (
                          <span key={ub} className="etiqueta-item">
                            {ub}
                          </span>
                        ))}
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </div>

            {/* Plan de limpieza dry-run */}
            <div className="campo-grupo">
              <span className="campo-etiqueta e-915275">
                <Sparkles size={14} />
                Plan de limpieza accionable ({limpiezaApi.plan_limpieza.length})
              </span>
              {limpiezaApi.plan_limpieza.length === 0 ? (
                <Ayuda>No hay acciones pendientes de limpieza de API.</Ayuda>
              ) : (
                <div className="grid-mejoras">
                  {limpiezaApi.plan_limpieza.map((accion) => (
                    <article key={accion.id} className="tarjeta-mejora">
                      <div className="tarjeta-mejora-cabecera">
                        <strong>
                          [{accion.id}] {accion.titulo}
                        </strong>
                        <span className="etiqueta-item">
                          Prioridad {accion.prioridad}
                        </span>
                      </div>
                      <p className="ayuda-campo">{accion.accion_sugerida}</p>
                      <span className="etiqueta-item">{accion.ubicacion}</span>
                    </article>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
      </Paso>

      {/* 4. Diagnóstico técnico de entorno */}
      <Paso
        numero={4}
        titulo="Diagnóstico técnico de entorno"
        ayuda="Estado del runtime Python, sistema operativo, aceleración GPU, binarios CLI y variables de .env."
      >
        <div className="e-659e26">
          <div className="e-015a5e">
            <Server size={16} />
            <span className="ayuda-campo e-116966">
              Resumen de plataforma y dependencias locales
            </span>
          </div>
          <button
            type="button"
            className="boton-secundario"
            onClick={() => void cargarEntorno()}
            disabled={cargandoEntorno}
          >
            <RefreshCw size={15} />
            {cargandoEntorno ? "Verificando..." : "Reverificar entorno"}
          </button>
        </div>

        {errorEntorno && <Aviso tipo="alerta">{errorEntorno}</Aviso>}

        <div className="grid-mejoras e-87c136">
          <article className="tarjeta-mejora">
            <div className="tarjeta-mejora-cabecera">
              <strong className="e-915275">
                <Terminal size={15} />
                Python
              </strong>
            </div>
            <p className="ayuda-campo">{textoPython(entorno?.python)}</p>
          </article>

          <article className="tarjeta-mejora">
            <div className="tarjeta-mejora-cabecera">
              <strong className="e-915275">
                <Server size={15} />
                Sistema operativo
              </strong>
            </div>
            <p className="ayuda-campo">{textoSo(entorno?.so)}</p>
          </article>

          <article className="tarjeta-mejora">
            <div className="tarjeta-mejora-cabecera">
              <strong className="e-915275">
                <Cpu size={15} />
                GPU activa
              </strong>
              {gpu.activa ? (
                <CheckCircle2 size={16} color="var(--color-acento-primario)" />
              ) : (
                <XCircle size={16} />
              )}
            </div>
            <p className="ayuda-campo">{gpu.detalle}</p>
          </article>
        </div>

        <div className="campo-grupo e-87c136">
          <span className="campo-etiqueta">Herramientas del sistema</span>
          <div className="grid-mejoras">
            {herramientas.map((herramienta) => (
              <article key={herramienta.nombre} className="tarjeta-mejora">
                <div className="tarjeta-mejora-cabecera">
                  <strong>{herramienta.nombre}</strong>
                  <span className="e-69ea0b">
                    {herramienta.disponible ? (
                      <>
                        <CheckCircle2 size={15} color="var(--color-ok)" />
                        <span>Disponible</span>
                      </>
                    ) : (
                      <>
                        <XCircle size={15} color="var(--color-peligro)" />
                        <span>No encontrada</span>
                      </>
                    )}
                  </span>
                </div>
                {herramienta.version && (
                  <p className="ayuda-campo">{herramienta.version}</p>
                )}
              </article>
            ))}
          </div>
        </div>

        <div className="campo-grupo">
          <span className="campo-etiqueta e-915275">
            <KeyRound size={14} />
            Variables de entorno (.env.example)
          </span>
          <Ayuda>
            Solo se muestra si cada clave está definida o ausente; los valores nunca se exponen.
          </Ayuda>
          <div className="grid-mejoras">
            {variablesEnv.map((variable) => (
              <article key={variable.nombre} className="tarjeta-mejora">
                <div className="tarjeta-mejora-cabecera">
                  <strong className="e-a3a209">{variable.nombre}</strong>
                  <span className="e-69ea0b">
                    {variable.configurada ? (
                      <>
                        <CheckCircle2 size={15} color="var(--color-ok)" />
                        <span>Configurada</span>
                      </>
                    ) : (
                      <>
                        <XCircle size={15} color="var(--color-pizarra)" />
                        <span>No configurada</span>
                      </>
                    )}
                  </span>
                </div>
              </article>
            ))}
          </div>
        </div>
      </Paso>
    </div>
  );
}
