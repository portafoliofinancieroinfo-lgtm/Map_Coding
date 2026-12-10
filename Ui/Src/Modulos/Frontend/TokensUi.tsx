import { useEffect, useState, type FormEvent } from "react";
import { Check, Copy, FolderOutput, Loader2, Palette, Save, ShieldCheck, Sparkles } from "lucide-react";
import {
  calcularContrasteWcag,
  exportarKitWeb,
  exportarTokensFrontend,
  guardarTokensFrontend,
  obtenerDisenoOptimo,
  obtenerTokensFrontend,
} from "../../Base/api";
import { Aviso, Ayuda, Paso } from "../../Base/componentes";
import { MUESTRA_WCAG } from "../../Base/paletas";
import type {
  ContextoAppDiseno,
  RespuestaDisenoOptimo,
  RespuestaExportarKitWeb,
  ResultadoContrasteWcag,
  TokensFrontend,
} from "../../Base/tipos";

const CONTEXTOS_DISENO: Array<{ id: ContextoAppDiseno; etiqueta: string }> = [
  { id: "general", etiqueta: "General" },
  { id: "saas_dashboard", etiqueta: "SaaS / Dashboard" },
  { id: "herramienta_dev", etiqueta: "Herramienta Dev" },
  { id: "landing_editorial", etiqueta: "Landing Editorial" },
  { id: "ecommerce", etiqueta: "E-commerce" },
  { id: "fintech", etiqueta: "Fintech" },
];

