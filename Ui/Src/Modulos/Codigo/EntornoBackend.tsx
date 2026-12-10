import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  CheckCircle2,
  Columns3,
  Cpu,
  Database,
  KeyRound,
  Play,
  RefreshCw,
  Server,
  Table2,
  Terminal,
  XCircle,
} from "lucide-react";
import { Aviso, Ayuda, Paso } from "../../Base/componentes";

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

interface ResultadoPruebaGet {
  ruta: string;
  codigoHttp: number;
  ok: boolean;
  duracionMs: number;
  cuerpoFormateado: string;
}

const RUTAS_GET_PREDEFINIDAS = [
  "/api/salud",
  "/api/referentes",
  "/api/templates-extraidos",
  "/api/frontend/tokens",
  "/api/backend/bd",
  "/api/backend/entorno",
] as const;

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

  // 2. Probador rápido de endpoints GET
  const [rutaSeleccionada, setRutaSeleccionada] = useState<string>(RUTAS_GET_PREDEFINIDAS[0]);
  const [rutaCustom, setRutaCustom] = useState<string>(RUTAS_GET_PREDEFINIDAS[0]);
  const [probandoGet, setProbandoGet] = useState(false);
  const [errorGet, setErrorGet] = useState<string | null>(null);
  const [resultadoGet, setResultadoGet] = useState<ResultadoPruebaGet | null>(null);

  // 3. Diagnóstico técnico de entorno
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
    void cargarEntorno();
  }, [cargarBd, cargarEntorno]);

  function alCambiarRutaPredefinida(nuevaRuta: string) {
    setRutaSeleccionada(nuevaRuta);
    setRutaCustom(nuevaRuta);
  }

  async function manejarProbarGet(evento: FormEvent) {
    evento.preventDefault();
    const rutaLimpia = rutaCustom.trim();
    if (!rutaLimpia) {
      setErrorGet("Indica una ruta GET para probar.");
      return;
    }
    const rutaNormalizada = rutaLimpia.startsWith("/") ? rutaLimpia : `/${rutaLimpia}`;

    setProbandoGet(true);
    setErrorGet(null);
    const inicio = performance.now();
    try {
      const res = await fetch(rutaNormalizada, { method: "GET" });
      const duracionMs = Math.round(performance.now() - inicio);
      const texto = await res.text();
      let cuerpoFormateado = texto;
      try {
        const parsed: unknown = JSON.parse(texto);
        cuerpoFormateado = JSON.stringify(parsed, null, 2);
      } catch {
        // Si la respuesta no es JSON válido, mostrar texto plano
      }
      setResultadoGet({
        ruta: rutaNormalizada,
        codigoHttp: res.status,
        ok: res.ok,
        duracionMs,
        cuerpoFormateado: cuerpoFormateado || "(respuesta vacía)",
      });
    } catch (err) {
      setErrorGet(
        err instanceof Error
          ? err.message
          : `Error de red al consultar ${rutaNormalizada}`
      );
      setResultadoGet(null);
    } finally {
      setProbandoGet(false);
    }
  }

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
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 12,
            flexWrap: "wrap",
            marginBottom: 12,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <Database size={16} />
            <span className="ayuda-campo" style={{ margin: 0 }}>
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
                  <strong style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                    <Table2 size={15} />
                    {tabla.nombre}
                  </strong>
                  <span className="etiqueta-item">
                    {tabla.filas} {tabla.filas === 1 ? "fila" : "filas"}
                  </span>
                </div>
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 6,
                    marginTop: 8,
                    marginBottom: 6,
                  }}
                >
                  <Columns3 size={13} />
                  <span className="ayuda-campo" style={{ margin: 0 }}>
                    Columnas ({tabla.columnas.length})
                  </span>
                </div>
                <div className="etiqueta-lista">
                  {tabla.columnas.map((colRaw, idx) => {
                    const col = normalizarColumna(colRaw);
                    return (
                      <span key={`${tabla.nombre}-${col.nombre}-${idx}`} className="etiqueta-item">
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

      {/* 2. Probador rápido de endpoints GET */}
      <Paso
        numero={2}
        titulo="Probador rápido de endpoints GET"
        ayuda="Ejecuta peticiones GET directas contra el backend FastAPI e inspecciona el JSON devuelto."
      >
        <form className="formulario-grid" onSubmit={(e) => void manejarProbarGet(e)}>
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="ruta-preset-get">
              Ruta predefinida
            </label>
            <select
              id="ruta-preset-get"
              className="campo-select"
              value={rutaSeleccionada}
              onChange={(e) => alCambiarRutaPredefinida(e.target.value)}
            >
              {RUTAS_GET_PREDEFINIDAS.map((ruta) => (
                <option key={ruta} value={ruta}>
                  {ruta}
                </option>
              ))}
            </select>
          </div>

          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="ruta-custom-get">
              Ruta GET personalizada
            </label>
            <input
              id="ruta-custom-get"
              className="campo-entrada"
              value={rutaCustom}
              onChange={(e) => setRutaCustom(e.target.value)}
              placeholder="/api/salud"
            />
          </div>

          <div className="campo-grupo campo-ancho-completo">
            <button type="submit" className="boton-primario" disabled={probandoGet}>
              <Play size={15} />
              {probandoGet ? "Consultando..." : "Probar GET"}
            </button>
          </div>
        </form>

        {errorGet && <Aviso tipo="alerta">{errorGet}</Aviso>}

        {resultadoGet && (
          <div className="campo-grupo" style={{ marginTop: 12 }}>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: 8,
                flexWrap: "wrap",
                marginBottom: 6,
              }}
            >
              <span className="campo-etiqueta" style={{ margin: 0 }}>
                Respuesta de {resultadoGet.ruta}
              </span>
              <div style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                <span className="etiqueta-item">
                  HTTP {resultadoGet.codigoHttp} ({resultadoGet.ok ? "OK" : "Error"})
                </span>
                <span className="etiqueta-item">{resultadoGet.duracionMs} ms</span>
              </div>
            </div>
            <pre
              className="bloque-codigo"
              style={{ maxHeight: 340, overflow: "auto", margin: 0 }}
            >
              {resultadoGet.cuerpoFormateado}
            </pre>
          </div>
        )}
      </Paso>

      {/* 3. Diagnóstico técnico de entorno */}
      <Paso
        numero={3}
        titulo="Diagnóstico técnico de entorno"
        ayuda="Estado del runtime Python, sistema operativo, aceleración GPU, binarios CLI y variables de .env."
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 12,
            flexWrap: "wrap",
            marginBottom: 12,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <Server size={16} />
            <span className="ayuda-campo" style={{ margin: 0 }}>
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

        <div className="grid-mejoras" style={{ marginBottom: 16 }}>
          <article className="tarjeta-mejora">
            <div className="tarjeta-mejora-cabecera">
              <strong style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <Terminal size={15} />
                Python
              </strong>
            </div>
            <p className="ayuda-campo">{textoPython(entorno?.python)}</p>
          </article>

          <article className="tarjeta-mejora">
            <div className="tarjeta-mejora-cabecera">
              <strong style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <Server size={15} />
                Sistema operativo
              </strong>
            </div>
            <p className="ayuda-campo">{textoSo(entorno?.so)}</p>
          </article>

          <article className="tarjeta-mejora">
            <div className="tarjeta-mejora-cabecera">
              <strong style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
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

        <div className="campo-grupo" style={{ marginBottom: 16 }}>
          <span className="campo-etiqueta">Herramientas del sistema</span>
          <div className="grid-mejoras">
            {herramientas.map((herramienta) => (
              <article key={herramienta.nombre} className="tarjeta-mejora">
                <div className="tarjeta-mejora-cabecera">
                  <strong>{herramienta.nombre}</strong>
                  <span
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: 5,
                      fontSize: 12,
                    }}
                  >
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
          <span
            className="campo-etiqueta"
            style={{ display: "inline-flex", alignItems: "center", gap: 6 }}
          >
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
                  <strong style={{ fontFamily: "var(--fuente-mono)", fontSize: 12 }}>
                    {variable.nombre}
                  </strong>
                  <span
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: 5,
                      fontSize: 12,
                    }}
                  >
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
