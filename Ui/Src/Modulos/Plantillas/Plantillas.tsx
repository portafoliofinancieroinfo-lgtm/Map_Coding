import { useCallback, useEffect, useState } from "react";
import { ArrowRight, FolderOutput, Loader2, Sparkles } from "lucide-react";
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
import { Avanzado, Aviso, Ayuda } from "../../Base/componentes";
import "./plantillas.css";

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
    return <Aviso tipo="info">Cargando tus diseños…</Aviso>;
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
      {error && (
        <Aviso tipo="alerta">
          No se pudieron cargar tus diseños: {error} Recarga la página para
          intentarlo de nuevo.
        </Aviso>
      )}

      {!error && plantillas.length === 0 && (
        <Aviso tipo="info">
          Aún no tienes diseños: crea uno en «Aprender de una web».
        </Aviso>
      )}

      <div className="bento-2-3">
        {plantillas.map((plantilla, indice) => {
          const esClaro = plantilla.contraste_claro;
          return (
            <article
              key={plantilla.codigo}
              className={`bento-arquetipo ${esClaro ? "panel-claro" : "panel-oscuro"} ${
                indice >= 2 ? "ancho-tercio" : ""
              }`}
            >
              <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                <div
                  className="disenos-vista"
                  role="img"
                  aria-label={`Vista previa de los colores de ${plantilla.nombre}`}
                >
                  {plantilla.paleta.map((hex, i) => (
                    <span key={`${i}-${hex}`} style={{ backgroundColor: hex }} />
                  ))}
                </div>
                <h3
                  style={{
                    margin: 0,
                    fontSize: "22px",
                    fontWeight: 800,
                    letterSpacing: "-0.03em",
                    lineHeight: 1.1,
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

              <div style={{ paddingTop: "14px" }}>
                <button
                  type="button"
                  className={esClaro ? "boton-claro" : "boton-primario"}
                  onClick={() => onCargarEnLienzo(plantilla)}
                >
                  <span>Usar este diseño</span>
                  <ArrowRight size={14} />
                </button>
              </div>
            </article>
          );
        })}
      </div>

      <Avanzado resumen="Para quien trabaja con código">
        <p className="paso-ayuda">
          Todo lo de aquí es opcional: sirve para llevar tus diseños a una web
          o conectarlos con otros programas.
        </p>

        <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
          <strong style={{ fontSize: "13px" }}>Datos técnicos de cada diseño</strong>
          <Ayuda>
            Código interno, formato original y métrica con los que se identifica
            cada diseño.
          </Ayuda>
          <ul className="disenos-lista">
            {plantillas.map((p) => (
              <li key={p.codigo}>
                {p.nombre}: {p.etiqueta} · {p.formato_base.toUpperCase()} ·{" "}
                {p.metrica_bento}
              </li>
            ))}
          </ul>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
          <strong style={{ fontSize: "13px" }}>Pedir ideas de mejora a la IA</strong>
          <Ayuda>
            La IA revisa tus diseños y propone mejoras. Puede tardar un par de
            minutos y el asistente se enciende solo; no cierres esta pantalla.
          </Ayuda>
          <div>
            <button
              type="button"
              className="boton-primario"
              onClick={() => void manejarAutoIterar()}
              disabled={autoIterando}
            >
              {autoIterando ? <Loader2 size={14} /> : <Sparkles size={14} />}
              <span>
                {autoIterando ? "Pensando ideas…" : "Pedir ideas de mejora"}
              </span>
            </button>
          </div>
          {autoIterando && (
            <Aviso tipo="info">
              Esto puede tardar. Estamos esperando la respuesta de la IA.
            </Aviso>
          )}
          {errorAutoIterar && (
            <Aviso tipo="alerta">
              No se pudieron obtener ideas: {errorAutoIterar} Vuelve a
              intentarlo en unos minutos.
            </Aviso>
          )}
          {resultadoAutoIterar && (
            <Aviso tipo="exito">
              <strong>Ideas de mejora</strong>
              {resultadoAutoIterar.modelo && (
                <span> (modelo: {resultadoAutoIterar.modelo})</span>
              )}
              {resultadoAutoIterar.resumen && <p>{resultadoAutoIterar.resumen}</p>}
              {Array.isArray(resultadoAutoIterar.propuestas) &&
              resultadoAutoIterar.propuestas.length > 0 ? (
                <ul className="disenos-lista">
                  {resultadoAutoIterar.propuestas.map((item, idx) => (
                    <li key={idx}>{renderizarTextoPropuesta(item)}</li>
                  ))}
                </ul>
              ) : (
                !resultadoAutoIterar.resumen && (
                  <pre className="disenos-lista" style={{ whiteSpace: "pre-wrap" }}>
                    {JSON.stringify(resultadoAutoIterar, null, 2)}
                  </pre>
                )
              )}
            </Aviso>
          )}
        </div>

        <form
          onSubmit={(evento) => void manejarExportarWeb(evento)}
          style={{ display: "flex", flexDirection: "column", gap: "8px" }}
        >
          <strong style={{ fontSize: "13px" }}>Exportar kit para web</strong>
          <Ayuda>
            Copia los colores y estilos de tus diseños a la carpeta de un
            proyecto web para que un programador los use.
          </Ayuda>
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="puente-ruta-destino">
              Carpeta de destino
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
          <div>
            <button type="submit" className="boton-primario" disabled={exportandoWeb}>
              {exportandoWeb ? <Loader2 size={14} /> : <FolderOutput size={14} />}
              <span>{exportandoWeb ? "Exportando…" : "Exportar kit para web"}</span>
            </button>
          </div>
          {errorExportarWeb && (
            <Aviso tipo="alerta">
              No se pudo exportar: {errorExportarWeb} Revisa que la carpeta
              exista e inténtalo de nuevo.
            </Aviso>
          )}
          {resultadoWeb && (
            <Aviso tipo="exito">
              {resultadoWeb.ok
                ? `Exportado en ${resultadoWeb.carpeta_salida}.`
                : "La exportación terminó."}
              {resultadoWeb.archivos.length > 0 &&
                ` Archivos: ${resultadoWeb.archivos.join(", ")}.`}
            </Aviso>
          )}
        </form>

        <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
          <strong style={{ fontSize: "13px" }}>
            Puente Web y MCP ({herramientasMcp.length} herramientas)
          </strong>
          <Ayuda>
            Lista de acciones que otros programas de IA pueden pedirle a Map_Studio.
          </Ayuda>
          {cargandoMcp ? (
            <Aviso tipo="info">Consultando las herramientas disponibles…</Aviso>
          ) : errorMcp ? (
            <Aviso tipo="alerta">
              No se pudo consultar la lista: {errorMcp} Recarga la página para
              intentarlo de nuevo.
            </Aviso>
          ) : herramientasMcp.length === 0 ? (
            <Ayuda>No hay herramientas registradas.</Ayuda>
          ) : (
            <ul className="disenos-lista">
              {herramientasMcp.map((h) => (
                <li key={h.nombre}>
                  <code>{h.nombre}</code>: {h.descripcion}
                </li>
              ))}
            </ul>
          )}
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
          <strong style={{ fontSize: "13px" }}>Plantilla n8n_flujo_base</strong>
          <Ayuda>
            Punto de partida para crear automatizaciones en n8n que reaccionen
            a los cambios de tus tarjetas de Planificar.
          </Ayuda>
        </div>
      </Avanzado>
    </div>
  );
}