export function TokensUi() {
  const [tokens, setTokens] = useState<TokensFrontend | null>(null);
  const [cargando, setCargando] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mensajeOk, setMensajeOk] = useState<string | null>(null);

  const [colorTexto, setColorTexto] = useState<string>(MUESTRA_WCAG.texto);
  const [colorFondo, setColorFondo] = useState<string>(MUESTRA_WCAG.fondo);
  const [contraste, setContraste] = useState<ResultadoContrasteWcag | null>(null);

  const [formatoCodigo, setFormatoCodigo] = useState<"css" | "tailwind">("css");
  const [codigoExportado, setCodigoExportado] = useState("");
  const [copiado, setCopiado] = useState(false);

  const [rutaDestino, setRutaDestino] = useState("C:\\Proyectos\\MiWeb");
  const [exportandoWeb, setExportandoWeb] = useState(false);
  const [errorExportarWeb, setErrorExportarWeb] = useState<string | null>(null);
  const [resultadoWeb, setResultadoWeb] = useState<RespuestaExportarKitWeb | null>(null);

  const [contextoDiseno, setContextoDiseno] = useState<ContextoAppDiseno>("general");
  const [calculandoDiseno, setCalculandoDiseno] = useState(false);
  const [errorDiseno, setErrorDiseno] = useState<string | null>(null);
  const [disenoOptimo, setDisenoOptimo] = useState<RespuestaDisenoOptimo | null>(null);

  useEffect(() => {
    void (async () => {
      setCargando(true);
      const res = await obtenerTokensFrontend();
      if (res.ok) {
        setTokens(res.datos);
        const exp = await exportarTokensFrontend("css", res.datos);
        if (exp.ok) setCodigoExportado(exp.datos.codigo);
      } else {
        setError(res.error);
      }
      const resWcag = await calcularContrasteWcag(MUESTRA_WCAG.texto, MUESTRA_WCAG.fondo);
      if (resWcag.ok) setContraste(resWcag.datos);
      setCargando(false);
    })();
  }, []);

  async function manejarGuardar() {
    if (!tokens) return;
    setGuardando(true);
    setError(null);
    setMensajeOk(null);
    const res = await guardarTokensFrontend(tokens);
    setGuardando(false);
    if (!res.ok) {
      setError(res.error);
      return;
    }
    setTokens(res.datos);
    setMensajeOk("Tokens guardados correctamente.");
    const exp = await exportarTokensFrontend(formatoCodigo, res.datos);
    if (exp.ok) setCodigoExportado(exp.datos.codigo);
  }

  async function manejarEvaluarContraste(a: string, b: string) {
    setColorTexto(a);
    setColorFondo(b);
    const res = await calcularContrasteWcag(a, b);
    if (res.ok) setContraste(res.datos);
  }

  async function manejarCambiarFormato(fmt: "css" | "tailwind") {
    setFormatoCodigo(fmt);
    if (!tokens) return;
    const exp = await exportarTokensFrontend(fmt, tokens);
    if (exp.ok) setCodigoExportado(exp.datos.codigo);
  }

  async function copiarCodigo() {
    if (!codigoExportado) return;
    try {
      await navigator.clipboard.writeText(codigoExportado);
      setCopiado(true);
      window.setTimeout(() => setCopiado(false), 1800);
    } catch {
      // Sin portapapeles
    }
  }

  async function manejarExportarWeb(evento: FormEvent) {
    evento.preventDefault();
    if (!rutaDestino.trim()) {
      setErrorExportarWeb("Indica la carpeta de destino.");
      return;
    }
    setExportandoWeb(true);
    setErrorExportarWeb(null);
    setResultadoWeb(null);
    const res = await exportarKitWeb(rutaDestino);
    setExportandoWeb(false);
    if (!res.ok) {
      setErrorExportarWeb(res.error);
      return;
    }
    setResultadoWeb(res.datos);
  }

  async function manejarCalcularDisenoOptimo() {
    setCalculandoDiseno(true);
    setErrorDiseno(null);
    const res = await obtenerDisenoOptimo(contextoDiseno);
    setCalculandoDiseno(false);
    if (!res.ok) {
      setErrorDiseno(res.error);
      return;
    }
    setDisenoOptimo(res.datos);
  }

  async function manejarAplicarDisenoOptimo() {
    if (!tokens || !disenoOptimo) return;
    const { paleta_optima, tipografia_dominante } = disenoOptimo;
    const nuevosTokens: TokensFrontend = {
      ...tokens,
      paleta_m13: {
        ...tokens.paleta_m13,
        fondo_oscuro: paleta_optima.fondo_oscuro,
        fondo_claro: paleta_optima.fondo_claro,
        superficie: paleta_optima.superficie,
        texto_sobre_oscuro: paleta_optima.texto_sobre_oscuro,
        texto_sobre_claro: paleta_optima.texto_sobre_claro,
        primario: paleta_optima.primario,
        acento: paleta_optima.acento,
      },
      tipografia_zero: {
        ...tokens.tipografia_zero,
        display: tipografia_dominante.display,
        cuerpo: tipografia_dominante.cuerpo,
        mono: tipografia_dominante.mono,
      },
    };
    setTokens(nuevosTokens);
    setMensajeOk("Tokens interpolados aplicados al editor. Pulsa «Guardar tokens» para persistirlos.");
    const exp = await exportarTokensFrontend(formatoCodigo, nuevosTokens);
    if (exp.ok) setCodigoExportado(exp.datos.codigo);
  }

  if (cargando) {
    return <Aviso tipo="info">Cargando design tokens del estudio…</Aviso>;
  }

  if (!tokens) {
    return <Aviso tipo="alerta">{error ?? "No se pudieron cargar los tokens."}</Aviso>;
  }

  return (
    <div className="modulo-columna">
      <Paso
        numero={1}
        titulo="Editor de Design Tokens"
        ayuda="Personaliza la paleta de colores, tipografías y radios base del estudio."
      >
        <div className="selector-colores" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(190px, 1fr))", gap: 10 }}>
          {Object.entries(tokens.paleta_m13).map(([clave, valor]) => (
            <label key={clave} style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13 }}>
              <input
                type="color"
                value={/^#[0-9a-fA-F]{6}$/.test(valor) ? valor : MUESTRA_WCAG.acento}
                onChange={(e) =>
                  setTokens({
                    ...tokens,
                    paleta_m13: { ...tokens.paleta_m13, [clave]: e.target.value.toUpperCase() },
                  })
                }
              />
              <span>
                <strong>{clave}</strong>
                <br />
                <code className="celda-mono">{valor}</code>
              </span>
            </label>
          ))}
        </div>

        <div className="formulario-grid">
          {Object.entries(tokens.tipografia_zero).map(([clave, valor]) => (
            <div key={clave} className="campo-grupo">
              <label className="campo-etiqueta" htmlFor={`font-${clave}`}>
                Fuente {clave}
              </label>
              <input
                id={`font-${clave}`}
                className="campo-entrada"
                value={valor}
                onChange={(e) =>
                  setTokens({
                    ...tokens,
                    tipografia_zero: { ...tokens.tipografia_zero, [clave]: e.target.value },
                  })
                }
              />
            </div>
          ))}
        </div>

        <div className="barra-acciones-linea">
          <button type="button" className="boton-primario" disabled={guardando} onClick={() => void manejarGuardar()}>
            {guardando ? <Loader2 size={14} /> : <Save size={14} />}
            <span>{guardando ? "Guardando..." : "Guardar tokens"}</span>
          </button>
          {mensajeOk && <Aviso tipo="exito">{mensajeOk}</Aviso>}
          {error && <Aviso tipo="alerta">{error}</Aviso>}
        </div>
      </Paso>

      <Paso
        numero={2}
        titulo="Verificador de Contraste WCAG"
        ayuda="Comprueba en vivo si un par de texto y fondo cumple accesibilidad AA (4.5:1) y AAA (7.0:1)."
      >
        <div className="barra-acciones-linea" style={{ flexWrap: "wrap" }}>
          <label style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <Palette size={14} />
            <span>Texto:</span>
            <input type="color" value={colorTexto} onChange={(e) => void manejarEvaluarContraste(e.target.value.toUpperCase(), colorFondo)} />
            <code className="celda-mono">{colorTexto}</code>
          </label>
          <label style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span>Fondo:</span>
            <input type="color" value={colorFondo} onChange={(e) => void manejarEvaluarContraste(colorTexto, e.target.value.toUpperCase())} />
            <code className="celda-mono">{colorFondo}</code>
          </label>
        </div>

        <div
          style={{
            padding: 16,
            borderRadius: 10,
            backgroundColor: colorFondo,
            color: colorTexto,
            border: "1px solid color-mix(in srgb, var(--color-lavanda-fria) 30%, transparent)",
          }}
        >
          <strong>Vista previa de legibilidad</strong>
          <p style={{ margin: "4px 0 0" }}>
            Texto de ejemplo sobre el fondo seleccionado para validar contraste real.
          </p>
        </div>

        {contraste && (
          <div className="etiqueta-lista">
            <span className="etiqueta-item">
              <ShieldCheck size={12} style={{ verticalAlign: "middle", marginRight: 4 }} />
              Ratio: <strong>{contraste.ratio}:1</strong>
            </span>
            <span className={`pildora-estado ${contraste.aa_normal ? "disponible" : "offline"}`}>
              AA Normal {contraste.aa_normal ? "Pasa" : "Falla"}
            </span>
            <span className={`pildora-estado ${contraste.aa_grande ? "disponible" : "offline"}`}>
              AA Grande {contraste.aa_grande ? "Pasa" : "Falla"}
            </span>
            <span className={`pildora-estado ${contraste.aaa_normal ? "disponible" : "offline"}`}>
              AAA Normal {contraste.aaa_normal ? "Pasa" : "Falla"}
            </span>
          </div>
        )}
      </Paso>

      <Paso
        numero={3}
        titulo="Exportar Tokens a Código y Kit Web"
        ayuda="Copia variables CSS o Tailwind, o exporta los archivos de tokens a la carpeta de tu proyecto web."
      >
        <div className="barra-acciones-linea">
          <div className="grupo-chips">
            <button
              type="button"
              className={`chip-formato ${formatoCodigo === "css" ? "activo" : ""}`}
              onClick={() => void manejarCambiarFormato("css")}
            >
              CSS Variables
            </button>
            <button
              type="button"
              className={`chip-formato ${formatoCodigo === "tailwind" ? "activo" : ""}`}
              onClick={() => void manejarCambiarFormato("tailwind")}
            >
              Tailwind Config
            </button>
          </div>
          <button type="button" className="boton-secundario" onClick={() => void copiarCodigo()}>
            {copiado ? <Check size={14} /> : <Copy size={14} />}
            <span>{copiado ? "Copiado" : "Copiar código"}</span>
          </button>
        </div>

        <pre className="bloque-codigo">
          <code>{codigoExportado}</code>
        </pre>

        <form onSubmit={(e) => void manejarExportarWeb(e)} style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <strong style={{ fontSize: 13 }}>Exportar kit para proyecto web en disco</strong>
          <Ayuda>Copia tokens_m13.css y tokens_estudio.json a la carpeta destino.</Ayuda>
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="tokens-ruta-web">Carpeta de destino</label>
            <input
              id="tokens-ruta-web"
              className="campo-entrada"
              value={rutaDestino}
              onChange={(e) => setRutaDestino(e.target.value)}
            />
          </div>
          <div>
            <button type="submit" className="boton-primario" disabled={exportandoWeb}>
              {exportandoWeb ? <Loader2 size={14} /> : <FolderOutput size={14} />}
              <span>{exportandoWeb ? "Exportando…" : "Exportar kit para web"}</span>
            </button>
          </div>
          {errorExportarWeb && <Aviso tipo="alerta">{errorExportarWeb}</Aviso>}
          {resultadoWeb && (
            <Aviso tipo="exito">
              Exportado en {resultadoWeb.carpeta_salida} ({resultadoWeb.archivos.join(", ")}).
            </Aviso>
          )}
        </form>
      </Paso>

      <Paso
        numero={4}
        titulo="Diseño óptimo interpolado por contexto"
        ayuda="Calcula paleta, tipografía y layout dominante a partir de los referentes del contexto elegido y detecta brechas frente a tus tokens actuales."
      >
        <div className="barra-acciones-linea" style={{ flexWrap: "wrap", alignItems: "flex-end" }}>
          <div className="campo-grupo" style={{ minWidth: 220 }}>
            <label className="campo-etiqueta" htmlFor="tokens-contexto-diseno">
              Contexto de la aplicación
            </label>
            <select
              id="tokens-contexto-diseno"
              className="campo-select"
              value={contextoDiseno}
              onChange={(e) => setContextoDiseno(e.target.value as ContextoAppDiseno)}
            >
              {CONTEXTOS_DISENO.map((ctx) => (
                <option key={ctx.id} value={ctx.id}>
                  {ctx.etiqueta}
                </option>
              ))}
            </select>
          </div>
          <button
            type="button"
            className="boton-primario"
            disabled={calculandoDiseno}
            onClick={() => void manejarCalcularDisenoOptimo()}
          >
            {calculandoDiseno ? <Loader2 size={14} className="icono-girando" /> : <Sparkles size={14} />}
            <span>{calculandoDiseno ? "Calculando…" : "Calcular diseño óptimo"}</span>
          </button>
          {disenoOptimo && (
            <button
              type="button"
              className="boton-secundario"
              onClick={() => void manejarAplicarDisenoOptimo()}
            >
              <Check size={14} />
              <span>Aplicar tokens interpolados</span>
            </button>
          )}
        </div>

        {errorDiseno && <Aviso tipo="alerta">{errorDiseno}</Aviso>}

        {disenoOptimo && (
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="etiqueta-lista">
              <span className="etiqueta-item">Contexto: {disenoOptimo.contexto_app}</span>
              <span className="etiqueta-item">Referentes usados: {disenoOptimo.referentes_usados}</span>
              {disenoOptimo.fallback_general && (
                <span className="etiqueta-item">Fallback general activo</span>
              )}
              <span className="etiqueta-item">
                WCAG Oscuro: {disenoOptimo.paleta_optima.contraste_oscuro_wcag}:1
              </span>
              <span className="etiqueta-item">
                WCAG Claro: {disenoOptimo.paleta_optima.contraste_claro_wcag}:1
              </span>
            </div>

            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fill, minmax(170px, 1fr))",
                gap: 8,
              }}
            >
              {(
                [
                  ["fondo_oscuro", disenoOptimo.paleta_optima.fondo_oscuro],
                  ["fondo_claro", disenoOptimo.paleta_optima.fondo_claro],
                  ["superficie", disenoOptimo.paleta_optima.superficie],
                  ["texto_sobre_oscuro", disenoOptimo.paleta_optima.texto_sobre_oscuro],
                  ["texto_sobre_claro", disenoOptimo.paleta_optima.texto_sobre_claro],
                  ["primario", disenoOptimo.paleta_optima.primario],
                  ["acento", disenoOptimo.paleta_optima.acento],
                ] as const
              ).map(([clave, hex]) => (
                <div
                  key={clave}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                    padding: 8,
                    borderRadius: 8,
                    border: "1px solid color-mix(in srgb, var(--color-lavanda-fria) 20%, transparent)",
                  }}
                >
                  <span
                    className="muestra-color"
                    style={{ backgroundColor: hex, width: 20, height: 20, borderRadius: 4, flexShrink: 0 }}
                    title={hex}
                  />
                  <span style={{ fontSize: 12 }}>
                    <strong>{clave}</strong>
                    <br />
                    <code className="celda-mono">{hex}</code>
                  </span>
                </div>
              ))}
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 10 }}>
              <div className="panel-oscuro" style={{ padding: 12 }}>
                <strong style={{ fontSize: 13 }}>Tipografía dominante</strong>
                <ul style={{ margin: "6px 0 0 16px", padding: 0, fontSize: 13 }}>
                  <li>Display: <code className="celda-mono">{disenoOptimo.tipografia_dominante.display}</code></li>
                  <li>Cuerpo: <code className="celda-mono">{disenoOptimo.tipografia_dominante.cuerpo}</code></li>
                  <li>Mono: <code className="celda-mono">{disenoOptimo.tipografia_dominante.mono}</code></li>
                </ul>
              </div>
              <div className="panel-oscuro" style={{ padding: 12 }}>
                <strong style={{ fontSize: 13 }}>Layout dominante</strong>
                <ul style={{ margin: "6px 0 0 16px", padding: 0, fontSize: 13 }}>
                  <li>Tipo: <strong>{disenoOptimo.layout_dominante.tipo}</strong></li>
                  <li>Densidad: <strong>{disenoOptimo.layout_dominante.densidad}</strong></li>
                </ul>
                {disenoOptimo.layout_dominante.patrones_frecuentes.length > 0 && (
                  <div className="etiqueta-lista" style={{ marginTop: 8 }}>
                    {disenoOptimo.layout_dominante.patrones_frecuentes.map((p) => (
                      <span key={p} className="etiqueta-item">{p}</span>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div>
              <strong style={{ fontSize: 13 }}>
                Brechas respecto a los tokens actuales ({disenoOptimo.brechas.length})
              </strong>
              {disenoOptimo.brechas.length === 0 ? (
                <Aviso tipo="exito">No hay brechas detectadas frente a los tokens actuales.</Aviso>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 6 }}>
                  {disenoOptimo.brechas.map((b, idx) => (
                    <div key={`${b.campo}-${idx}`} className="aviso aviso-info" style={{ flexDirection: "column", alignItems: "flex-start", gap: 2 }}>
                      <div>
                        <strong>{b.campo}</strong>: <code className="celda-mono">{b.actual}</code> →{" "}
                        <code className="celda-mono">{b.recomendado}</code>
                      </div>
                      <span className="ayuda-campo" style={{ margin: 0 }}>{b.motivo}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </Paso>
    </div>
  );
}
