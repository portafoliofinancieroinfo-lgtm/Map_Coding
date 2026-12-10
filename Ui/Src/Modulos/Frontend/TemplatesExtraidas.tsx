import { useEffect, useState, type FormEvent } from "react";
import { Check, Code2, Copy, Download, ExternalLink, FolderTree, Layers, Loader2, Plus, Trash2 } from "lucide-react";
import {
  eliminarTemplateExtraido,
  exportarTemplateFramework,
  extraerTemplate,
  listarTemplatesExtraidos,
} from "../../Base/api";
import { Aviso, Paso } from "../../Base/componentes";
import type {
  FrameworkExportacion,
  ResultadoExportarFramework,
  TemplateExtraido,
} from "../../Base/tipos";

type PestanaDetalle = "html" | "css" | "js" | "assets" | "tokens" | "componentes" | "licencia";

const FRAMEWORKS: Array<{ id: FrameworkExportacion; etiqueta: string }> = [
  { id: "html", etiqueta: "HTML / CSS plano" },
  { id: "react", etiqueta: "React (Vite + TS)" },
  { id: "vue", etiqueta: "Vue 3 (Vite)" },
  { id: "svelte", etiqueta: "Svelte (Vite)" },
];

export function TemplatesExtraidas() {
  const [templates, setTemplates] = useState<TemplateExtraido[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [origen, setOrigen] = useState("");
  const [nombre, setNombre] = useState("");
  const [licencia, setLicencia] = useState("MIT / Verificar fuente");
  const [etiquetasTexto, setEtiquetasTexto] = useState("");
  const [extrayendo, setExtrayendo] = useState(false);

  const [seleccionadoId, setSeleccionadoId] = useState<number | null>(null);
  const [pestanaDetalle, setPestanaDetalle] = useState<PestanaDetalle>("html");

  const [framework, setFramework] = useState<FrameworkExportacion>("react");
  const [exportando, setExportando] = useState(false);
  const [exportacion, setExportacion] = useState<ResultadoExportarFramework | null>(null);
  const [archivoActivo, setArchivoActivo] = useState<string>("");
  const [copiado, setCopiado] = useState(false);

  async function cargarTemplates() {
    setCargando(true);
    setError(null);
    try {
      const res = await listarTemplatesExtraidos();
      if (!res.ok) {
        setError(res.error);
        return;
      }
      setTemplates(res.datos);
      if (res.datos.length > 0 && seleccionadoId === null) {
        setSeleccionadoId(res.datos[0].id);
      }
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    void cargarTemplates();
  }, []);

  const seleccionado = templates.find((t) => t.id === seleccionadoId) ?? templates[0] ?? null;

  async function manejarExtraer(e: FormEvent) {
    e.preventDefault();
    if (!origen.trim() || extrayendo) return;
    setExtrayendo(true);
    setError(null);
    try {
      const etiquetas = etiquetasTexto
        .split(",")
        .map((x) => x.trim())
        .filter(Boolean);
      const res = await extraerTemplate({
        origen: origen.trim(),
        nombre: nombre.trim() || undefined,
        licencia: licencia.trim() || "Por verificar",
        ...(etiquetas.length > 0 ? { etiquetas } : {}),
      });
      if (!res.ok) {
        setError(res.error);
        return;
      }
      setTemplates((prev) => [res.datos, ...prev]);
      setSeleccionadoId(res.datos.id);
      setExportacion(null);
      setOrigen("");
      setNombre("");
      setEtiquetasTexto("");
    } finally {
      setExtrayendo(false);
    }
  }

  async function manejarEliminar(id: number) {
    const res = await eliminarTemplateExtraido(id);
    if (!res.ok) {
      setError(res.error);
      return;
    }
    setTemplates((prev) => prev.filter((t) => t.id !== id));
    if (seleccionadoId === id) {
      setSeleccionadoId(null);
      setExportacion(null);
    }
  }

  async function manejarExportar(fw: FrameworkExportacion) {
    if (!seleccionado) return;
    setFramework(fw);
    setExportando(true);
    setError(null);
    try {
      const res = await exportarTemplateFramework(seleccionado.id, fw);
      if (!res.ok) {
        setError(res.error);
        return;
      }
      setExportacion(res.datos);
      setArchivoActivo(res.datos.estructura_carpetas[0] ?? "");
    } finally {
      setExportando(false);
    }
  }

  async function copiarCodigoArchivo() {
    if (!exportacion || !archivoActivo) return;
    try {
      await navigator.clipboard.writeText(exportacion.archivos[archivoActivo] ?? "");
      setCopiado(true);
      window.setTimeout(() => setCopiado(false), 1600);
    } catch {
      // Sin acceso al portapapeles
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <Paso
        numero={1}
        titulo="Extraer template completo"
        ayuda="Captura HTML, CSS, JS, assets, tokens de diseño, componentes y licencia desde sitios de templates o carpetas locales."
      >
        <form onSubmit={(e) => void manejarExtraer(e)} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="tpl-origen">
              URL del sitio o carpeta local
            </label>
            <input
              id="tpl-origen"
              className="campo-entrada"
              placeholder="https://html5up.net/uploads/demos/editorial/ o C:\Proyectos\MiTemplate"
              value={origen}
              onChange={(e) => setOrigen(e.target.value)}
            />
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 10 }}>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="tpl-nombre">
                Nombre (opcional)
              </label>
              <input
                id="tpl-nombre"
                className="campo-entrada"
                placeholder="Landing SaaS Editorial"
                value={nombre}
                onChange={(e) => setNombre(e.target.value)}
              />
            </div>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="tpl-licencia">
                Licencia o fuente
              </label>
              <input
                id="tpl-licencia"
                className="campo-entrada"
                value={licencia}
                onChange={(e) => setLicencia(e.target.value)}
              />
            </div>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="tpl-etiquetas">
                Etiquetas (separadas por coma)
              </label>
              <input
                id="tpl-etiquetas"
                className="campo-entrada"
                placeholder="landing, pricing, saas"
                value={etiquetasTexto}
                onChange={(e) => setEtiquetasTexto(e.target.value)}
              />
            </div>
          </div>
          <div>
            <button type="submit" className="boton-primario" disabled={extrayendo || !origen.trim()}>
              {extrayendo ? <Loader2 size={15} className="icono-girando" /> : <Plus size={15} />}
              <span>{extrayendo ? "Extrayendo template…" : "Extraer y guardar template"}</span>
            </button>
          </div>
        </form>
        {error && <Aviso tipo="alerta">{error}</Aviso>}
      </Paso>

      <Paso
        numero={2}
        titulo={`Templates extraídas (${templates.length})`}
        ayuda="Selecciona un template para inspeccionar su código, assets, tokens, componentes y licencia."
      >
        {cargando ? (
          <Aviso tipo="info">Cargando templates extraídas…</Aviso>
        ) : templates.length === 0 ? (
          <Aviso tipo="info">Todavía no has extraído ningún template.</Aviso>
        ) : (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))", gap: 12 }}>
            {templates.map((tpl) => {
              const activo = seleccionado?.id === tpl.id;
              return (
                <article
                  key={tpl.id}
                  className="ref-tarjeta"
                  style={{ borderColor: activo ? "var(--acento, var(--color-azul-vivo))" : undefined }}
                >
                  {tpl.captura_url && (
                    <div className="ref-captura" style={{ height: 120 }}>
                      <img src={tpl.captura_url} alt={`Captura de ${tpl.nombre}`} />
                    </div>
                  )}
                  <div>
                    <h3 style={{ margin: 0, fontSize: 15 }}>{tpl.nombre}</h3>
                    <p className="ayuda-campo" style={{ wordBreak: "break-all" }}>
                      {tpl.fuente_url || "Origen local"}
                    </p>
                  </div>
                  <div className="etiqueta-lista">
                    <span className="etiqueta-item">{tpl.licencia}</span>
                    <span className="etiqueta-item">{tpl.componentes.length} comp.</span>
                    <span className="etiqueta-item">{tpl.assets.length} assets</span>
                    {tpl.etiquetas.map((et) => (
                      <span key={et} className="etiqueta-item">
                        {et}
                      </span>
                    ))}
                  </div>
                  <div className="ref-acciones">
                    <button
                      type="button"
                      className={activo ? "boton-primario" : "boton-secundario"}
                      onClick={() => {
                        setSeleccionadoId(tpl.id);
                        setExportacion(null);
                      }}
                    >
                      <Layers size={14} />
                      <span>{activo ? "Seleccionado" : "Inspeccionar"}</span>
                    </button>
                    <button
                      type="button"
                      className="boton-secundario"
                      aria-label={`Eliminar ${tpl.nombre}`}
                      onClick={() => void manejarEliminar(tpl.id)}
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        )}

        {seleccionado && (
          <div className="ref-tarjeta" style={{ marginTop: 12 }}>
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
              <strong>Detalle completo: {seleccionado.nombre}</strong>
              <div className="grupo-chips">
                {(["html", "css", "js", "assets", "tokens", "componentes", "licencia"] as PestanaDetalle[]).map((tab) => (
                  <button
                    key={tab}
                    type="button"
                    className={`chip-formato ${pestanaDetalle === tab ? "activo" : ""}`}
                    onClick={() => setPestanaDetalle(tab)}
                  >
                    {tab.toUpperCase()}
                  </button>
                ))}
              </div>
            </div>

            {pestanaDetalle === "html" && (
              <pre className="bloque-codigo" style={{ maxHeight: 260, overflowY: "auto" }}>
                <code>{seleccionado.html || "Sin HTML extraído."}</code>
              </pre>
            )}
            {pestanaDetalle === "css" && (
              <pre className="bloque-codigo" style={{ maxHeight: 260, overflowY: "auto" }}>
                <code>{seleccionado.css || "Sin CSS inline/local."}</code>
              </pre>
            )}
            {pestanaDetalle === "js" && (
              <pre className="bloque-codigo" style={{ maxHeight: 260, overflowY: "auto" }}>
                <code>{seleccionado.js || "Sin JS extraído."}</code>
              </pre>
            )}
            {pestanaDetalle === "assets" && (
              <ul className="disenos-lista">
                {seleccionado.assets.length === 0 ? (
                  <li>Sin assets detectados.</li>
                ) : (
                  seleccionado.assets.map((a, i) => (
                    <li key={`${a.ruta}-${i}`}>
                      <code>{a.tipo}</code> — {a.ruta}
                    </li>
                  ))
                )}
              </ul>
            )}
            {pestanaDetalle === "tokens" && (
              <pre className="bloque-codigo" style={{ maxHeight: 260, overflowY: "auto" }}>
                <code>{JSON.stringify(seleccionado.tokens, null, 2)}</code>
              </pre>
            )}
            {pestanaDetalle === "componentes" && (
              <ul className="disenos-lista">
                {seleccionado.componentes.length === 0 ? (
                  <li>Sin componentes estructurales detectados.</li>
                ) : (
                  seleccionado.componentes.map((c, i) => (
                    <li key={`${c.etiqueta}-${i}`}>
                      <code>&lt;{c.etiqueta}&gt;</code>
                      {c.id ? ` #${c.id}` : ""}
                      {c.clases && c.clases.length > 0 ? ` .${c.clases.join(".")}` : ""}
                    </li>
                  ))
                )}
              </ul>
            )}
            {pestanaDetalle === "licencia" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <p style={{ margin: 0 }}>
                  <strong>Licencia:</strong> {seleccionado.licencia}
                </p>
                <p style={{ margin: 0, wordBreak: "break-all" }}>
                  <strong>Fuente:</strong>{" "}
                  {/^https?:\/\//i.test(seleccionado.fuente_url) ? (
                    <a href={seleccionado.fuente_url} target="_blank" rel="noreferrer">
                      {seleccionado.fuente_url} <ExternalLink size={12} />
                    </a>
                  ) : (
                    seleccionado.fuente_url || "No especificada"
                  )}
                </p>
              </div>
            )}
          </div>
        )}
      </Paso>

      <Paso
        numero={3}
        titulo="Exportar a varios frameworks"
        ayuda="Genera la misma pieza con estructura de carpetas e instrucciones para HTML/CSS plano, React, Vue o Svelte."
      >
        {!seleccionado ? (
          <Aviso tipo="info">Selecciona primero un template en el paso 2.</Aviso>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="grupo-chips">
              {FRAMEWORKS.map((fw) => (
                <button
                  key={fw.id}
                  type="button"
                  className={`chip-formato ${framework === fw.id && exportacion ? "activo" : ""}`}
                  disabled={exportando}
                  onClick={() => void manejarExportar(fw.id)}
                >
                  <Download size={13} />
                  <span>{fw.etiqueta}</span>
                </button>
              ))}
            </div>

            {exportando && <Aviso tipo="info">Generando variante para {framework}…</Aviso>}

            {exportacion && (
              <div className="ref-tarjeta">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                  <strong>
                    <Code2 size={14} /> Variante {exportacion.framework.toUpperCase()} — {exportacion.nombre_template}
                  </strong>
                  <span className="etiqueta-item">{exportacion.licencia}</span>
                </div>

                <div>
                  <span className="campo-etiqueta">
                    <FolderTree size={13} /> Estructura de carpetas
                  </span>
                  <div className="grupo-chips" style={{ marginTop: 6 }}>
                    {exportacion.estructura_carpetas.map((ruta) => (
                      <button
                        key={ruta}
                        type="button"
                        className={`chip-formato ${archivoActivo === ruta ? "activo" : ""}`}
                        onClick={() => setArchivoActivo(ruta)}
                      >
                        <code>{ruta}</code>
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <span className="campo-etiqueta">Cómo ejecutarla</span>
                  <ol style={{ margin: "6px 0 0 18px", padding: 0 }}>
                    {exportacion.instrucciones.map((inst, idx) => (
                      <li key={idx} style={{ marginBottom: 4 }}>
                        {inst}
                      </li>
                    ))}
                  </ol>
                </div>

                {archivoActivo && (
                  <div>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                      <code>{archivoActivo}</code>
                      <button type="button" className="boton-secundario" onClick={() => void copiarCodigoArchivo()}>
                        {copiado ? <Check size={14} /> : <Copy size={14} />}
                        <span>{copiado ? "Copiado" : "Copiar archivo"}</span>
                      </button>
                    </div>
                    <pre className="bloque-codigo" style={{ maxHeight: 280, overflowY: "auto" }}>
                      <code>{exportacion.archivos[archivoActivo] ?? ""}</code>
                    </pre>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </Paso>
    </div>
  );
}
