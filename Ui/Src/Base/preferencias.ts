export type TemaEstudio = "grafito" | "negro" | "esmeralda" | "purpura";

export const CLAVE_TEMA_ESTUDIO = "map_studio_tema";
export const CLAVE_RUTA_PROYECTO = "map_studio_ruta_proyecto";

const TEMAS_VALIDOS: TemaEstudio[] = ["grafito", "negro", "esmeralda", "purpura"];

export function leerTemaEstudio(): TemaEstudio {
  try {
    const guardado = window.localStorage.getItem(CLAVE_TEMA_ESTUDIO);
    if (guardado && TEMAS_VALIDOS.includes(guardado as TemaEstudio)) {
      return guardado as TemaEstudio;
    }
  } catch {
    // localStorage no disponible
  }
  return "grafito";
}

export function aplicarTemaEstudio(tema: TemaEstudio): void {
  document.documentElement.dataset.tema = tema;
  try {
    window.localStorage.setItem(CLAVE_TEMA_ESTUDIO, tema);
  } catch {
    // Ignorar errores de almacenamiento
  }
}

export function leerRutaProyecto(): string {
  try {
    return window.localStorage.getItem(CLAVE_RUTA_PROYECTO) ?? "";
  } catch {
    return "";
  }
}

export function guardarRutaProyecto(ruta: string): void {
  try {
    const limpia = ruta.trim();
    if (limpia) {
      window.localStorage.setItem(CLAVE_RUTA_PROYECTO, limpia);
    } else {
      window.localStorage.removeItem(CLAVE_RUTA_PROYECTO);
    }
  } catch {
    // Ignorar errores de almacenamiento
  }
}

export type ModoRedIA = "local" | "online";
export const CLAVE_MODO_RED = "map_studio_modo_red";

export function leerModoRed(): ModoRedIA {
  try {
    const guardado = window.localStorage.getItem(CLAVE_MODO_RED);
    if (guardado === "local" || guardado === "online") {
      return guardado;
    }
  } catch {
    // localStorage no disponible
  }
  return "online";
}

export function guardarModoRed(modo: ModoRedIA): void {
  try {
    window.localStorage.setItem(CLAVE_MODO_RED, modo);
  } catch {
    // Ignorar errores de almacenamiento
  }
}
