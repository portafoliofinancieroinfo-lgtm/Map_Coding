import { useEffect, useMemo, useRef, useState } from "react";
import {
  Check,
  ClipboardCopy,
  Code2,
  Crosshair,
  FolderOpen,
  Globe,
  Layers,
  Monitor,
  Play,
  RefreshCw,
  ShieldCheck,
  Smartphone,
  Tablet,
  Trash2,
} from "lucide-react";
import {
  elegirCarpetaSistema,
  evaluarSello,
  generarCambiosMapa,
  generarMapaProyecto,
  iniciarSesionInspectorVivo,
  listarCatalogoVivo,
  listarMundo,
  sincronizarCatalogoVivo,
} from "../../Base/api";
import { Aviso } from "../../Base/componentes";
import { IFRAME_VISTA_PREVIA } from "../../Base/paletas";
import type {
  ConexionMapaProyecto,
  EntradaFrontMapa,
  EsquemaSqlMapa,
  MarcadorInspectorVivo,
  MundoPropuesta,
  PiezaCatalogoVivo,
  RespuestaMapaProyecto,
  ResultadoSello,
} from "../../Base/tipos";
import "./mapa.css";

type ModoLienzo = "vivo" | "catalogo" | "relaciones";
type AnchoDispositivo = "1280px" | "768px" | "375px";
type FiltroCatalogo = "todos" | "objeto" | "pantalla";
type PropuestaPantalla = MundoPropuesta & {
  nombre: string;
  origen_archivo: string;
  estado: string;
  html: string;
};

function normalizarPropuesta(item: MundoPropuesta): PropuestaPantalla {
  return {
    ...item,
    nombre: item.nombre || item.titulo || `Propuesta #${item.id}`,
    origen_archivo: item.origen_archivo || item.alcance || item.proyecto_ruta || "Sin origen",
    estado: item.estado || "borrador",
    html: item.html || item.html_saneado || "",
  };
}

interface MensajeElementoCrudo {
  tipo?: unknown;
  selector?: unknown;
  texto?: unknown;
  texto_visible?: unknown;
  estilos?: Record<string, unknown>;
  componente?: unknown;
  origen?:
    | string
    | {
        componente?: unknown;
        archivo?: unknown;
        linea?: unknown;
        fuente?: unknown;
      };
}

function normalizarRuta(ruta: string): string {
  return ruta.replace(/\\/g, "/").replace(/:\d+(?::\d+)?$/, "").trim().toLowerCase();
}

function coincidenRutas(a: string, b: string): boolean {
  const na = normalizarRuta(a);
  const nb = normalizarRuta(b);
  if (!na || !nb) return false;
  return na === nb || na.endsWith(`/${nb}`) || nb.endsWith(`/${na}`) || na.endsWith(nb) || nb.endsWith(na);
}

function construirPreviewHtml(pieza: PiezaCatalogoVivo): string {
  const cuerpo = pieza.html_snapshot?.trim()
    ? pieza.html_snapshot
    : `<div style="padding:12px;font-family:sans-serif;color:${IFRAME_VISTA_PREVIA.aviso};font-size:12px;">Sin snapshot HTML (${pieza.nombre})</div>`;
  return `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:8px;font-family:Inter,Segoe UI,sans-serif;background:${IFRAME_VISTA_PREVIA.fondo};color:${IFRAME_VISTA_PREVIA.texto};box-sizing:border-box;}*,*::before,*::after{box-sizing:border-box;}</style></head><body>${cuerpo}</body></html>`;
}

function extraerOrigenTexto(crudo: MensajeElementoCrudo): { origen: string; componente: string } {
  if (typeof crudo.origen === "string") {
    return {
      origen: crudo.origen,
      componente: typeof crudo.componente === "string" ? crudo.componente : "",
    };
  }
  if (crudo.origen && typeof crudo.origen === "object") {
    const fuente =
      typeof crudo.origen.fuente === "string"
        ? crudo.origen.fuente
        : typeof crudo.origen.archivo === "string"
          ? `${crudo.origen.archivo}${typeof crudo.origen.linea === "number" ? `:${crudo.origen.linea}` : ""}`
          : "";
    const componente =
      typeof crudo.origen.componente === "string"
        ? crudo.origen.componente
        : typeof crudo.componente === "string"
          ? crudo.componente
          : "";
    return { origen: fuente, componente };
  }
  return {
    origen: "",
    componente: typeof crudo.componente === "string" ? crudo.componente : "",
  };
}

