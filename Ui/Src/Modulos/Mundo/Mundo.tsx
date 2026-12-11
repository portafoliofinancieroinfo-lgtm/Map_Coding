import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Compass,
  FileText,
  Lightbulb,
  RefreshCw,
  Scale,
  Trash2,
  ClipboardCheck,
} from "lucide-react";
import { BloqueoModoIa } from "../../Base/BloqueoModoIa";
import {
  eliminarRegistroMundo,
  listarMundo,
  obtenerResumenMundo,
} from "../../Base/api";
import { Aviso } from "../../Base/componentes";
import { PropuestasPisaPanel } from "./PropuestasPisaPanel";
import type {
  EstadoIa,
  MundoDecision,
  MundoDocumento,
  MundoHallazgo,
  MundoPropuesta,
  MundoReferente,
  MundoResumen,
  TipoRegistroMundo,
} from "../../Base/tipos";

type RegistroMundo =
  | MundoReferente
  | MundoDocumento
  | MundoHallazgo
  | MundoDecision
  | MundoPropuesta;

const PESTANAS_MUNDO: Array<{
  id: TipoRegistroMundo;
  etiqueta: string;
  icono: typeof Compass;
}> = [
  { id: "referentes", etiqueta: "Referentes", icono: Compass },
  { id: "documentos", etiqueta: "Documentos", icono: FileText },
  { id: "hallazgos", etiqueta: "Hallazgos", icono: AlertTriangle },
  { id: "decisiones", etiqueta: "Decisiones", icono: Scale },
  { id: "propuestas", etiqueta: "Propuestas", icono: Lightbulb },
];

const RESUMEN_INICIAL: MundoResumen = {
  referentes: 0,
  documentos: 0,
  hallazgos_abiertos: 0,
  decisiones: 0,
  propuestas: 0,
};

function formatearFecha(valor?: string): string {
  if (!valor) return "";
  const fecha = new Date(valor);
  if (Number.isNaN(fecha.getTime())) return valor;
  return fecha.toLocaleString("es-ES", {
    dateStyle: "short",
    timeStyle: "short",
  });
}

function tituloRegistro(tipo: TipoRegistroMundo, item: RegistroMundo): string {
  if (tipo === "referentes") {
    return (item as MundoReferente).nombre || `Referente #${item.id}`;
  }
  return (item as Exclude<RegistroMundo, MundoReferente>).titulo || `Registro #${item.id}`;
}

function detalleRegistro(tipo: TipoRegistroMundo, item: RegistroMundo): string {
  switch (tipo) {
    case "referentes": {
      const ref = item as MundoReferente;
      return ref.descripcion || ref.resumen || ref.origen || "";
    }
    case "documentos": {
      const doc = item as MundoDocumento;
      return doc.resumen || doc.contenido || doc.ruta || "";
    }
    case "hallazgos": {
      const hal = item as MundoHallazgo;
      return hal.detalle || hal.archivo || "";
    }
    case "decisiones": {
      const dec = item as MundoDecision;
      return dec.decision || dec.contexto || dec.consecuencias || "";
    }
    case "propuestas": {
      const prop = item as MundoPropuesta;
      return prop.objetivo || prop.detalle || prop.alcance || "";
    }
  }
}

function metadatosRegistro(tipo: TipoRegistroMundo, item: RegistroMundo): string[] {
  const etiquetas: string[] = [];
  if (tipo === "referentes") {
    const ref = item as MundoReferente;
    if (ref.tipo) etiquetas.push(ref.tipo);
    if (ref.origen) etiquetas.push(ref.origen);
    if (Array.isArray(ref.etiquetas)) {
      etiquetas.push(...ref.etiquetas.slice(0, 3));
    }
  } else if (tipo === "documentos") {
    const doc = item as MundoDocumento;
    if (doc.tipo) etiquetas.push(doc.tipo);
    if (doc.estado) etiquetas.push(doc.estado);
    if (doc.ruta) etiquetas.push(doc.ruta);
  } else if (tipo === "hallazgos") {
    const hal = item as MundoHallazgo;
    if (hal.severidad) etiquetas.push(`Severidad: ${hal.severidad}`);
    if (hal.estado) etiquetas.push(hal.estado);
    if (hal.categoria) etiquetas.push(hal.categoria);
    if (hal.archivo) etiquetas.push(hal.archivo);
  } else if (tipo === "decisiones") {
    const dec = item as MundoDecision;
    if (dec.estado) etiquetas.push(dec.estado);
  } else if (tipo === "propuestas") {
    const prop = item as MundoPropuesta;
    if (prop.prioridad) etiquetas.push(`Prioridad: ${prop.prioridad}`);
    if (prop.estado) etiquetas.push(prop.estado);
    if (prop.alcance) etiquetas.push(prop.alcance);
  }
  return etiquetas;
}

