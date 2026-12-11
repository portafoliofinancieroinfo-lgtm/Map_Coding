import { useEffect, useState, type FormEvent } from "react";
import { FolderGit2, FolderTree } from "lucide-react";
import { generarAppEstructurada, obtenerArquetiposApp } from "../../Base/api";
import { BloqueoModoIa } from "../../Base/BloqueoModoIa";
import { Aviso, Ayuda, Paso } from "../../Base/componentes";
import type { ArquetipoApp, EstadoIa, RespuestaGenerarApp } from "../../Base/tipos";

export function GeneradorAppPanel({ estadoIa }: { estadoIa: EstadoIa }) {
  const [arquetipos, setArquetipos] = useState<ArquetipoApp[]>([]);
  const [nombreApp, setNombreApp] = useState("MiApp");
  const [rutaDestino, setRutaDestino] = useState("C:\\Proyectos\\MiApp");
  const [arquetipo, setArquetipo] = useState("fullstack-modular");
  const [descripcionApp, setDescripcionApp] = useState("");
  const [generando, setGenerando] = useState(false);
  const [errorGenerador, setErrorGenerador] = useState<string | null>(null);
  const [resultadoGenerador, setResultadoGenerador] = useState<RespuestaGenerarApp | null>(null);

  useEffect(() => {
    void (async () => {
      const resArq = await obtenerArquetiposApp();
      if (resArq.ok) {
        setArquetipos(resArq.datos);
        if (resArq.datos.length > 0 && !resArq.datos.some((a) => a.codigo === arquetipo)) {
          setArquetipo(resArq.datos[0].codigo);
        }
      }
    })();
  }, []);

  const arquetipoSeleccionado = arquetipos.find((a) => a.codigo === arquetipo) ?? null;

  async function manejarGenerarApp(evento: FormEvent) {
    evento.preventDefault();
    if (!nombreApp.trim() || !rutaDestino.trim()) {
      setErrorGenerador("Indica el nombre de la aplicación y la ruta de destino.");
      return;
    }
    setGenerando(true);
    setErrorGenerador(null);
    setResultadoGenerador(null);
    try {
      const res = await generarAppEstructurada({
        nombre: nombreApp,
        ruta_destino: rutaDestino,
        arquetipo,
        descripcion: descripcionApp,
      });
      if (!res.ok) {
        setErrorGenerador(res.error);
      } else {
        setResultadoGenerador(res.datos);
      }
    } finally {
      setGenerando(false);
    }
  }

  return (
    <BloqueoModoIa estado={estadoIa}>
      <Paso
        numero={1}
        titulo="Generador de Apps Estructuradas"
        ayuda="Crea una estructura modular limpia en disco y enriquécela con arquitectura generada por el motor IA seleccionado."
      >
        <form className="formulario-grid" onSubmit={(e) => void manejarGenerarApp(e)}>
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="gen-nombre">
              Nombre del proyecto
            </label>
            <input
              id="gen-nombre"
              className="campo-entrada"
              value={nombreApp}
              onChange={(e) => setNombreApp(e.target.value)}
              placeholder="Ej. GestorClientes"
              required
            />
          </div>

          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="gen-ruta">
              Ruta de destino
            </label>
            <input
              id="gen-ruta"
              className="campo-entrada"
              value={rutaDestino}
              onChange={(e) => setRutaDestino(e.target.value)}
              placeholder="C:\Proyectos\MiApp"
              required
            />
          </div>

          <div className="campo-grupo campo-ancho-completo">
            <label className="campo-etiqueta" htmlFor="gen-arquetipo">
              Arquetipo de arquitectura
            </label>
            <select
              id="gen-arquetipo"
              className="campo-select"
              value={arquetipo}
              onChange={(e) => setArquetipo(e.target.value)}
            >
              {arquetipos.length > 0 ? (
                arquetipos.map((item) => (
                  <option key={item.codigo} value={item.codigo}>
                    {item.nombre} ({item.codigo})
                  </option>
                ))
              ) : (
                <>
                  <option value="fullstack-modular">Fullstack Modular (fullstack-modular)</option>
                  <option value="api-fastapi-modular">API FastAPI Modular (api-fastapi-modular)</option>
                  <option value="landing-react-ts">Landing React + TS (landing-react-ts)</option>
                </>
              )}
            </select>
            {arquetipoSeleccionado && (
              <>
                <Ayuda>{arquetipoSeleccionado.descripcion}</Ayuda>
                {arquetipoSeleccionado.carpetas.length > 0 && (
                  <div className="etiqueta-lista">
                    {arquetipoSeleccionado.carpetas.map((carpeta) => (
                      <span key={carpeta} className="etiqueta-item">
                        {carpeta}
                      </span>
                    ))}
                  </div>
                )}
              </>
            )}
          </div>

          <div className="campo-grupo campo-ancho-completo">
            <label className="campo-etiqueta" htmlFor="gen-desc">
              Descripción de la aplicación
            </label>
            <textarea
              id="gen-desc"
              className="campo-area"
              rows={3}
              value={descripcionApp}
              onChange={(e) => setDescripcionApp(e.target.value)}
              placeholder="Describe el dominio, entidades principales y qué problema resuelve tu app..."
            />
          </div>

          <div className="campo-ancho-completo barra-acciones-linea">
            <button type="submit" className="boton-primario" disabled={generando}>
              <FolderGit2 size={15} />
              <span>{generando ? "Generando estructura..." : "Generar aplicación"}</span>
            </button>
          </div>
        </form>

        {errorGenerador && <Aviso tipo="alerta">{errorGenerador}</Aviso>}

        {resultadoGenerador && (
          <div className="panel-resultado">
            <Aviso tipo="exito">
              Proyecto creado en <strong>{resultadoGenerador.ruta_proyecto}</strong> usando{" "}
              <strong>{resultadoGenerador.proveedor_usado}</strong> ({resultadoGenerador.arquetipo}).
            </Aviso>

            {resultadoGenerador.archivos_creados.length > 0 && (
              <div className="campo-grupo">
                <span className="campo-etiqueta">
                  <FolderTree size={12} style={{ verticalAlign: "middle", marginRight: 6 }} />
                  Archivos creados ({resultadoGenerador.archivos_creados.length})
                </span>
                <ul className="lista-archivos">
                  {resultadoGenerador.archivos_creados.map((archivo) => (
                    <li key={archivo}>{archivo}</li>
                  ))}
                </ul>
              </div>
            )}

            {resultadoGenerador.resumen_ia && (
              <div className="campo-grupo">
                <span className="campo-etiqueta">Resumen arquitectónico de la IA</span>
                <pre className="bloque-codigo bloque-texto">{resultadoGenerador.resumen_ia}</pre>
              </div>
            )}
          </div>
        )}
      </Paso>
    </BloqueoModoIa>
  );
}
