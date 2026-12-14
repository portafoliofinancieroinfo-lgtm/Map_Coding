import { useState } from "react";
import {
  Copy,
  Database,
  FileCode2,
  Folder,
  FolderCheck,
  FolderTree,
  RefreshCw,
  Route,
  Server,
} from "lucide-react";
import {
  diagnosticarEstructuraProyecto,
  explorarProyectoCodigo,
  generarMapaProyecto,
  leerArchivoProyectoCodigo,
} from "../../Base/api";
import { Aviso, Ayuda, Paso } from "../../Base/componentes";
import type {
  EntradaArbolProyecto,
  EstadoConexionMapa,
  RespuestaDiagnosticoEstructura,
  RespuestaLeerArchivo,
  RespuestaMapaProyecto,
} from "../../Base/tipos";

type SeccionMapa = "conexiones" | "endpoints_back" | "front" | "esquemas_sql";
type FiltroEstadoConexion = "todas" | EstadoConexionMapa;

const ETIQUETA_ESTADO_MAPA: Record<EstadoConexionMapa, string> = {
  conectada: "Conectada",
  sin_consumidor: "Sin consumidor",
  sin_handler: "Sin handler",
};

const CLASE_ESTADO_MAPA: Record<EstadoConexionMapa, string> = {
  conectada: "estado-conectada",
  sin_consumidor: "estado-sin-consumidor",
  sin_handler: "estado-sin-handler",
};