export function Mundo({
  rutaApp = "",
  estadoIa = { conectada: false, clientes: [] },
}: {
  rutaApp: string;
  estadoIa: EstadoIa;
}) {
  const [tabActiva, setTabActiva] = useState<TipoRegistroMundo>("referentes");
  const [resumen, setResumen] = useState<MundoResumen>(RESUMEN_INICIAL);
  const [registros, setRegistros] = useState<RegistroMundo[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [confirmandoId, setConfirmandoId] = useState<number | null>(null);
  const [eliminandoId, setEliminandoId] = useState<number | null>(null);
  const [verPropuestasPisa, setVerPropuestasPisa] = useState(false);

  const proyectoActivo = rutaApp.trim() || undefined;

  const cargarMundo = useCallback(
    async (tipo: TipoRegistroMundo) => {
      setCargando(true);
      setError(null);
      setConfirmandoId(null);
      try {
        const [resResumen, resLista] = await Promise.all([
          obtenerResumenMundo(proyectoActivo),
          listarMundo<RegistroMundo>(tipo, proyectoActivo),
        ]);
        if (resResumen.ok) {
          setResumen(resResumen.datos);
        } else {
          setError(resResumen.error);
        }
        if (resLista.ok) {
          setRegistros(resLista.datos);
        } else {
          setRegistros([]);
          setError((prev) => prev ?? resLista.error);
        }
      } finally {
        setCargando(false);
      }
    },
    [proyectoActivo]
  );

  useEffect(() => {
    void cargarMundo(tabActiva);
  }, [cargarMundo, tabActiva]);

  async function manejarEliminar(id: number) {
    setEliminandoId(id);
    setError(null);
    try {
      const res = await eliminarRegistroMundo(tabActiva, id, proyectoActivo);
      if (!res.ok) {
        setError(res.error);
        return;
      }
      setRegistros((prev) => prev.filter((item) => item.id !== id));
      setConfirmandoId(null);
      const resResumen = await obtenerResumenMundo(proyectoActivo);
      if (resResumen.ok) {
        setResumen(resResumen.datos);
      }
    } finally {
      setEliminandoId(null);
    }
  }

  const tarjetasConteo: Array<{
    clave: string;
    etiqueta: string;
    valor: number;
    tab: TipoRegistroMundo;
  }> = [
    { clave: "referentes", etiqueta: "Referentes", valor: resumen.referentes, tab: "referentes" },
    { clave: "documentos", etiqueta: "Documentos", valor: resumen.documentos, tab: "documentos" },
    {
      clave: "hallazgos",
      etiqueta: "Hallazgos abiertos",
      valor: resumen.hallazgos_abiertos,
      tab: "hallazgos",
    },
    { clave: "decisiones", etiqueta: "Decisiones", valor: resumen.decisiones, tab: "decisiones" },
    { clave: "propuestas", etiqueta: "Propuestas", valor: resumen.propuestas, tab: "propuestas" },
  ];

  const pestanaInfo =
    PESTANAS_MUNDO.find((item) => item.id === tabActiva) ?? PESTANAS_MUNDO[0];

  return (
    <div className="mundo-contenedor">
      {!estadoIa.conectada && (
        <div className="mundo-banner-ia">
          <BloqueoModoIa estado={estadoIa} />
          <p className="mundo-nota-lectura">
            <BookOpen size={14} aria-hidden="true" />
            <span>
              Modo solo lectura activo: puedes consultar el historial guardado del proyecto mientras conectas la IA.
            </span>
          </p>
        </div>
      )}

      <div className="mundo-barra-superior">
        <div className="mundo-proyecto-info">
          <span className="mundo-proyecto-etiqueta">Proyecto activo</span>
          <code className="mundo-proyecto-ruta">
            {resumen.proyecto || proyectoActivo || "Workspace actual"}
          </code>
        </div>
        <button
          type="button"
          className="boton-secundario"
          disabled={cargando}
          onClick={() => void cargarMundo(tabActiva)}
        >
          <RefreshCw size={14} />
          <span>{cargando ? "Actualizando…" : "Actualizar"}</span>
        </button>
      </div>

      <div className="mundo-resumen-grid" role="region" aria-label="Resumen de Mundo">
        {tarjetasConteo.map((tarjeta) => (
          <button
            key={tarjeta.clave}
            type="button"
            className={`mundo-tarjeta-conteo ${tabActiva === tarjeta.tab ? "activa" : ""}`}
            onClick={() => {
              setVerPropuestasPisa(false);
              setTabActiva(tarjeta.tab);
            }}
          >
            <span className="mundo-conteo-valor">{tarjeta.valor}</span>
            <span className="mundo-conteo-etiqueta">{tarjeta.etiqueta}</span>
          </button>
        ))}
      </div>

      <div className="grupo-chips mundo-tabs" role="tablist" aria-label="Categorias de Mundo">
        {PESTANAS_MUNDO.map((tab) => {
          const Icono = tab.icono;
          const activa = !verPropuestasPisa && tabActiva === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={activa}
              className={`chip-formato ${activa ? "activo" : ""}`}
              onClick={() => {
                setVerPropuestasPisa(false);
                setTabActiva(tab.id);
              }}
            >
              <Icono size={14} aria-hidden="true" />
              <span>{tab.etiqueta}</span>
            </button>
          );
        })}
        <button
          type="button"
          role="tab"
          aria-selected={verPropuestasPisa}
          className={`chip-formato ${verPropuestasPisa ? "activo" : ""}`}
          onClick={() => setVerPropuestasPisa(true)}
        >
          <ClipboardCheck size={14} aria-hidden="true" />
          <span>Propuestas PISA</span>
        </button>
      </div>

      {error && <Aviso tipo="alerta">{error}</Aviso>}

      {verPropuestasPisa && <PropuestasPisaPanel rutaApp={rutaApp} />}

      {!verPropuestasPisa && (
      <section className="mundo-lista-panel" aria-label={pestanaInfo.etiqueta}>
        {cargando ? (
          <p className="mundo-estado-vacio">Cargando {pestanaInfo.etiqueta.toLowerCase()}…</p>
        ) : registros.length === 0 ? (
          <p className="mundo-estado-vacio">
            No hay {pestanaInfo.etiqueta.toLowerCase()} registrados para este proyecto.
          </p>
        ) : (
          <div className="mundo-lista">
            {registros.map((item) => {
              const titulo = tituloRegistro(tabActiva, item);
              const detalle = detalleRegistro(tabActiva, item);
              const metas = metadatosRegistro(tabActiva, item);
              const fecha = formatearFecha(item.actualizado_en ?? item.creado_en);
              const confirmando = confirmandoId === item.id;
              const eliminando = eliminandoId === item.id;

              return (
                <article key={item.id} className="mundo-registro-tarjeta">
                  <div className="mundo-registro-cabecera">
                    <div className="mundo-registro-titular">
                      <h3 className="mundo-registro-titulo">{titulo}</h3>
                      {fecha && <span className="mundo-registro-fecha">{fecha}</span>}
                    </div>

                    <div className="mundo-registro-acciones">
                      {confirmando ? (
                        <>
                          <button
                            type="button"
                            className="mundo-boton-peligro mundo-boton-compacto"
                            disabled={eliminando}
                            onClick={() => void manejarEliminar(item.id)}
                          >
                            {eliminando ? "Eliminando…" : "Confirmar"}
                          </button>
                          <button
                            type="button"
                            className="boton-secundario mundo-boton-compacto"
                            disabled={eliminando}
                            onClick={() => setConfirmandoId(null)}
                          >
                            Cancelar
                          </button>
                        </>
                      ) : (
                        <button
                          type="button"
                          className="boton-secundario mundo-boton-compacto"
                          aria-label={`Eliminar ${titulo}`}
                          onClick={() => setConfirmandoId(item.id)}
                        >
                          <Trash2 size={13} aria-hidden="true" />
                          <span>Eliminar</span>
                        </button>
                      )}
                    </div>
                  </div>

                  {detalle && <p className="mundo-registro-detalle">{detalle}</p>}

                  {metas.length > 0 && (
                    <div className="mundo-registro-metas">
                      {metas.map((meta, indice) => (
                        <span key={`${item.id}-meta-${indice}`} className="mundo-meta-pildora">
                          {meta}
                        </span>
                      ))}
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )}
      </section>
      )}
    </div>
  );
}
