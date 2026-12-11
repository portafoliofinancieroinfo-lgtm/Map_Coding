import type { ContextoAppDiseno, ReferenteWeb, TipoReferente } from "../../Base/tipos";

export type TabDetalle = "resumen" | "templates" | "tokens" | "componentes" | "landings";

export const PESTANAS_DETALLE: Array<{ id: TabDetalle; etiqueta: string }> = [
  { id: "resumen", etiqueta: "Resumen y Captura" },
  { id: "templates", etiqueta: "Templates extraídas" },
  { id: "tokens", etiqueta: "Design Tokens y WCAG" },
  { id: "componentes", etiqueta: "Componentes UI" },
  { id: "landings", etiqueta: "Landings" },
];

export const CONTEXTOS_APP: Array<{ id: ContextoAppDiseno; etiqueta: string }> = [
  { id: "general", etiqueta: "General" },
  { id: "saas_dashboard", etiqueta: "SaaS / Dashboard" },
  { id: "herramienta_dev", etiqueta: "Herramienta Dev" },
  { id: "landing_editorial", etiqueta: "Landing Editorial" },
  { id: "ecommerce", etiqueta: "E-commerce" },
  { id: "fintech", etiqueta: "Fintech" },
];

export function etiquetaContexto(contexto?: string): string {
  return CONTEXTOS_APP.find((c) => c.id === contexto)?.etiqueta ?? contexto ?? "General";
}

export interface EstadoPlantillaTarjeta {
  ok: boolean;
  mensaje: string;
}

/** Deduce el tipo de origen para que la persona no tenga que elegirlo. */
export function deducirTipo(origen: string): TipoReferente {
  if (!/^https?:\/\//i.test(origen)) return "local";
  return /\.git$|github\.com|gitlab\.com|bitbucket\.org/i.test(origen) ? "git" : "web";
}

/** Nombre por defecto: el dominio de la web o el último tramo de la carpeta. */
export function nombreDesdeOrigen(origen: string): string {
  try {
    if (/^https?:\/\//i.test(origen)) return new URL(origen).hostname.replace(/^www\./, "");
  } catch {
    /* se usa el texto tal cual */
  }
  const partes = origen.split(/[\\/]+/).filter(Boolean);
  return partes[partes.length - 1] ?? origen;
}

export function obtenerMetricasReferente(
  ref: ReferenteWeb,
  errorAnalisisPorId: Record<number, string>
) {
  const colores = ref.resumen?.colores ?? ref.paleta ?? [];
  const fuentes = ref.resumen?.fuentes ?? ref.tipografia ?? [];
  const patrones = ref.resumen?.patrones ?? ref.patrones ?? [];
  const etiquetas = ref.etiquetas ?? [];
  const falloAnalisis = errorAnalisisPorId[ref.id];
  const estadoTexto = (ref.estado ?? "").toLowerCase();
  const hayError = Boolean(falloAnalisis) || /error|fall/.test(estadoTexto);
  const analizado = !hayError && (estadoTexto === "analizado" || colores.length > 0);
  const esUrl = /^https?:\/\//i.test(ref.origen);
  const resumen = analizado
    ? `Encontramos ${colores.length} ${colores.length === 1 ? "color" : "colores"} y ${fuentes.length} ${
        fuentes.length === 1 ? "tipografía" : "tipografías"
      }.`
    : "";

  return {
    colores,
    fuentes,
    patrones,
    etiquetas,
    falloAnalisis,
    hayError,
    analizado,
    esUrl,
    resumen,
  };
}