export function ExploradorCodigoPanel() {
  const [rutaExplorar, setRutaExplorar] = useState("");
  const [explorando, setExplorando] = useState(false);
  const [errorExplorar, setErrorExplorar] = useState<string | null>(null);
  const [entradasArbol, setEntradasArbol] = useState<EntradaArbolProyecto[]>([]);
  const [archivoAbierto, setArchivoAbierto] = useState<RespuestaLeerArchivo | null>(null);
  const [diagnosticando, setDiagnosticando] = useState(false);
  const [errorEstructura, setErrorEstructura] = useState<string | null>(null);
  const [estructura, setEstructura] = useState<RespuestaDiagnosticoEstructura | null>(null);

  const [filtroMapa, setFiltroMapa] = useState("");
  const [mapeando, setMapeando] = useState(false);
  const [errorMapa, setErrorMapa] = useState<string | null>(null);
  const [resultadoMapa, setResultadoMapa] = useState<RespuestaMapaProyecto | null>(null);
  const [seccionMapa, setSeccionMapa] = useState<SeccionMapa>("conexiones");
  const [estadoFiltroMapa, setEstadoFiltroMapa] = useState<FiltroEstadoConexion>("todas");
  const [avisoCopiado, setAvisoCopiado] = useState<string | null>(null);

  async function manejarExplorar() {
    setExplorando(true);
    setErrorExplorar(null);
    const res = await explorarProyectoCodigo(rutaExplorar || undefined, 3);
    setExplorando(false);
    if (!res.ok) {
      setErrorExplorar(res.error);
      return;
    }
    setEntradasArbol(res.datos.entradas);
  }

  async function manejarDiagnosticarEstructura() {
    setDiagnosticando(true);
    setErrorEstructura(null);
    try {
      const res = await diagnosticarEstructuraProyecto({
        ruta_app: rutaExplorar.trim() || undefined,
      });
      if (!res.ok) {
        setErrorEstructura(res.error);
        return;
      }
      setEstructura(res.datos);
    } finally {
      setDiagnosticando(false);
    }
  }

  async function manejarAbrirArchivo(rel: string) {
    setErrorExplorar(null);
    const rutaNormalizada = rel.replace(/\\/g, "/");
    const res = await leerArchivoProyectoCodigo(rutaNormalizada, rutaExplorar || undefined);
    if (!res.ok) {
      setErrorExplorar(res.error);
      return;
    }
    setArchivoAbierto(res.datos);
  }

  async function manejarGenerarMapa(forzar = false) {
    setMapeando(true);
    setErrorMapa(null);
    try {
      const res = await generarMapaProyecto({
        ruta_app: rutaExplorar || undefined,
        filtro: filtroMapa || undefined,
        forzar,
      });
      if (!res.ok) {
        setErrorMapa(res.error);
        return;
      }
      setResultadoMapa(res.datos);
    } finally {
      setMapeando(false);
    }
  }

  async function manejarCopiarMapaParaIA() {
    if (!resultadoMapa) return;
    const conexionesVisibles =
      estadoFiltroMapa === "todas"
        ? resultadoMapa.conexiones
        : resultadoMapa.conexiones.filter((c) => c.estado === estadoFiltroMapa);

    const lineas: string[] = [
      "CONTEXTO MAPA (Front <-> API <-> Back <-> SQL)",
      `Proyecto: ${resultadoMapa.ruta_app}`,
      `Hash: ${resultadoMapa.hash_proyecto} (${resultadoMapa.cacheado ? "cache" : "indexado"})`,
      ...(resultadoMapa.filtro ? [`Filtro: ${resultadoMapa.filtro}`] : []),
      `Resumen: Front=${resultadoMapa.resumen.total_front}, Endpoints=${resultadoMapa.resumen.total_endpoints_back}, Conexiones=${resultadoMapa.resumen.total_conexiones} (conectadas=${resultadoMapa.resumen.conectadas}, sin_consumidor=${resultadoMapa.resumen.sin_consumidor}, sin_handler=${resultadoMapa.resumen.sin_handler}), SQL=${resultadoMapa.resumen.total_esquemas_sql}`,
    ];

    if (conexionesVisibles.length > 0) {
      lineas.push("", `Conexiones visibles (${conexionesVisibles.length}):`);
      for (const item of conexionesVisibles.slice(0, 20)) {
        const metodos = item.metodos_back.length > 0 ? `[${item.metodos_back.join(",")}] ` : "";
        const backRefs = item.endpoints_back
          .map((ep) => `${ep.archivo}:${ep.linea} (${ep.funcion})`)
          .join(", ");
        const frontRefs = item.archivos_front.join(", ");
        lineas.push(
          `- (${item.estado}) ${metodos}${item.ruta}${frontRefs ? ` | Front: ${frontRefs}` : ""}${backRefs ? ` | Back: ${backRefs}` : ""}`
        );
      }
      if (conexionesVisibles.length > 20) {
        lineas.push(`... y ${conexionesVisibles.length - 20} conexión(es) más.`);
      }
    }

    if (resultadoMapa.esquemas_sql.length > 0) {
      lineas.push("", `Esquemas SQL (${resultadoMapa.esquemas_sql.length}):`);
      for (const tabla of resultadoMapa.esquemas_sql.slice(0, 15)) {
        lineas.push(`- ${tabla.tabla} (${tabla.archivo}:${tabla.linea})`);
      }
    }

    lineas.push("", "Analiza este mapa e indícame qué acciones o correcciones priorizar.");

    try {
      await navigator.clipboard.writeText(lineas.join("\n"));
      setAvisoCopiado("Copiado para Antigravity / Claude");
    } catch {
      setAvisoCopiado("No se pudo acceder al portapapeles del navegador.");
    }
  }

  return (
    <>
      <Paso
        numero={1}
        titulo="Explorador de Proyecto (Solo Lectura)"
        ayuda="Lista archivos de Map_Coding o de cualquier proyecto local y visualiza su código de forma segura."
      >
        <div className="barra-acciones-linea">
          <input
      className="campo-entrada e-97445a"
      
      value={rutaExplorar}
      onChange={(e) => setRutaExplorar(e.target.value)}
      placeholder="Ruta del proyecto (vacío = Map_Coding)"
     />
          <button
            type="button"
            className="boton-primario"
            disabled={explorando}
            onClick={() => void manejarExplorar()}
          >
            <FolderTree size={14} />
            <span>{explorando ? "Cargando..." : "Cargar árbol"}</span>
          </button>
          <button
            type="button"
            className="boton-secundario"
            disabled={diagnosticando}
            onClick={() => void manejarDiagnosticarEstructura()}
          >
            <FolderCheck size={14} />
            <span>{diagnosticando ? "Analizando..." : "Diagnosticar carpetas"}</span>
          </button>
        </div>

        {errorExplorar && <Aviso tipo="alerta">{errorExplorar}</Aviso>}
        {errorEstructura && <Aviso tipo="alerta">{errorEstructura}</Aviso>}

        {estructura && (
          <div className="panel-resultado">
            <div className="mapa-resumen-grid">
              <div className="mapa-metrica metrica-exito">
                <span className="mapa-metrica-valor">
                  {estructura.puntaje_documentacion_y_estructura}/100
                </span>
                <span className="mapa-metrica-etiqueta">Docs y Estructura</span>
              </div>
              <div className="mapa-metrica">
                <span className="mapa-metrica-valor">{estructura.puntaje_organizacion}/100</span>
                <span className="mapa-metrica-etiqueta">Organización</span>
              </div>
              <div className="mapa-metrica">
                <span className="mapa-metrica-valor">{estructura.medicion.carpetas_medidas}</span>
                <span className="mapa-metrica-etiqueta">Carpetas</span>
              </div>
              <div className="mapa-metrica metrica-aviso">
                <span className="mapa-metrica-valor">{estructura.raiz.sueltos.length}</span>
                <span className="mapa-metrica-etiqueta">Sueltos en raíz</span>
              </div>
            </div>

            {estructura.carpetas_medidas.length > 0 && (
              <div className="grid-mejoras">
                {estructura.carpetas_medidas.slice(0, 12).map((c) => (
                  <article key={c.carpeta} className="tarjeta-mejora">
                    <div className="tarjeta-mejora-cabecera">
                      <strong>{c.carpeta}</strong>
                      <span className="etiqueta-item">{c.estado}</span>
                    </div>
                    <p className="ayuda-campo">
                      {c.archivos} archivo(s) · {c.peso} · prof. {c.profundidad}
                    </p>
                  </article>
                ))}
              </div>
            )}

            {estructura.movimientos_sugeridos.length > 0 && (
              <ul className="lista-archivos">
                {estructura.movimientos_sugeridos.map((mov, idx) => (
                  <li key={idx}>{mov}</li>
                ))}
              </ul>
            )}
          </div>
        )}

        {(entradasArbol.length > 0 || archivoAbierto) && (
          <div className="e-066037">
            <div className="panel-oscuro e-2d31a0">
              {entradasArbol.length > 0 ? (
                entradasArbol.map((item) => (
                  <div key={item.ruta} style={{ paddingLeft: (item.nivel - 1) * 12, marginBottom: 4 }}>
                    {item.tipo === "dir" ? (
                      <span className="ayuda-campo e-915275">
                        <Folder size={13} /> {item.ruta.split("/").pop()}
                      </span>
                    ) : (
                      <button
            type="button"
            className="boton-secundario e-ef54d1"
            
            onClick={() => void manejarAbrirArchivo(item.ruta)}
           >
                        <FileCode2 size={12} />
                        <span>{item.ruta.split("/").pop()}</span>
                      </button>
                    )}
                  </div>
                ))
              ) : (
                <Ayuda>Pulsa &quot;Cargar árbol&quot; para navegar carpetas.</Ayuda>
              )}
            </div>

            <div className="panel-oscuro e-2d31a0">
              {archivoAbierto ? (
                <>
                  <div className="barra-acciones-linea">
                    <code className="celda-mono">{archivoAbierto.ruta}</code>
                    <span className="etiqueta-item">{archivoAbierto.tamano_bytes} bytes</span>
                  </div>
                  <pre className="bloque-codigo">{archivoAbierto.contenido}</pre>
                </>
              ) : (
                <Ayuda>Selecciona un archivo del árbol para ver su contenido.</Ayuda>
              )}
            </div>
          </div>
        )}
      </Paso>

      <Paso
        numero={2}
        titulo="Mapa Front ↔ API ↔ Back ↔ SQL"
        ayuda="Indexa el proyecto seleccionado arriba (o Map_Coding si está vacío) para cruzar llamadas del frontend, endpoints backend y tablas SQL."
      >
        <form
          className="barra-acciones-linea"
          onSubmit={(e) => {
            e.preventDefault();
            void manejarGenerarMapa(false);
          }}
        >
          <input
      className="campo-entrada e-97445a"
      
      value={filtroMapa}
      onChange={(e) => setFiltroMapa(e.target.value)}
      placeholder="Filtro opcional: ruta API, archivo, función o tabla SQL (ej. /api/codigo/mapa, referentes, esquema)"
     />
          <button type="submit" className="boton-primario" disabled={mapeando}>
            <Route size={14} />
            <span>{mapeando ? "Indexando..." : "Indexar / Mapear"}</span>
          </button>
          <button
            type="button"
            className="boton-secundario"
            disabled={mapeando}
            onClick={() => void manejarGenerarMapa(true)}
          >
            <RefreshCw size={14} />
            <span>Actualizar sin cache</span>
          </button>
        </form>

        {errorMapa && <Aviso tipo="alerta">{errorMapa}</Aviso>}

        {resultadoMapa && (
          <div className="panel-resultado">
            <div className="cta-swarm-banner">
              <div className="campo-grupo">
                <strong>{resultadoMapa.ruta_app}</strong>
                <span className="ayuda-campo">
                  {resultadoMapa.cacheado ? "Resultado en caché" : "Indexación reciente"} · Hash{" "}
                  <code>{resultadoMapa.hash_proyecto.slice(0, 10)}</code>
                  {resultadoMapa.filtro ? ` · Filtro: "${resultadoMapa.filtro}"` : ""}
                </span>
              </div>
              <button
                type="button"
                className="boton-primario"
                onClick={() => void manejarCopiarMapaParaIA()}
              >
                <Copy size={14} />
                <span>Copiar contexto para IA</span>
              </button>
            </div>
            {avisoCopiado && <Aviso tipo="exito">{avisoCopiado}</Aviso>}

            <div className="mapa-resumen-grid">
              <div className="mapa-metrica">
                <span className="mapa-metrica-valor">{resultadoMapa.resumen.total_front}</span>
                <span className="mapa-metrica-etiqueta">Front</span>
              </div>
              <div className="mapa-metrica">
                <span className="mapa-metrica-valor">
                  {resultadoMapa.resumen.total_endpoints_back}
                </span>
                <span className="mapa-metrica-etiqueta">Endpoints</span>
              </div>
              <div className="mapa-metrica metrica-exito">
                <span className="mapa-metrica-valor">
                  {resultadoMapa.resumen.conectadas}/{resultadoMapa.resumen.total_conexiones}
                </span>
                <span className="mapa-metrica-etiqueta">Conexiones</span>
              </div>
              <div className="mapa-metrica">
                <span className="mapa-metrica-valor">
                  {resultadoMapa.resumen.total_esquemas_sql}
                </span>
                <span className="mapa-metrica-etiqueta">SQL</span>
              </div>
              <div className="mapa-metrica metrica-aviso">
                <span className="mapa-metrica-valor">
                  {resultadoMapa.resumen.sin_consumidor}
                </span>
                <span className="mapa-metrica-etiqueta">Sin consumidor</span>
              </div>
              <div className="mapa-metrica metrica-alerta">
                <span className="mapa-metrica-valor">
                  {resultadoMapa.resumen.sin_handler}
                </span>
                <span className="mapa-metrica-etiqueta">Sin handler</span>
              </div>
            </div>

            <div className="mapa-tabs-barra">
              <div className="mapa-tabs-grupo" role="tablist" aria-label="Vistas del mapa">
                <button
                  type="button"
                  role="tab"
                  aria-selected={seccionMapa === "conexiones"}
                  className={`mapa-tab-btn ${seccionMapa === "conexiones" ? "activo" : ""}`}
                  onClick={() => setSeccionMapa("conexiones")}
                >
                  <Route size={13} />
                  <span>Conexiones ({resultadoMapa.conexiones.length})</span>
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={seccionMapa === "endpoints_back"}
                  className={`mapa-tab-btn ${seccionMapa === "endpoints_back" ? "activo" : ""}`}
                  onClick={() => setSeccionMapa("endpoints_back")}
                >
                  <Server size={13} />
                  <span>Endpoints Back ({resultadoMapa.endpoints_back.length})</span>
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={seccionMapa === "front"}
                  className={`mapa-tab-btn ${seccionMapa === "front" ? "activo" : ""}`}
                  onClick={() => setSeccionMapa("front")}
                >
                  <FileCode2 size={13} />
                  <span>Front ({resultadoMapa.front.length})</span>
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={seccionMapa === "esquemas_sql"}
                  className={`mapa-tab-btn ${seccionMapa === "esquemas_sql" ? "activo" : ""}`}
                  onClick={() => setSeccionMapa("esquemas_sql")}
                >
                  <Database size={13} />
                  <span>Esquemas SQL ({resultadoMapa.esquemas_sql.length})</span>
                </button>
              </div>

              {seccionMapa === "conexiones" && (
                <div className="mapa-tabs-grupo" aria-label="Filtrar conexiones por estado">
                  {(
                    [
                      ["todas", "Todas"],
                      ["conectada", "Conectadas"],
                      ["sin_consumidor", "Sin consumidor"],
                      ["sin_handler", "Sin handler"],
                    ] as Array<[FiltroEstadoConexion, string]>
                  ).map(([clave, etiqueta]) => (
                    <button
                      key={clave}
                      type="button"
                      className={`mapa-tab-btn ${estadoFiltroMapa === clave ? "activo" : ""}`}
                      onClick={() => setEstadoFiltroMapa(clave)}
                    >
                      {etiqueta}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {seccionMapa === "conexiones" && (() => {
              const conexionesVisibles =
                estadoFiltroMapa === "todas"
                  ? resultadoMapa.conexiones
                  : resultadoMapa.conexiones.filter((c) => c.estado === estadoFiltroMapa);
              if (conexionesVisibles.length === 0) {
                return <Ayuda>No hay conexiones para el filtro seleccionado.</Ayuda>;
              }
              return (
                <div className="mapa-lista">
                  {conexionesVisibles.map((conexion) => (
                    <article key={conexion.ruta} className="mapa-item">
                      <div className="mapa-item-cabecera">
                        <div className="mapa-meta-fila">
                          {conexion.metodos_back.map((metodo) => (
                            <span key={metodo} className="mapa-metodo-badge">
                              {metodo}
                            </span>
                          ))}
                          <code className="celda-mono">{conexion.ruta}</code>
                        </div>
                        <span
                          className={`mapa-badge-estado ${CLASE_ESTADO_MAPA[conexion.estado]}`}
                        >
                          {ETIQUETA_ESTADO_MAPA[conexion.estado]}
                        </span>
                      </div>

                      {conexion.archivos_front.length > 0 && (
                        <div className="mapa-meta-fila">
                          <span>Front:</span>
                          {conexion.archivos_front.map((archivo) => (
                            <button
                              key={archivo}
                              type="button"
                              className="mapa-archivo-enlace"
                              onClick={() => void manejarAbrirArchivo(archivo)}
                              title="Abrir en visor superior"
                            >
                              {archivo}
                            </button>
                          ))}
                        </div>
                      )}

                      {conexion.endpoints_back.length > 0 && (
                        <div className="mapa-meta-fila">
                          <span>Back:</span>
                          {conexion.endpoints_back.map((ep, idx) => (
                            <button
                              key={`${ep.archivo}-${ep.linea}-${ep.metodo}-${idx}`}
                              type="button"
                              className="mapa-archivo-enlace"
                              onClick={() => void manejarAbrirArchivo(ep.archivo)}
                              title="Abrir en visor superior"
                            >
                              {ep.metodo} {ep.archivo}:{ep.linea} ({ep.funcion})
                            </button>
                          ))}
                        </div>
                      )}
                    </article>
                  ))}
                </div>
              );
            })()}

            {seccionMapa === "endpoints_back" && (
              resultadoMapa.endpoints_back.length > 0 ? (
                <div className="mapa-lista">
                  {resultadoMapa.endpoints_back.map((ep, idx) => (
                    <article
                      key={`${ep.archivo}-${ep.linea}-${ep.metodo}-${ep.ruta}-${idx}`}
                      className="mapa-item"
                    >
                      <div className="mapa-item-cabecera">
                        <div className="mapa-meta-fila">
                          <span className="mapa-metodo-badge">{ep.metodo}</span>
                          <code className="celda-mono">{ep.ruta}</code>
                        </div>
                        <button
                          type="button"
                          className="mapa-archivo-enlace"
                          onClick={() => void manejarAbrirArchivo(ep.archivo)}
                          title="Abrir en visor superior"
                        >
                          {ep.archivo}:{ep.linea}
                        </button>
                      </div>
                      <div className="mapa-meta-fila">
                        <span>Handler:</span>
                        <code className="celda-mono">{ep.funcion}</code>
                      </div>
                    </article>
                  ))}
                </div>
              ) : (
                <Ayuda>No se encontraron endpoints backend con el filtro actual.</Ayuda>
              )
            )}

            {seccionMapa === "front" && (
              resultadoMapa.front.length > 0 ? (
                <div className="mapa-lista">
                  {resultadoMapa.front.map((item) => (
                    <article key={item.archivo} className="mapa-item">
                      <div className="mapa-item-cabecera">
                        <button
                          type="button"
                          className="mapa-archivo-enlace"
                          onClick={() => void manejarAbrirArchivo(item.archivo)}
                          title="Abrir en visor superior"
                        >
                          {item.archivo}
                        </button>
                        <span className="etiqueta-item">
                          {item.llamadas_api.length} API · {item.imports.length} imports
                        </span>
                      </div>
                      {item.llamadas_api.length > 0 && (
                        <div className="etiqueta-lista">
                          {item.llamadas_api.map((llamada) => (
                            <span key={llamada} className="etiqueta-item">
                              {llamada}
                            </span>
                          ))}
                        </div>
                      )}
                      {item.imports.length > 0 && (
                        <div className="mapa-meta-fila">
                          <span>Imports:</span>
                          <span>
                            {item.imports.slice(0, 6).join(", ")}
                            {item.imports.length > 6
                              ? ` (+${item.imports.length - 6})`
                              : ""}
                          </span>
                        </div>
                      )}
                    </article>
                  ))}
                </div>
              ) : (
                <Ayuda>No se encontraron archivos frontend con el filtro actual.</Ayuda>
              )
            )}

            {seccionMapa === "esquemas_sql" && (
              resultadoMapa.esquemas_sql.length > 0 ? (
                <div className="mapa-lista">
                  {resultadoMapa.esquemas_sql.map((esquema, idx) => (
                    <article
                      key={`${esquema.archivo}-${esquema.linea}-${esquema.tabla}-${idx}`}
                      className="mapa-item"
                    >
                      <div className="mapa-item-cabecera">
                        <div className="mapa-meta-fila">
                          <Database size={13} />
                          <strong>{esquema.tabla}</strong>
                        </div>
                        <button
                          type="button"
                          className="mapa-archivo-enlace"
                          onClick={() => void manejarAbrirArchivo(esquema.archivo)}
                          title="Abrir en visor superior"
                        >
                          {esquema.archivo}:{esquema.linea}
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              ) : (
                <Ayuda>No se encontraron esquemas SQL con el filtro actual.</Ayuda>
              )
            )}
          </div>
        )}
      </Paso>
    </>
  );
}
