import { useCallback, useEffect, useRef, useState, type CSSProperties, type FormEvent } from "react";
import {
  AlertCircle,
  AlertTriangle,
  BookOpen,
  Check,
  CheckCircle2,
  Code2,
  Copy,
  Crosshair,
  Globe,
  Info,
  Layers,
  Loader2,
  Monitor,
  Moon,
  Palette,
  RefreshCw,
  RotateCcw,
  Save,
  Search,
  Send,
  ShieldCheck,
  Sliders,
  Smartphone,
  Sparkles,
  Sun,
  Trash2,
} from "lucide-react";
import {
  generarCambiosMapa,
  guardarPiezaCatalogoVivo,
  iniciarSesionInspectorVivo,
  listarCatalogoVivo,
  sincronizarCatalogoVivo,
  validarCatalogoVivo,
} from "../../Base/api";
import { Aviso, Ayuda, Paso } from "../../Base/componentes";
import { COLORES_CAMPO_DEFECTO, PALETA_PLAYGROUND_CLARA, PALETA_PLAYGROUND_OSCURA } from "../../Base/paletas";
import type {
  EstadoPiezaCatalogoVivo,
  MarcadorInspectorVivo,
  MensajeElementoInspectorVivo,
  PiezaCatalogoVivo,
  RespuestaCatalogoVivo,
  RespuestaSesionInspectorVivo,
  RespuestaValidarCatalogoVivo,
  TipoPiezaCatalogoVivo,
} from "../../Base/tipos";

type ModoVistaComponentes = "playground" | "vivo" | "catalogo";
type FiltroTipoCatalogo = "todos" | TipoPiezaCatalogoVivo;
type ModoViewportVivo = "escritorio" | "movil";
type PropEstiloVivo = "color" | "backgroundColor" | "fontSize" | "padding";

const ESTILO_ESTADO_CATALOGO: Record<
  EstadoPiezaCatalogoVivo,
  { etiqueta: string; bg: string; fg: string; borde: string }
> = {
  sincronizado: {
    etiqueta: "sincronizado",
    bg: "color-mix(in srgb, var(--color-ok) 16%, transparent)",
    fg: "var(--color-ok-claro)",
    borde: "color-mix(in srgb, var(--color-ok) 35%, transparent)",
  },
  modificado_en_codigo: {
    etiqueta: "modificado_en_codigo",
    bg: "color-mix(in srgb, var(--color-aviso) 18%, transparent)",
    fg: "var(--color-aviso-claro)",
    borde: "color-mix(in srgb, var(--color-aviso) 40%, transparent)",
  },
  origen_inexistente: {
    etiqueta: "origen_inexistente",
    bg: "color-mix(in srgb, var(--color-peligro) 18%, transparent)",
    fg: "var(--color-peligro-claro)",
    borde: "color-mix(in srgb, var(--color-peligro) 40%, transparent)",
  },
  pendiente: {
    etiqueta: "pendiente",
    bg: "color-mix(in srgb, var(--color-info) 16%, transparent)",
    fg: "var(--color-info)",
    borde: "color-mix(in srgb, var(--color-info) 35%, transparent)",
  },
};

interface MarcadorVivoLocal {
  id: number;
  selector: string;
  texto_visible: string;
  texto_nuevo: string;
  dimensiones?: { width: number; height: number };
  estilos_antes: Record<PropEstiloVivo, string>;
  estilos_despues: Record<PropEstiloVivo, string>;
  origen: string;
  componente: string;
  nota: string;
}

const CAMPOS_ESTILO_VIVO: Array<{
  clave: PropEstiloVivo;
  etiqueta: string;
  placeholder: string;
  esColor?: boolean;
}> = [
  { clave: "color", etiqueta: "Color", placeholder: COLORES_CAMPO_DEFECTO.color, esColor: true },
  { clave: "backgroundColor", etiqueta: "Fondo", placeholder: COLORES_CAMPO_DEFECTO.fondo, esColor: true },
  { clave: "fontSize", etiqueta: "Tamaño fuente", placeholder: "16px" },
  { clave: "padding", etiqueta: "Padding", placeholder: "8px 14px" },
];

function extraerEstilosIniciales(
  estilos?: Record<string, string>
): Record<PropEstiloVivo, string> {
  const fuente = estilos ?? {};
  return {
    color: fuente.color ?? "",
    backgroundColor: fuente.backgroundColor ?? fuente["background-color"] ?? "",
    fontSize: fuente.fontSize ?? fuente["font-size"] ?? "",
    padding: fuente.padding ?? "",
  };
}

