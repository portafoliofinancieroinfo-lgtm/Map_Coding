import { useEffect, useMemo, useRef, useState } from "react";
import {
  Code2,
  Columns2,
  Crosshair,
  FolderOpen,
  Globe,
  Layers,
  Monitor,
  Play,
  RefreshCw,
  Smartphone,
  Tablet,
} from "lucide-react";
import {
  aplicarPropuestaEstilo,
  elegirCarpetaSistema,
  evaluarSello,
  generarCambiosMapa,
  generarMapaProyecto,
  iniciarSesionInspectorVivo,
  listarCatalogoVivo,
  listarMundo,
  listarPropuestasEstilos,
  sincronizarCatalogoVivo,
} from "../../Base/api";
import { Aviso } from "../../Base/componentes";
import type {
  ConexionMapaProyecto,
  EntradaFrontMapa,
  EsquemaSqlMapa,
  MarcadorInspectorVivo,
  MundoPropuesta,
  PiezaCatalogoVivo,
  PropuestaEstiloLocal,
  RespuestaMapaProyecto,
  ResultadoSello,
} from "../../Base/tipos";
import { BarraEstilosVivo } from "./BarraEstilosVivo";
import { MapaCatalogo } from "./MapaCatalogo";
import { MapaInspector } from "./MapaInspector";
import { MapaRelaciones } from "./MapaRelaciones";
import {
  coincidenRutas,
  extraerOrigenTexto,
  normalizarPropuesta,
  type AnchoDispositivo,
  type FiltroCatalogo,
  type MensajeElementoCrudo,
  type ModoLienzo,
  type PropuestaPantalla,
  type VistaComparativa,
} from "./MapaTipos";
import "./mapa.css";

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
  const [vistaComparativa, setVistaComparativa] = useState<VistaComparativa>("lado_a_lado");
  const [estadoAviso, setEstadoAviso] = useState<{ tipo: "info" | "alerta" | "exito"; texto: string } | null>(null);
  const [copiadoReciente, setCopiadoReciente] = useState<"cambios" | "contexto" | null>(null);
  const [propuestasEstilos, setPropuestasEstilos] = useState<PropuestaEstiloLocal[]>([]);
  const [slugEstiloPreview, setSlugEstiloPreview] = useState<string | null>(null);
  const [cargandoEstilos, setCargandoEstilos] = useState(false);
  const [aplicandoEstilo, setAplicandoEstilo] = useState(false);

  const iframeRef = useRef<HTMLIFrameElement | null>(null);

  async function cargarEstilosLocales(rutaObjetivo?: string) {
    setCargandoEstilos(true);
    try {
      const res = await listarPropuestasEstilos(rutaObjetivo ?? rutaApp);
      if (res.ok) {
        setPropuestasEstilos(res.datos.propuestas);
      }
    } finally {
      setCargandoEstilos(false);
    }
  }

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
      await cargarEstilosLocales(rutaInicial);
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

  function enviarTemaIframe(propuesta: PropuestaEstiloLocal | null) {
    if (!propuesta) {
      iframeRef.current?.contentWindow?.postMessage({ tipo: "mapstudio:tema", reset: true }, "*");
      return;
    }
    iframeRef.current?.contentWindow?.postMessage(
      { tipo: "mapstudio:tema", slug: propuesta.slug, css: propuesta.css },
      "*"
    );
  }

  function alCargarIframeVivo() {
    enviarModoIframe(modoMarcar);
    if (slugEstiloPreview) {
      const activa = propuestasEstilos.find((p) => p.slug === slugEstiloPreview) ?? null;
      if (activa) enviarTemaIframe(activa);
    }
  }

  function manejarSeleccionarEstilo(propuesta: PropuestaEstiloLocal | null) {
    setSlugEstiloPreview(propuesta?.slug ?? null);
    enviarTemaIframe(propuesta);
  }

  async function manejarAplicarEstilo(slug: string) {
    setAplicandoEstilo(true);
    setEstadoAviso(null);
    try {
      const res = await aplicarPropuestaEstilo(slug, rutaApp);
      if (!res.ok) {
        setEstadoAviso({ tipo: "alerta", texto: res.error });
        return;
      }
      setEstadoAviso({
        tipo: "exito",
        texto: `Estilo '${slug}' guardado en .map/tokens.json y decisiones.md.`,
      });
      await cargarEstilosLocales();
    } finally {
      setAplicandoEstilo(false);
    }
  }

  function alternarModoMarcar() {
    const siguiente = !modoMarcar;
    setModoMarcar(siguiente);
    enviarModoIframe(siguiente);
  }

  function abrirPropuesta(propuesta: PropuestaPantalla, vistaInicial?: VistaComparativa) {
    setPropuestaActiva(propuesta);
    setModo("vivo");
    setVistaComparativa(vistaInicial ?? (urlProxy ? "lado_a_lado" : "despues"));
  }

  function agregarComentarioPantalla() {
    setMarcadores((previos) => {
      const numero = previos.length + 1;
      const nuevo: MarcadorInspectorVivo = {
        numero,
        selector: "pantalla-completa",
        texto_visible: `Pantalla (${anchoDispositivo})`,
        texto_nuevo: "",
        estilos_antes: {},
        estilos_despues: {},
        origen: archivoSeleccionado || urlApp,
        componente: "Pantalla completa",
        nota: "",
      };
      const siguiente = [...previos, nuevo];
      setIndiceMarcadorActivo(siguiente.length - 1);
      return siguiente;
    });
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
      await cargarEstilosLocales(rutaDestino);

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
      setTimeout(() => setCopiadoReciente(null), 1800);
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
                  <button
                    type="button"
                    className="mapa-chip"
                    onClick={agregarComentarioPantalla}
                  >
                    <span>+ Comentar pantalla</span>
                  </button>
                  {!propuestaActiva && propuestas.length > 0 && (
                    <button
                      type="button"
                      className="mapa-chip"
                      onClick={() => abrirPropuesta(propuestas[0], "lado_a_lado")}
                    >
                      <Columns2 size={13} />
                      <span>Comparar Antes/Despues</span>
                    </button>
                  )}
                </div>

                <BarraEstilosVivo
                  propuestas={propuestasEstilos}
                  slugPreview={slugEstiloPreview}
                  cargando={cargandoEstilos}
                  aplicando={aplicandoEstilo}
                  hayIframeActivo={Boolean(urlProxy)}
                  onSeleccionar={manejarSeleccionarEstilo}
                  onAplicar={(slug) => void manejarAplicarEstilo(slug)}
                  onRecargar={() => void cargarEstilosLocales()}
                />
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
         className="mapa-input e-55585d"
         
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
         className="mapa-input e-2f3f7d"
         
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
                  <div className="mapa-comparativa-controles" role="group" aria-label="Comparativa Antes y Despues">
                    <button
                      type="button"
                      className={`mapa-chip ${vistaComparativa === "lado_a_lado" ? "activo" : ""}`}
                      onClick={() => setVistaComparativa("lado_a_lado")}
                    >
                      <Columns2 size={13} />
                      <span>Antes vs Despues</span>
                    </button>
                    <button
                      type="button"
                      className={`mapa-chip ${vistaComparativa === "antes" ? "activo" : ""}`}
                      onClick={() => setVistaComparativa("antes")}
                    >
                      <span>Antes (En vivo)</span>
                    </button>
                    <button
                      type="button"
                      className={`mapa-chip ${vistaComparativa === "despues" ? "activo" : ""}`}
                      onClick={() => setVistaComparativa("despues")}
                    >
                      <span>Despues (Propuesta)</span>
                    </button>
                    <button
                      type="button"
                      className="boton-secundario"
                      onClick={() => setPropuestaActiva(null)}
                    >
                      Volver a la app
                    </button>
                  </div>
                </div>

                {vistaComparativa === "lado_a_lado" && (
                  <div className="mapa-comparativa-grid">
                    <div className="mapa-comparativa-panel">
                      <div className="mapa-comparativa-etiqueta">
                        <span>Antes — App en vivo</span>
                        <code>{urlApp}</code>
                      </div>
                      {urlProxy ? (
                        <iframe
                          ref={iframeRef}
                          src={urlProxy}
                          title="Antes - App en vivo inspeccionada"
                          className="mapa-iframe-vivo"
                          onLoad={alCargarIframeVivo}
                        />
                      ) : (
                        <div className="mapa-vacio">
                          <Globe size={28} />
                          <p>Conecta la app en vivo para comparar lado a lado y usar Marcar #n.</p>
                          <button
                            type="button"
                            className="boton-primario"
                            onClick={() => void manejarConectarVivo()}
                          >
                            <Play size={14} />
                            <span>Conectar {urlApp}</span>
                          </button>
                        </div>
                      )}
                    </div>

                    <div className="mapa-comparativa-panel">
                      <div className="mapa-comparativa-etiqueta">
                        <span>Despues — Propuesta</span>
                        <code>{propuestaActiva.nombre}</code>
                      </div>
                      <iframe
                        title={propuestaActiva.nombre}
                        sandbox=""
                        srcDoc={propuestaActiva.html}
                        className="mapa-iframe-vivo"
                      />
                    </div>
                  </div>
                )}

                {vistaComparativa === "antes" && (
                  urlProxy ? (
                    <div className="mapa-iframe-envoltorio">
                      <div className="mapa-iframe-marco" style={{ maxWidth: anchoDispositivo }}>
                        <iframe
                          ref={iframeRef}
                          src={urlProxy}
                          title="Antes - App en vivo inspeccionada"
                          className="mapa-iframe-vivo"
                          onLoad={alCargarIframeVivo}
                        />
                      </div>
                    </div>
                  ) : (
                    <div className="mapa-vacio">
                      <Globe size={30} />
                      <p>Conecta la app local para inspeccionar el estado Antes.</p>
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

                {vistaComparativa === "despues" && (
                  <iframe
                    title={propuestaActiva.nombre}
                    sandbox=""
                    srcDoc={propuestaActiva.html}
                    className="mapa-iframe"
                  />
                )}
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
                          onLoad={alCargarIframeVivo}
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
                  <MapaCatalogo
                    piezasFiltradas={piezasFiltradas}
                    piezaSeleccionadaId={piezaSeleccionadaId}
                    onSeleccionarPieza={(pieza) => {
                      setPiezaSeleccionadaId(pieza.id);
                      if (pieza.archivo_origen) {
                        setArchivoSeleccionado(pieza.archivo_origen);
                      }
                    }}
                  />
                )}

                {modo === "relaciones" && (
                  <MapaRelaciones
                    mapa={mapa}
                    frontFiltrado={frontFiltrado}
                    rutaOrigenActiva={rutaOrigenActiva}
                    entradaFrontActiva={entradaFrontActiva}
                    conexionesRelacionadas={conexionesRelacionadas}
                    sqlRelacionado={sqlRelacionado}
                    onSeleccionarArchivo={setArchivoSeleccionado}
                  />
                )}
              </>
            )}
          </div>
        </section>

        <MapaInspector
          rutaApp={rutaApp}
          marcadores={marcadores}
          indiceMarcadorActivo={indiceMarcadorActivo}
          marcadorActivo={marcadorActivo}
          rutaOrigenActiva={rutaOrigenActiva}
          conexionesRelacionadas={conexionesRelacionadas}
          mapa={mapa}
          sello={sello}
          cargandoSello={cargandoSello}
          propuestas={propuestas}
          propuestaActiva={propuestaActiva}
          copiadoReciente={copiadoReciente}
          onLimpiarMarcadores={() => {
            setMarcadores([]);
            setIndiceMarcadorActivo(-1);
          }}
          onSeleccionarMarcador={(idx, origen) => {
            setIndiceMarcadorActivo(idx);
            if (origen) setArchivoSeleccionado(origen);
          }}
          onEliminarMarcador={eliminarMarcador}
          onActualizarMarcadorActivo={actualizarMarcadorActivo}
          onActualizarEstiloMarcador={actualizarEstiloMarcador}
          onEvaluarSello={() => void manejarEvaluarSello()}
          onClickHallazgoSello={manejarClickHallazgoSello}
          onAbrirPropuesta={abrirPropuesta}
          onCopiarCambiosMapa={() => void manejarCopiarCambiosMapa()}
          onCopiarContextoMapa={() => void manejarCopiarContextoMapa()}
        />
      </div>
    </div>
  );
}
