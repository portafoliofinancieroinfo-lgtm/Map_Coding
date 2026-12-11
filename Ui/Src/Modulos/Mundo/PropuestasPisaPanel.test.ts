import { describe, expect, it } from "vitest";
import { textoDecisiones } from "./PropuestasPisaPanel";
import type { PropuestaPisa } from "../../Base/tipos";

const propuesta = (id: number): PropuestaPisa => ({
  id,
  proyecto_ruta: "C:/demo",
  huella: `huella${id}`,
  cambios: [{ clave: "variables.limite_inline_max", antes: 8, despues: 40 }],
  perfil: {},
});

describe("textoDecisiones", () => {
  it("incluye id, huella y decision de las propuestas decididas", () => {
    const texto = textoDecisiones([propuesta(1), propuesta(2)], { 1: "aprobada", 2: "rechazada" });
    expect(texto).toContain("id: 1 | huella: huella1 | decision: aprobada");
    expect(texto).toContain("id: 2 | huella: huella2 | decision: rechazada");
    expect(texto).toContain("variables.limite_inline_max: 8 -> 40");
    expect(texto).not.toContain("Sin decidir");
  });

  it("lista aparte las propuestas sin decidir para no tocarlas", () => {
    const texto = textoDecisiones([propuesta(1), propuesta(2)], { 1: "aprobada" });
    expect(texto).toContain("Sin decidir (no tocar): 2");
    expect(texto).not.toContain("id: 2 |");
  });
});
