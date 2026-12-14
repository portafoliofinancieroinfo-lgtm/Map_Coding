import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Check,
  Copy,
  FileText,
  FolderOpen,
  FolderTree,
  RefreshCw,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { elegirCarpetaSistema, obtenerGrafoDocumental } from "../../Base/api";
import { Aviso, Ayuda } from "../../Base/componentes";
import type {
  AristaGrafoArchivo,
  AristaGrafoDocumental,
  NodoGrafoArchivo,
  NodoGrafoDocumental,
  RespuestaGrafoDocumental,
} from "../../Base/tipos";

type ModoGrafoDoc = "documental" | "archivos";

interface ColumnaVisual {
  id: string;
  titulo: string;
  color: string;
}

interface NodoVisual {
  id: string;
  etiqueta: string;
  subetiqueta?: string;
  columna: number;
  color: string;
  punteado?: boolean;
  alerta?: boolean;
}

const COLUMNAS_DOC: ColumnaVisual[] = [
  { id: "raiz", titulo: "Docs Raíz / Faltantes", color: "#38bdf8" },
  { id: "manuales", titulo: "Manuales y Planes", color: "#34d399" },
  { id: "adr_skill", titulo: "ADRs y Skills", color: "#a78bfa" },
  { id: "codigo", titulo: "Código Referenciado", color: "#f59e0b" },
];

const COLUMNAS_ARCHIVOS: ColumnaVisual[] = [
  { id: "raiz", titulo: "Proyecto", color: "#38bdf8" },
  { id: "carpetas", titulo: "Carpetas 1er Nivel", color: "#34d399" },
  { id: "archivos_raiz", titulo: "Archivos en Raíz", color: "#f59e0b" },
];

const COLOR_CATEGORIA_DOC: Record<string, string> = {
  raiz_doc: "#38bdf8",
  manual: "#34d399",
  plan: "#fbbf24",
  adr: "#a78bfa",
  skill: "#f472b6",
  faltante: "#f87171",
  codigo: "#f59e0b",
};

const COLOR_ESTADO_ARCHIVO: Record<string, string> = {
  ok: "#34d399",
  alerta: "#f59e0b",
  huerfana: "#a78bfa",
  duplicada: "#f87171",
};

const ANCHO_NODO = 228;
const ALTO_NODO = 40;
const PASO_X = 286;
const PASO_Y = 52;
const MARGEN_X = 24;
const MARGEN_Y = 50;
const MAX_NODOS_POR_COLUMNA = 20;

function acortar(texto: string, max = 26): string {
  if (texto.length <= max) return texto;
  const partes = texto.split("/");
  const base = partes[partes.length - 1] || texto;
  if (base.length <= max - 2) return `…/${base}`;
  return `${base.slice(0, max - 1)}…`;
}

function columnaDoc(categoria: string): number {
  if (categoria === "raiz_doc" || categoria === "faltante") return 0;
  if (categoria === "manual" || categoria === "plan") return 1;
  if (categoria === "adr" || categoria === "skill") return 2;
  return 3;
}

function columnaArchivo(tipo: string): number {
  if (tipo === "raiz") return 0;
  if (tipo === "carpeta") return 1;
  return 2;
}