function normalizarHexColor(valor: string, defecto: string): string {
  const limpio = valor.trim();
  if (/^#[0-9a-fA-F]{6}$/.test(limpio)) return limpio;
  if (/^#[0-9a-fA-F]{3}$/.test(limpio)) {
    return `#${limpio[1]}${limpio[1]}${limpio[2]}${limpio[2]}${limpio[3]}${limpio[3]}`;
  }
  const rgb = limpio.match(/^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/i);
  if (rgb) {
    const aHex = (n: string) =>
      Math.max(0, Math.min(255, Number(n)))
        .toString(16)
        .padStart(2, "0");
    return `#${aHex(rgb[1])}${aHex(rgb[2])}${aHex(rgb[3])}`;
  }
  return defecto;
}

type ModoTema = "claro" | "oscuro";
type BloqueId =
  | "botones"
  | "tarjeta"
  | "badges"
  | "alertas"
  | "formularios"
  | "tabla"
  | "completo";

interface VariablesTema {
  fondo: string;
  superficie: string;
  texto: string;
  primario: string;
  acento: string;
  radio_px: number;
}

const TEMA_OSCURO: VariablesTema = { ...PALETA_PLAYGROUND_OSCURA, radio_px: 10 };

const TEMA_CLARO: VariablesTema = { ...PALETA_PLAYGROUND_CLARA, radio_px: 10 };

const SNIPPETS_JSX: Record<Exclude<BloqueId, "completo">, string> = {
  botones: `<div className="flex flex-wrap gap-3">
  <button type="button" className="btn-primario">
    Guardar cambios
  </button>
  <button type="button" className="btn-secundario">
    Vista previa
  </button>
  <button type="button" className="btn-peligro">
    Eliminar
  </button>
</div>`,
  tarjeta: `<article className="tarjeta-editorial">
  <span className="etiqueta">Guia de diseno</span>
  <h3>Sistema de tokens vivos</h3>
  <p>
    Centraliza colores, radios y jerarquia tipografica para mantener consistencia visual.
  </p>
  <button type="button" className="btn-primario">
    Explorar guia
  </button>
</article>`,
  badges: `<div className="flex flex-wrap gap-2">
  <span className="pildora pildora-exito">Publicado</span>
  <span className="pildora pildora-aviso">En revision</span>
  <span className="pildora pildora-error">Bloqueado</span>
  <span className="pildora pildora-info">Borrador</span>
</div>`,
  alertas: `<div className="stack-alertas">
  <div role="status" className="alerta alerta-info">
    Los cambios se sincronizan automaticamente con el entorno local.
  </div>
  <div role="status" className="alerta alerta-exito">
    Compilacion completada sin advertencias de accesibilidad.
  </div>
  <div role="alert" className="alerta alerta-error">
    Falta definir el contraste minimo para el texto secundario.
  </div>
</div>`,
  formularios: `<div className="grid-campos">
  <label className="campo">
    <span>Nombre del componente</span>
    <input type="text" placeholder="Ej. TarjetaResumen" />
  </label>
  <label className="campo">
    <span>Variante</span>
    <select defaultValue="elevada">
      <option value="elevada">Elevada</option>
      <option value="contorno">Contorno</option>
      <option value="plana">Plana</option>
    </select>
  </label>
</div>`,
  tabla: `<table className="tabla-compacta">
  <thead>
    <tr>
      <th>Componente</th>
      <th>Estado</th>
      <th>Version</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>Boton</td>
      <td>Estable</td>
      <td>v2.4</td>
    </tr>
    <tr>
      <td>Tarjeta</td>
      <td>Estable</td>
      <td>v2.1</td>
    </tr>
    <tr>
      <td>Tabla</td>
      <td>Beta</td>
      <td>v1.3</td>
    </tr>
  </tbody>
</table>`,
};

function construirSnippetCompleto(vars: VariablesTema, modo: ModoTema): string {
  return `/* Tema ${modo} */
:root {
  --fondo: ${vars.fondo};
  --superficie: ${vars.superficie};
  --texto: ${vars.texto};
  --primario: ${vars.primario};
  --acento: ${vars.acento};
  --radio-px: ${vars.radio_px}px;
}

export function VistaUi() {
  return (
    <section className="playground-ui">
${SNIPPETS_JSX.botones}

${SNIPPETS_JSX.tarjeta}

${SNIPPETS_JSX.badges}

${SNIPPETS_JSX.alertas}

${SNIPPETS_JSX.formularios}

${SNIPPETS_JSX.tabla}
    </section>
  );
}`;
}

export function ComponentesUi() {
  const [vistaModo, setVistaModo] = useState<ModoVistaComponentes>("playground");

  // Estado Playground
  const [modo, setModo] = useState<ModoTema>("oscuro");
  const [vars, setVars] = useState<VariablesTema>(TEMA_OSCURO);
  const [copiado, setCopiado] = useState<BloqueId | null>(null);
  const [errorCopia, setErrorCopia] = useState<string | null>(null);
  const [nombreDemo, setNombreDemo] = useState("TarjetaProducto");
  const [varianteDemo, setVarianteDemo] = useState("elevada");
  const [clicsDemo, setClicsDemo] = useState(0);

  // Estado Inspector en vivo
  const [urlApp, setUrlApp] = useState("http://127.0.0.1:5173");
  const [sesionVivo, setSesionVivo] = useState<RespuestaSesionInspectorVivo | null>(null);
  const [conectandoVivo, setConectandoVivo] = useState(false);
  const [modoInspeccion, setModoInspeccion] = useState(true);
  const [viewportVivo, setViewportVivo] = useState<ModoViewportVivo>("escritorio");
  const [marcadores, setMarcadores] = useState<MarcadorVivoLocal[]>([]);
  const [enviandoCambios, setEnviandoCambios] = useState(false);
  const [errorVivo, setErrorVivo] = useState<string | null>(null);
  const [avisoVivo, setAvisoVivo] = useState<string | null>(null);
  const [ultimoBloqueCambios, setUltimoBloqueCambios] = useState<string | null>(null);
  const iframeRef = useRef<HTMLIFrameElement | null>(null);
  const contadorMarcadorRef = useRef(1);

  // Estado Catalogo vivo
  const [rutaAppCatalogo, setRutaAppCatalogo] = useState("");
  const [catalogoVivo, setCatalogoVivo] = useState<RespuestaCatalogoVivo | null>(null);
  const [validacionCatalogo, setValidacionCatalogo] =
    useState<RespuestaValidarCatalogoVivo | null>(null);
  const [cargandoCatalogo, setCargandoCatalogo] = useState(false);
  const [sincronizandoCatalogo, setSincronizandoCatalogo] = useState(false);
  const [validandoCatalogo, setValidandoCatalogo] = useState(false);
  const [errorCatalogo, setErrorCatalogo] = useState<string | null>(null);
  const [avisoCatalogo, setAvisoCatalogo] = useState<string | null>(null);
  const [filtroTipoCatalogo, setFiltroTipoCatalogo] =
    useState<FiltroTipoCatalogo>("todos");
  const [busquedaCatalogo, setBusquedaCatalogo] = useState("");
  const [piezaEditandoId, setPiezaEditandoId] = useState<string | null>(null);
  const [borradoresSnapshot, setBorradoresSnapshot] = useState<Record<string, string>>({});
  const [guardandoPiezaId, setGuardandoPiezaId] = useState<string | null>(null);
  const catalogoInicializadoRef = useRef(false);

  const cargarCatalogoVivo = useCallback(async (rutaObjetivo?: string) => {
    setCargandoCatalogo(true);
    setErrorCatalogo(null);
    try {
      const res = await listarCatalogoVivo(rutaObjetivo);
      if (!res.ok) {
        setErrorCatalogo(res.error);
        return;
      }
      setCatalogoVivo(res.datos);
    } finally {
      setCargandoCatalogo(false);
    }
  }, []);

  useEffect(() => {
    if (vistaModo !== "catalogo" || catalogoInicializadoRef.current) return;
    catalogoInicializadoRef.current = true;
    void cargarCatalogoVivo(rutaAppCatalogo);
  }, [vistaModo, rutaAppCatalogo, cargarCatalogoVivo]);

  async function manejarSincronizarCatalogo(evento?: FormEvent) {
    evento?.preventDefault();
    setSincronizandoCatalogo(true);
    setErrorCatalogo(null);
    setAvisoCatalogo(null);
    setValidacionCatalogo(null);
    try {
      const res = await sincronizarCatalogoVivo({
        ruta_app: rutaAppCatalogo.trim() || undefined,
      });
      if (!res.ok) {
        setErrorCatalogo(res.error);
        return;
      }
      setCatalogoVivo(res.datos);
      setAvisoCatalogo(
        `Catalogo sincronizado (${res.datos.resumen.total} pieza(s) en ${res.datos.ruta_app || "Map_Studio"}).`
      );
    } finally {
      setSincronizandoCatalogo(false);
    }
  }

  async function manejarValidarCatalogo() {
    setValidandoCatalogo(true);
    setErrorCatalogo(null);
    setAvisoCatalogo(null);
    try {
      const res = await validarCatalogoVivo(rutaAppCatalogo.trim() || undefined);
      if (!res.ok) {
        setErrorCatalogo(res.error);
        return;
      }
      setValidacionCatalogo(res.datos);
      setCatalogoVivo({
        ok: res.datos.ok,
        ruta_app: res.datos.ruta_app,
        resumen: res.datos.resumen,
        piezas: res.datos.piezas,
      });
      const totalHallazgos = res.datos.errores.length + res.datos.avisos.length;
      setAvisoCatalogo(
        totalHallazgos === 0
          ? "Validacion completada sin errores ni avisos."
          : `Validacion completada: ${res.datos.errores.length} error(es) y ${res.datos.avisos.length} aviso(s).`
      );
    } finally {
      setValidandoCatalogo(false);
    }
  }

  function alternarEditorSnapshot(pieza: PiezaCatalogoVivo) {
    if (piezaEditandoId === pieza.id) {
      setPiezaEditandoId(null);
      return;
    }
    setPiezaEditandoId(pieza.id);
    setBorradoresSnapshot((prev) =>
      prev[pieza.id] !== undefined ? prev : { ...prev, [pieza.id]: pieza.html_snapshot ?? "" }
    );
  }

  async function manejarGuardarPiezaCatalogo(pieza: PiezaCatalogoVivo) {
    const htmlActual = borradoresSnapshot[pieza.id] ?? pieza.html_snapshot ?? "";
    setGuardandoPiezaId(pieza.id);
    setErrorCatalogo(null);
    setAvisoCatalogo(null);
    try {
      const res = await guardarPiezaCatalogoVivo({
        id: pieza.id,
        ruta_app: rutaAppCatalogo.trim() || pieza.ruta_app || undefined,
        tipo: pieza.tipo,
        nombre: pieza.nombre,
        grupo: pieza.grupo,
        archivo_origen: pieza.archivo_origen,
        html_snapshot: htmlActual,
        variantes: pieza.variantes,
        dialogos: pieza.dialogos,
      });
      if (!res.ok) {
        setErrorCatalogo(res.error);
        return;
      }
      const piezaGuardada = res.datos.pieza;
      setBorradoresSnapshot((prev) => ({
        ...prev,
        [pieza.id]: piezaGuardada.html_snapshot ?? htmlActual,
      }));
      setCatalogoVivo((prev) => {
        if (!prev) return prev;
        const piezasActualizadas = prev.piezas.map((item) =>
          item.id === piezaGuardada.id ? piezaGuardada : item
        );
        return {
          ...prev,
          piezas: piezasActualizadas,
          resumen: {
            total: piezasActualizadas.length,
            objetos: piezasActualizadas.filter((p) => p.tipo === "objeto").length,
            pantallas: piezasActualizadas.filter((p) => p.tipo === "pantalla").length,
            sincronizados: piezasActualizadas.filter((p) => p.estado === "sincronizado").length,
            modificados: piezasActualizadas.filter((p) => p.estado === "modificado_en_codigo")
              .length,
            origen_inexistente: piezasActualizadas.filter(
              (p) => p.estado === "origen_inexistente"
            ).length,
            pendientes: piezasActualizadas.filter((p) => p.estado === "pendiente").length,
          },
        };
      });
      setAvisoCatalogo(`Pieza "${piezaGuardada.nombre}" guardada y marcada como ${piezaGuardada.estado}.`);
    } finally {
      setGuardandoPiezaId(null);
    }
  }

  async function manejarCopiarPiezaParaIA(pieza: PiezaCatalogoVivo) {
    const motivo =
      pieza.estado === "origen_inexistente"
        ? "su archivo de origen no existe en disco"
        : "su codigo origen fue modificado y el catalogo quedo desactualizado";
    const objetivo = [
      `Revisar y sincronizar pieza del Catalogo vivo (${pieza.tipo}): ${pieza.nombre}`,
      `Grupo: ${pieza.grupo || "General"}`,
      `Estado: ${pieza.estado} (${motivo})`,
      `Archivo origen: ${pieza.archivo_origen}`,
      ...(rutaAppCatalogo.trim() || pieza.ruta_app
        ? [`Proyecto: ${rutaAppCatalogo.trim() || pieza.ruta_app}`]
        : []),
      pieza.html_snapshot?.trim()
        ? `Snapshot HTML actual:\n\`\`\`html\n${pieza.html_snapshot.trim()}\n\`\`\``
        : "Snapshot HTML actual: (vacio)",
    ].join("\n");

    try {
      await navigator.clipboard.writeText(objetivo);
      setAvisoCatalogo("Copiado para Antigravity / Claude");
    } catch {
      setErrorCatalogo("No se pudo copiar al portapapeles.");
    }
  }

  const enviarMensajeIframe = useCallback((payload: Record<string, unknown>) => {
    iframeRef.current?.contentWindow?.postMessage(payload, "*");
  }, []);

  useEffect(() => {
    if (!sesionVivo) return;
    enviarMensajeIframe({ tipo: "mapstudio:modo", activo: modoInspeccion });
  }, [modoInspeccion, sesionVivo, enviarMensajeIframe]);

  useEffect(() => {
    function manejarMensajeIframe(evento: MessageEvent) {
      if (vistaModo !== "vivo" || !sesionVivo) return;
      const datos = evento.data as Partial<MensajeElementoInspectorVivo> | null;
      if (!datos || typeof datos !== "object" || datos.tipo !== "mapstudio:elemento") {
        return;
      }
      if (typeof datos.selector !== "string" || !datos.selector.trim()) return;

      const estilosIniciales = extraerEstilosIniciales(datos.estilos);
      const textoVisible = typeof datos.texto_visible === "string" ? datos.texto_visible : "";
      const nuevoMarcador: MarcadorVivoLocal = {
        id: contadorMarcadorRef.current++,
        selector: datos.selector.trim(),
        texto_visible: textoVisible,
        texto_nuevo: textoVisible,
        dimensiones: datos.dimensiones,
        estilos_antes: { ...estilosIniciales },
        estilos_despues: { ...estilosIniciales },
        origen: typeof datos.origen === "string" ? datos.origen : "",
        componente: typeof datos.componente === "string" ? datos.componente : "",
        nota: "",
      };
      setMarcadores((prev) => [...prev, nuevoMarcador]);
      setErrorVivo(null);
    }

    window.addEventListener("message", manejarMensajeIframe);
    return () => window.removeEventListener("message", manejarMensajeIframe);
  }, [vistaModo, sesionVivo]);

  async function manejarConectarApp(evento: FormEvent) {
    evento.preventDefault();
    const urlLimpia = urlApp.trim();
    if (!urlLimpia) {
      setErrorVivo("Ingresa la URL local de la app (ej. http://127.0.0.1:5173).");
      return;
    }
    setConectandoVivo(true);
    setErrorVivo(null);
    setAvisoVivo(null);
    try {
      const res = await iniciarSesionInspectorVivo(urlLimpia);
      if (!res.ok) {
        setErrorVivo(res.error);
        return;
      }
      setSesionVivo(res.datos);
      setMarcadores([]);
      setUltimoBloqueCambios(null);
      setModoInspeccion(true);
      setAvisoVivo(`Conectado a ${res.datos.url_app} mediante proxy local.`);
    } finally {
      setConectandoVivo(false);
    }
  }

  function manejarCargaIframe() {
    enviarMensajeIframe({ tipo: "mapstudio:modo", activo: modoInspeccion });
  }

  function actualizarTextoMarcador(id: number, nuevoTexto: string) {
    let selectorObjetivo = "";
    setMarcadores((prev) =>
      prev.map((m) => {
        if (m.id !== id) return m;
        selectorObjetivo = m.selector;
        return { ...m, texto_nuevo: nuevoTexto };
      })
    );
    if (selectorObjetivo) {
      enviarMensajeIframe({
        tipo: "mapstudio:preview",
        selector: selectorObjetivo,
        texto: nuevoTexto,
      });
    }
  }

  function actualizarEstiloMarcador(id: number, prop: PropEstiloVivo, valor: string) {
    let selectorObjetivo = "";
    setMarcadores((prev) =>
      prev.map((m) => {
        if (m.id !== id) return m;
        selectorObjetivo = m.selector;
        return {
          ...m,
          estilos_despues: { ...m.estilos_despues, [prop]: valor },
        };
      })
    );
    if (selectorObjetivo) {
      enviarMensajeIframe({
        tipo: "mapstudio:preview",
        selector: selectorObjetivo,
        css: { [prop]: valor },
      });
    }
  }

  function actualizarNotaMarcador(id: number, nota: string) {
    setMarcadores((prev) => prev.map((m) => (m.id === id ? { ...m, nota } : m)));
  }

  function eliminarMarcador(id: number) {
    setMarcadores((prev) => prev.filter((m) => m.id !== id));
  }

  async function manejarEnviarCambiosAlChat() {
    if (!sesionVivo) {
      setErrorVivo("Conecta primero una app en vivo.");
      return;
    }
    if (marcadores.length === 0) {
      setErrorVivo("Selecciona al menos un elemento en la app para generar CAMBIOS MAPA.");
      return;
    }

    const payload: MarcadorInspectorVivo[] = marcadores.map((m, idx) => {
      const estilosAntes: Record<string, string> = {};
      const estilosDespues: Record<string, string> = {};
      for (const campo of CAMPOS_ESTILO_VIVO) {
        const antes = m.estilos_antes[campo.clave].trim();
        const despues = m.estilos_despues[campo.clave].trim();
        if (antes) estilosAntes[campo.clave] = antes;
        if (despues) estilosDespues[campo.clave] = despues;
      }

      return {
        numero: idx + 1,
        selector: m.selector,
        texto_visible: m.texto_visible,
        ...(m.texto_nuevo !== m.texto_visible ? { texto_nuevo: m.texto_nuevo } : {}),
        ...(Object.keys(estilosAntes).length > 0 ? { estilos_antes: estilosAntes } : {}),
        ...(Object.keys(estilosDespues).length > 0 ? { estilos_despues: estilosDespues } : {}),
        ...(m.origen ? { origen: m.origen } : {}),
        ...(m.componente ? { componente: m.componente } : {}),
        ...(m.nota.trim() ? { nota: m.nota.trim() } : {}),
      };
    });

    setEnviandoCambios(true);
    setErrorVivo(null);
    setAvisoVivo(null);
    try {
      const res = await generarCambiosMapa(sesionVivo.url_app, payload);
      if (!res.ok) {
        setErrorVivo(res.error);
        return;
      }
      setUltimoBloqueCambios(res.datos.cambios_mapa);
      try {
        await navigator.clipboard.writeText(res.datos.cambios_mapa);
        setAvisoVivo(
          `CAMBIOS MAPA (${res.datos.total} marcador(es)) · Copiado para Antigravity / Claude`
        );
      } catch {
        setAvisoVivo(
          `Bloque CAMBIOS MAPA generado (${res.datos.total} marcador(es)).`
        );
      }
    } finally {
      setEnviandoCambios(false);
    }
  }

  function cambiarModo(nuevoModo: ModoTema) {
    setModo(nuevoModo);
    setVars(nuevoModo === "claro" ? TEMA_CLARO : TEMA_OSCURO);
  }

  function actualizarColor(clave: Exclude<keyof VariablesTema, "radio_px">, valor: string) {
    setVars((prev) => ({ ...prev, [clave]: valor }));
  }

  function restablecerTema() {
    setVars(modo === "claro" ? TEMA_CLARO : TEMA_OSCURO);
  }

  async function copiarSnippet(id: BloqueId) {
    const texto =
      id === "completo" ? construirSnippetCompleto(vars, modo) : SNIPPETS_JSX[id];
    try {
      await navigator.clipboard.writeText(texto);
      setErrorCopia(null);
      setCopiado(id);
      window.setTimeout(() => {
        setCopiado((actual) => (actual === id ? null : actual));
      }, 1800);
    } catch {
      setErrorCopia("No se pudo acceder al portapapeles en este navegador.");
    }
  }

  const esClaro = modo === "claro";
  const bordeSutil = esClaro ? "color-mix(in srgb, var(--color-fondo-profundo) 14%, transparent)" : "color-mix(in srgb, var(--color-pizarra) 24%, transparent)";
  const textoTenue = esClaro ? "color-mix(in srgb, var(--color-fondo-profundo) 68%, transparent)" : "color-mix(in srgb, var(--color-gris-nieve) 72%, transparent)";
  const radio = `${vars.radio_px}px`;
  const radioControl = `${Math.max(4, Math.round(vars.radio_px * 0.75))}px`;

  const estiloContenedorLive: CSSProperties & Record<string, string> = {
    "--pg-fondo": vars.fondo,
    "--pg-superficie": vars.superficie,
    "--pg-texto": vars.texto,
    "--pg-primario": vars.primario,
    "--pg-acento": vars.acento,
    "--pg-radio": radio,
    backgroundColor: "var(--pg-fondo)",
    color: "var(--pg-texto)",
    borderRadius: "var(--pg-radio)",
    border: `1px solid ${bordeSutil}`,
    padding: "20px",
    display: "grid",
    gap: "16px",
  };

  const estiloBloque: CSSProperties = {
    backgroundColor: "var(--pg-superficie)",
    border: `1px solid ${bordeSutil}`,
    borderRadius: "var(--pg-radio)",
    padding: "16px",
    display: "grid",
    gap: "12px",
  };

  const estiloCabeceraBloque: CSSProperties = {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    gap: "12px",
    flexWrap: "wrap",
  };

  const estiloBtnCopiar: CSSProperties = {
    display: "inline-flex",
    alignItems: "center",
    gap: "6px",
    padding: "6px 10px",
    fontSize: "12px",
    fontWeight: 600,
    borderRadius: radioControl,
    border: `1px solid ${bordeSutil}`,
    backgroundColor: "transparent",
    color: "var(--pg-texto)",
    cursor: "pointer",
  };

  const estiloCampoLive: CSSProperties = {
    width: "100%",
    padding: "8px 10px",
    borderRadius: radioControl,
    border: `1px solid ${bordeSutil}`,
    backgroundColor: "var(--pg-fondo)",
    color: "var(--pg-texto)",
    fontSize: "13px",
  };

  const camposColor: Array<{
    clave: Exclude<keyof VariablesTema, "radio_px">;
    etiqueta: string;
  }> = [
    { clave: "fondo", etiqueta: "Fondo" },
    { clave: "superficie", etiqueta: "Superficie" },
    { clave: "texto", etiqueta: "Texto" },
    { clave: "primario", etiqueta: "Primario" },
    { clave: "acento", etiqueta: "Acento" },
  ];

  return (
    <div style={{ display: "grid", gap: "20px" }}>
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "12px",
        }}
      >
        <div className="grupo-chips" role="tablist" aria-label="Modo de Componentes UI">
          <button
            type="button"
            role="tab"
            aria-selected={vistaModo === "playground"}
            className={`chip-formato ${vistaModo === "playground" ? "activo" : ""}`}
            onClick={() => setVistaModo("playground")}
          >
            <Layers size={14} style={{ marginRight: "6px", verticalAlign: "-2px" }} />
            Playground
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={vistaModo === "vivo"}
            className={`chip-formato ${vistaModo === "vivo" ? "activo" : ""}`}
            onClick={() => setVistaModo("vivo")}
          >
            <Globe size={14} style={{ marginRight: "6px", verticalAlign: "-2px" }} />
            App en vivo
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={vistaModo === "catalogo"}
            className={`chip-formato ${vistaModo === "catalogo" ? "activo" : ""}`}
            onClick={() => setVistaModo("catalogo")}
          >
            <BookOpen size={14} style={{ marginRight: "6px", verticalAlign: "-2px" }} />
            Catalogo vivo
          </button>
        </div>

        {vistaModo === "vivo" && sesionVivo && (
          <span style={{ fontSize: "12px", opacity: 0.78 }}>
            Proxy activo: <code>{sesionVivo.url_app}</code>
          </span>
        )}
        {vistaModo === "catalogo" && catalogoVivo && (
          <span style={{ fontSize: "12px", opacity: 0.78 }}>
            Proyecto: <code>{catalogoVivo.ruta_app || "Map_Studio"}</code>
          </span>
        )}
      </div>

      {vistaModo === "catalogo" ? (
        <div style={{ display: "grid", gap: "16px" }}>
          <Paso
            numero={1}
            titulo="Catalogo vivo sincronizado con origen"
            ayuda="Sincroniza objetos y pantallas desde el codigo fuente, valida cambios respecto al hash guardado y actualiza snapshots HTML."
          >
            <form
              onSubmit={(e) => void manejarSincronizarCatalogo(e)}
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: "10px",
                alignItems: "flex-end",
              }}
            >
              <label className="campo-grupo" style={{ flex: "1 1 260px", margin: 0 }}>
                <span className="campo-etiqueta">ruta_app (opcional, vacio = Map_Studio)</span>
                <input
                  type="text"
                  className="campo-entrada"
                  value={rutaAppCatalogo}
                  onChange={(e) => setRutaAppCatalogo(e.target.value)}
                  placeholder="Vacio = Map_Studio (ej. C:\Proyectos\MiApp)"
                />
              </label>

              <button
                type="submit"
                className="boton-primario"
                disabled={sincronizandoCatalogo || cargandoCatalogo}
              >
                {sincronizandoCatalogo ? (
                  <>
                    <Loader2 size={15} className="icono-girando" />
                    <span>Sincronizando…</span>
                  </>
                ) : (
                  <>
                    <RefreshCw size={15} />
                    <span>Sincronizar</span>
                  </>
                )}
              </button>

              <button
                type="button"
                className="boton-secundario"
                disabled={validandoCatalogo || cargandoCatalogo}
                onClick={() => void manejarValidarCatalogo()}
              >
                {validandoCatalogo ? (
                  <>
                    <Loader2 size={15} className="icono-girando" />
                    <span>Validando…</span>
                  </>
                ) : (
                  <>
                    <ShieldCheck size={15} />
                    <span>Validar cambios</span>
                  </>
                )}
              </button>

              <button
                type="button"
                className="boton-secundario"
                disabled={cargandoCatalogo}
                onClick={() => void cargarCatalogoVivo(rutaAppCatalogo.trim() || undefined)}
                title="Recargar catalogo guardado"
                aria-label="Recargar catalogo guardado"
              >
                {cargandoCatalogo ? (
                  <Loader2 size={15} className="icono-girando" />
                ) : (
                  <RotateCcw size={15} />
                )}
              </button>
            </form>

            {errorCatalogo && (
              <div style={{ marginTop: "10px" }}>
                <Aviso tipo="alerta">{errorCatalogo}</Aviso>
              </div>
            )}
            {avisoCatalogo && !errorCatalogo && (
              <div style={{ marginTop: "10px" }}>
                <Aviso tipo="exito">{avisoCatalogo}</Aviso>
              </div>
            )}

            {catalogoVivo && (
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))",
                  gap: "10px",
                  marginTop: "14px",
                }}
              >
                {[
                  { etiqueta: "Total", valor: catalogoVivo.resumen.total, color: "var(--color-gris-claro)" },
                  { etiqueta: "Objetos", valor: catalogoVivo.resumen.objetos, color: "var(--color-acento-suave)" },
                  { etiqueta: "Pantallas", valor: catalogoVivo.resumen.pantallas, color: "var(--color-lavanda)" },
                  {
                    etiqueta: "Sincronizados",
                    valor: catalogoVivo.resumen.sincronizados,
                    color: "var(--color-ok-claro)",
                  },
                  {
                    etiqueta: "Modificados",
                    valor: catalogoVivo.resumen.modificados,
                    color: "var(--color-aviso-claro)",
                  },
                  {
                    etiqueta: "Origen inexistente",
                    valor: catalogoVivo.resumen.origen_inexistente,
                    color: "var(--color-peligro-claro)",
                  },
                  ...(catalogoVivo.resumen.pendientes > 0
                    ? [
                        {
                          etiqueta: "Pendientes",
                          valor: catalogoVivo.resumen.pendientes,
                          color: "var(--color-info)",
                        },
                      ]
                    : []),
                ].map((metrica) => (
                  <div
                    key={metrica.etiqueta}
                    style={{
                      padding: "10px 12px",
                      borderRadius: "10px",
                      border: "1px solid color-mix(in srgb, var(--color-pizarra) 22%, transparent)",
                      backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 45%, transparent)",
                      display: "grid",
                      gap: "2px",
                    }}
                  >
                    <span style={{ fontSize: "11px", opacity: 0.74 }}>{metrica.etiqueta}</span>
                    <strong style={{ fontSize: "20px", color: metrica.color }}>
                      {metrica.valor}
                    </strong>
                  </div>
                ))}
              </div>
            )}

            {validacionCatalogo &&
              (validacionCatalogo.errores.length > 0 ||
                validacionCatalogo.avisos.length > 0 ||
                validacionCatalogo.cambios.length > 0) && (
                <div style={{ display: "grid", gap: "10px", marginTop: "14px" }}>
                  {validacionCatalogo.errores.length > 0 && (
                    <div
                      role="alert"
                      style={{
                        padding: "12px",
                        borderRadius: "10px",
                        border: "1px solid color-mix(in srgb, var(--color-peligro) 45%, transparent)",
                        backgroundColor: "color-mix(in srgb, var(--color-peligro) 12%, transparent)",
                        display: "grid",
                        gap: "6px",
                      }}
                    >
                      <strong
                        style={{
                          display: "inline-flex",
                          alignItems: "center",
                          gap: "6px",
                          fontSize: "13px",
                          color: "var(--color-peligro-pastel)",
                        }}
                      >
                        <AlertCircle size={15} />
                        Errores de validacion ({validacionCatalogo.errores.length})
                      </strong>
                      <ul style={{ margin: 0, paddingLeft: "18px", fontSize: "12px" }}>
                        {validacionCatalogo.errores.map((err, idx) => (
                          <li key={`err-${idx}`}>{err}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {validacionCatalogo.avisos.length > 0 && (
                    <div
                      role="status"
                      style={{
                        padding: "12px",
                        borderRadius: "10px",
                        border: "1px solid color-mix(in srgb, var(--color-aviso) 45%, transparent)",
                        backgroundColor: "color-mix(in srgb, var(--color-aviso) 12%, transparent)",
                        display: "grid",
                        gap: "6px",
                      }}
                    >
                      <strong
                        style={{
                          display: "inline-flex",
                          alignItems: "center",
                          gap: "6px",
                          fontSize: "13px",
                          color: "var(--color-aviso-pastel)",
                        }}
                      >
                        <AlertTriangle size={15} />
                        Avisos de validacion ({validacionCatalogo.avisos.length})
                      </strong>
                      <ul style={{ margin: 0, paddingLeft: "18px", fontSize: "12px" }}>
                        {validacionCatalogo.avisos.map((av, idx) => (
                          <li key={`av-${idx}`}>{av}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {validacionCatalogo.cambios.length > 0 && (
                    <div
                      style={{
                        padding: "10px 12px",
                        borderRadius: "10px",
                        border: "1px solid color-mix(in srgb, var(--color-pizarra) 24%, transparent)",
                        backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 45%, transparent)",
                        display: "grid",
                        gap: "6px",
                        fontSize: "12px",
                      }}
                    >
                      <strong>Cambios detectados ({validacionCatalogo.cambios.length})</strong>
                      <div style={{ display: "grid", gap: "4px" }}>
                        {validacionCatalogo.cambios.map((cambio) => (
                          <div
                            key={`${cambio.id}-${cambio.estado}`}
                            style={{
                              display: "flex",
                              flexWrap: "wrap",
                              alignItems: "center",
                              justifyContent: "space-between",
                              gap: "8px",
                            }}
                          >
                            <span>
                              <strong>{cambio.nombre}</strong> — <code>{cambio.archivo_origen}</code>
                            </span>
                            <span style={{ opacity: 0.85 }}>{cambio.estado}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
          </Paso>

          <Paso
            numero={2}
            titulo="Piezas del catalogo"
            ayuda="Filtra por tipo o texto, edita el html_snapshot para resincronizar o envia piezas modificadas/rotas al Chat."
          >
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                alignItems: "center",
                justifyContent: "space-between",
                gap: "12px",
                marginBottom: "14px",
              }}
            >
              <div className="grupo-chips" role="group" aria-label="Filtrar piezas por tipo">
                {(
                  [
                    { id: "todos", etiqueta: "Todos" },
                    { id: "objeto", etiqueta: "Objetos" },
                    { id: "pantalla", etiqueta: "Pantallas" },
                  ] as Array<{ id: FiltroTipoCatalogo; etiqueta: string }>
                ).map((opcion) => (
                  <button
                    key={opcion.id}
                    type="button"
                    className={`chip-formato ${filtroTipoCatalogo === opcion.id ? "activo" : ""}`}
                    onClick={() => setFiltroTipoCatalogo(opcion.id)}
                  >
                    {opcion.etiqueta}
                  </button>
                ))}
              </div>

              <label
                className="campo-grupo"
                style={{
                  flex: "1 1 240px",
                  maxWidth: "360px",
                  margin: 0,
                  position: "relative",
                }}
              >
                <span className="campo-etiqueta" style={{ display: "inline-flex", gap: "6px" }}>
                  <Search size={13} />
                  Buscar por nombre, grupo o archivo
                </span>
                <input
                  type="search"
                  className="campo-entrada"
                  value={busquedaCatalogo}
                  onChange={(e) => setBusquedaCatalogo(e.target.value)}
                  placeholder="Ej. ComponentesUi, boton, Frontend…"
                />
              </label>
            </div>

            {(() => {
              const piezas = catalogoVivo?.piezas ?? [];
              const textoFiltro = busquedaCatalogo.trim().toLowerCase();
              const piezasFiltradas = piezas.filter((pieza) => {
                if (filtroTipoCatalogo !== "todos" && pieza.tipo !== filtroTipoCatalogo) {
                  return false;
                }
                if (!textoFiltro) return true;
                return (
                  pieza.nombre.toLowerCase().includes(textoFiltro) ||
                  pieza.grupo.toLowerCase().includes(textoFiltro) ||
                  pieza.archivo_origen.toLowerCase().includes(textoFiltro) ||
                  pieza.estado.toLowerCase().includes(textoFiltro)
                );
              });

              if (cargandoCatalogo && !catalogoVivo) {
                return (
                  <Ayuda>
                    <span style={{ display: "inline-flex", alignItems: "center", gap: "8px" }}>
                      <Loader2 size={15} className="icono-girando" />
                      Cargando catalogo vivo…
                    </span>
                  </Ayuda>
                );
              }

              if (piezas.length === 0) {
                return (
                  <Ayuda>
                    No hay piezas registradas todavia. Pulsa <strong>Sincronizar</strong> para
                    descubrir objetos y pantallas desde el codigo origen.
                  </Ayuda>
                );
              }

              if (piezasFiltradas.length === 0) {
                return (
                  <Ayuda>
                    Ninguna pieza coincide con el filtro actual ({filtroTipoCatalogo}
                    {textoFiltro ? ` · "${busquedaCatalogo.trim()}"` : ""}).
                  </Ayuda>
                );
              }

              return (
                <div style={{ display: "grid", gap: "12px" }}>
                  {piezasFiltradas.map((pieza) => {
                    const estiloEstado =
                      ESTILO_ESTADO_CATALOGO[pieza.estado] ?? ESTILO_ESTADO_CATALOGO.pendiente;
                    const estaEditando = piezaEditandoId === pieza.id;
                    const estaGuardando = guardandoPiezaId === pieza.id;
                    const requiereAtencion =
                      pieza.estado === "modificado_en_codigo" ||
                      pieza.estado === "origen_inexistente";
                    const borradorActual =
                      borradoresSnapshot[pieza.id] ?? pieza.html_snapshot ?? "";

                    return (
                      <article
                        key={pieza.id}
                        style={{
                          display: "grid",
                          gap: "10px",
                          padding: "14px",
                          borderRadius: "10px",
                          border: `1px solid ${
                            requiereAtencion
                              ? estiloEstado.borde
                              : "color-mix(in srgb, var(--color-pizarra) 24%, transparent)"
                          }`,
                          backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 45%, transparent)",
                        }}
                      >
                        <div
                          style={{
                            display: "flex",
                            flexWrap: "wrap",
                            alignItems: "center",
                            justifyContent: "space-between",
                            gap: "10px",
                          }}
                        >
                          <div
                            style={{
                              display: "flex",
                              flexWrap: "wrap",
                              alignItems: "center",
                              gap: "8px",
                              minWidth: 0,
                            }}
                          >
                            <strong style={{ fontSize: "14px" }}>{pieza.nombre}</strong>
                            <span
                              style={{
                                padding: "2px 8px",
                                borderRadius: "999px",
                                fontSize: "11px",
                                fontWeight: 600,
                                textTransform: "uppercase",
                                backgroundColor: "color-mix(in srgb, var(--color-pizarra) 16%, transparent)",
                                color: "var(--color-texto-frio)",
                              }}
                            >
                              {pieza.tipo}
                            </span>
                            <span
                              style={{
                                padding: "2px 9px",
                                borderRadius: "999px",
                                fontSize: "11px",
                                fontWeight: 600,
                                backgroundColor: estiloEstado.bg,
                                color: estiloEstado.fg,
                                border: `1px solid ${estiloEstado.borde}`,
                              }}
                            >
                              {estiloEstado.etiqueta}
                            </span>
                            {pieza.grupo && (
                              <span style={{ fontSize: "12px", opacity: 0.78 }}>
                                Grupo: <strong>{pieza.grupo}</strong>
                              </span>
                            )}
                          </div>

                          <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
                            <button
                              type="button"
                              className="boton-secundario"
                              onClick={() => alternarEditorSnapshot(pieza)}
                              style={{ padding: "6px 10px", fontSize: "12px" }}
                            >
                              <Code2 size={14} />
                              <span>{estaEditando ? "Ocultar snapshot" : "Editar snapshot"}</span>
                            </button>

                            {requiereAtencion && (
                              <button
                                type="button"
                                className="boton-primario"
                                onClick={() => void manejarCopiarPiezaParaIA(pieza)}
                                style={{ padding: "6px 10px", fontSize: "12px" }}
                              >
                                <Copy size={14} />
                                <span>Copiar contexto para IA</span>
                              </button>
                            )}
                          </div>
                        </div>

                        <div
                          style={{
                            display: "flex",
                            flexWrap: "wrap",
                            alignItems: "center",
                            justifyContent: "space-between",
                            gap: "8px",
                            fontSize: "12px",
                            opacity: 0.84,
                          }}
                        >
                          <code
                            style={{
                              wordBreak: "break-all",
                              padding: "3px 7px",
                              borderRadius: "6px",
                              backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 65%, transparent)",
                            }}
                          >
                            {pieza.archivo_origen}
                          </code>
                          {pieza.actualizado_en && (
                            <span style={{ fontSize: "11px", opacity: 0.72 }}>
                              Actualizado: {pieza.actualizado_en}
                            </span>
                          )}
                        </div>

                        {estaEditando && (
                          <div
                            style={{
                              display: "grid",
                              gap: "10px",
                              paddingTop: "8px",
                              borderTop: "1px solid color-mix(in srgb, var(--color-pizarra) 18%, transparent)",
                            }}
                          >
                            <label className="campo-grupo" style={{ margin: 0 }}>
                              <span className="campo-etiqueta">html_snapshot</span>
                              <textarea
                                className="campo-entrada"
                                rows={6}
                                value={borradorActual}
                                onChange={(e) =>
                                  setBorradoresSnapshot((prev) => ({
                                    ...prev,
                                    [pieza.id]: e.target.value,
                                  }))
                                }
                                placeholder="<div>Snapshot HTML de la pieza…</div>"
                                style={{
                                  fontFamily: "monospace",
                                  fontSize: "12px",
                                  lineHeight: 1.45,
                                }}
                              />
                            </label>

                            <div
                              style={{
                                display: "flex",
                                flexWrap: "wrap",
                                justifyContent: "flex-end",
                                gap: "8px",
                              }}
                            >
                              <button
                                type="button"
                                className="boton-secundario"
                                onClick={() => setPiezaEditandoId(null)}
                                disabled={estaGuardando}
                              >
                                Cancelar
                              </button>
                              <button
                                type="button"
                                className="boton-primario"
                                disabled={estaGuardando}
                                onClick={() => void manejarGuardarPiezaCatalogo(pieza)}
                              >
                                {estaGuardando ? (
                                  <>
                                    <Loader2 size={14} className="icono-girando" />
                                    <span>Guardando…</span>
                                  </>
                                ) : (
                                  <>
                                    <Save size={14} />
                                    <span>Guardar y marcar sincronizado</span>
                                  </>
                                )}
                              </button>
                            </div>
                          </div>
                        )}
                      </article>
                    );
                  })}
                </div>
              );
            })()}
          </Paso>
        </div>
      ) : vistaModo === "vivo" ? (
        <div style={{ display: "grid", gap: "16px" }}>
          <Paso
            numero={1}
            titulo="Conectar app local en vivo"
            ayuda="Abre tu app local a través del proxy de Map_Studio para inspeccionar elementos y previsualizar cambios en tiempo real."
          >
            <form
              onSubmit={(e) => void manejarConectarApp(e)}
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: "10px",
                alignItems: "flex-end",
              }}
            >
              <label className="campo-grupo" style={{ flex: "1 1 280px", margin: 0 }}>
                <span className="campo-etiqueta">URL de la app local</span>
                <input
                  type="url"
                  className="campo-entrada"
                  value={urlApp}
                  onChange={(e) => setUrlApp(e.target.value)}
                  placeholder="http://127.0.0.1:5173"
                  required
                />
              </label>

              <button
                type="submit"
                className="boton-primario"
                disabled={conectandoVivo}
              >
                {conectandoVivo ? (
                  <>
                    <Loader2 size={15} className="icono-girando" />
                    <span>Conectando…</span>
                  </>
                ) : (
                  <>
                    <Globe size={15} />
                    <span>Conectar app</span>
                  </>
                )}
              </button>

              {sesionVivo && (
                <>
                  <button
                    type="button"
                    className={modoInspeccion ? "boton-primario" : "boton-secundario"}
                    aria-pressed={modoInspeccion}
                    onClick={() => setModoInspeccion((activo) => !activo)}
                  >
                    <Crosshair size={15} />
                    <span>Modo inspección (#{marcadores.length + 1})</span>
                  </button>

                  <div style={{ display: "flex", gap: "6px" }}>
                    <button
                      type="button"
                      className={
                        viewportVivo === "escritorio" ? "boton-primario" : "boton-secundario"
                      }
                      aria-pressed={viewportVivo === "escritorio"}
                      onClick={() => setViewportVivo("escritorio")}
                      title="Vista escritorio (1280px)"
                    >
                      <Monitor size={15} />
                      <span>1280px</span>
                    </button>
                    <button
                      type="button"
                      className={
                        viewportVivo === "movil" ? "boton-primario" : "boton-secundario"
                      }
                      aria-pressed={viewportVivo === "movil"}
                      onClick={() => setViewportVivo("movil")}
                      title="Vista móvil (375px)"
                    >
                      <Smartphone size={15} />
                      <span>375px</span>
                    </button>
                    <button
                      type="button"
                      className="boton-secundario"
                      onClick={() => {
                        if (iframeRef.current && sesionVivo) {
                          iframeRef.current.src = sesionVivo.url_proxy;
                        }
                      }}
                      title="Recargar vista previa"
                      aria-label="Recargar vista previa"
                    >
                      <RefreshCw size={15} />
                    </button>
                  </div>
                </>
              )}
            </form>

            {errorVivo && (
              <div style={{ marginTop: "10px" }}>
                <Aviso tipo="alerta">{errorVivo}</Aviso>
              </div>
            )}
            {avisoVivo && !errorVivo && (
              <div style={{ marginTop: "10px" }}>
                <Aviso tipo="exito">{avisoVivo}</Aviso>
              </div>
            )}
          </Paso>

          {sesionVivo && (
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: "16px",
                alignItems: "flex-start",
              }}
            >
              {/* Lienzo Iframe */}
              <div
                style={{
                  flex: "1 1 560px",
                  minWidth: 0,
                  display: "grid",
                  gap: "8px",
                  justifyItems: viewportVivo === "movil" ? "center" : "stretch",
                  padding: "12px",
                  borderRadius: "12px",
                  border: "1px solid color-mix(in srgb, var(--color-pizarra) 24%, transparent)",
                  backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 35%, transparent)",
                }}
              >
                <div
                  style={{
                    width: "100%",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    fontSize: "12px",
                    opacity: 0.8,
                  }}
                >
                  <span>
                    {modoInspeccion
                      ? "Haz clic en cualquier elemento para crear un marcador #n"
                      : "Modo navegación libre (inspección pausada)"}
                  </span>
                  <span>{viewportVivo === "movil" ? "375px" : "1280px"}</span>
                </div>

                <iframe
                  ref={iframeRef}
                  src={sesionVivo.url_proxy}
                  title="Inspector visual en vivo"
                  onLoad={manejarCargaIframe}
                  style={{
                    width: viewportVivo === "movil" ? "375px" : "100%",
                    maxWidth: viewportVivo === "movil" ? "375px" : "1280px",
                    height: "680px",
                    border: "1px solid color-mix(in srgb, var(--color-pizarra) 30%, transparent)",
                    borderRadius: "10px",
                    backgroundColor: "var(--color-blanco)",
                  }}
                />
              </div>

              {/* Panel lateral de marcadores */}
              <aside
                style={{
                  flex: "0 1 380px",
                  width: "100%",
                  maxWidth: "420px",
                  display: "grid",
                  gap: "12px",
                  padding: "14px",
                  borderRadius: "12px",
                  border: "1px solid color-mix(in srgb, var(--color-pizarra) 24%, transparent)",
                  backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 35%, transparent)",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: "8px",
                  }}
                >
                  <strong style={{ fontSize: "14px" }}>
                    Marcadores ({marcadores.length})
                  </strong>
                  {marcadores.length > 0 && (
                    <button
                      type="button"
                      className="boton-secundario"
                      onClick={() => setMarcadores([])}
                      style={{ padding: "4px 8px", fontSize: "12px" }}
                    >
                      <RotateCcw size={13} />
                      <span>Limpiar</span>
                    </button>
                  )}
                </div>

                {marcadores.length === 0 ? (
                  <Ayuda>
                    Activa <strong>Modo inspección (#n)</strong> y haz clic sobre un elemento
                    en la app para editar su texto, estilos en vivo y anotar cambios.
                  </Ayuda>
                ) : (
                  <div
                    style={{
                      display: "grid",
                      gap: "12px",
                      maxHeight: "560px",
                      overflowY: "auto",
                      paddingRight: "2px",
                    }}
                  >
                    {marcadores.map((m, idx) => (
                      <article
                        key={m.id}
                        style={{
                          display: "grid",
                          gap: "10px",
                          padding: "12px",
                          borderRadius: "10px",
                          border: "1px solid color-mix(in srgb, var(--color-pizarra) 24%, transparent)",
                          backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 55%, transparent)",
                        }}
                      >
                        <div
                          style={{
                            display: "flex",
                            alignItems: "center",
                            justifyContent: "space-between",
                            gap: "8px",
                          }}
                        >
                          <div
                            style={{
                              display: "flex",
                              alignItems: "center",
                              gap: "8px",
                              minWidth: 0,
                            }}
                          >
                            <span
                              style={{
                                display: "inline-flex",
                                alignItems: "center",
                                justifyContent: "center",
                                padding: "2px 8px",
                                borderRadius: "999px",
                                fontSize: "12px",
                                fontWeight: 700,
                                backgroundColor: "color-mix(in srgb, var(--color-acento-primario) 24%, transparent)",
                                color: "var(--color-acento-suave)",
                              }}
                            >
                              #{idx + 1}
                            </span>
                            {m.componente && (
                              <strong
                                style={{
                                  fontSize: "13px",
                                  overflow: "hidden",
                                  textOverflow: "ellipsis",
                                  whiteSpace: "nowrap",
                                }}
                                title={m.componente}
                              >
                                {m.componente}
                              </strong>
                            )}
                          </div>
                          <button
                            type="button"
                            className="boton-secundario"
                            onClick={() => eliminarMarcador(m.id)}
                            aria-label={`Eliminar marcador #${idx + 1}`}
                            style={{ padding: "4px 6px" }}
                          >
                            <Trash2 size={13} />
                          </button>
                        </div>

                        <div style={{ display: "grid", gap: "4px", fontSize: "11px", opacity: 0.82 }}>
                          <code
                            style={{
                              wordBreak: "break-all",
                              padding: "4px 6px",
                              borderRadius: "6px",
                              backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 65%, transparent)",
                            }}
                          >
                            {m.selector}
                          </code>
                          {(m.origen || m.dimensiones) && (
                            <div
                              style={{
                                display: "flex",
                                flexWrap: "wrap",
                                justifyContent: "space-between",
                                gap: "6px",
                              }}
                            >
                              {m.origen && <span title={m.origen}>{m.origen}</span>}
                              {m.dimensiones && (
                                <span>
                                  {Math.round(m.dimensiones.width)}×
                                  {Math.round(m.dimensiones.height)}px
                                </span>
                              )}
                            </div>
                          )}
                        </div>

                        <label className="campo-grupo" style={{ margin: 0 }}>
                          <span className="campo-etiqueta">Texto visible (en vivo)</span>
                          <input
                            type="text"
                            className="campo-entrada"
                            value={m.texto_nuevo}
                            onChange={(e) => actualizarTextoMarcador(m.id, e.target.value)}
                            placeholder="Texto del elemento"
                          />
                        </label>

                        <div
                          style={{
                            display: "grid",
                            gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
                            gap: "8px",
                          }}
                        >
                          {CAMPOS_ESTILO_VIVO.map((campo) => (
                            <label key={campo.clave} className="campo-grupo" style={{ margin: 0 }}>
                              <span className="campo-etiqueta">{campo.etiqueta}</span>
                              <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                                {campo.esColor && (
                                  <input
                                    type="color"
                                    value={normalizarHexColor(
                                      m.estilos_despues[campo.clave],
                                      campo.clave === "color" ? COLORES_CAMPO_DEFECTO.color : COLORES_CAMPO_DEFECTO.fondo
                                    )}
                                    onChange={(e) =>
                                      actualizarEstiloMarcador(m.id, campo.clave, e.target.value)
                                    }
                                    aria-label={`${campo.etiqueta} marcador #${idx + 1}`}
                                    style={{
                                      width: "30px",
                                      height: "30px",
                                      padding: "1px",
                                      border: "none",
                                      borderRadius: "6px",
                                      cursor: "pointer",
                                      background: "transparent",
                                      flexShrink: 0,
                                    }}
                                  />
                                )}
                                <input
                                  type="text"
                                  className="campo-entrada"
                                  value={m.estilos_despues[campo.clave]}
                                  onChange={(e) =>
                                    actualizarEstiloMarcador(m.id, campo.clave, e.target.value)
                                  }
                                  placeholder={campo.placeholder}
                                />
                              </div>
                            </label>
                          ))}
                        </div>

                        <label className="campo-grupo" style={{ margin: 0 }}>
                          <span className="campo-etiqueta">Qué cambiar</span>
                          <textarea
                            className="campo-entrada"
                            rows={2}
                            value={m.nota}
                            onChange={(e) => actualizarNotaMarcador(m.id, e.target.value)}
                            placeholder="Ej. Aumentar contraste y alinear a la izquierda"
                          />
                        </label>
                      </article>
                    ))}
                  </div>
                )}

                <button
                  type="button"
                  className="boton-primario"
                  disabled={marcadores.length === 0 || enviandoCambios}
                  onClick={() => void manejarEnviarCambiosAlChat()}
                  style={{ width: "100%", justifyContent: "center" }}
                >
                  {enviandoCambios ? (
                    <>
                      <Loader2 size={15} className="icono-girando" />
                      <span>Generando CAMBIOS MAPA…</span>
                    </>
                  ) : (
                    <>
                      <Copy size={15} />
                      <span>Copiar CAMBIOS MAPA para IA</span>
                    </>
                  )}
                </button>

                {ultimoBloqueCambios && (
                  <pre
                    style={{
                      margin: 0,
                      padding: "10px",
                      fontSize: "11px",
                      whiteSpace: "pre-wrap",
                      borderRadius: "8px",
                      backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 75%, transparent)",
                      maxHeight: "180px",
                      overflowY: "auto",
                    }}
                  >
                    {ultimoBloqueCambios}
                  </pre>
                )}
              </aside>
            </div>
          )}
        </div>
      ) : (
        <>
          <Paso
            numero={1}
            titulo="Variables CSS y tema"
            ayuda="Ajusta las variables en vivo y alterna entre tema claro y oscuro."
          >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "12px",
            marginBottom: "14px",
          }}
        >
          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
            <button
              type="button"
              className={modo === "claro" ? "boton-primario" : "boton-secundario"}
              onClick={() => cambiarModo("claro")}
              aria-pressed={modo === "claro"}
            >
              <Sun size={15} />
              <span>Tema Claro</span>
            </button>
            <button
              type="button"
              className={modo === "oscuro" ? "boton-primario" : "boton-secundario"}
              onClick={() => cambiarModo("oscuro")}
              aria-pressed={modo === "oscuro"}
            >
              <Moon size={15} />
              <span>Tema Oscuro</span>
            </button>
          </div>

          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
            <button type="button" className="boton-secundario" onClick={restablecerTema}>
              <RotateCcw size={15} />
              <span>Restablecer</span>
            </button>
            <button
              type="button"
              className="boton-primario"
              onClick={() => void copiarSnippet("completo")}
            >
              {copiado === "completo" ? <Check size={15} /> : <Copy size={15} />}
              <span>
                {copiado === "completo" ? "Snippet copiado" : "Copiar snippet JSX"}
              </span>
            </button>
          </div>
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
            gap: "12px",
          }}
        >
          {camposColor.map((campo) => (
            <label key={campo.clave} className="campo-grupo">
              <span
                className="campo-etiqueta"
                style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}
              >
                <Palette size={13} />
                {campo.etiqueta}
              </span>
              <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                <input
                  type="color"
                  value={vars[campo.clave]}
                  onChange={(e) => actualizarColor(campo.clave, e.target.value)}
                  aria-label={`Color ${campo.etiqueta}`}
                  style={{
                    width: "38px",
                    height: "34px",
                    padding: "2px",
                    border: "none",
                    borderRadius: "6px",
                    cursor: "pointer",
                    background: "transparent",
                  }}
                />
                <input
                  type="text"
                  className="campo-entrada"
                  value={vars[campo.clave]}
                  onChange={(e) => actualizarColor(campo.clave, e.target.value)}
                  aria-label={`Valor hexadecimal de ${campo.etiqueta}`}
                />
              </div>
            </label>
          ))}

          <label className="campo-grupo">
            <span
              className="campo-etiqueta"
              style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}
            >
              <Sliders size={13} />
              Radio ({vars.radio_px}px)
            </span>
            <input
              type="range"
              min={0}
              max={24}
              value={vars.radio_px}
              onChange={(e) =>
                setVars((prev) => ({ ...prev, radio_px: Number(e.target.value) }))
              }
              aria-label="Radio en pixeles"
              style={{ width: "100%", marginTop: "8px", cursor: "pointer" }}
            />
          </label>
        </div>

        <Ayuda>
          Las variables (--fondo, --superficie, --texto, --primario, --acento, --radio-px) se
          aplican unicamente al lienzo del Playground.
        </Ayuda>

        {errorCopia && (
          <div style={{ marginTop: "10px" }}>
            <Aviso tipo="alerta">{errorCopia}</Aviso>
          </div>
        )}
        {copiado && !errorCopia && (
          <div style={{ marginTop: "10px" }}>
            <Aviso tipo="exito">
              Snippet JSX copiado al portapapeles ({copiado}).
            </Aviso>
          </div>
        )}
      </Paso>

      <Paso
        numero={2}
        titulo="Playground interactivo de componentes"
        ayuda="Prueba cada bloque en vivo y copia su snippet JSX limpio."
      >
        <div style={estiloContenedorLive} data-modo-playground={modo}>
          {/* 1. Botones */}
          <section style={estiloBloque}>
            <div style={estiloCabeceraBloque}>
              <strong style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
                <Layers size={15} />
                Botones de accion
              </strong>
              <button
                type="button"
                style={estiloBtnCopiar}
                onClick={() => void copiarSnippet("botones")}
              >
                {copiado === "botones" ? <Check size={13} /> : <Copy size={13} />}
                <span>{copiado === "botones" ? "Copiado" : "Copiar snippet JSX"}</span>
              </button>
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "10px", alignItems: "center" }}>
              <button
                type="button"
                onClick={() => setClicsDemo((c) => c + 1)}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "6px",
                  padding: "9px 14px",
                  borderRadius: radioControl,
                  border: "none",
                  backgroundColor: "var(--pg-primario)",
                  color: "var(--color-blanco)",
                  fontWeight: 600,
                  cursor: "pointer",
                }}
              >
                <Send size={14} />
                <span>Primario</span>
              </button>
              <button
                type="button"
                onClick={() => setClicsDemo((c) => c + 1)}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "6px",
                  padding: "9px 14px",
                  borderRadius: radioControl,
                  border: `1px solid ${bordeSutil}`,
                  backgroundColor: "transparent",
                  color: "var(--pg-texto)",
                  fontWeight: 600,
                  cursor: "pointer",
                }}
              >
                <Sparkles size={14} />
                <span>Secundario</span>
              </button>
              <button
                type="button"
                onClick={() => setClicsDemo(0)}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "6px",
                  padding: "9px 14px",
                  borderRadius: radioControl,
                  border: "none",
                  backgroundColor: "var(--color-peligro-intenso)",
                  color: "var(--color-blanco)",
                  fontWeight: 600,
                  cursor: "pointer",
                }}
              >
                <Trash2 size={14} />
                <span>Peligro</span>
              </button>
              <span style={{ fontSize: "12px", color: textoTenue }}>
                Interacciones: {clicsDemo}
              </span>
            </div>
          </section>

          {/* 2. Tarjeta editorial */}
          <section style={estiloBloque}>
            <div style={estiloCabeceraBloque}>
              <strong>Tarjeta editorial</strong>
              <button
                type="button"
                style={estiloBtnCopiar}
                onClick={() => void copiarSnippet("tarjeta")}
              >
                {copiado === "tarjeta" ? <Check size={13} /> : <Copy size={13} />}
                <span>{copiado === "tarjeta" ? "Copiado" : "Copiar snippet JSX"}</span>
              </button>
            </div>
            <article
              style={{
                backgroundColor: "var(--pg-fondo)",
                border: `1px solid ${bordeSutil}`,
                borderRadius: "var(--pg-radio)",
                padding: "16px",
                display: "grid",
                gap: "8px",
              }}
            >
              <span
                style={{
                  fontSize: "11px",
                  fontWeight: 700,
                  textTransform: "uppercase",
                  letterSpacing: "0.06em",
                  color: "var(--pg-acento)",
                }}
              >
                Guia de diseno
              </span>
              <h3 style={{ margin: 0, fontSize: "17px" }}>Sistema de tokens vivos</h3>
              <p style={{ margin: 0, fontSize: "13px", color: textoTenue, lineHeight: 1.5 }}>
                Centraliza colores, radios y jerarquia tipografica para mantener consistencia
                visual entre vistas.
              </p>
            </article>
          </section>

          {/* 3. Badges / Pildoras de estado */}
          <section style={estiloBloque}>
            <div style={estiloCabeceraBloque}>
              <strong>Badges y pildoras de estado</strong>
              <button
                type="button"
                style={estiloBtnCopiar}
                onClick={() => void copiarSnippet("badges")}
              >
                {copiado === "badges" ? <Check size={13} /> : <Copy size={13} />}
                <span>{copiado === "badges" ? "Copiado" : "Copiar snippet JSX"}</span>
              </button>
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
              {[
                { texto: "Publicado", bg: "color-mix(in srgb, var(--color-ok) 16%, transparent)", fg: "var(--color-ok)" },
                { texto: "En revision", bg: "color-mix(in srgb, var(--color-aviso) 16%, transparent)", fg: "var(--color-aviso)" },
                { texto: "Bloqueado", bg: "color-mix(in srgb, var(--color-peligro) 16%, transparent)", fg: "var(--color-peligro)" },
                { texto: "Borrador", bg: "color-mix(in srgb, var(--color-info) 16%, transparent)", fg: vars.acento },
              ].map((badge) => (
                <span
                  key={badge.texto}
                  style={{
                    padding: "4px 10px",
                    borderRadius: "999px",
                    fontSize: "12px",
                    fontWeight: 600,
                    backgroundColor: badge.bg,
                    color: badge.fg,
                  }}
                >
                  {badge.texto}
                </span>
              ))}
            </div>
          </section>

          {/* 4. Alertas */}
          <section style={estiloBloque}>
            <div style={estiloCabeceraBloque}>
              <strong>Alertas (info, exito, error)</strong>
              <button
                type="button"
                style={estiloBtnCopiar}
                onClick={() => void copiarSnippet("alertas")}
              >
                {copiado === "alertas" ? <Check size={13} /> : <Copy size={13} />}
                <span>{copiado === "alertas" ? "Copiado" : "Copiar snippet JSX"}</span>
              </button>
            </div>
            <div style={{ display: "grid", gap: "8px", fontSize: "13px" }}>
              <div
                role="status"
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "8px",
                  padding: "10px 12px",
                  borderRadius: radioControl,
                  backgroundColor: "color-mix(in srgb, var(--color-info) 14%, transparent)",
                  border: `1px solid ${vars.acento}`,
                }}
              >
                <Info size={16} color={vars.acento} />
                <span>Los cambios se sincronizan automaticamente con el entorno local.</span>
              </div>
              <div
                role="status"
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "8px",
                  padding: "10px 12px",
                  borderRadius: radioControl,
                  backgroundColor: "color-mix(in srgb, var(--color-ok) 14%, transparent)",
                  border: "1px solid var(--color-ok)",
                }}
              >
                <CheckCircle2 size={16} color="var(--color-ok)" />
                <span>Compilacion completada sin advertencias de accesibilidad.</span>
              </div>
              <div
                role="alert"
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "8px",
                  padding: "10px 12px",
                  borderRadius: radioControl,
                  backgroundColor: "color-mix(in srgb, var(--color-peligro) 14%, transparent)",
                  border: "1px solid var(--color-peligro)",
                }}
              >
                <AlertCircle size={16} color="var(--color-peligro)" />
                <span>Falta definir el contraste minimo para el texto secundario.</span>
              </div>
            </div>
          </section>

          {/* 5. Inputs / Select */}
          <section style={estiloBloque}>
            <div style={estiloCabeceraBloque}>
              <strong>Inputs y Select</strong>
              <button
                type="button"
                style={estiloBtnCopiar}
                onClick={() => void copiarSnippet("formularios")}
              >
                {copiado === "formularios" ? <Check size={13} /> : <Copy size={13} />}
                <span>{copiado === "formularios" ? "Copiado" : "Copiar snippet JSX"}</span>
              </button>
            </div>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
                gap: "12px",
              }}
            >
              <label style={{ display: "grid", gap: "6px", fontSize: "12px" }}>
                <span>Nombre del componente</span>
                <input
                  type="text"
                  value={nombreDemo}
                  onChange={(e) => setNombreDemo(e.target.value)}
                  style={estiloCampoLive}
                />
              </label>
              <label style={{ display: "grid", gap: "6px", fontSize: "12px" }}>
                <span>Variante</span>
                <select
                  value={varianteDemo}
                  onChange={(e) => setVarianteDemo(e.target.value)}
                  style={estiloCampoLive}
                >
                  <option value="elevada">Elevada</option>
                  <option value="contorno">Contorno</option>
                  <option value="plana">Plana</option>
                </select>
              </label>
            </div>
          </section>

          {/* 6. Tabla compacta */}
          <section style={estiloBloque}>
            <div style={estiloCabeceraBloque}>
              <strong>Tabla compacta</strong>
              <button
                type="button"
                style={estiloBtnCopiar}
                onClick={() => void copiarSnippet("tabla")}
              >
                {copiado === "tabla" ? <Check size={13} /> : <Copy size={13} />}
                <span>{copiado === "tabla" ? "Copiado" : "Copiar snippet JSX"}</span>
              </button>
            </div>
            <div style={{ overflowX: "auto" }}>
              <table
                style={{
                  width: "100%",
                  borderCollapse: "collapse",
                  fontSize: "13px",
                  textAlign: "left",
                }}
              >
                <thead>
                  <tr style={{ borderBottom: `1px solid ${bordeSutil}`, color: textoTenue }}>
                    <th style={{ padding: "8px 10px" }}>Componente</th>
                    <th style={{ padding: "8px 10px" }}>Estado</th>
                    <th style={{ padding: "8px 10px" }}>Version</th>
                  </tr>
                </thead>
                <tbody>
                  {[
                    { nombre: "Boton", estado: "Estable", version: "v2.4" },
                    { nombre: "Tarjeta", estado: "Estable", version: "v2.1" },
                    { nombre: "Tabla", estado: "Beta", version: "v1.3" },
                  ].map((fila) => (
                    <tr key={fila.nombre} style={{ borderBottom: `1px solid ${bordeSutil}` }}>
                      <td style={{ padding: "8px 10px", fontWeight: 600 }}>{fila.nombre}</td>
                      <td style={{ padding: "8px 10px" }}>{fila.estado}</td>
                      <td style={{ padding: "8px 10px", color: textoTenue }}>{fila.version}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      </Paso>
        </>
      )}
    </div>
  );
}
