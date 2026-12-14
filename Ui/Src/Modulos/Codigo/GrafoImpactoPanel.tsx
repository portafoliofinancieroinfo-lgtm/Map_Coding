import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Check,
  Copy,
  FolderOpen,
  GitBranch,
  RefreshCw,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import {
  elegirCarpetaSistema,
  generarMapaProyecto,
  obtenerGrafoImpacto,
} from "../../Base/api";
import { Aviso, Ayuda } from "../../Base/componentes";
import type {
  NodoGrafoImpacto,
  RespuestaGrafoImpacto,
  RespuestaMapaProyecto,
  TipoNodoGrafo,
} from "../../Base/tipos";

type FiltroCapaGrafo = "todos" | TipoNodoGrafo;

const CAPAS_ORDEN: TipoNodoGrafo[] = ["front", "api", "modulo", "sql"];

const ETIQUETA_CAPA: Record<TipoNodoGrafo, string> = {
  front: "Front",
  api: "API",
  modulo: "Módulos Back",
  sql: "SQL",
};

const COLOR_CAPA: Record<TipoNodoGrafo, string> = {
  front: "#38bdf8",
  api: "#a78bfa",
  modulo: "#34d399",
  sql: "#f59e0b",
};

const MAX_NODOS_POR_COLUMNA = 18;
const ANCHO_NODO = 210;
const ALTO_NODO = 34;
const PASO_X = 275;
const PASO_Y = 46;
const MARGEN_X = 24;
const MARGEN_Y = 48;

function etiquetaCorta(texto: string, max = 26): string {
  if (texto.length <= max) return texto;
  const partes = texto.split("/");
  const base = partes[partes.length - 1] || texto;
  if (base.length <= max) return `…/${base}`;
  return `${base.slice(0, max - 1)}…`;
}

