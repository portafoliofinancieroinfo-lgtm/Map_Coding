import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  FolderOutput,
  LayoutGrid,
  Loader2,
  Palette,
  Sparkles,
  Wrench,
} from "lucide-react";
import {
  autoIterarEstudio,
  exportarKitWeb,
  listarHerramientasMcp,
} from "../../Base/api";
import type {
  HerramientaMcp,
  PlantillaEstudio,
  PropuestaAutoIteracion,
  RespuestaAutoIterarEstudio,
  RespuestaExportarKitWeb,
} from "../../Base/tipos";

interface PropsPlantillas {
  plantillas: PlantillaEstudio[];
  cargando: boolean;
  error: string | null;
  onCargarEnLienzo: (plantilla: PlantillaEstudio) => void;
}

function renderizarTextoPropuesta(item: PropuestaAutoIteracion | string): string {
  if (typeof item === "string") {
    return item;
  }
  const encabezado = [item.objetivo, item.tipo].filter(Boolean).join(" - ");
  const cuerpo = item.propuesta ?? item.mejora ?? item.impacto ?? "";
  if (encabezado && cuerpo) {
    return `${encabezado}: ${cuerpo}`;
  }
  return cuerpo || encabezado || JSON.stringify(item);
}

export function Plantillas({
  plantillas,
  cargando,
  error,
  onCargarEnLienzo,
}: PropsPlantillas) {
  const [rutaDestino, setRutaDestino] = useState("C:\\Proyectos\\SANJO\\Saas\\Web");
  const [exportandoWeb, setExportandoWeb] = useState(false);
  const [errorExportarWeb, setErrorExportarWeb] = useState<string | null>(null);
  const [resultadoWeb, setResultadoWeb] =
    useState<RespuestaExportarKitWeb | null>(null);

  const [herramientasMcp, setHerramientasMcp] = useState<HerramientaMcp[]>([]);
  const [cargandoMcp, setCargandoMcp] = useState(true);
  const [errorMcp, setErrorMcp] = useState<string | null>(null);

  const [autoIterando, setAutoIterando] = useState(false);
  const [errorAutoIterar, setErrorAutoIterar] = useState<string | null>(null);
  const [resultadoAutoIterar, setResultadoAutoIterar] =
    useState<RespuestaAutoIterarEstudio | null>(null);

  const cargarMcp = useCallback(async () => {
    setCargandoMcp(true);
    const res = await listarHerramientasMcp();
    if (res.ok) setHerramientasMcp(res.datos);
    setErrorMcp(res.ok ? null : res.error);
    setCargandoMcp(false);
  }, []);

  useEffect(() => {
    void cargarMcp();
  }, [cargarMcp]);

  async function manejarExportarWeb(evento: React.FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (!rutaDestino.trim()) {
      setErrorExportarWeb("Indica una ruta de destino valida.");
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

  async function manejarAutoIterar() {
    setAutoIterando(true);
    setErrorAutoIterar(null);
    setResultadoAutoIterar(null);

    const res = await autoIterarEstudio();
    setAutoIterando(false);

    if (!res.ok) {
      setErrorAutoIterar(res.error);
      return;
    }

    setResultadoAutoIterar(res.datos);
  }

  if (cargando) {
    return (
      <div className="panel-oscuro">
        <p style={{ margin: 0, color: "var(--color-texto-frio)" }}>
          Cargando arquetipos de estudio...
        </p>
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
      {error && <div
        role="alert"
        className="panel-oscuro"
        style={{ fontSize: "12.5px", color: "#F9AFED" }}
      >
        {error}
      </div>}
      <div
        className="panel-oscuro"
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexWrap: "wrap",
          gap: "12px",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <LayoutGrid size={18} color="#F9AFED" />
          <span style={{ fontSize: "13.5px", color: "var(--color-texto-frio)" }}>
            Sistema bento 2+3 con alternancia de contraste Questrade y acentos M13.
          </span>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "12px", flexWrap: "wrap" }}>
          <span
            style={{
              fontFamily: "var(--fuente-mono)",
              fontSize: "12px",
              color: "var(--color-acento-suave)",
            }}
          >
            {plantillas.length} arquetipos listos
          </span>
          <button
            type="button"
            className="boton-primario"
            onClick={() => void manejarAutoIterar()}
            disabled={autoIterando}
          >
            {autoIterando ? <Loader2 size={14} /> : <Sparkles size={14} />}
            <span>
              {autoIterando ? "Analizando..." : "Auto-iterar Estudio (IA)"}
            </span>
          </button>
        </div>
      </div>

      {errorAutoIterar && (
        <div
          role="alert"
          className="panel-oscuro"
          style={{
            borderColor: "rgba(248, 113, 113, 0.45)",
            background: "rgba(185, 28, 28, 0.16)",
            color: "#FECACA",
            display: "flex",
            alignItems: "center",
            gap: "8px",
            fontSize: "13px",
          }}
        >
          <AlertCircle size={16} />
          <span>{errorAutoIterar}</span>
        </div>
      )}

      {resultadoAutoIterar && (
        <article
          className="panel-oscuro"
          style={{ display: "flex", flexDirection: "column", gap: "10px" }}
        >
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "10px", flexWrap: "wrap" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <Sparkles size={16} color="#F9AFED" />
              <h3 style={{ margin: 0, fontSize: "15px" }}>
                Propuestas de auto-iteracion del estudio
              </h3>
            </div>
            {resultadoAutoIterar.modelo && (
              <span
                style={{
                  fontFamily: "var(--fuente-mono)",
                  fontSize: "11px",
                  color: "var(--color-acento-suave)",
                }}
              >
                Modelo: {resultadoAutoIterar.modelo}
              </span>
            )}
          </div>

          {resultadoAutoIterar.resumen && (
            <p style={{ margin: 0, fontSize: "13px", color: "var(--color-texto-frio)", lineHeight: 1.5 }}>
              {resultadoAutoIterar.resumen}
            </p>
          )}

          {Array.isArray(resultadoAutoIterar.propuestas) &&
          resultadoAutoIterar.propuestas.length > 0 ? (
            <ul
              style={{
                margin: 0,
                paddingLeft: "18px",
                display: "flex",
                flexDirection: "column",
                gap: "6px",
                fontSize: "13px",
                color: "var(--color-texto-frio)",
              }}
            >
              {resultadoAutoIterar.propuestas.map((item, idx) => (
                <li key={idx}>{renderizarTextoPropuesta(item)}</li>
              ))}
            </ul>
          ) : (
            !resultadoAutoIterar.resumen && (
              <pre
                style={{
                  margin: 0,
                  fontFamily: "var(--fuente-mono)",
                  fontSize: "11.5px",
                  color: "var(--color-texto-frio)",
                  whiteSpace: "pre-wrap",
                }}
              >
                {JSON.stringify(resultadoAutoIterar, null, 2)}
              </pre>
            )
          )}
        </article>
      )}

      <div className="bento-2-3">
        {plantillas.map((plantilla, indice) => {
          const esTercio = indice >= 2;
          const esClaro = plantilla.contraste_claro;
          return (
            <article
              key={plantilla.codigo}
              className={`bento-arquetipo ${esClaro ? "panel-claro" : "panel-oscuro"} ${
                esTercio ? "ancho-tercio" : ""
              }`}
            >
              <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: "8px",
                  }}
                >
                  <span
                    style={{
                      fontFamily: "var(--fuente-mono)",
                      fontSize: "11px",
                      fontWeight: 700,
                      letterSpacing: "0.04em",
                      color: esClaro ? "var(--color-azul-oscuro)" : "var(--color-acento-creativo)",
                    }}
                  >
                    {plantilla.etiqueta}
                  </span>
                  <span
                    style={{
                      fontSize: "11px",
                      fontFamily: "var(--fuente-mono)",
                      opacity: 0.72,
                    }}
                  >
                    {plantilla.formato_base.toUpperCase()} / {plantilla.metrica_bento}
                  </span>
                </div>

                <h3
                  style={{
                    margin: 0,
                    fontSize: "24px",
                    fontWeight: 800,
                    letterSpacing: "-0.04em",
                    lineHeight: 1,
                  }}
                >
                  {plantilla.nombre}
                </h3>

                <p
                  className="texto-tenue"
                  style={{ margin: 0, fontSize: "13.5px", lineHeight: 1.5 }}
                >
                  {plantilla.descripcion}
                </p>
              </div>

              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: "12px",
                  paddingTop: "14px",
                  borderTop: esClaro ? "var(--borde-claro)" : "var(--borde-oscuro)",
                }}
              >
                <div className="paleta-muestras" title="Paleta del arquetipo">
                  <Palette size={14} style={{ opacity: 0.7 }} />
                  {plantilla.paleta.map((hex, indice) => (
                    <span
                      key={`${indice}-${hex}`}
                      className="muestra-color"
                      style={{ backgroundColor: hex }}
                      title={hex}
                    />
                  ))}
                </div>

                <button
                  type="button"
                  className={esClaro ? "boton-claro" : "boton-primario"}
                  onClick={() => onCargarEnLienzo(plantilla)}
                >
                  <span>Cargar en Lienzo</span>
                  <ArrowRight size={14} />
                </button>
              </div>
            </article>
          );
        })}
      </div>

      <article
        className="panel-oscuro"
        style={{ display: "flex", flexDirection: "column", gap: "14px" }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            flexWrap: "wrap",
            gap: "10px",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <FolderOutput size={18} color="#7090E8" />
            <h3 style={{ margin: 0, fontSize: "16px" }}>Puente Web y MCP</h3>
          </div>
          <span
            style={{
              fontFamily: "var(--fuente-mono)",
              fontSize: "11px",
              color: "var(--color-acento-suave)",
            }}
          >
            {herramientasMcp.length} herramientas MCP
          </span>
        </div>

        <form
          onSubmit={(evento) => void manejarExportarWeb(evento)}
          style={{
            display: "flex",
            alignItems: "flex-end",
            gap: "12px",
            flexWrap: "wrap",
          }}
        >
          <div className="campo-grupo" style={{ flex: "1 1 300px" }}>
            <label className="campo-etiqueta" htmlFor="puente-ruta-destino">
              Ruta destino para kit de tokens web
            </label>
            <input
              id="puente-ruta-destino"
              type="text"
              className="campo-entrada"
              placeholder="C:\Proyectos\SANJO\Saas\Web"
              value={rutaDestino}
              onChange={(evento) => setRutaDestino(evento.target.value)}
            />
          </div>

          <button
            type="submit"
            className="boton-primario"
            disabled={exportandoWeb}
          >
            {exportandoWeb ? <Loader2 size={14} /> : <FolderOutput size={14} />}
            <span>
              {exportandoWeb ? "Exportando..." : "Exportar Tokens Web"}
            </span>
          </button>
        </form>

        {errorExportarWeb && (
          <div
            role="alert"
            style={{
              padding: "10px 12px",
              borderRadius: "var(--radio-control)",
              border: "1px solid rgba(248, 113, 113, 0.45)",
              background: "rgba(185, 28, 28, 0.16)",
              color: "#FECACA",
              display: "flex",
              alignItems: "center",
              gap: "8px",
              fontSize: "12.5px",
            }}
          >
            <AlertCircle size={15} />
            <span>{errorExportarWeb}</span>
          </div>
        )}

        {resultadoWeb && (
          <div
            style={{
              padding: "10px 12px",
              borderRadius: "var(--radio-control)",
              border: "var(--borde-oscuro)",
              background: "rgba(3, 39, 135, 0.25)",
              display: "flex",
              flexDirection: "column",
              gap: "6px",
              fontSize: "12.5px",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: "8px", color: "#86EFAC" }}>
              <CheckCircle2 size={15} />
              <strong>
                {resultadoWeb.ok
                  ? `Exportado en ${resultadoWeb.carpeta_salida}`
                  : "Exportacion finalizada"}
              </strong>
            </div>
            {resultadoWeb.archivos.length > 0 && (
              <div
                style={{
                  fontFamily: "var(--fuente-mono)",
                  fontSize: "11.5px",
                  color: "var(--color-texto-frio)",
                }}
              >
                Archivos: {resultadoWeb.archivos.join(", ")}
              </div>
            )}
          </div>
        )}

        <div
          style={{
            paddingTop: "12px",
            borderTop: "var(--borde-oscuro)",
            display: "flex",
            flexDirection: "column",
            gap: "8px",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "6px", fontSize: "12.5px", color: "var(--color-texto-frio)" }}>
            <Wrench size={14} color="#F9AFED" />
            <span>Herramientas MCP disponibles</span>
          </div>

          {cargandoMcp ? (
            <span style={{ fontSize: "12px", color: "var(--color-texto-frio)" }}>
              Consultando servidor MCP...
            </span>
          ) : errorMcp ? (
            <span role="alert" style={{ fontSize: "12px", color: "#FCA5A5" }}>{errorMcp}</span>
          ) : herramientasMcp.length === 0 ? (
            <span style={{ fontSize: "12px", color: "var(--color-texto-frio)" }}>
              No hay herramientas MCP registradas.
            </span>
          ) : (
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
                gap: "8px",
              }}
            >
              {herramientasMcp.map((herramienta) => (
                <div
                  key={herramienta.nombre}
                  style={{
                    padding: "8px 10px",
                    borderRadius: "var(--radio-control)",
                    border: "var(--borde-oscuro)",
                    background: "rgba(13, 4, 58, 0.45)",
                    display: "flex",
                    flexDirection: "column",
                    gap: "3px",
                  }}
                >
                  <span
                    style={{
                      fontFamily: "var(--fuente-mono)",
                      fontSize: "11.5px",
                      fontWeight: 700,
                      color: "var(--color-acento-suave)",
                    }}
                  >
                    {herramienta.nombre}
                  </span>
                  <span style={{ fontSize: "12px", color: "var(--color-texto-frio)", lineHeight: 1.4 }}>
                    {herramienta.descripcion}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </article>
    </div>
  );
}