export function GrafoDocumentalPanel() {
  const [rutaApp, setRutaApp] = useState("");
  const [modo, setModo] = useState<ModoGrafoDoc>("documental");
  const [datos, setDatos] = useState<RespuestaGrafoDocumental | null>(null);
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [busqueda, setBusqueda] = useState("");
  const [nodoSeleccionadoId, setNodoSeleccionadoId] = useState<string | null>(null);
  const [zoom, setZoom] = useState(1);
  const [copiado, setCopiado] = useState(false);

  const cargarGrafo = useCallback(
    async (rutaObjetivo?: string) => {
      setCargando(true);
      setError(null);
      try {
        const rutaLimpia = (rutaObjetivo ?? rutaApp).trim() || undefined;
        const res = await obtenerGrafoDocumental(rutaLimpia);
        if (!res.ok) {
          setError(res.error);
          return;
        }
        setDatos(res.datos);
        if (res.datos.ruta_app && !rutaApp.trim()) {
          setRutaApp(res.datos.ruta_app);
        }
      } finally {
        setCargando(false);
      }
    },
    [rutaApp]
  );

  useEffect(() => {
    void cargarGrafo();
    // Carga inicial unica del proyecto actual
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

  const aristasActuales: Array<AristaGrafoDocumental | AristaGrafoArchivo> = useMemo(() => {
    if (!datos) return [];
    return modo === "documental"
      ? datos.grafo_documental.aristas
      : datos.grafo_archivos.aristas;
  }, [datos, modo]);

  const vecinosSeleccion = useMemo(() => {
    const conjunto = new Set<string>();
    if (!nodoSeleccionadoId) return conjunto;
    conjunto.add(nodoSeleccionadoId);
    for (const arista of aristasActuales) {
      if (arista.origen === nodoSeleccionadoId || arista.destino === nodoSeleccionadoId) {
        conjunto.add(arista.origen);
        conjunto.add(arista.destino);
      }
    }
    return conjunto;
  }, [aristasActuales, nodoSeleccionadoId]);

  const columnas = modo === "documental" ? COLUMNAS_DOC : COLUMNAS_ARCHIVOS;

  const { posiciones, nodosVisibles, aristasVisibles, anchoSvg, altoSvg, truncados } =
    useMemo(() => {
      const termino = busqueda.trim().toLowerCase();
      const visuales: NodoVisual[] = [];

      if (datos && modo === "documental") {
        for (const nodo of datos.grafo_documental.nodos) {
          if (
            termino &&
            !nodo.etiqueta.toLowerCase().includes(termino) &&
            !nodo.categoria.toLowerCase().includes(termino) &&
            !nodo.estado.toLowerCase().includes(termino)
          ) {
            continue;
          }
          const sub =
            nodo.estado === "faltante"
              ? "faltante"
              : nodo.categoria === "codigo"
                ? "carpeta codigo"
                : `${nodo.categoria} · ${nodo.tamano_texto}`;
          visuales.push({
            id: nodo.id,
            etiqueta: nodo.etiqueta,
            subetiqueta: sub,
            columna: columnaDoc(nodo.categoria),
            color: COLOR_CATEGORIA_DOC[nodo.categoria] ?? "#94a3b8",
            punteado: nodo.estado === "faltante",
            alerta: nodo.estado === "faltante",
          });
        }
      } else if (datos && modo === "archivos") {
        for (const nodo of datos.grafo_archivos.nodos) {
          if (
            termino &&
            !nodo.etiqueta.toLowerCase().includes(termino) &&
            !nodo.tipo.toLowerCase().includes(termino) &&
            !nodo.estado.toLowerCase().includes(termino)
          ) {
            continue;
          }
          const sub =
            nodo.tipo === "carpeta"
              ? `${nodo.archivos} arch · ${nodo.peso_texto}${nodo.estado !== "ok" ? ` · ${nodo.estado}` : ""}`
              : nodo.tipo === "raiz"
                ? `${nodo.archivos} arch · ${nodo.peso_texto}`
                : `${nodo.peso_texto}${nodo.estado === "alerta" ? " · suelto" : ""}`;
          visuales.push({
            id: nodo.id,
            etiqueta: nodo.etiqueta,
            subetiqueta: sub,
            columna: columnaArchivo(nodo.tipo),
            color:
              nodo.tipo === "raiz"
                ? "#38bdf8"
                : COLOR_ESTADO_ARCHIVO[nodo.estado] ?? "#94a3b8",
            alerta: nodo.estado !== "ok",
          });
        }
      }

      const porColumna: NodoVisual[][] = columnas.map(() => []);
      for (const n of visuales) {
        const idx = Math.min(Math.max(n.columna, 0), columnas.length - 1);
        porColumna[idx].push(n);
      }

      // Priorizar nodos con alerta o seleccionados al inicio de cada columna
      for (const lista of porColumna) {
        lista.sort((a, b) => {
          const aSel = vecinosSeleccion.has(a.id) ? 0 : 1;
          const bSel = vecinosSeleccion.has(b.id) ? 0 : 1;
          if (aSel !== bSel) return aSel - bSel;
          const aAl = a.alerta ? 0 : 1;
          const bAl = b.alerta ? 0 : 1;
          if (aAl !== bAl) return aAl - bAl;
          return a.etiqueta.localeCompare(b.etiqueta);
        });
      }

      let totalTruncados = 0;
      const pos = new Map<string, { x: number; y: number; nodo: NodoVisual }>();
      const visibles: NodoVisual[] = [];
      let maxFilas = 1;

      porColumna.forEach((lista, colIdx) => {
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

      const aristas = aristasActuales.filter(
        (a) => pos.has(a.origen) && pos.has(a.destino)
      );

      const ancho = MARGEN_X * 2 + (columnas.length - 1) * PASO_X + ANCHO_NODO;
      const alto = Math.max(320, MARGEN_Y + maxFilas * PASO_Y + 32);

      return {
        posiciones: pos,
        nodosVisibles: visibles,
        aristasVisibles: aristas,
        anchoSvg: ancho,
        altoSvg: alto,
        truncados: totalTruncados,
      };
    }, [datos, modo, busqueda, columnas, aristasActuales, vecinosSeleccion]);

  const nodoDocActivo: NodoGrafoDocumental | null = useMemo(() => {
    if (!datos || modo !== "documental" || !nodoSeleccionadoId) return null;
    return datos.grafo_documental.nodos.find((n) => n.id === nodoSeleccionadoId) ?? null;
  }, [datos, modo, nodoSeleccionadoId]);

  const nodoArchivoActivo: NodoGrafoArchivo | null = useMemo(() => {
    if (!datos || modo !== "archivos" || !nodoSeleccionadoId) return null;
    return datos.grafo_archivos.nodos.find((n) => n.id === nodoSeleccionadoId) ?? null;
  }, [datos, modo, nodoSeleccionadoId]);

  const aristasEntrantes = useMemo(
    () =>
      nodoSeleccionadoId
        ? aristasActuales.filter((a) => a.destino === nodoSeleccionadoId)
        : [],
    [aristasActuales, nodoSeleccionadoId]
  );

  const aristasSalientes = useMemo(
    () =>
      nodoSeleccionadoId
        ? aristasActuales.filter((a) => a.origen === nodoSeleccionadoId)
        : [],
    [aristasActuales, nodoSeleccionadoId]
  );

  async function manejarCopiarResumenIa() {
    if (!datos) return;
    const r = datos.resumen;
    const lineas = [
      `GRAFO DOCUMENTAL Y DE ARCHIVOS — ${datos.nombre_proyecto}`,
      `Ruta: ${datos.ruta_app}`,
      `Documentos detectados: ${r.total_docs_detectados} | Faltantes: ${r.total_docs_faltantes} | Referencias: ${r.total_aristas_doc}`,
      `Carpetas 1er nivel: ${r.total_carpetas} (con alerta: ${r.carpetas_con_alerta}) | Sueltos en raiz: ${r.sueltos_raiz} | Peso total: ${r.peso_total_texto}`,
    ];
    if (nodoDocActivo) {
      lineas.push(
        `Nodo documental seleccionado: ${nodoDocActivo.etiqueta} (${nodoDocActivo.categoria}, ${nodoDocActivo.estado})`
      );
    } else if (nodoArchivoActivo) {
      lineas.push(
        `Nodo de archivo seleccionado: ${nodoArchivoActivo.etiqueta} (${nodoArchivoActivo.tipo}, ${nodoArchivoActivo.estado}, ${nodoArchivoActivo.archivos} archivos, ${nodoArchivoActivo.peso_texto})`
      );
    }
    if (datos.propuestas.length > 0) {
      lineas.push(
        "Propuestas de documentacion y organizacion:",
        ...datos.propuestas
          .slice(0, 12)
          .map((p) => `- [${p.id}] (${p.prioridad}) ${p.titulo}: ${p.accion_sugerida}`)
      );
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
              aria-label="Ruta del proyecto para grafo documental y de archivos"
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
              aria-label="Alejar grafo documental"
            >
              <ZoomOut size={14} />
            </button>
            <span className="etiqueta-item">{Math.round(zoom * 100)}%</span>
            <button
              type="button"
              className="boton-secundario"
              onClick={() => setZoom((z) => Math.min(1.6, Number((z + 0.15).toFixed(2))))}
              aria-label="Acercar grafo documental"
            >
              <ZoomIn size={14} />
            </button>
          </div>
        </div>

        <div className="barra-acciones-linea">
          <div className="grupo-chips" role="tablist" aria-label="Modo de grafo documental y archivos">
            <button
              type="button"
              role="tab"
              aria-selected={modo === "documental"}
              className={`chip-formato ${modo === "documental" ? "activo" : ""}`}
              onClick={() => {
                setModo("documental");
                setNodoSeleccionadoId(null);
              }}
            >
              <FileText size={13} />
              <span>Grafo Documental</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={modo === "archivos"}
              className={`chip-formato ${modo === "archivos" ? "activo" : ""}`}
              onClick={() => {
                setModo("archivos");
                setNodoSeleccionadoId(null);
              }}
            >
              <FolderTree size={13} />
              <span>Grafo de Archivos</span>
            </button>
          </div>

          <input
            type="search"
            className="campo-entrada grafo-input-busqueda"
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
            placeholder={
              modo === "documental"
                ? "Filtrar documento, categoría o carpeta..."
                : "Filtrar carpeta, archivo o estado..."
            }
            aria-label="Filtrar nodos del grafo documental y archivos"
          />
        </div>

        {datos && (
          <div className="mapa-resumen-grid">
            {modo === "documental" ? (
              <>
                <div className="mapa-metrica metrica-exito">
                  <span className="mapa-metrica-valor">{datos.resumen.total_docs_detectados}</span>
                  <span className="mapa-metrica-etiqueta">Docs detectados</span>
                </div>
                <div className="mapa-metrica metrica-aviso">
                  <span className="mapa-metrica-valor">{datos.resumen.total_docs_faltantes}</span>
                  <span className="mapa-metrica-etiqueta">Docs faltantes</span>
                </div>
                <div className="mapa-metrica">
                  <span className="mapa-metrica-valor">{datos.resumen.total_aristas_doc}</span>
                  <span className="mapa-metrica-etiqueta">Referencias reales</span>
                </div>
                <div className="mapa-metrica">
                  <span className="mapa-metrica-valor">{datos.resumen.total_propuestas}</span>
                  <span className="mapa-metrica-etiqueta">Propuestas</span>
                </div>
              </>
            ) : (
              <>
                <div className="mapa-metrica">
                  <span className="mapa-metrica-valor">{datos.resumen.total_carpetas}</span>
                  <span className="mapa-metrica-etiqueta">Carpetas 1er nivel</span>
                </div>
                <div className="mapa-metrica metrica-aviso">
                  <span className="mapa-metrica-valor">{datos.resumen.carpetas_con_alerta}</span>
                  <span className="mapa-metrica-etiqueta">Carpetas en alerta</span>
                </div>
                <div className="mapa-metrica metrica-aviso">
                  <span className="mapa-metrica-valor">{datos.resumen.sueltos_raiz}</span>
                  <span className="mapa-metrica-etiqueta">Sueltos en raíz</span>
                </div>
                <div className="mapa-metrica metrica-exito">
                  <span className="mapa-metrica-valor">{datos.resumen.peso_total_texto}</span>
                  <span className="mapa-metrica-etiqueta">Peso total ({datos.resumen.archivos_total} arch)</span>
                </div>
              </>
            )}
          </div>
        )}
      </div>

      {error && <Aviso tipo="alerta">{error}</Aviso>}

      <div className="grafo-layout">
        <div className="panel-oscuro grafo-lienzo-contenedor">
          {nodosVisibles.length === 0 ? (
            <Ayuda>
              {cargando
                ? "Construyendo grafo documental y de archivos…"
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
                aria-label={
                  modo === "documental"
                    ? "Grafo visual interactivo de documentación y referencias al código"
                    : "Grafo visual interactivo de carpetas y archivos del proyecto"
                }
              >
                <defs>
                  <marker
                    id="grafo-doc-flecha"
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

                {columnas.map((col, idx) => (
                  <g key={col.id} transform={`translate(${MARGEN_X + idx * PASO_X}, 14)`}>
                    <rect
                      x={0}
                      y={0}
                      width={ANCHO_NODO}
                      height={22}
                      rx={6}
                      fill="rgba(255,255,255,0.04)"
                      stroke={col.color}
                      strokeOpacity={0.45}
                    />
                    <text x={10} y={15} fill={col.color} fontSize="11" fontWeight="600">
                      {col.titulo}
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
                  const dx = Math.max(42, Math.abs(x2 - x1) * 0.45);
                  const d =
                    orig.x === dest.x
                      ? `M ${x1} ${y1} C ${x1 + 42} ${y1}, ${x1 + 42} ${y2}, ${x1} ${y2}`
                      : `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;

                  const haySeleccion = Boolean(nodoSeleccionadoId);
                  const resaltada =
                    haySeleccion &&
                    (arista.origen === nodoSeleccionadoId || arista.destino === nodoSeleccionadoId);

                  return (
                    <path
                      key={`${arista.origen}->${arista.destino}:${arista.tipo}`}
                      d={d}
                      fill="none"
                      className={`grafo-arista ${resaltada ? "resaltada" : haySeleccion ? "atenuada" : ""}`}
                      markerEnd="url(#grafo-doc-flecha)"
                    >
                      <title>{`${arista.origen} —(${arista.tipo})→ ${arista.destino}`}</title>
                    </path>
                  );
                })}

                {nodosVisibles.map((nodo) => {
                  const p = posiciones.get(nodo.id);
                  if (!p) return null;
                  const esSeleccionado = nodo.id === nodoSeleccionadoId;
                  const esVecino = Boolean(nodoSeleccionadoId) && vecinosSeleccion.has(nodo.id);
                  const atenuado = Boolean(nodoSeleccionadoId) && !esVecino;

                  return (
                    <g
                      key={nodo.id}
                      transform={`translate(${p.x}, ${p.y})`}
                      className={`grafo-nodo ${esSeleccionado ? "seleccionado" : ""} ${
                        esVecino ? "impactado" : ""
                      } ${atenuado ? "atenuado" : ""}`}
                      onClick={() =>
                        setNodoSeleccionadoId((actual) => (actual === nodo.id ? null : nodo.id))
                      }
                      role="button"
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          setNodoSeleccionadoId((actual) => (actual === nodo.id ? null : nodo.id));
                        }
                      }}
                    >
                      <title>{`${nodo.etiqueta}${nodo.subetiqueta ? ` (${nodo.subetiqueta})` : ""}`}</title>
                      <rect
                        width={ANCHO_NODO}
                        height={ALTO_NODO}
                        rx={8}
                        fill={
                          esSeleccionado
                            ? "rgba(56, 189, 248, 0.18)"
                            : nodo.alerta
                              ? "rgba(248, 113, 113, 0.1)"
                              : "rgba(15, 23, 42, 0.86)"
                        }
                        stroke={esSeleccionado ? "#f8fafc" : nodo.color}
                        strokeWidth={esSeleccionado ? 2 : esVecino ? 1.6 : 1}
                        strokeDasharray={nodo.punteado ? "5 3" : undefined}
                      />
                      <circle cx={12} cy={15} r={4} fill={nodo.color} />
                      <text
                        x={22}
                        y={18}
                        fill="#e2e8f0"
                        fontSize="11.5"
                        fontFamily="var(--fuente-mono)"
                      >
                        {acortar(nodo.etiqueta, 25)}
                      </text>
                      {nodo.subetiqueta && (
                        <text x={22} y={32} fill="#94a3b8" fontSize="9.5">
                          {acortar(nodo.subetiqueta, 32)}
                        </text>
                      )}
                    </g>
                  );
                })}
              </svg>
            </div>
          )}

          {truncados > 0 && (
            <p className="ayuda-campo">
              Mostrando hasta {MAX_NODOS_POR_COLUMNA} nodos por columna ({truncados} más ocultos). Usa el buscador para filtrar.
            </p>
          )}
        </div>

        <aside className="panel-oscuro grafo-inspector" aria-label="Detalle del nodo seleccionado">
          <div className="barra-acciones-linea">
            <strong className="grafo-inspector-titulo">
              {modo === "documental" ? <FileText size={15} /> : <FolderTree size={15} />}
              <span>Detalle del nodo</span>
            </strong>
            <button
              type="button"
              className="boton-secundario"
              disabled={!datos}
              onClick={() => void manejarCopiarResumenIa()}
            >
              {copiado ? <Check size={13} /> : <Copy size={13} />}
              <span>{copiado ? "Copiado" : "Copiar resumen para IA"}</span>
            </button>
          </div>

          {nodoDocActivo ? (
            <div className="grafo-detalle-bloque">
              <div className="campo-grupo">
                <span className="etiqueta-item">
                  {nodoDocActivo.categoria.toUpperCase()} · {nodoDocActivo.estado.toUpperCase()}
                </span>
                <code className="celda-mono">{nodoDocActivo.etiqueta}</code>
                {nodoDocActivo.estado === "ok" && nodoDocActivo.categoria !== "codigo" && (
                  <span className="ayuda-campo">
                    {nodoDocActivo.tamano_texto} · {nodoDocActivo.lineas} líneas
                  </span>
                )}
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
                  Entrantes ({aristasEntrantes.length}) · Salientes ({aristasSalientes.length})
                </span>
                {aristasEntrantes.length + aristasSalientes.length > 0 ? (
                  <ul className="lista-archivos">
                    {aristasEntrantes.slice(0, 12).map((a) => (
                      <li key={`in-${a.origen}-${a.tipo}`}>
                        ← [{a.tipo}] {a.origen}
                      </li>
                    ))}
                    {aristasSalientes.slice(0, 12).map((a) => (
                      <li key={`out-${a.destino}-${a.tipo}`}>
                        → [{a.tipo}] {a.destino}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <Ayuda>Este nodo no tiene referencias registradas en el grafo actual.</Ayuda>
                )}
              </div>
            </div>
          ) : nodoArchivoActivo ? (
            <div className="grafo-detalle-bloque">
              <div className="campo-grupo">
                <span className="etiqueta-item">
                  {nodoArchivoActivo.tipo.toUpperCase()} · {nodoArchivoActivo.estado.toUpperCase()}
                </span>
                <code className="celda-mono">{nodoArchivoActivo.etiqueta}</code>
                <span className="ayuda-campo">
                  {nodoArchivoActivo.archivos} archivo(s) · {nodoArchivoActivo.peso_texto} · profundidad{" "}
                  {nodoArchivoActivo.profundidad}
                </span>
                {nodoArchivoActivo.detalle_estado && nodoArchivoActivo.detalle_estado !== "ok" && (
                  <span className="ayuda-campo">Motivo: {nodoArchivoActivo.detalle_estado}</span>
                )}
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
                  Conexiones ({aristasEntrantes.length + aristasSalientes.length})
                </span>
                <ul className="lista-archivos">
                  {aristasEntrantes.slice(0, 12).map((a) => (
                    <li key={`in-${a.origen}-${a.tipo}`}>
                      ← [{a.tipo}] {a.origen}
                    </li>
                  ))}
                  {aristasSalientes.slice(0, 12).map((a) => (
                    <li key={`out-${a.destino}-${a.tipo}`}>
                      → [{a.tipo}] {a.destino}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          ) : (
            <Ayuda>
              Haz clic en cualquier nodo del grafo SVG para inspeccionar sus conexiones, peso, estado y referencias.
            </Ayuda>
          )}

          {datos && datos.propuestas.length > 0 && (
            <div className="campo-grupo">
              <span className="campo-etiqueta">
                Propuestas de organización ({datos.propuestas.length})
              </span>
              <ul className="lista-archivos">
                {datos.propuestas.slice(0, 8).map((prop) => (
                  <li key={prop.id}>
                    [{prop.prioridad}] {prop.titulo}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