export function GrafoImpactoPanel() {
  const [rutaApp, setRutaApp] = useState("");
  const [grafo, setGrafo] = useState<RespuestaGrafoImpacto | null>(null);
  const [mapa, setMapa] = useState<RespuestaMapaProyecto | null>(null);
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [filtroCapa, setFiltroCapa] = useState<FiltroCapaGrafo>("todos");
  const [busqueda, setBusqueda] = useState("");
  const [nodoSeleccionadoId, setNodoSeleccionadoId] = useState<string | null>(null);
  const [zoom, setZoom] = useState(1);
  const [copiado, setCopiado] = useState(false);

  const cargarGrafo = useCallback(async (rutaObjetivo?: string, archivoObjetivo?: string) => {
    setCargando(true);
    setError(null);
    try {
      const rutaLimpia = (rutaObjetivo ?? rutaApp).trim() || undefined;
      const [resGrafo, resMapa] = await Promise.all([
        obtenerGrafoImpacto(rutaLimpia, archivoObjetivo),
        generarMapaProyecto({ ruta_app: rutaLimpia }),
      ]);
      if (!resGrafo.ok) {
        setError(resGrafo.error);
        return;
      }
      setGrafo(resGrafo.datos);
      if (resGrafo.datos.ruta_app && !rutaApp.trim()) {
        setRutaApp(resGrafo.datos.ruta_app);
      }
      if (resMapa.ok) {
        setMapa(resMapa.datos);
      }
    } finally {
      setCargando(false);
    }
  }, [rutaApp]);

  useEffect(() => {
    void cargarGrafo();
    // Carga inicial unica del workspace actual
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function manejarElegirCarpeta() {
    const res = await elegirCarpetaSistema(rutaApp);
    if (!res.ok) {
      setError(res.error);
      return;
    }
    if (!res.datos.cancelado && res.datos.ruta) {
      setRutaApp(res.datos.ruta);
      setNodoSeleccionadoId(null);
      await cargarGrafo(res.datos.ruta);
    }
  }

  async function manejarSeleccionarNodo(nodo: NodoGrafoImpacto) {
    if (nodoSeleccionadoId === nodo.id) {
      setNodoSeleccionadoId(null);
      return;
    }
    setNodoSeleccionadoId(nodo.id);
    const objetivo = nodo.archivo || nodo.etiqueta;
    if (objetivo) {
      const res = await obtenerGrafoImpacto(rutaApp.trim() || undefined, objetivo);
      if (res.ok) {
        setGrafo(res.datos);
      }
    }
  }

  const nodosImpactadosSet = useMemo(() => {
    const conjunto = new Set<string>(grafo?.nodos_impactados ?? []);
    if (nodoSeleccionadoId) {
      conjunto.add(nodoSeleccionadoId);
      for (const arista of grafo?.aristas ?? []) {
        if (arista.origen === nodoSeleccionadoId || arista.destino === nodoSeleccionadoId) {
          conjunto.add(arista.origen);
          conjunto.add(arista.destino);
        }
      }
    }
    return conjunto;
  }, [grafo, nodoSeleccionadoId]);

  const { posiciones, nodosVisibles, aristasVisibles, anchoSvg, altoSvg, truncados } = useMemo(() => {
    const todos = grafo?.nodos ?? [];
    const termino = busqueda.trim().toLowerCase();

    const filtrados = todos.filter((n) => {
      if (filtroCapa !== "todos" && n.tipo !== filtroCapa) return false;
      if (!termino) return true;
      return (
        n.etiqueta.toLowerCase().includes(termino) ||
        n.id.toLowerCase().includes(termino) ||
        (n.archivo ?? "").toLowerCase().includes(termino)
      );
    });

    const columnas: Record<TipoNodoGrafo, NodoGrafoImpacto[]> = {
      front: [],
      api: [],
      modulo: [],
      sql: [],
    };
    for (const nodo of filtrados) {
      const capa = CAPAS_ORDEN.includes(nodo.tipo as TipoNodoGrafo)
        ? (nodo.tipo as TipoNodoGrafo)
        : "modulo";
      columnas[capa].push(nodo);
    }

    // Priorizar nodos impactados o seleccionados al tope de cada columna
    for (const capa of CAPAS_ORDEN) {
      columnas[capa].sort((a, b) => {
        const aImp = nodosImpactadosSet.has(a.id) ? 0 : 1;
        const bImp = nodosImpactadosSet.has(b.id) ? 0 : 1;
        if (aImp !== bImp) return aImp - bImp;
        return a.etiqueta.localeCompare(b.etiqueta);
      });
    }

    let totalTruncados = 0;
    const pos = new Map<string, { x: number; y: number; nodo: NodoGrafoImpacto }>();
    const visibles: NodoGrafoImpacto[] = [];
    let maxFilas = 1;

    CAPAS_ORDEN.forEach((capa, colIdx) => {
      const lista = columnas[capa];
      if (lista.length > MAX_NODOS_POR_COLUMNA) {
        totalTruncados += lista.length - MAX_NODOS_POR_COLUMNA;
      }
      const corte = lista.slice(0, MAX_NODOS_POR_COLUMNA);
      if (corte.length > maxFilas) maxFilas = corte.length;

      corte.forEach((nodo, filaIdx) => {
        pos.set(nodo.id, {
          x: MARGEN_X + colIdx * PASO_X,
          y: MARGEN_Y + filaIdx * PASO_Y,
          nodo,
        });
        visibles.push(nodo);
      });
    });

    const aristas = (grafo?.aristas ?? []).filter(
      (a) => pos.has(a.origen) && pos.has(a.destino)
    );

    const ancho = MARGEN_X * 2 + (CAPAS_ORDEN.length - 1) * PASO_X + ANCHO_NODO;
    const alto = Math.max(320, MARGEN_Y + maxFilas * PASO_Y + 32);

    return {
      posiciones: pos,
      nodosVisibles: visibles,
      aristasVisibles: aristas,
      anchoSvg: ancho,
      altoSvg: alto,
      truncados: totalTruncados,
    };
  }, [grafo, filtroCapa, busqueda, nodosImpactadosSet]);

  const nodoActivo = useMemo(
    () => (grafo?.nodos ?? []).find((n) => n.id === nodoSeleccionadoId) ?? null,
    [grafo, nodoSeleccionadoId]
  );

  const aristasEntrantes = useMemo(
    () => (nodoSeleccionadoId ? (grafo?.aristas ?? []).filter((a) => a.destino === nodoSeleccionadoId) : []),
    [grafo, nodoSeleccionadoId]
  );

  const aristasSalientes = useMemo(
    () => (nodoSeleccionadoId ? (grafo?.aristas ?? []).filter((a) => a.origen === nodoSeleccionadoId) : []),
    [grafo, nodoSeleccionadoId]
  );

  async function manejarCopiarImpacto() {
    if (!grafo) return;
    const lineas = [
      "GRAFO DE IMPACTO (Front -> API -> Back -> SQL)",
      `Proyecto: ${grafo.ruta_app}`,
      ...(nodoActivo ? [`Nodo seleccionado: [${nodoActivo.tipo}] ${nodoActivo.etiqueta}`] : []),
      `Nodos: ${grafo.resumen.total_nodos} | Aristas: ${grafo.resumen.total_aristas} | Impactados: ${grafo.impactados.length}`,
    ];
    if (grafo.impactados.length > 0) {
      lineas.push("Archivos impactados:", ...grafo.impactados.slice(0, 20).map((f) => `- ${f}`));
    }
    if (grafo.rutas_impactadas.length > 0) {
      lineas.push("Rutas API impactadas:", ...grafo.rutas_impactadas.slice(0, 15).map((r) => `- ${r}`));
    }
    try {
      await navigator.clipboard.writeText(lineas.join("\n"));
      setCopiado(true);
      window.setTimeout(() => setCopiado(false), 1800);
    } catch {
      setError("No se pudo acceder al portapapeles.");
    }
  }

  return (
    <div className="modulo-columna">
      <div className="panel-oscuro grafo-panel-barra">
        <div className="barra-acciones-linea">
          <div className="grafo-ruta-grupo">
            <input
              type="text"
              className="campo-entrada grafo-input-ruta"
              value={rutaApp}
              onChange={(e) => setRutaApp(e.target.value)}
              placeholder="Ruta del proyecto (vacío = Map_Coding)"
              aria-label="Ruta del proyecto para grafo de impacto"
            />
            <button
              type="button"
              className="boton-secundario"
              onClick={() => void manejarElegirCarpeta()}
            >
              <FolderOpen size={14} />
              <span>Elegir carpeta</span>
            </button>
            <button
              type="button"
              className="boton-primario"
              disabled={cargando}
              onClick={() => {
                setNodoSeleccionadoId(null);
                void cargarGrafo();
              }}
            >
              <RefreshCw size={14} />
              <span>{cargando ? "Analizando…" : "Cargar grafo"}</span>
            </button>
          </div>

          <div className="grafo-zoom-grupo">
            <button
              type="button"
              className="boton-secundario"
              onClick={() => setZoom((z) => Math.max(0.6, Number((z - 0.15).toFixed(2))))}
              aria-label="Alejar grafo"
            >
              <ZoomOut size={14} />
            </button>
            <span className="etiqueta-item">{Math.round(zoom * 100)}%</span>
            <button
              type="button"
              className="boton-secundario"
              onClick={() => setZoom((z) => Math.min(1.6, Number((z + 0.15).toFixed(2))))}
              aria-label="Acercar grafo"
            >
              <ZoomIn size={14} />
            </button>
          </div>
        </div>

        <div className="barra-acciones-linea">
          <div className="grupo-chips" role="group" aria-label="Filtrar capas del grafo">
            {(["todos", ...CAPAS_ORDEN] as FiltroCapaGrafo[]).map((capa) => (
              <button
                key={capa}
                type="button"
                className={`chip-formato ${filtroCapa === capa ? "activo" : ""}`}
                onClick={() => setFiltroCapa(capa)}
              >
                {capa === "todos"
                  ? `Todas (${grafo?.resumen.total_nodos ?? 0})`
                  : `${ETIQUETA_CAPA[capa]} (${grafo?.resumen.por_tipo_nodo[capa] ?? 0})`}
              </button>
            ))}
          </div>

          <input
            type="search"
            className="campo-entrada grafo-input-busqueda"
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
            placeholder="Filtrar archivo, ruta /api/ o tabla..."
            aria-label="Filtrar nodos del grafo"
          />
        </div>

        {grafo && (
          <div className="mapa-resumen-grid">
            <div className="mapa-metrica">
              <span className="mapa-metrica-valor">{grafo.resumen.total_nodos}</span>
              <span className="mapa-metrica-etiqueta">Nodos</span>
            </div>
            <div className="mapa-metrica">
              <span className="mapa-metrica-valor">{grafo.resumen.total_aristas}</span>
              <span className="mapa-metrica-etiqueta">Aristas</span>
            </div>
            <div className="mapa-metrica metrica-exito">
              <span className="mapa-metrica-valor">
                {mapa ? `${mapa.resumen.conectadas}/${mapa.resumen.total_conexiones}` : "--"}
              </span>
              <span className="mapa-metrica-etiqueta">API conectadas</span>
            </div>
            <div className="mapa-metrica metrica-aviso">
              <span className="mapa-metrica-valor">{grafo.impactados.length}</span>
              <span className="mapa-metrica-etiqueta">Impactados</span>
            </div>
          </div>
        )}
      </div>

      {error && <Aviso tipo="alerta">{error}</Aviso>}

      <div className="grafo-layout">
        <div className="panel-oscuro grafo-lienzo-contenedor">
          {nodosVisibles.length === 0 ? (
            <Ayuda>
              {cargando
                ? "Construyendo grafo de dependencias Front → API → Back → SQL…"
                : "No hay nodos que coincidan con el filtro actual."}
            </Ayuda>
          ) : (
            <div className="grafo-svg-scroll">
              <svg
                className="grafo-svg"
                width={Math.round(anchoSvg * zoom)}
                height={Math.round(altoSvg * zoom)}
                viewBox={`0 0 ${anchoSvg} ${altoSvg}`}
                role="img"
                aria-label="Grafo visual interactivo de impacto Front, API, Modulos y SQL"
              >
                <defs>
                  <marker
                    id="grafo-flecha"
                    viewBox="0 0 10 10"
                    refX="8"
                    refY="5"
                    markerWidth="6"
                    markerHeight="6"
                    orient="auto-start-reverse"
                  >
                    <path d="M 0 1 L 10 5 L 0 9 z" fill="currentColor" />
                  </marker>
                </defs>

                {CAPAS_ORDEN.map((capa, idx) => (
                  <g key={capa} transform={`translate(${MARGEN_X + idx * PASO_X}, 14)`}>
                    <rect
                      x={0}
                      y={0}
                      width={ANCHO_NODO}
                      height={22}
                      rx={6}
                      fill="rgba(255,255,255,0.04)"
                      stroke={COLOR_CAPA[capa]}
                      strokeOpacity={0.45}
                    />
                    <text
                      x={10}
                      y={15}
                      fill={COLOR_CAPA[capa]}
                      fontSize="11"
                      fontWeight="600"
                    >
                      {ETIQUETA_CAPA[capa]} ({grafo?.resumen.por_tipo_nodo[capa] ?? 0})
                    </text>
                  </g>
                ))}

                {aristasVisibles.map((arista) => {
                  const orig = posiciones.get(arista.origen);
                  const dest = posiciones.get(arista.destino);
                  if (!orig || !dest) return null;

                  const x1 = orig.x + ANCHO_NODO;
                  const y1 = orig.y + ALTO_NODO / 2;
                  const x2 = dest.x;
                  const y2 = dest.y + ALTO_NODO / 2;
                  const dx = Math.max(40, Math.abs(x2 - x1) * 0.45);
                  const d =
                    orig.x === dest.x
                      ? `M ${x1} ${y1} C ${x1 + 42} ${y1}, ${x1 + 42} ${y2}, ${x1} ${y2}`
                      : `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;

                  const haySeleccion = Boolean(nodoSeleccionadoId);
                  const resaltada =
                    haySeleccion &&
                    (arista.origen === nodoSeleccionadoId ||
                      arista.destino === nodoSeleccionadoId ||
                      (nodosImpactadosSet.has(arista.origen) &&
                        nodosImpactadosSet.has(arista.destino)));

                  return (
                    <path
                      key={`${arista.origen}->${arista.destino}:${arista.tipo}`}
                      d={d}
                      fill="none"
                      className={`grafo-arista ${resaltada ? "resaltada" : haySeleccion ? "atenuada" : ""}`}
                      markerEnd="url(#grafo-flecha)"
                    >
                      <title>{`${arista.origen} —(${arista.tipo})→ ${arista.destino}`}</title>
                    </path>
                  );
                })}

                {nodosVisibles.map((nodo) => {
                  const p = posiciones.get(nodo.id);
                  if (!p) return null;
                  const capa = CAPAS_ORDEN.includes(nodo.tipo as TipoNodoGrafo)
                    ? (nodo.tipo as TipoNodoGrafo)
                    : "modulo";
                  const color = COLOR_CAPA[capa];
                  const esSeleccionado = nodo.id === nodoSeleccionadoId;
                  const esImpactado = Boolean(nodoSeleccionadoId) && nodosImpactadosSet.has(nodo.id);
                  const atenuado = Boolean(nodoSeleccionadoId) && !esImpactado;

                  return (
                    <g
                      key={nodo.id}
                      transform={`translate(${p.x}, ${p.y})`}
                      className={`grafo-nodo ${esSeleccionado ? "seleccionado" : ""} ${
                        esImpactado ? "impactado" : ""
                      } ${atenuado ? "atenuado" : ""}`}
                      onClick={() => void manejarSeleccionarNodo(nodo)}
                      role="button"
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          void manejarSeleccionarNodo(nodo);
                        }
                      }}
                    >
                      <title>{`${ETIQUETA_CAPA[capa]}: ${nodo.etiqueta}`}</title>
                      <rect
                        width={ANCHO_NODO}
                        height={ALTO_NODO}
                        rx={8}
                        fill={esSeleccionado ? "rgba(56, 189, 248, 0.18)" : "rgba(15, 23, 42, 0.86)"}
                        stroke={esSeleccionado ? "#f8fafc" : color}
                        strokeWidth={esSeleccionado ? 2 : esImpactado ? 1.6 : 1}
                      />
                      <circle cx={12} cy={ALTO_NODO / 2} r={4} fill={color} />
                      <text
                        x={22}
                        y={21}
                        fill="#e2e8f0"
                        fontSize="11.5"
                        fontFamily="var(--fuente-mono)"
                      >
                        {etiquetaCorta(nodo.etiqueta)}
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>
          )}

          {truncados > 0 && (
            <p className="ayuda-campo">
              Mostrando hasta {MAX_NODOS_POR_COLUMNA} nodos por capa ({truncados} más ocultos). Usa el buscador para enfocar un archivo o ruta.
            </p>
          )}
        </div>

        <aside className="panel-oscuro grafo-inspector" aria-label="Detalle de impacto del nodo">
          <div className="barra-acciones-linea">
            <strong className="grafo-inspector-titulo">
              <GitBranch size={15} />
              <span>Impacto del nodo</span>
            </strong>
            <button
              type="button"
              className="boton-secundario"
              disabled={!grafo}
              onClick={() => void manejarCopiarImpacto()}
            >
              {copiado ? <Check size={13} /> : <Copy size={13} />}
              <span>{copiado ? "Copiado" : "Copiar para IA"}</span>
            </button>
          </div>

          {nodoActivo ? (
            <div className="grafo-detalle-bloque">
              <div className="campo-grupo">
                <span className="etiqueta-item">{nodoActivo.tipo.toUpperCase()}</span>
                <code className="celda-mono">{nodoActivo.etiqueta}</code>
              </div>

              <button
                type="button"
                className="boton-secundario"
                onClick={() => setNodoSeleccionadoId(null)}
              >
                Limpiar selección
              </button>

              <div className="campo-grupo">
                <span className="campo-etiqueta">
                  Archivos impactados ({grafo?.impactados.length ?? 0})
                </span>
                {grafo && grafo.impactados.length > 0 ? (
                  <ul className="lista-archivos">
                    {grafo.impactados.map((arch) => (
                      <li key={arch}>{arch}</li>
                    ))}
                  </ul>
                ) : (
                  <Ayuda>Sin impacto transitivo adicional reportado.</Ayuda>
                )}
              </div>

              <div className="campo-grupo">
                <span className="campo-etiqueta">
                  Entrantes ({aristasEntrantes.length}) · Salientes ({aristasSalientes.length})
                </span>
                <ul className="lista-archivos">
                  {aristasEntrantes.slice(0, 10).map((a) => (
                    <li key={`in-${a.origen}-${a.tipo}`}>
                      ← [{a.tipo}] {a.origen}
                    </li>
                  ))}
                  {aristasSalientes.slice(0, 10).map((a) => (
                    <li key={`out-${a.destino}-${a.tipo}`}>
                      → [{a.tipo}] {a.destino}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          ) : (
            <Ayuda>
              Haz clic en cualquier nodo del grafo SVG para resaltar sus dependencias directas y el impacto transitivo Front → API → Back → SQL.
            </Ayuda>
          )}
        </aside>
      </div>
    </div>
  );
}
