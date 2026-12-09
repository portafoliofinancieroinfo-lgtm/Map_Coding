import { useState } from "react";
import { ArrowRight, Loader2, Sparkles } from "lucide-react";
import { autoIterarEstudio } from "../../Base/api";
import type {
  PlantillaEstudio,
  PropuestaAutoIteracion,
  RespuestaAutoIterarEstudio,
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
  const [autoIterando, setAutoIterando] = useState(false);
  const [errorAutoIterar, setErrorAutoIterar] = useState<string | null>(null);
  const [resultadoAutoIterar, setResultadoAutoIterar] =
    useState<RespuestaAutoIterarEstudio | null>(null);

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
      </Avanzado>
    </div>
  );
}
