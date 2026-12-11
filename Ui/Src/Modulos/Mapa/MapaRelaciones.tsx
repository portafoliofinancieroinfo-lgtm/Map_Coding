import { Code2 } from "lucide-react";
import type {
  ConexionMapaProyecto,
  EntradaFrontMapa,
  EsquemaSqlMapa,
  RespuestaMapaProyecto,
} from "../../Base/tipos";
import { coincidenRutas } from "./MapaTipos";

interface PropsMapaRelaciones {
  mapa: RespuestaMapaProyecto | null;
  frontFiltrado: EntradaFrontMapa[];
  rutaOrigenActiva: string;
  entradaFrontActiva: EntradaFrontMapa | null;
  conexionesRelacionadas: ConexionMapaProyecto[];
  sqlRelacionado: EsquemaSqlMapa[];
  onSeleccionarArchivo: (archivo: string) => void;
}

export function MapaRelaciones({
  mapa,
  frontFiltrado,
  rutaOrigenActiva,
  entradaFrontActiva,
  conexionesRelacionadas,
  sqlRelacionado,
  onSeleccionarArchivo,
}: PropsMapaRelaciones) {
  if (!mapa) {
    return (
      <div className="mapa-vacio">
        <Code2 size={34} />
        <h3>Sin indice de relaciones</h3>
        <p>
          Pulsa <strong>Indexar proyecto</strong> para construir el grafo entre pantallas,
          llamadas <code>/api/...</code>, handlers <code>archivo:linea</code> y tablas SQL.
        </p>
      </div>
    );
  }

  return (
    <div className="mapa-relaciones-grid">
      <div className="mapa-lista-archivos" role="listbox" aria-label="Archivos front">
        {frontFiltrado.map((item) => (
          <button
            key={item.archivo}
            type="button"
            role="option"
            aria-selected={coincidenRutas(item.archivo, rutaOrigenActiva)}
            className={`mapa-archivo-btn ${
              coincidenRutas(item.archivo, rutaOrigenActiva) ? "activo" : ""
            }`}
            onClick={() => onSeleccionarArchivo(item.archivo)}
          >
            <span className="mapa-archivo-nombre">{item.archivo}</span>
            <span className="mapa-archivo-sub">
              {item.imports.length} imports · {item.llamadas_api.length} llamadas API
            </span>
          </button>
        ))}
      </div>

      <div className="mapa-detalle-archivo">
        {entradaFrontActiva ? (
          <>
            <div className="mapa-bloque-relacion">
              <h4>Archivo seleccionado</h4>
              <div className="mapa-codigo-item">{entradaFrontActiva.archivo}</div>
            </div>

            <div className="mapa-bloque-relacion">
              <h4>Imports ({entradaFrontActiva.imports.length})</h4>
              <ul className="mapa-lista-codigo">
                {entradaFrontActiva.imports.length > 0 ? (
                  entradaFrontActiva.imports.map((imp) => (
                    <li key={imp} className="mapa-codigo-item">
                      {imp}
                    </li>
                  ))
                ) : (
                  <li className="mapa-codigo-item">Sin imports registrados</li>
                )}
              </ul>
            </div>

            <div className="mapa-bloque-relacion">
              <h4>Llamadas API y Handlers Backend ({conexionesRelacionadas.length})</h4>
              <ul className="mapa-lista-codigo">
                {conexionesRelacionadas.length > 0 ? (
                  conexionesRelacionadas.map((conn) => (
                    <li key={conn.ruta} className="mapa-codigo-item">
                      <strong>{conn.metodos_back.join("/") || "API"}</strong> {conn.ruta}{" "}
                      ({conn.estado})
                      {conn.endpoints_back.map((ep) => (
                        <div key={`${ep.archivo}:${ep.linea}:${ep.funcion}`}>
                          ↳ {ep.archivo}:{ep.linea} · {ep.funcion}
                        </div>
                      ))}
                    </li>
                  ))
                ) : entradaFrontActiva.llamadas_api.length > 0 ? (
                  entradaFrontActiva.llamadas_api.map((api) => (
                    <li key={api} className="mapa-codigo-item">
                      {api}
                    </li>
                  ))
                ) : (
                  <li className="mapa-codigo-item">Sin llamadas /api/... detectadas</li>
                )}
              </ul>
            </div>

            <div className="mapa-bloque-relacion">
              <h4>Tablas SQL asociadas ({sqlRelacionado.length})</h4>
              <ul className="mapa-lista-codigo">
                {sqlRelacionado.length > 0 ? (
                  sqlRelacionado.map((sq) => (
                    <li key={`${sq.archivo}:${sq.linea}:${sq.tabla}`} className="mapa-codigo-item">
                      {sq.tabla} — {sq.archivo}:{sq.linea}
                    </li>
                  ))
                ) : (
                  <li className="mapa-codigo-item">Sin tablas SQL detectadas</li>
                )}
              </ul>
            </div>
          </>
        ) : (
          <div className="mapa-vacio">
            <Code2 size={28} />
            <h3>Selecciona un archivo front</h3>
            <p>Haz clic en cualquier archivo de la izquierda para ver su trazabilidad completa.</p>
          </div>
        )}
      </div>
    </div>
  );
}
