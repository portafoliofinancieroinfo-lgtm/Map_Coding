/** Paletas de muestra y valores por defecto que son datos (se exportan, se comparan o viven en un iframe), no estilos de la UI. */

export const MUESTRAS_TEMA = {
  grafito: "linear-gradient(135deg, #1e293b 50%, #3b82f6 50%)",
  negro: "linear-gradient(135deg, #09090b 50%, #52525b 50%)",
  esmeralda: "linear-gradient(135deg, #064e3b 50%, #10b981 50%)",
  purpura: "linear-gradient(135deg, #12084a 50%, #a855f7 50%)",
} as const;

export const PALETA_PLAYGROUND_OSCURA = {
  fondo: "#0f172a",
  superficie: "#1e293b",
  texto: "#f1f5f9",
  primario: "#3b82f6",
  acento: "#38bdf8",
} as const;

export const PALETA_PLAYGROUND_CLARA = {
  fondo: "#f8fafc",
  superficie: "#ffffff",
  texto: "#0f172a",
  primario: "#2563eb",
  acento: "#0284c7",
} as const;

export const PALETA_LANDING_INICIAL = {
  fondo: "#0f172a",
  texto: "#f8fafc",
  primario: "#2563eb",
  acento: "#38bdf8",
} as const;

/** Color de texto del boton en el HTML exportado de una landing (el archivo descargado no ve las variables de la UI). */
export const TEXTO_BOTON_EXPORTADO = "#ffffff";

/** Muestra del verificador de contraste WCAG. */
export const MUESTRA_WCAG = { texto: "#FFFFFF", fondo: "#0D043A", acento: "#206FE3" } as const;

/** Valores iniciales de los selectores de color del inspector. */
export const COLORES_CAMPO_DEFECTO = { color: "#f8fafc", fondo: "#1e293b" } as const;

/** Colores del iframe de vista previa (un iframe no hereda las variables CSS de la UI). */
export const IFRAME_VISTA_PREVIA = { fondo: "#ffffff", texto: "#0f172a", aviso: "#475569" } as const;
