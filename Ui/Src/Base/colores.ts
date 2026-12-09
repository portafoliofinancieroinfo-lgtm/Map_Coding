import type { CSSProperties } from "react";
import type { ClaveColorPieza, ColoresPieza } from "./tipos";

export const CLAVES_COLOR: Array<{ clave: ClaveColorPieza; nombre: string }> = [
  { clave: "fondo", nombre: "Fondo" },
  { clave: "texto", nombre: "Texto" },
  { clave: "primario", nombre: "Boton" },
  { clave: "acento", nombre: "Acento" },
];

/** Colores que muestra el tema cuando el usuario no ha elegido ninguno. */
export function coloresPorDefecto(claro: boolean): Record<ClaveColorPieza, string> {
  return claro
    ? { fondo: "#FFFFFF", texto: "#0D043A", primario: "#206FE3", acento: "#032787" }
    : { fondo: "#0D043A", texto: "#FFFFFF", primario: "#206FE3", acento: "#F9AFED" };
}

/** Texto oscuro o blanco segun la luminancia del fondo (misma regla que el render del backend). */
export function textoSobre(fondoHex: string): string {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(fondoHex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.4 ? "#0D043A" : "#FFFFFF";
}

export function clasesColores(colores?: ColoresPieza): string {
  return CLAVES_COLOR.filter(({ clave }) => colores?.[clave])
    .map(({ clave }) => `pieza-c-${clave}`)
    .join(" ");
}

export function variablesColores(colores?: ColoresPieza): CSSProperties | undefined {
  if (!colores) return undefined;
  const vars: Record<string, string> = {};
  for (const { clave } of CLAVES_COLOR) {
    const valor = colores[clave];
    if (!valor) continue;
    vars[`--pc-${clave}`] = valor;
    vars[`--pc-${clave}-texto`] = textoSobre(valor);
  }
  return vars as CSSProperties;
}
