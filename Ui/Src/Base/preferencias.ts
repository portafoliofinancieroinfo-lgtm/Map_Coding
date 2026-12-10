import type { ProveedorCodigo } from "./tipos";

export type TemaEstudio = "grafito" | "negro" | "esmeralda" | "purpura";

export const CLAVE_PROVEEDOR_IA = "map_studio_proveedor_ia";
export const CLAVE_TEMA_ESTUDIO = "map_studio_tema";
export const CLAVE_RUTA_PROYECTO = "map_studio_ruta_proyecto";
export const CLAVE_MODELO_OLLAMA = "map_studio_modelo_ollama";
export const EVENTO_PROVEEDOR_IA = "map-studio:proveedor-ia";

const PROVEEDORES_VALIDOS: ProveedorCodigo[] = ["ollama", "gemini", "claude"];
const TEMAS_VALIDOS: TemaEstudio[] = ["grafito", "negro", "esmeralda", "purpura"];

export function esProveedorValido(valor: string | null): valor is ProveedorCodigo {
  return valor !== null && PROVEEDORES_VALIDOS.includes(valor as ProveedorCodigo);
}

export function leerProveedorIA(): ProveedorCodigo {
  try {
    const guardado = window.localStorage.getItem(CLAVE_PROVEEDOR_IA);
    if (esProveedorValido(guardado)) {
      return guardado;
    }
  } catch {
    // localStorage no disponible
  }
  return "ollama";
}

export function guardarProveedorIA(proveedor: ProveedorCodigo): void {
  try {
    window.localStorage.setItem(CLAVE_PROVEEDOR_IA, proveedor);
  } catch {
    // Ignorar errores de almacenamiento
  }
  window.dispatchEvent(
    new CustomEvent<ProveedorCodigo>(EVENTO_PROVEEDOR_IA, { detail: proveedor })
  );
}

export function suscribirProveedorIA(
  alCambiar: (proveedor: ProveedorCodigo) => void
): () => void {
  const manejarEvento = (evento: Event) => {
    const detalle = (evento as CustomEvent<string>).detail;
    if (esProveedorValido(detalle)) {
      alCambiar(detalle);
    }
  };
  const manejarStorage = (evento: StorageEvent) => {
    if (evento.key === CLAVE_PROVEEDOR_IA && esProveedorValido(evento.newValue)) {
      alCambiar(evento.newValue);
    }
  };
  window.addEventListener(EVENTO_PROVEEDOR_IA, manejarEvento);
  window.addEventListener("storage", manejarStorage);
  return () => {
    window.removeEventListener(EVENTO_PROVEEDOR_IA, manejarEvento);
    window.removeEventListener("storage", manejarStorage);
  };
}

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

export function leerModeloOllama(): string {
  try {
    return window.localStorage.getItem(CLAVE_MODELO_OLLAMA) || "auto";
  } catch {
    return "auto";
  }
}

export function guardarModeloOllama(modelo: string): void {
  try {
    window.localStorage.setItem(CLAVE_MODELO_OLLAMA, modelo || "auto");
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
