import { useState, type CSSProperties } from "react";
import {
  AlertCircle,
  Check,
  CheckCircle2,
  Copy,
  Info,
  Layers,
  Moon,
  Palette,
  RotateCcw,
  Send,
  Sliders,
  Sparkles,
  Sun,
  Trash2,
} from "lucide-react";
import { Aviso, Ayuda, Paso } from "../../Base/componentes";
import { PALETA_PLAYGROUND_CLARA, PALETA_PLAYGROUND_OSCURA } from "../../Base/paletas";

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

export function PlaygroundUiPanel() {
  const [modo, setModo] = useState<ModoTema>("oscuro");
  const [vars, setVars] = useState<VariablesTema>(TEMA_OSCURO);
  const [copiado, setCopiado] = useState<BloqueId | null>(null);
  const [errorCopia, setErrorCopia] = useState<string | null>(null);
  const [nombreDemo, setNombreDemo] = useState("TarjetaProducto");
  const [varianteDemo, setVarianteDemo] = useState("elevada");
  const [clicsDemo, setClicsDemo] = useState(0);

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
  );
}
