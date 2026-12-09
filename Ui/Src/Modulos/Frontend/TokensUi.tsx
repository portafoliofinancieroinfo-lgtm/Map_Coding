import { useEffect, useState, type FormEvent } from "react";
import { Check, Copy, FolderOutput, Loader2, Palette, Save, ShieldCheck } from "lucide-react";
import {
  calcularContrasteWcag,
  exportarKitWeb,
  exportarTokensFrontend,
  guardarTokensFrontend,
  obtenerTokensFrontend,
} from "../../Base/api";
import { Aviso, Ayuda, Paso } from "../../Base/componentes";
import type {
  RespuestaExportarKitWeb,
  ResultadoContrasteWcag,
  TokensFrontend,
} from "../../Base/tipos";

export function TokensUi() {
  const [tokens, setTokens] = useState<TokensFrontend | null>(null);
  const [cargando, setCargando] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mensajeOk, setMensajeOk] = useState<string | null>(null);

  const [colorTexto, setColorTexto] = useState("#FFFFFF");
  const [colorFondo, setColorFondo] = useState("#0D043A");
  const [contraste, setContraste] = useState<ResultadoContrasteWcag | null>(null);

  const [formatoCodigo, setFormatoCodigo] = useState<"css" | "tailwind">("css");
  const [codigoExportado, setCodigoExportado] = useState("");
  const [copiado, setCopiado] = useState(false);

  const [rutaDestino, setRutaDestino] = useState("C:\\Proyectos\\MiWeb");
  const [exportandoWeb, setExportandoWeb] = useState(false);
  const [errorExportarWeb, setErrorExportarWeb] = useState<string | null>(null);
  const [resultadoWeb, setResultadoWeb] = useState<RespuestaExportarKitWeb | null>(null);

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
      const resWcag = await calcularContrasteWcag("#FFFFFF", "#0D043A");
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
                value={/^#[0-9a-fA-F]{6}$/.test(valor) ? valor : "#206FE3"}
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
            border: "1px solid rgba(184,195,232,0.3)",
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
    </div>
  );
}