export function MapaVisual() {
  const [rutaApp, setRutaApp] = useState("");
  const [urlApp, setUrlApp] = useState("http://127.0.0.1:5173");
  const [urlProxy, setUrlProxy] = useState("");
  const [modo, setModo] = useState<ModoLienzo>("vivo");
  const [anchoDispositivo, setAnchoDispositivo] = useState<AnchoDispositivo>("1280px");
  const [modoMarcar, setModoMarcar] = useState(false);

  const [mapa, setMapa] = useState<RespuestaMapaProyecto | null>(null);
  const [piezas, setPiezas] = useState<PiezaCatalogoVivo[]>([]);
  const [filtroCatalogo, setFiltroCatalogo] = useState<FiltroCatalogo>("todos");
  const [busqueda, setBusqueda] = useState("");

  const [archivoSeleccionado, setArchivoSeleccionado] = useState("");
  const [piezaSeleccionadaId, setPiezaSeleccionadaId] = useState("");

  const [marcadores, setMarcadores] = useState<MarcadorInspectorVivo[]>([]);
  const [indiceMarcadorActivo, setIndiceMarcadorActivo] = useState<number>(-1);

  const [cargandoIndice, setCargandoIndice] = useState(false);
  const [cargandoVivo, setCargandoVivo] = useState(false);
  const [sello, setSello] = useState<ResultadoSello | null>(null);
  const [cargandoSello, setCargandoSello] = useState(false);
  const [propuestas, setPropuestas] = useState<PropuestaPantalla[]>([]);
  const [propuestaActiva, setPropuestaActiva] = useState<PropuestaPantalla | null>(null);
  const [estadoAviso, setEstadoAviso] = useState<{ tipo: "info" | "alerta" | "exito"; texto: string } | null>(null);
  const [copiadoReciente, setCopiadoReciente] = useState<"" | "cambios" | "contexto">("");

  const iframeRef = useRef<HTMLIFrameElement | null>(null);

  useEffect(() => {
    void (async () => {
      const resCatalogo = await listarCatalogoVivo();
      let rutaInicial = "";
      if (resCatalogo.ok) {
        setPiezas(resCatalogo.datos.piezas);
        if (resCatalogo.datos.ruta_app) {
          rutaInicial = resCatalogo.datos.ruta_app;
          setRutaApp((actual) => actual || resCatalogo.datos.ruta_app);
        }
      }
      const resPropuestas = await listarMundo<MundoPropuesta>(
        "propuestas",
        rutaInicial || undefined
      );
      if (resPropuestas.ok) {
        setPropuestas(resPropuestas.datos.map(normalizarPropuesta));
      }
    })();
  }, []);

  useEffect(() => {
    function manejarMensaje(evento: MessageEvent) {
      const datos = evento.data as MensajeElementoCrudo | null;
      if (!datos || typeof datos !== "object" || datos.tipo !== "mapstudio:elemento") {
        return;
      }
      const selector = typeof datos.selector === "string" ? datos.selector : "";
      if (!selector) return;

      const textoVisible =
        typeof datos.texto_visible === "string"
          ? datos.texto_visible
          : typeof datos.texto === "string"
            ? datos.texto
            : "";

      const estilosCrudos = datos.estilos ?? {};
      const estilos: Record<string, string> = {
        color: typeof estilosCrudos.color === "string" ? estilosCrudos.color : "",
        backgroundColor:
          typeof estilosCrudos.backgroundColor === "string" ? estilosCrudos.backgroundColor : "",
        fontSize: typeof estilosCrudos.fontSize === "string" ? estilosCrudos.fontSize : "",
        padding: typeof estilosCrudos.padding === "string" ? estilosCrudos.padding : "",
      };

      const { origen, componente } = extraerOrigenTexto(datos);

      setMarcadores((previos) => {
        const numero = previos.length + 1;
        const nuevo: MarcadorInspectorVivo = {
          numero,
          selector,
          texto_visible: textoVisible,
          texto_nuevo: textoVisible,
          estilos_antes: { ...estilos },
          estilos_despues: { ...estilos },
          origen,
          componente,
          nota: "",
        };
        const siguiente = [...previos, nuevo];
        setIndiceMarcadorActivo(siguiente.length - 1);
        return siguiente;
      });

      if (origen) {
        setArchivoSeleccionado(origen);
      }
    }

    window.addEventListener("message", manejarMensaje);
    return () => window.removeEventListener("message", manejarMensaje);
  }, []);

  function enviarModoIframe(activo: boolean) {
    iframeRef.current?.contentWindow?.postMessage({ tipo: "mapstudio:modo", activo }, "*");
  }

  function alternarModoMarcar() {
    const siguiente = !modoMarcar;
    setModoMarcar(siguiente);
    enviarModoIframe(siguiente);
  }

  async function manejarElegirCarpeta() {
    const res = await elegirCarpetaSistema(rutaApp);
    if (!res.ok) {
      setEstadoAviso({ tipo: "alerta", texto: res.error });
      return;
    }
    if (!res.datos.cancelado && res.datos.ruta) {
      setRutaApp(res.datos.ruta);
    }
  }

  async function manejarIndexarProyecto() {
    setCargandoIndice(true);
    setEstadoAviso(null);
    try {
      const [resMapa, resCatalogo] = await Promise.all([
        generarMapaProyecto({ ruta_app: rutaApp.trim() || undefined, forzar: true }),
        sincronizarCatalogoVivo({ ruta_app: rutaApp.trim() || undefined }),
      ]);

      if (!resMapa.ok) {
        setEstadoAviso({ tipo: "alerta", texto: resMapa.error });
        return;
      }

      setMapa(resMapa.datos);
      if (resMapa.datos.ruta_app && !rutaApp.trim()) {
        setRutaApp(resMapa.datos.ruta_app);
      }
      if (resMapa.datos.front.length > 0 && !archivoSeleccionado) {
        setArchivoSeleccionado(resMapa.datos.front[0].archivo);
      }

      if (resCatalogo.ok) {
        setPiezas(resCatalogo.datos.piezas);
      }

      const rutaDestino = (resMapa.datos.ruta_app || rutaApp).trim();
      const [resSello, resPropuestas] = await Promise.all([
        evaluarSello(rutaDestino),
        listarMundo<MundoPropuesta>("propuestas", rutaDestino || undefined),
      ]);
      if (resSello.ok) {
        setSello(resSello.datos);
      }
      if (resPropuestas.ok) {
        setPropuestas(resPropuestas.datos.map(normalizarPropuesta));
      }

      setEstadoAviso({
        tipo: "exito",
        texto: `Indexado: ${resMapa.datos.resumen.total_front} archivos front, ${resMapa.datos.resumen.total_endpoints_back} endpoints y ${resCatalogo.ok ? resCatalogo.datos.resumen.total : 0} piezas de catalogo.`,
      });
    } finally {
      setCargandoIndice(false);
    }
  }

  async function manejarEvaluarSello() {
    setCargandoSello(true);
    setEstadoAviso(null);
    try {
      const res = await evaluarSello(rutaApp.trim());
      if (!res.ok) {
        setEstadoAviso({ tipo: "alerta", texto: res.error });
        return;
      }
      setSello(res.datos);
    } finally {
      setCargandoSello(false);
    }
  }

  function manejarClickHallazgoSello(archivo: string, linea: number) {
    const coincidencia = mapa?.front.find((item) => coincidenRutas(item.archivo, archivo));
    setArchivoSeleccionado(coincidencia ? coincidencia.archivo : archivo);
    if (coincidencia) {
      setModo("relaciones");
    }
    if (navigator.clipboard?.writeText) {
      void navigator.clipboard.writeText(`${archivo}:${linea}`).catch(() => undefined);
    }
  }

  async function manejarConectarVivo() {
    if (!urlApp.trim()) {
      setEstadoAviso({ tipo: "alerta", texto: "Indica una URL local para conectar en vivo." });
      return;
    }
    setCargandoVivo(true);
    setEstadoAviso(null);
    try {
      const res = await iniciarSesionInspectorVivo(urlApp);
      if (!res.ok) {
        setEstadoAviso({ tipo: "alerta", texto: res.error });
        return;
      }
      setUrlProxy(res.datos.url_proxy);
      setModo("vivo");
      setEstadoAviso({
        tipo: "exito",
        texto: `Conectado al proxy mismo-origen (${res.datos.url_app}). Activa "Marcar #n" para inspeccionar.`,
      });
    } finally {
      setCargandoVivo(false);
    }
  }

  const marcadorActivo =
    indiceMarcadorActivo >= 0 && indiceMarcadorActivo < marcadores.length
      ? marcadores[indiceMarcadorActivo]
      : null;

  function actualizarMarcadorActivo(
    cambios: Partial<MarcadorInspectorVivo>,
    cssPreview?: Record<string, string>,
    textoPreview?: string
  ) {
    if (indiceMarcadorActivo < 0) return;
    const actual = marcadores[indiceMarcadorActivo];
    if (!actual) return;

    setMarcadores((previos) =>
      previos.map((item, idx) => (idx === indiceMarcadorActivo ? { ...item, ...cambios } : item))
    );

    if (actual.selector && (cssPreview || textoPreview !== undefined)) {
      iframeRef.current?.contentWindow?.postMessage(
        {
          tipo: "mapstudio:preview",
          selector: actual.selector,
          ...(cssPreview ? { css: cssPreview } : {}),
          ...(textoPreview !== undefined ? { texto: textoPreview } : {}),
        },
        "*"
      );
    }
  }

  function actualizarEstiloMarcador(prop: string, valor: string) {
    if (!marcadorActivo) return;
    const nuevosEstilos = {
      ...marcadorActivo.estilos_despues,
      [prop]: valor,
    };
    actualizarMarcadorActivo({ estilos_despues: nuevosEstilos }, { [prop]: valor });
  }

  function eliminarMarcador(indice: number) {
    setMarcadores((previos) => {
      const filtrados = previos
        .filter((_, idx) => idx !== indice)
        .map((item, idx) => ({ ...item, numero: idx + 1 }));
      setIndiceMarcadorActivo((actual) => {
        if (filtrados.length === 0) return -1;
        if (actual >= filtrados.length) return filtrados.length - 1;
        return actual;
      });
      return filtrados;
    });
  }

  const piezasFiltradas = useMemo(() => {
    const termino = busqueda.trim().toLowerCase();
    return piezas.filter((pieza) => {
      if (filtroCatalogo !== "todos" && pieza.tipo !== filtroCatalogo) return false;
      if (!termino) return true;
      return (
        pieza.nombre.toLowerCase().includes(termino) ||
        pieza.grupo.toLowerCase().includes(termino) ||
        pieza.archivo_origen.toLowerCase().includes(termino)
      );
    });
  }, [piezas, filtroCatalogo, busqueda]);

  const frontFiltrado = useMemo(() => {
    const lista = mapa?.front ?? [];
    const termino = busqueda.trim().toLowerCase();
    if (!termino) return lista;
    return lista.filter(
      (item) =>
        item.archivo.toLowerCase().includes(termino) ||
        item.llamadas_api.some((llamada) => llamada.toLowerCase().includes(termino))
    );
  }, [mapa, busqueda]);

  const rutaOrigenActiva = marcadorActivo?.origen || archivoSeleccionado;

  const entradaFrontActiva: EntradaFrontMapa | null = useMemo(() => {
    if (!mapa || !rutaOrigenActiva) return null;
    return (
      mapa.front.find((item) => coincidenRutas(item.archivo, rutaOrigenActiva)) ?? null
    );
  }, [mapa, rutaOrigenActiva]);

  const conexionesRelacionadas: ConexionMapaProyecto[] = useMemo(() => {
    if (!mapa || !rutaOrigenActiva) return [];
    const llamadas = new Set(entradaFrontActiva?.llamadas_api ?? []);
    return mapa.conexiones.filter((conn) => {
      if (llamadas.has(conn.ruta)) return true;
      return conn.archivos_front.some((arch) => coincidenRutas(arch, rutaOrigenActiva));
    });
  }, [mapa, rutaOrigenActiva, entradaFrontActiva]);

  const sqlRelacionado: EsquemaSqlMapa[] = useMemo(() => {
    if (!mapa) return [];
    if (conexionesRelacionadas.length === 0) return mapa.esquemas_sql.slice(0, 8);
    const textoBack = conexionesRelacionadas
      .flatMap((c) => c.endpoints_back.map((e) => `${e.archivo} ${e.funcion}`.toLowerCase()))
      .join(" ");
    const filtrados = mapa.esquemas_sql.filter((sq) =>
      textoBack.includes(sq.tabla.toLowerCase())
    );
    return filtrados.length > 0 ? filtrados : mapa.esquemas_sql.slice(0, 8);
  }, [mapa, conexionesRelacionadas]);

  async function copiarAlPortapapeles(texto: string, tipo: "cambios" | "contexto") {
    try {
      await navigator.clipboard.writeText(texto);
      setCopiadoReciente(tipo);
      setTimeout(() => setCopiadoReciente(""), 1800);
    } catch {
      setEstadoAviso({
        tipo: "alerta",
        texto: "No se pudo acceder al portapapeles del navegador.",
      });
    }
  }

  async function manejarCopiarCambiosMapa() {
    if (marcadores.length === 0) {
      setEstadoAviso({
        tipo: "info",
        texto: "Marca al menos un elemento en la app en vivo antes de copiar CAMBIOS MAPA.",
      });
      return;
    }
    const res = await generarCambiosMapa(urlApp, marcadores);
    if (!res.ok) {
      setEstadoAviso({ tipo: "alerta", texto: res.error });
      return;
    }
    await copiarAlPortapapeles(res.datos.cambios_mapa, "cambios");
    setEstadoAviso({
      tipo: "exito",
      texto: `Copiado CAMBIOS MAPA con ${res.datos.total} marcador(es).`,
    });
  }

  async function manejarCopiarContextoMapa() {
    const lineas: string[] = ["CONTEXTO MAPA"];
    if (rutaApp.trim()) lineas.push(`Proyecto: ${rutaApp.trim()}`);
    if (rutaOrigenActiva) lineas.push(`Archivo origen: ${rutaOrigenActiva}`);
    if (marcadorActivo?.componente) lineas.push(`Componente: ${marcadorActivo.componente}`);
    if (marcadorActivo?.selector) lineas.push(`Selector: ${marcadorActivo.selector}`);

    if (entradaFrontActiva?.imports.length) {
      lineas.push(`Imports (${entradaFrontActiva.imports.length}): ${entradaFrontActiva.imports.join(", ")}`);
    }

    if (conexionesRelacionadas.length > 0) {
      lineas.push("Endpoints y Handlers Backend:");
      for (const conn of conexionesRelacionadas) {
        const handlers =
          conn.endpoints_back.length > 0
            ? conn.endpoints_back.map((e) => `${e.archivo}:${e.linea} (${e.funcion})`).join(", ")
            : "sin_handler";
        lineas.push(`- [${conn.estado}] ${conn.metodos_back.join("/") || "REQ"} ${conn.ruta} -> ${handlers}`);
      }
    } else if (entradaFrontActiva?.llamadas_api.length) {
      lineas.push(`Llamadas API: ${entradaFrontActiva.llamadas_api.join(", ")}`);
    }

    if (sqlRelacionado.length > 0) {
      lineas.push("Tablas SQL:");
      for (const sq of sqlRelacionado) {
        lineas.push(`- ${sq.tabla} (${sq.archivo}:${sq.linea})`);
      }
    }

    await copiarAlPortapapeles(lineas.join("\n"), "contexto");
    setEstadoAviso({
      tipo: "exito",
      texto: "Copiado CONTEXTO MAPA al portapapeles.",
    });
  }

  return (
    <div className="mapa-ide">
      <header className="mapa-barra" aria-label="Proyecto activo y modos del mapa">
        <div className="mapa-barra-fila">
          <div className="mapa-campo-ruta">
            <input
              type="text"
              className="mapa-input"
              value={rutaApp}
              onChange={(ev) => setRutaApp(ev.target.value)}
              placeholder="Ruta del proyecto local (vacia = workspace actual)"
              aria-label="Ruta del proyecto"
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
              disabled={cargandoIndice}
              onClick={() => void manejarIndexarProyecto()}
            >
              <RefreshCw size={14} />
              <span>{cargandoIndice ? "Indexando..." : "Indexar proyecto"}</span>
            </button>
          </div>

          <div className="mapa-campo-url">
            <input
              type="text"
              className="mapa-input"
              value={urlApp}
              onChange={(ev) => setUrlApp(ev.target.value)}
              placeholder="http://127.0.0.1:5173"
              aria-label="URL de la app en vivo"
            />
            <button
              type="button"
              className="boton-secundario"
              disabled={cargandoVivo}
              onClick={() => void manejarConectarVivo()}
            >
              <Play size={14} />
              <span>{cargandoVivo ? "Conectando..." : "Conectar en vivo"}</span>
            </button>
          </div>
        </div>

        <div className="mapa-barra-fila">
          <div className="mapa-modos" role="tablist" aria-label="Modos de lienzo">
            <button
              type="button"
              role="tab"
              aria-selected={modo === "vivo"}
              className={`mapa-modo-btn ${modo === "vivo" ? "activo" : ""}`}
              onClick={() => setModo("vivo")}
            >
              <Globe size={14} />
              <span>App en vivo</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={modo === "catalogo"}
              className={`mapa-modo-btn ${modo === "catalogo" ? "activo" : ""}`}
              onClick={() => setModo("catalogo")}
            >
              <Layers size={14} />
              <span>Objetos visuales</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={modo === "relaciones"}
              className={`mapa-modo-btn ${modo === "relaciones" ? "activo" : ""}`}
              onClick={() => setModo("relaciones")}
            >
              <Code2 size={14} />
              <span>Relaciones (Codigo)</span>
            </button>
          </div>

          <div className="mapa-metricas">
            {mapa && (
              <>
                <span className="mapa-pildora">Front: {mapa.resumen.total_front}</span>
                <span className="mapa-pildora">Back: {mapa.resumen.total_endpoints_back}</span>
                <span className="mapa-pildora ok">Conectadas: {mapa.resumen.conectadas}</span>
              </>
            )}
            <span className="mapa-pildora">Catalogo: {piezas.length}</span>
            <span className={`mapa-pildora ${sello && sello.puntaje >= 80 ? "ok" : ""}`}>
              Sello: {sello ? `${sello.puntaje}/100` : "--"}
            </span>
          </div>
        </div>
      </header>

      {estadoAviso && <Aviso tipo={estadoAviso.tipo}>{estadoAviso.texto}</Aviso>}

      <div className="mapa-espacio">
        <section className="mapa-lienzo" aria-label="Lienzo principal">
          <div className="mapa-lienzo-cabecera">
            {modo === "vivo" && (
              <>
                <div className="mapa-controles-grupo" role="group" aria-label="Tamano de pantalla">
                  <button
                    type="button"
                    className={`mapa-chip ${anchoDispositivo === "1280px" ? "activo" : ""}`}
                    onClick={() => setAnchoDispositivo("1280px")}
                  >
                    <Monitor size={13} />
                    <span>1280px</span>
                  </button>
                  <button
                    type="button"
                    className={`mapa-chip ${anchoDispositivo === "768px" ? "activo" : ""}`}
                    onClick={() => setAnchoDispositivo("768px")}
                  >
                    <Tablet size={13} />
                    <span>768px</span>
                  </button>
                  <button
                    type="button"
                    className={`mapa-chip ${anchoDispositivo === "375px" ? "activo" : ""}`}
                    onClick={() => setAnchoDispositivo("375px")}
                  >
                    <Smartphone size={13} />
                    <span>375px</span>
                  </button>
                </div>

                <div className="mapa-controles-grupo">
                  <button
                    type="button"
                    aria-pressed={modoMarcar}
                    className={`mapa-chip ${modoMarcar ? "marcar-activo" : ""}`}
                    onClick={alternarModoMarcar}
                  >
                    <Crosshair size={13} />
                    <span>{modoMarcar ? "Marcando #n (Activo)" : "Marcar #n"}</span>
                  </button>
                </div>
              </>
            )}

            {modo === "catalogo" && (
              <>
                <div className="mapa-controles-grupo">
                  {(["todos", "objeto", "pantalla"] as const).map((tipo) => (
                    <button
                      key={tipo}
                      type="button"
                      className={`mapa-chip ${filtroCatalogo === tipo ? "activo" : ""}`}
                      onClick={() => setFiltroCatalogo(tipo)}
                    >
                      {tipo}
                    </button>
                  ))}
                </div>
                <input
                  type="search"
                  className="mapa-input"
                  style={{ maxWidth: 260 }}
                  value={busqueda}
                  onChange={(ev) => setBusqueda(ev.target.value)}
                  placeholder="Filtrar pieza u origen..."
                  aria-label="Filtrar objetos visuales"
                />
              </>
            )}

            {modo === "relaciones" && (
              <>
                <span className="mapa-pildora">
                  {frontFiltrado.length} archivos frontend indexados
                </span>
                <input
                  type="search"
                  className="mapa-input"
                  style={{ maxWidth: 280 }}
                  value={busqueda}
                  onChange={(ev) => setBusqueda(ev.target.value)}
                  placeholder="Filtrar archivo o /api/..."
                  aria-label="Filtrar relaciones de codigo"
                />
              </>
            )}
          </div>

          <div className="mapa-lienzo-cuerpo">
            {propuestaActiva ? (
              <div className="mapa-propuesta-vista">
                <div className="mapa-propuesta-barra">
                  <strong>{propuestaActiva.nombre}</strong>
                  <button
                    type="button"
                    className="boton-secundario"
                    onClick={() => setPropuestaActiva(null)}
                  >
                    Volver a la app
                  </button>
                </div>
                <iframe
                  title={propuestaActiva.nombre}
                  sandbox=""
                  srcDoc={propuestaActiva.html}
                  className="mapa-iframe"
                />
              </div>
            ) : (
              <>
                {modo === "vivo" && (
              urlProxy ? (
                <div className="mapa-iframe-envoltorio">
                  <div className="mapa-iframe-marco" style={{ maxWidth: anchoDispositivo }}>
                    <iframe
                      ref={iframeRef}
                      src={urlProxy}
                      title="App en vivo inspeccionada"
                      className="mapa-iframe-vivo"
                      onLoad={() => enviarModoIframe(modoMarcar)}
                    />
                  </div>
                </div>
              ) : (
                <div className="mapa-vacio">
                  <Globe size={34} />
                  <h3>Conecta tu app local en vivo</h3>
                  <p>
                    Ingresa la URL local (por ejemplo <code>http://127.0.0.1:5173</code> o{" "}
                    <code>http://127.0.0.1:8765</code>) y pulsa <strong>Conectar en vivo</strong> para
                    inspeccionar componentes React, editar CSS en caliente y marcar cambios #n.
                  </p>
                  <button
                    type="button"
                    className="boton-primario"
                    onClick={() => void manejarConectarVivo()}
                  >
                    <Play size={14} />
                    <span>Conectar {urlApp}</span>
                  </button>
                </div>
              )
            )}

            {modo === "catalogo" && (
              piezasFiltradas.length > 0 ? (
                <div className="mapa-catalogo-grilla">
                  {piezasFiltradas.map((pieza) => (
                    <article
                      key={pieza.id}
                      className={`mapa-pieza-tarjeta ${
                        piezaSeleccionadaId === pieza.id ? "activa" : ""
                      }`}
                      onClick={() => {
                        setPiezaSeleccionadaId(pieza.id);
                        if (pieza.archivo_origen) {
                          setArchivoSeleccionado(pieza.archivo_origen);
                        }
                      }}
                    >
                      <div className="mapa-pieza-cabecera">
                        <h3 className="mapa-pieza-titulo" title={pieza.nombre}>
                          {pieza.nombre}
                        </h3>
                        <span className={`mapa-estado-badge ${pieza.estado}`}>
                          {pieza.estado}
                        </span>
                      </div>
                      <div className="mapa-pieza-meta" title={pieza.archivo_origen}>
                        {pieza.tipo} · {pieza.grupo} · {pieza.archivo_origen || "sin origen"}
                      </div>
                      <div className="mapa-pieza-preview">
                        <iframe
                          title={`Preview ${pieza.nombre}`}
                          className="mapa-pieza-iframe"
                          sandbox=""
                          srcDoc={construirPreviewHtml(pieza)}
                        />
                      </div>
                    </article>
                  ))}
                </div>
              ) : (
                <div className="mapa-vacio">
                  <Layers size={34} />
                  <h3>Catalogo vivo vacio</h3>
                  <p>
                    Pulsa <strong>Indexar proyecto</strong> para sincronizar objetos y pantallas desde
                    el codigo fuente hacia la grilla visual.
                  </p>
                </div>
              )
            )}

            {modo === "relaciones" && (
              mapa ? (
                <div className="mapa-relaciones-grid">
                  <div className="mapa-lista-archivos" role="listbox" aria-label="Archivos front">
                    {frontFiltrado.map((item) => (
                      <button
                        key={item.archivo}
                        type="button"
                        role="option"
                        aria-selected={coincidenRutas(item.archivo, rutaOrigenActiva)}
                        className={`mapa-archivo-btn ${
                          coincidenRutas(item.archivo, rutaOrigenActiva) ? "activo" : ""
                        }`}
                        onClick={() => setArchivoSeleccionado(item.archivo)}
                      >
                        <span className="mapa-archivo-nombre">{item.archivo}</span>
                        <span className="mapa-archivo-sub">
                          {item.imports.length} imports · {item.llamadas_api.length} llamadas API
                        </span>
                      </button>
                    ))}
                  </div>

                  <div className="mapa-detalle-archivo">
                    {entradaFrontActiva ? (
                      <>
                        <div className="mapa-bloque-relacion">
                          <h4>Archivo seleccionado</h4>
                          <div className="mapa-codigo-item">{entradaFrontActiva.archivo}</div>
                        </div>

                        <div className="mapa-bloque-relacion">
                          <h4>Imports ({entradaFrontActiva.imports.length})</h4>
                          <ul className="mapa-lista-codigo">
                            {entradaFrontActiva.imports.length > 0 ? (
                              entradaFrontActiva.imports.map((imp) => (
                                <li key={imp} className="mapa-codigo-item">
                                  {imp}
                                </li>
                              ))
                            ) : (
                              <li className="mapa-codigo-item">Sin imports registrados</li>
                            )}
                          </ul>
                        </div>

                        <div className="mapa-bloque-relacion">
                          <h4>Llamadas API y Handlers Backend ({conexionesRelacionadas.length})</h4>
                          <ul className="mapa-lista-codigo">
                            {conexionesRelacionadas.length > 0 ? (
                              conexionesRelacionadas.map((conn) => (
                                <li key={conn.ruta} className="mapa-codigo-item">
                                  <strong>{conn.metodos_back.join("/") || "API"}</strong> {conn.ruta}{" "}
                                  ({conn.estado})
                                  {conn.endpoints_back.map((ep) => (
                                    <div key={`${ep.archivo}:${ep.linea}:${ep.funcion}`}>
                                      ↳ {ep.archivo}:{ep.linea} · {ep.funcion}
                                    </div>
                                  ))}
                                </li>
                              ))
                            ) : entradaFrontActiva.llamadas_api.length > 0 ? (
                              entradaFrontActiva.llamadas_api.map((api) => (
                                <li key={api} className="mapa-codigo-item">
                                  {api}
                                </li>
                              ))
                            ) : (
                              <li className="mapa-codigo-item">Sin llamadas /api/... detectadas</li>
                            )}
                          </ul>
                        </div>

                        <div className="mapa-bloque-relacion">
                          <h4>Tablas SQL asociadas ({sqlRelacionado.length})</h4>
                          <ul className="mapa-lista-codigo">
                            {sqlRelacionado.length > 0 ? (
                              sqlRelacionado.map((sq) => (
                                <li key={`${sq.archivo}:${sq.linea}:${sq.tabla}`} className="mapa-codigo-item">
                                  {sq.tabla} — {sq.archivo}:{sq.linea}
                                </li>
                              ))
                            ) : (
                              <li className="mapa-codigo-item">Sin tablas SQL detectadas</li>
                            )}
                          </ul>
                        </div>
                      </>
                    ) : (
                      <div className="mapa-vacio">
                        <Code2 size={28} />
                        <h3>Selecciona un archivo front</h3>
                        <p>Haz clic en cualquier archivo de la izquierda para ver su trazabilidad completa.</p>
                      </div>
                    )}
                  </div>
                </div>
              ) : (
                <div className="mapa-vacio">
                  <Code2 size={34} />
                  <h3>Sin indice de relaciones</h3>
                  <p>
                    Pulsa <strong>Indexar proyecto</strong> para construir el grafo entre pantallas,
                    llamadas <code>/api/...</code>, handlers <code>archivo:linea</code> y tablas SQL.
                  </p>
                </div>
              )
            )}
              </>
            )}
          </div>
        </section>

        <aside className="mapa-inspector" aria-label="Inspector y Modo Desarrollador">
          <div className="mapa-inspector-titulo">
            <h2>Inspector & Modo Dev</h2>
            {marcadores.length > 0 && (
              <button
                type="button"
                className="mapa-chip"
                onClick={() => {
                  setMarcadores([]);
                  setIndiceMarcadorActivo(-1);
                }}
              >
                <Trash2 size={12} />
                <span>Limpiar</span>
              </button>
            )}
          </div>

          <div className="mapa-caja-origen">
            <strong>{marcadorActivo?.componente || "Origen activo"}</strong>
            <code>{rutaOrigenActiva || "Selecciona un archivo o marca un elemento"}</code>
            {marcadorActivo?.selector && (
              <code>Selector: {marcadorActivo.selector}</code>
            )}
          </div>

          <div>
            <div className="campo-etiqueta" style={{ marginBottom: 6 }}>
              Marcadores ({marcadores.length})
            </div>
            {marcadores.length > 0 ? (
              <div className="mapa-marcadores-lista">
                {marcadores.map((item, idx) => (
                  <div
                    key={`${item.selector ?? "sel"}-${idx}`}
                    className={`mapa-marcador-item ${idx === indiceMarcadorActivo ? "activo" : ""}`}
                    onClick={() => {
                      setIndiceMarcadorActivo(idx);
                      if (item.origen) setArchivoSeleccionado(item.origen);
                    }}
                  >
                    <span className="mapa-marcador-num">#{item.numero ?? idx + 1}</span>
                    <div className="mapa-marcador-info">
                      <div>{item.componente || item.texto_visible || item.selector}</div>
                      <small>{item.origen || item.selector}</small>
                    </div>
                    <button
                      type="button"
                      className="mapa-chip"
                      aria-label={`Eliminar marcador ${idx + 1}`}
                      onClick={(ev) => {
                        ev.stopPropagation();
                        eliminarMarcador(idx);
                      }}
                    >
                      ×
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <p className="ayuda-campo" style={{ margin: 0 }}>
                Activa <strong>Marcar #n</strong> y haz clic sobre la app en vivo para capturar elementos.
              </p>
            )}
          </div>

          {marcadorActivo && (
            <div className="mapa-editor-grid">
              <div className="campo-etiqueta">Edicion en vivo (#{marcadorActivo.numero})</div>
              <div className="mapa-editor-fila">
                <label htmlFor="mapa-txt">Texto</label>
                <input
                  id="mapa-txt"
                  type="text"
                  className="mapa-input"
                  value={marcadorActivo.texto_nuevo ?? ""}
                  onChange={(ev) => {
                    const val = ev.target.value;
                    actualizarMarcadorActivo({ texto_nuevo: val }, undefined, val);
                  }}
                />
              </div>
              <div className="mapa-editor-fila">
                <label htmlFor="mapa-color">color</label>
                <input
                  id="mapa-color"
                  type="text"
                  className="mapa-input"
                  value={marcadorActivo.estilos_despues?.color ?? ""}
                  onChange={(ev) => actualizarEstiloMarcador("color", ev.target.value)}
                />
              </div>
              <div className="mapa-editor-fila">
                <label htmlFor="mapa-bg">background</label>
                <input
                  id="mapa-bg"
                  type="text"
                  className="mapa-input"
                  value={marcadorActivo.estilos_despues?.backgroundColor ?? ""}
                  onChange={(ev) => actualizarEstiloMarcador("backgroundColor", ev.target.value)}
                />
              </div>
              <div className="mapa-editor-fila">
                <label htmlFor="mapa-fs">fontSize</label>
                <input
                  id="mapa-fs"
                  type="text"
                  className="mapa-input"
                  value={marcadorActivo.estilos_despues?.fontSize ?? ""}
                  onChange={(ev) => actualizarEstiloMarcador("fontSize", ev.target.value)}
                />
              </div>
              <div className="mapa-editor-fila">
                <label htmlFor="mapa-pad">padding</label>
                <input
                  id="mapa-pad"
                  type="text"
                  className="mapa-input"
                  value={marcadorActivo.estilos_despues?.padding ?? ""}
                  onChange={(ev) => actualizarEstiloMarcador("padding", ev.target.value)}
                />
              </div>
              <textarea
                className="mapa-textarea"
                placeholder="Nota para el agente (ej. alinear boton y usar token primario)"
                value={marcadorActivo.nota ?? ""}
                onChange={(ev) => actualizarMarcadorActivo({ nota: ev.target.value })}
                aria-label="Nota del marcador"
              />
            </div>
          )}

          <div>
            <div className="campo-etiqueta" style={{ marginBottom: 6 }}>
              API y Handlers Backend ({conexionesRelacionadas.length})
            </div>
            {conexionesRelacionadas.length > 0 ? (
              <ul className="mapa-lista-codigo">
                {conexionesRelacionadas.map((conn) => (
                  <li key={conn.ruta} className="mapa-codigo-item">
                    <strong>{conn.metodos_back.join("/") || "API"}</strong> {conn.ruta}
                    {conn.endpoints_back.map((ep) => (
                      <div key={`${ep.archivo}:${ep.linea}`}>
                        {ep.archivo}:{ep.linea} ({ep.funcion})
                      </div>
                    ))}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="ayuda-campo" style={{ margin: 0 }}>
                {mapa
                  ? "No hay endpoints cruzados para el origen actual."
                  : "Indexa el proyecto para cruzar rutas API y handlers archivo:linea."}
              </p>
            )}
          </div>

          <div className="sello-tarjeta-inspector">
            <div className="sello-cabecera">
              <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                <ShieldCheck size={14} />
                <strong>Sello de originalidad</strong>
              </div>
              <button
                type="button"
                className="mapa-chip"
                onClick={() => void manejarEvaluarSello()}
                disabled={cargandoSello}
              >
                <RefreshCw size={12} className={cargandoSello ? "girar" : undefined} />
                <span>{cargandoSello ? "Evaluando..." : "Evaluar Sello"}</span>
              </button>
            </div>

            {sello ? (
              <>
                <div className="sello-puntaje-fila">
                  <strong className="sello-puntaje-valor">{sello.puntaje}/100</strong>
                  <span className="ayuda-campo" style={{ margin: 0 }}>
                    {sello.total_hallazgos} hallazgo(s)
                  </span>
                </div>

                <div className="sello-desglose">
                  <span className="sello-nivel">Piso: {sello.desglose.piso ?? 0}</span>
                  <span className="sello-nivel">Reflejo: {sello.desglose.reflejo ?? 0}</span>
                  <span className="sello-nivel">Acabado: {sello.desglose.acabado ?? 0}</span>
                </div>

                {sello.hallazgos.length === 0 ? (
                  <p className="ayuda-campo" style={{ margin: 0 }}>
                    Sin hallazgos de originalidad.
                  </p>
                ) : (
                  <div className="sello-lista">
                    {sello.hallazgos.map((h, idx) => (
                      <div key={`${h.id}-${h.archivo}-${h.linea}-${idx}`} className="sello-hallazgo">
                        <div className="sello-hallazgo-top">
                          <span className="etiqueta-item">{h.id}</span>
                          <span className="sello-nivel-badge">{h.nivel}</span>
                        </div>
                        <button
                          type="button"
                          className="sello-ruta-btn"
                          title="Seleccionar en mapa y copiar archivo:linea"
                          onClick={() => manejarClickHallazgoSello(h.archivo, h.linea)}
                        >
                          {h.archivo}:{h.linea}
                        </button>
                        {h.como_arreglar && (
                          <p className="sello-arreglar">{h.como_arreglar}</p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </>
            ) : (
              <p className="ayuda-campo" style={{ margin: 0 }}>
                Pulsa <strong>Evaluar Sello</strong> o actualiza el mapa para medir originalidad sin IA.
              </p>
            )}
          </div>

          <div className="mapa-propuestas-tarjeta">
            <div className="sello-cabecera">
              <strong>Propuestas de pantalla</strong>
              <span className="etiqueta-item">{propuestas.length}</span>
            </div>
            {propuestas.length > 0 ? (
              <div className="mapa-propuestas-lista">
                {propuestas.map((propuesta) => (
                  <div
                    key={propuesta.id}
                    className={`mapa-propuesta-item ${
                      propuestaActiva?.id === propuesta.id ? "activa" : ""
                    }`}
                  >
                    <div className="mapa-propuesta-cabecera">
                      <strong>{propuesta.nombre}</strong>
                      <span className="sello-nivel-badge">{propuesta.estado}</span>
                    </div>
                    <div className="mapa-propuesta-origen">{propuesta.origen_archivo}</div>
                    <button
                      type="button"
                      className="mapa-chip"
                      onClick={() => setPropuestaActiva(propuesta)}
                    >
                      Abrir propuesta
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <p className="ayuda-campo" style={{ margin: 0 }}>
                Sin propuestas guardadas en <code>mundo_propuestas</code>.
              </p>
            )}
          </div>

          <div className="mapa-acciones-portapapeles">
            <button
              type="button"
              className="boton-primario"
              onClick={() => void manejarCopiarCambiosMapa()}
            >
              {copiadoReciente === "cambios" ? <Check size={14} /> : <ClipboardCopy size={14} />}
              <span>
                {copiadoReciente === "cambios" ? "CAMBIOS MAPA copiado" : "Copiar CAMBIOS MAPA"}
              </span>
            </button>
            <button
              type="button"
              className="boton-secundario"
              onClick={() => void manejarCopiarContextoMapa()}
            >
              {copiadoReciente === "contexto" ? <Check size={14} /> : <ClipboardCopy size={14} />}
              <span>
                {copiadoReciente === "contexto" ? "CONTEXTO MAPA copiado" : "Copiar CONTEXTO MAPA"}
              </span>
            </button>
          </div>
        </aside>
      </div>
    </div>
  );
}
