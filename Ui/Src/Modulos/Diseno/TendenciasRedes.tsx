import { useEffect, useState, type FormEvent } from "react";
import { ExternalLink, Globe, Loader2, Plus, Search, Trash2, TrendingUp } from "lucide-react";
import {
  buscarTendenciasDiseno,
  crearReferenciaRed,
  eliminarReferenciaRed,
  listarReferenciasRedes,
} from "../../Base/api";
import { Aviso, Paso } from "../../Base/componentes";
import type { ReferenciaRedSocial, RespuestaTendencias } from "../../Base/tipos";

type CategoriaTendencia = "todas" | "diseno" | "marketing";

export function TendenciasRedes() {
  // Tendencias
  const [consulta, setConsulta] = useState("");
  const [categoria, setCategoria] = useState<CategoriaTendencia>("todas");
  const [buscando, setBuscando] = useState(false);
  const [errorTendencias, setErrorTendencias] = useState<string | null>(null);
  const [tendencias, setTendencias] = useState<RespuestaTendencias | null>(null);

  // Referencias de redes sociales
  const [referencias, setReferencias] = useState<ReferenciaRedSocial[]>([]);
  const [cargandoRedes, setCargandoRedes] = useState(true);
  const [filtroPlataforma, setFiltroPlataforma] = useState("");
  const [urlRed, setUrlRed] = useState("");
  const [nombreRed, setNombreRed] = useState("");
  const [etiquetasRed, setEtiquetasRed] = useState("");
  const [notasRed, setNotasRed] = useState("");
  const [guardandoRed, setGuardandoRed] = useState(false);
  const [errorRedes, setErrorRedes] = useState<string | null>(null);

  async function cargarReferenciasRedes(plataforma?: string) {
    setCargandoRedes(true);
    try {
      const res = await listarReferenciasRedes(plataforma || undefined);
      if (res.ok) {
        setReferencias(res.datos);
      } else {
        setErrorRedes(res.error);
      }
    } finally {
      setCargandoRedes(false);
    }
  }

  useEffect(() => {
    void cargarReferenciasRedes();
  }, []);

  async function manejarBuscarTendencias(e: FormEvent) {
    e.preventDefault();
    if (buscando) return;
    setBuscando(true);
    setErrorTendencias(null);
    try {
      const res = await buscarTendenciasDiseno(consulta, categoria, 15);
      if (!res.ok) {
        setErrorTendencias(res.error);
        return;
      }
      setTendencias(res.datos);
    } finally {
      setBuscando(false);
    }
  }

  async function manejarAgregarRed(e: FormEvent) {
    e.preventDefault();
    if (!urlRed.trim() || guardandoRed) return;
    setGuardandoRed(true);
    setErrorRedes(null);
    try {
      const etiquetas = etiquetasRed
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean);
      const res = await crearReferenciaRed({
        url: urlRed.trim(),
        nombre: nombreRed.trim() || undefined,
        ...(etiquetas.length > 0 ? { etiquetas } : {}),
        notas: notasRed.trim() || undefined,
      });
      if (!res.ok) {
        setErrorRedes(res.error);
        return;
      }
      setReferencias((prev) => [res.datos, ...prev]);
      setUrlRed("");
      setNombreRed("");
      setEtiquetasRed("");
      setNotasRed("");
    } finally {
      setGuardandoRed(false);
    }
  }

  async function manejarEliminarRed(id: number) {
    const res = await eliminarReferenciaRed(id);
    if (!res.ok) {
      setErrorRedes(res.error);
      return;
    }
    setReferencias((prev) => prev.filter((r) => r.id !== id));
  }

  const plataformasPresentes = Array.from(new Set(referencias.map((r) => r.plataforma)));
  const referenciasVisibles = filtroPlataforma
    ? referencias.filter((r) => r.plataforma === filtroPlataforma)
    : referencias;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <Paso
        numero={1}
        titulo="Tendencias de diseño y marketing"
        ayuda="Busca artículos y novedades reales en fuentes especializadas con su fuente y fecha."
      >
        <form onSubmit={(e) => void manejarBuscarTendencias(e)} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <input
              className="campo-entrada"
              style={{ flex: 1, minWidth: 220 }}
              placeholder="Ej. bento, typography, reels, seo, dark mode..."
              value={consulta}
              onChange={(e) => setConsulta(e.target.value)}
            />
            <button type="submit" className="boton-primario" disabled={buscando}>
              {buscando ? <Loader2 size={15} className="icono-girando" /> : <Search size={15} />}
              <span>{buscando ? "Buscando…" : "Buscar tendencias"}</span>
            </button>
          </div>

          <div className="grupo-chips">
            {(
              [
                { id: "todas", etiqueta: "Todas" },
                { id: "diseno", etiqueta: "Diseño" },
                { id: "marketing", etiqueta: "Marketing" },
              ] as Array<{ id: CategoriaTendencia; etiqueta: string }>
            ).map((cat) => (
              <button
                key={cat.id}
                type="button"
                className={`chip-formato ${categoria === cat.id ? "activo" : ""}`}
                onClick={() => setCategoria(cat.id)}
              >
                <TrendingUp size={13} />
                <span>{cat.etiqueta}</span>
              </button>
            ))}
          </div>
        </form>

        {errorTendencias && <Aviso tipo="alerta">{errorTendencias}</Aviso>}

        {tendencias && (
          <div style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 8 }}>
            {tendencias.errores_fuentes.length > 0 && (
              <Aviso tipo="alerta">
                Algunas fuentes no respondieron: {tendencias.errores_fuentes.join(" | ")}
              </Aviso>
            )}
            {tendencias.resultados.length === 0 ? (
              <Aviso tipo="info">No se encontraron tendencias para esa búsqueda.</Aviso>
            ) : (
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: 12 }}>
                {tendencias.resultados.map((item, idx) => (
                  <article key={`${item.url}-${idx}`} className="ref-tarjeta">
                    <div style={{ display: "flex", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
                      <span className="etiqueta-item">{item.fuente}</span>
                      <span className="celda-mono" style={{ fontSize: 12 }}>
                        {item.fecha || "Sin fecha"}
                      </span>
                    </div>
                    <h3 style={{ margin: 0, fontSize: 15 }}>{item.titulo}</h3>
                    {item.resumen && <p className="ayuda-campo">{item.resumen}</p>}
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "auto" }}>
                      <span className="etiqueta-item">{item.categoria}</span>
                      <a
                        href={item.url}
                        target="_blank"
                        rel="noreferrer"
                        className="boton-secundario"
                        style={{ textDecoration: "none" }}
                      >
                        <span>Leer fuente</span>
                        <ExternalLink size={13} />
                      </a>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </div>
        )}
      </Paso>

      <Paso
        numero={2}
        titulo="Referencias de redes sociales"
        ayuda="Guarda canales, perfiles o páginas de redes por URL para inspirar futuras campañas."
      >
        <form onSubmit={(e) => void manejarAgregarRed(e)} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="red-url">
              URL del canal o página
            </label>
            <input
              id="red-url"
              className="campo-entrada"
              placeholder="https://www.instagram.com/marca_referente/ o https://www.youtube.com/@canal"
              value={urlRed}
              onChange={(e) => setUrlRed(e.target.value)}
            />
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 10 }}>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="red-nombre">
                Nombre (opcional)
              </label>
              <input
                id="red-nombre"
                className="campo-entrada"
                placeholder="Se deduce de la URL si se deja vacío"
                value={nombreRed}
                onChange={(e) => setNombreRed(e.target.value)}
              />
            </div>
            <div className="campo-grupo">
              <label className="campo-etiqueta" htmlFor="red-etiquetas">
                Etiquetas (separadas por coma)
              </label>
              <input
                id="red-etiquetas"
                className="campo-entrada"
                placeholder="reels, carrusel, b2b"
                value={etiquetasRed}
                onChange={(e) => setEtiquetasRed(e.target.value)}
              />
            </div>
          </div>
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="red-notas">
              Notas (opcional)
            </label>
            <input
              id="red-notas"
              className="campo-entrada"
              placeholder="Qué te gusta de este canal (ritmo, tipografía, ganchos...)"
              value={notasRed}
              onChange={(e) => setNotasRed(e.target.value)}
            />
          </div>
          <div>
            <button type="submit" className="boton-primario" disabled={guardandoRed || !urlRed.trim()}>
              <Plus size={15} />
              <span>{guardandoRed ? "Guardando…" : "Guardar referencia social"}</span>
            </button>
          </div>
        </form>

        {errorRedes && <Aviso tipo="alerta">{errorRedes}</Aviso>}

        {plataformasPresentes.length > 0 && (
          <div className="grupo-chips" style={{ marginTop: 8 }}>
            <button
              type="button"
              className={`chip-formato ${filtroPlataforma === "" ? "activo" : ""}`}
              onClick={() => setFiltroPlataforma("")}
            >
              Todas ({referencias.length})
            </button>
            {plataformasPresentes.map((plat) => (
              <button
                key={plat}
                type="button"
                className={`chip-formato ${filtroPlataforma === plat ? "activo" : ""}`}
                onClick={() => setFiltroPlataforma(plat)}
              >
                {plat}
              </button>
            ))}
          </div>
        )}

        {cargandoRedes ? (
          <Aviso tipo="info">Cargando referencias sociales…</Aviso>
        ) : referenciasVisibles.length === 0 ? (
          <Aviso tipo="info">Todavía no hay canales o páginas guardadas.</Aviso>
        ) : (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: 12, marginTop: 8 }}>
            {referenciasVisibles.map((ref) => (
              <article key={ref.id} className="ref-tarjeta">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                  <span className="etiqueta-item">
                    <Globe size={12} /> {ref.plataforma}
                  </span>
                  <button
                    type="button"
                    className="boton-secundario"
                    style={{ padding: "4px 8px" }}
                    aria-label={`Eliminar ${ref.nombre}`}
                    onClick={() => void manejarEliminarRed(ref.id)}
                  >
                    <Trash2 size={13} />
                  </button>
                </div>
                <h3 style={{ margin: 0, fontSize: 15 }}>{ref.nombre}</h3>
                <a
                  href={ref.url}
                  target="_blank"
                  rel="noreferrer"
                  className="ayuda-campo"
                  style={{ display: "inline-flex", alignItems: "center", gap: 4, wordBreak: "break-all" }}
                >
                  <span>{ref.url}</span>
                  <ExternalLink size={12} />
                </a>
                {ref.notas && <p className="ayuda-campo">{ref.notas}</p>}
                {ref.etiquetas.length > 0 && (
                  <div className="etiqueta-lista">
                    {ref.etiquetas.map((et) => (
                      <span key={et} className="etiqueta-item">
                        {et}
                      </span>
                    ))}
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </Paso>
    </div>
  );
}
