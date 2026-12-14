import { IFRAME_VISTA_PREVIA } from "../../Base/paletas";
import type { MundoPropuesta, PiezaCatalogoVivo } from "../../Base/tipos";

export type ModoLienzo = "vivo" | "catalogo" | "relaciones";
export type AnchoDispositivo = "1280px" | "768px" | "375px";
export type FiltroCatalogo = "todos" | "objeto" | "pantalla";
export type VistaComparativa = "lado_a_lado" | "antes" | "despues";

export type PropuestaPantalla = MundoPropuesta & {
  nombre: string;
  origen_archivo: string;
  estado: string;
  html: string;
};

export interface MensajeElementoCrudo {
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

export function normalizarPropuesta(item: MundoPropuesta): PropuestaPantalla {
  return {
    ...item,
    nombre: item.nombre || item.titulo || `Propuesta #${item.id}`,
    origen_archivo: item.origen_archivo || item.alcance || item.proyecto_ruta || "Sin origen",
    estado: item.estado || "borrador",
    html: item.html || item.html_saneado || "",
  };
}

export function normalizarRuta(ruta: string): string {
  return ruta.replace(/\\/g, "/").replace(/:\d+(?::\d+)?$/, "").trim().toLowerCase();
}

export function coincidenRutas(a: string, b: string): boolean {
  const na = normalizarRuta(a);
  const nb = normalizarRuta(b);
  if (!na || !nb) return false;
  return na === nb || na.endsWith(`/${nb}`) || nb.endsWith(`/${na}`) || na.endsWith(nb) || nb.endsWith(na);
}

export function construirPreviewHtml(pieza: PiezaCatalogoVivo): string {
  const cuerpo = pieza.html_snapshot?.trim()
    ? pieza.html_snapshot
    : `<div style="padding:12px;font-family:sans-serif;color:${IFRAME_VISTA_PREVIA.aviso};font-size:12px;">Sin snapshot HTML (${pieza.nombre})</div>`;
  return `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:8px;font-family:Inter,Segoe UI,sans-serif;background:${IFRAME_VISTA_PREVIA.fondo};color:${IFRAME_VISTA_PREVIA.texto};box-sizing:border-box;}*,*::before,*::after{box-sizing:border-box;}</style></head><body>${cuerpo}</body></html>`;
}

export function extraerOrigenTexto(crudo: MensajeElementoCrudo): { origen: string; componente: string } {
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
