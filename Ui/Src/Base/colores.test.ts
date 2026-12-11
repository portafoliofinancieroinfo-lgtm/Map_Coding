import { describe, expect, it } from "vitest";
import { clasesColores, coloresPorDefecto, textoSobre } from "./colores";

describe("colores", () => {
  it("elige texto oscuro sobre fondo claro y blanco sobre fondo oscuro", () => {
    expect(textoSobre("#FFFFFF")).toBe("#0D043A");
    expect(textoSobre("#000000")).toBe("#FFFFFF");
  });

  it("entrega colores distintos para tema claro y oscuro", () => {
    expect(coloresPorDefecto(true).fondo).not.toBe(coloresPorDefecto(false).fondo);
  });

  it("solo genera clases para los colores definidos", () => {
    expect(clasesColores({ fondo: "#FFFFFF" })).toBe("pieza-c-fondo");
    expect(clasesColores(undefined)).toBe("");
  });
});
