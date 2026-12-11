import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  AlertCircle,
  AlertTriangle,
  Code2,
  Copy,
  Loader2,
  RefreshCw,
  RotateCcw,
  Save,
  Search,
  ShieldCheck,
} from "lucide-react";
import {
  guardarPiezaCatalogoVivo,
  listarCatalogoVivo,
  sincronizarCatalogoVivo,
  validarCatalogoVivo,
} from "../../Base/api";
import { Aviso, Ayuda, Paso } from "../../Base/componentes";
import type {
  EstadoPiezaCatalogoVivo,
  PiezaCatalogoVivo,
  RespuestaCatalogoVivo,
  RespuestaValidarCatalogoVivo,
  TipoPiezaCatalogoVivo,
} from "../../Base/tipos";

type FiltroTipoCatalogo = "todos" | TipoPiezaCatalogoVivo;

const ESTILO_ESTADO_CATALOGO: Record<
  EstadoPiezaCatalogoVivo,
  { etiqueta: string; bg: string; fg: string; borde: string }
> = {
  sincronizado: {
    etiqueta: "sincronizado",
    bg: "color-mix(in srgb, var(--color-ok) 16%, transparent)",
    fg: "var(--color-ok-claro)",
    borde: "color-mix(in srgb, var(--color-ok) 35%, transparent)",
  },
  modificado_en_codigo: {
    etiqueta: "modificado_en_codigo",
    bg: "color-mix(in srgb, var(--color-aviso) 18%, transparent)",
    fg: "var(--color-aviso-claro)",
    borde: "color-mix(in srgb, var(--color-aviso) 40%, transparent)",
  },
  origen_inexistente: {
    etiqueta: "origen_inexistente",
    bg: "color-mix(in srgb, var(--color-peligro) 18%, transparent)",
    fg: "var(--color-peligro-claro)",
    borde: "color-mix(in srgb, var(--color-peligro) 40%, transparent)",
  },
  pendiente: {
    etiqueta: "pendiente",
    bg: "color-mix(in srgb, var(--color-info) 16%, transparent)",
    fg: "var(--color-info)",
    borde: "color-mix(in srgb, var(--color-info) 35%, transparent)",
  },
};

interface PropsCatalogoVivoPanel {
  alCambiarProyecto?: (proyecto: string | null) => void;
}

export function CatalogoVivoPanel({ alCambiarProyecto }: PropsCatalogoVivoPanel) {
  const [rutaAppCatalogo, setRutaAppCatalogo] = useState("");
  const [catalogoVivo, setCatalogoVivo] = useState<RespuestaCatalogoVivo | null>(null);
  const [validacionCatalogo, setValidacionCatalogo] =
    useState<RespuestaValidarCatalogoVivo | null>(null);
  const [cargandoCatalogo, setCargandoCatalogo] = useState(false);
  const [sincronizandoCatalogo, setSincronizandoCatalogo] = useState(false);
  const [validandoCatalogo, setValidandoCatalogo] = useState(false);
  const [errorCatalogo, setErrorCatalogo] = useState<string | null>(null);
  const [avisoCatalogo, setAvisoCatalogo] = useState<string | null>(null);
  const [filtroTipoCatalogo, setFiltroTipoCatalogo] =
    useState<FiltroTipoCatalogo>("todos");
  const [busquedaCatalogo, setBusquedaCatalogo] = useState("");
  const [piezaEditandoId, setPiezaEditandoId] = useState<string | null>(null);
  const [borradoresSnapshot, setBorradoresSnapshot] = useState<Record<string, string>>({});
  const [guardandoPiezaId, setGuardandoPiezaId] = useState<string | null>(null);

  const cargarCatalogoVivo = useCallback(async (rutaObjetivo?: string) => {
    setCargandoCatalogo(true);
    setErrorCatalogo(null);
    try {
      const res = await listarCatalogoVivo(rutaObjetivo);
      if (!res.ok) {
        setErrorCatalogo(res.error);
        return;
      }
      setCatalogoVivo(res.datos);
      alCambiarProyecto?.(res.datos.ruta_app || "Map_Coding");
    } finally {
      setCargandoCatalogo(false);
    }
  }, [alCambiarProyecto]);

  useEffect(() => {
    void cargarCatalogoVivo();
  }, [cargarCatalogoVivo]);

  async function manejarSincronizarCatalogo(evento?: FormEvent) {
    evento?.preventDefault();
    setSincronizandoCatalogo(true);
    setErrorCatalogo(null);
    setAvisoCatalogo(null);
    setValidacionCatalogo(null);
    try {
      const res = await sincronizarCatalogoVivo({
        ruta_app: rutaAppCatalogo.trim() || undefined,
      });
      if (!res.ok) {
        setErrorCatalogo(res.error);
        return;
      }
      setCatalogoVivo(res.datos);
      alCambiarProyecto?.(res.datos.ruta_app || "Map_Coding");
      setAvisoCatalogo(
        `Catalogo sincronizado (${res.datos.resumen.total} pieza(s) en ${res.datos.ruta_app || "Map_Coding"}).`
      );
    } finally {
      setSincronizandoCatalogo(false);
    }
  }

  async function manejarValidarCatalogo() {
    setValidandoCatalogo(true);
    setErrorCatalogo(null);
    setAvisoCatalogo(null);
    try {
      const res = await validarCatalogoVivo(rutaAppCatalogo.trim() || undefined);
      if (!res.ok) {
        setErrorCatalogo(res.error);
        return;
      }
      setValidacionCatalogo(res.datos);
      setCatalogoVivo({
        ok: res.datos.ok,
        ruta_app: res.datos.ruta_app,
        resumen: res.datos.resumen,
        piezas: res.datos.piezas,
      });
      alCambiarProyecto?.(res.datos.ruta_app || "Map_Coding");
      const totalHallazgos = res.datos.errores.length + res.datos.avisos.length;
      setAvisoCatalogo(
        totalHallazgos === 0
          ? "Validacion completada sin errores ni avisos."
          : `Validacion completada: ${res.datos.errores.length} error(es) y ${res.datos.avisos.length} aviso(s).`
      );
    } finally {
      setValidandoCatalogo(false);
    }
  }

  function alternarEditorSnapshot(pieza: PiezaCatalogoVivo) {
    if (piezaEditandoId === pieza.id) {
      setPiezaEditandoId(null);
      return;
    }
    setPiezaEditandoId(pieza.id);
    setBorradoresSnapshot((prev) =>
      prev[pieza.id] !== undefined ? prev : { ...prev, [pieza.id]: pieza.html_snapshot ?? "" }
    );
  }

  async function manejarGuardarPiezaCatalogo(pieza: PiezaCatalogoVivo) {
    const htmlActual = borradoresSnapshot[pieza.id] ?? pieza.html_snapshot ?? "";
    setGuardandoPiezaId(pieza.id);
    setErrorCatalogo(null);
    setAvisoCatalogo(null);
    try {
      const res = await guardarPiezaCatalogoVivo({
        id: pieza.id,
        ruta_app: rutaAppCatalogo.trim() || pieza.ruta_app || undefined,
        tipo: pieza.tipo,
        nombre: pieza.nombre,
        grupo: pieza.grupo,
        archivo_origen: pieza.archivo_origen,
        html_snapshot: htmlActual,
        variantes: pieza.variantes,
        dialogos: pieza.dialogos,
      });
      if (!res.ok) {
        setErrorCatalogo(res.error);
        return;
      }
      const piezaGuardada = res.datos.pieza;
      setBorradoresSnapshot((prev) => ({
        ...prev,
        [pieza.id]: piezaGuardada.html_snapshot ?? htmlActual,
      }));
      setCatalogoVivo((prev) => {
        if (!prev) return prev;
        const piezasActualizadas = prev.piezas.map((item) =>
          item.id === piezaGuardada.id ? piezaGuardada : item
        );
        return {
          ...prev,
          piezas: piezasActualizadas,
          resumen: {
            total: piezasActualizadas.length,
            objetos: piezasActualizadas.filter((p) => p.tipo === "objeto").length,
            pantallas: piezasActualizadas.filter((p) => p.tipo === "pantalla").length,
            sincronizados: piezasActualizadas.filter((p) => p.estado === "sincronizado").length,
            modificados: piezasActualizadas.filter((p) => p.estado === "modificado_en_codigo")
              .length,
            origen_inexistente: piezasActualizadas.filter(
              (p) => p.estado === "origen_inexistente"
            ).length,
            pendientes: piezasActualizadas.filter((p) => p.estado === "pendiente").length,
          },
        };
      });
      setAvisoCatalogo(`Pieza "${piezaGuardada.nombre}" guardada y marcada como ${piezaGuardada.estado}.`);
    } finally {
      setGuardandoPiezaId(null);
    }
  }

  async function manejarCopiarPiezaParaIA(pieza: PiezaCatalogoVivo) {
    const motivo =
      pieza.estado === "origen_inexistente"
        ? "su archivo de origen no existe en disco"
        : "su codigo origen fue modificado y el catalogo quedo desactualizado";
    const objetivo = [
      `Revisar y sincronizar pieza del Catalogo vivo (${pieza.tipo}): ${pieza.nombre}`,
      `Grupo: ${pieza.grupo || "General"}`,
      `Estado: ${pieza.estado} (${motivo})`,
      `Archivo origen: ${pieza.archivo_origen}`,
      ...(rutaAppCatalogo.trim() || pieza.ruta_app
        ? [`Proyecto: ${rutaAppCatalogo.trim() || pieza.ruta_app}`]
        : []),
      pieza.html_snapshot?.trim()
        ? `Snapshot HTML actual:\n\`\`\`html\n${pieza.html_snapshot.trim()}\n\`\`\``
        : "Snapshot HTML actual: (vacio)",
    ].join("\n");

    try {
      await navigator.clipboard.writeText(objetivo);
      setAvisoCatalogo("Copiado para Antigravity / Claude");
    } catch {
      setErrorCatalogo("No se pudo copiar al portapapeles.");
    }
  }

  const piezas = catalogoVivo?.piezas ?? [];
  const textoFiltro = busquedaCatalogo.trim().toLowerCase();
  const piezasFiltradas = piezas.filter((pieza) => {
    if (filtroTipoCatalogo !== "todos" && pieza.tipo !== filtroTipoCatalogo) {
      return false;
    }
    if (!textoFiltro) return true;
    return (
      pieza.nombre.toLowerCase().includes(textoFiltro) ||
      pieza.grupo.toLowerCase().includes(textoFiltro) ||
      pieza.archivo_origen.toLowerCase().includes(textoFiltro) ||
      pieza.estado.toLowerCase().includes(textoFiltro)
    );
  });

  return (
    <div className="e-7e970f">
      <Paso
        numero={1}
        titulo="Catalogo vivo sincronizado con origen"
        ayuda="Sincroniza objetos y pantallas desde el codigo fuente, valida cambios respecto al hash guardado y actualiza snapshots HTML."
      >
        <form
          onSubmit={(e) => void manejarSincronizarCatalogo(e)}
          className="e-e28814"
        >
          <label className="campo-grupo e-766b48">
            <span className="campo-etiqueta">ruta_app (opcional, vacio = Map_Coding)</span>
            <input
              type="text"
              className="campo-entrada"
              value={rutaAppCatalogo}
              onChange={(e) => setRutaAppCatalogo(e.target.value)}
              placeholder="Vacio = Map_Coding (ej. C:\Proyectos\MiApp)"
            />
          </label>

          <button
            type="submit"
            className="boton-primario"
            disabled={sincronizandoCatalogo || cargandoCatalogo}
          >
            {sincronizandoCatalogo ? (
              <>
                <Loader2 size={15} className="icono-girando" />
                <span>Sincronizando…</span>
              </>
            ) : (
              <>
                <RefreshCw size={15} />
                <span>Sincronizar</span>
              </>
            )}
          </button>

          <button
            type="button"
            className="boton-secundario"
            disabled={validandoCatalogo || cargandoCatalogo}
            onClick={() => void manejarValidarCatalogo()}
          >
            {validandoCatalogo ? (
              <>
                <Loader2 size={15} className="icono-girando" />
                <span>Validando…</span>
              </>
            ) : (
              <>
                <ShieldCheck size={15} />
                <span>Validar cambios</span>
              </>
            )}
          </button>

          <button
            type="button"
            className="boton-secundario"
            disabled={cargandoCatalogo}
            onClick={() => void cargarCatalogoVivo(rutaAppCatalogo.trim() || undefined)}
            title="Recargar catalogo guardado"
            aria-label="Recargar catalogo guardado"
          >
            {cargandoCatalogo ? (
              <Loader2 size={15} className="icono-girando" />
            ) : (
              <RotateCcw size={15} />
            )}
          </button>
        </form>

        {errorCatalogo && (
          <div className="e-d2c171">
            <Aviso tipo="alerta">{errorCatalogo}</Aviso>
          </div>
        )}
        {avisoCatalogo && !errorCatalogo && (
          <div className="e-d2c171">
            <Aviso tipo="exito">{avisoCatalogo}</Aviso>
          </div>
        )}

        {catalogoVivo && (
          <div
            className="e-d33c40"
          >
            {[
              { etiqueta: "Total", valor: catalogoVivo.resumen.total, color: "var(--color-gris-claro)" },
              { etiqueta: "Objetos", valor: catalogoVivo.resumen.objetos, color: "var(--color-acento-suave)" },
              { etiqueta: "Pantallas", valor: catalogoVivo.resumen.pantallas, color: "var(--color-lavanda)" },
              {
                etiqueta: "Sincronizados",
                valor: catalogoVivo.resumen.sincronizados,
                color: "var(--color-ok-claro)",
              },
              {
                etiqueta: "Modificados",
                valor: catalogoVivo.resumen.modificados,
                color: "var(--color-aviso-claro)",
              },
              {
                etiqueta: "Origen inexistente",
                valor: catalogoVivo.resumen.origen_inexistente,
                color: "var(--color-peligro-claro)",
              },
              ...(catalogoVivo.resumen.pendientes > 0
                ? [
                    {
                      etiqueta: "Pendientes",
                      valor: catalogoVivo.resumen.pendientes,
                      color: "var(--color-info)",
                    },
                  ]
                : []),
            ].map((metrica) => (
              <div
                key={metrica.etiqueta}
                className="e-b290c1"
              >
                <span className="e-17d2ca">{metrica.etiqueta}</span>
                <strong style={{ fontSize: "20px", color: metrica.color }}>
                  {metrica.valor}
                </strong>
              </div>
            ))}
          </div>
        )}

        {validacionCatalogo &&
          (validacionCatalogo.errores.length > 0 ||
            validacionCatalogo.avisos.length > 0 ||
            validacionCatalogo.cambios.length > 0) && (
            <div className="e-8982b1">
              {validacionCatalogo.errores.length > 0 && (
                <div
                  role="alert"
                  className="e-96b004"
                >
                  <strong
                    className="e-fc4b46"
                  >
                    <AlertCircle size={15} />
                    Errores de validacion ({validacionCatalogo.errores.length})
                  </strong>
                  <ul className="e-b7adf6">
                    {validacionCatalogo.errores.map((err, idx) => (
                      <li key={`err-${idx}`}>{err}</li>
                    ))}
                  </ul>
                </div>
              )}

              {validacionCatalogo.avisos.length > 0 && (
                <div
                  role="status"
                  className="e-0c888d"
                >
                  <strong
                    className="e-457c4e"
                  >
                    <AlertTriangle size={15} />
                    Avisos de validacion ({validacionCatalogo.avisos.length})
                  </strong>
                  <ul className="e-b7adf6">
                    {validacionCatalogo.avisos.map((av, idx) => (
                      <li key={`av-${idx}`}>{av}</li>
                    ))}
                  </ul>
                </div>
              )}

              {validacionCatalogo.cambios.length > 0 && (
                <div
                  className="e-5fba70"
                >
                  <strong>Cambios detectados ({validacionCatalogo.cambios.length})</strong>
                  <div className="e-fae00d">
                    {validacionCatalogo.cambios.map((cambio) => (
                      <div
                        key={`${cambio.id}-${cambio.estado}`}
                        className="e-ee48c4"
                      >
                        <span>
                          <strong>{cambio.nombre}</strong> — <code>{cambio.archivo_origen}</code>
                        </span>
                        <span className="e-f6411e">{cambio.estado}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
      </Paso>

      <Paso
        numero={2}
        titulo="Piezas del catalogo"
        ayuda="Filtra por tipo o texto, edita el html_snapshot para resincronizar o envia piezas modificadas/rotas al Chat."
      >
        <div
          className="e-bc6797"
        >
          <div className="grupo-chips" role="group" aria-label="Filtrar piezas por tipo">
            {(
              [
                { id: "todos", etiqueta: "Todos" },
                { id: "objeto", etiqueta: "Objetos" },
                { id: "pantalla", etiqueta: "Pantallas" },
              ] as Array<{ id: FiltroTipoCatalogo; etiqueta: string }>
            ).map((opcion) => (
              <button
                key={opcion.id}
                type="button"
                className={`chip-formato ${filtroTipoCatalogo === opcion.id ? "activo" : ""}`}
                onClick={() => setFiltroTipoCatalogo(opcion.id)}
              >
                {opcion.etiqueta}
              </button>
            ))}
          </div>

          <label
      className="campo-grupo e-514c20"
      
     >
            <span className="campo-etiqueta e-6bf231">
              <Search size={13} />
              Buscar por nombre, grupo o archivo
            </span>
            <input
              type="search"
              className="campo-entrada"
              value={busquedaCatalogo}
              onChange={(e) => setBusquedaCatalogo(e.target.value)}
              placeholder="Ej. ComponentesUi, boton, Frontend…"
            />
          </label>
        </div>

        {cargandoCatalogo && !catalogoVivo ? (
          <Ayuda>
            <span className="e-48a19c">
              <Loader2 size={15} className="icono-girando" />
              Cargando catalogo vivo…
            </span>
          </Ayuda>
        ) : piezas.length === 0 ? (
          <Ayuda>
            No hay piezas registradas todavia. Pulsa <strong>Sincronizar</strong> para
            descubrir objetos y pantallas desde el codigo origen.
          </Ayuda>
        ) : piezasFiltradas.length === 0 ? (
          <Ayuda>
            Ninguna pieza coincide con el filtro actual ({filtroTipoCatalogo}
            {textoFiltro ? ` · "${busquedaCatalogo.trim()}"` : ""}).
          </Ayuda>
        ) : (
          <div className="e-6788b4">
            {piezasFiltradas.map((pieza) => {
              const estiloEstado =
                ESTILO_ESTADO_CATALOGO[pieza.estado] ?? ESTILO_ESTADO_CATALOGO.pendiente;
              const estaEditando = piezaEditandoId === pieza.id;
              const estaGuardando = guardandoPiezaId === pieza.id;
              const requiereAtencion =
                pieza.estado === "modificado_en_codigo" ||
                pieza.estado === "origen_inexistente";
              const borradorActual =
                borradoresSnapshot[pieza.id] ?? pieza.html_snapshot ?? "";

              return (
                <article
                  key={pieza.id}
                  style={{
                    display: "grid",
                    gap: "10px",
                    padding: "14px",
                    borderRadius: "10px",
                    border: `1px solid ${
                      requiereAtencion
                        ? estiloEstado.borde
                        : "color-mix(in srgb, var(--color-pizarra) 24%, transparent)"
                    }`,
                    backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 45%, transparent)",
                  }}
                >
                  <div
                    className="e-713085"
                  >
                    <div
                      className="e-3b1d95"
                    >
                      <strong className="e-433de3">{pieza.nombre}</strong>
                      <span
                        className="e-9f250a"
                      >
                        {pieza.tipo}
                      </span>
                      <span
                        style={{
                          padding: "2px 9px",
                          borderRadius: "999px",
                          fontSize: "11px",
                          fontWeight: 600,
                          backgroundColor: estiloEstado.bg,
                          color: estiloEstado.fg,
                          border: `1px solid ${estiloEstado.borde}`,
                        }}
                      >
                        {estiloEstado.etiqueta}
                      </span>
                      {pieza.grupo && (
                        <span className="e-13ee06">
                          Grupo: <strong>{pieza.grupo}</strong>
                        </span>
                      )}
                    </div>

                    <div className="e-c21c70">
                      <button
            type="button"
            className="boton-secundario e-9d57d8"
            onClick={() => alternarEditorSnapshot(pieza)}
            
           >
                        <Code2 size={14} />
                        <span>{estaEditando ? "Ocultar snapshot" : "Editar snapshot"}</span>
                      </button>

                      {requiereAtencion && (
                        <button
             type="button"
             className="boton-primario e-9d57d8"
             onClick={() => void manejarCopiarPiezaParaIA(pieza)}
             
            >
                          <Copy size={14} />
                          <span>Copiar contexto para IA</span>
                        </button>
                      )}
                    </div>
                  </div>

                  <div
                    className="e-d87f61"
                  >
                    <code
                      className="e-a6492c"
                    >
                      {pieza.archivo_origen}
                    </code>
                    {pieza.actualizado_en && (
                      <span className="e-e12d8f">
                        Actualizado: {pieza.actualizado_en}
                      </span>
                    )}
                  </div>

                  {estaEditando && (
                    <div
                      className="e-51e531"
                    >
                      <label className="campo-grupo e-116966">
                        <span className="campo-etiqueta">html_snapshot</span>
                        <textarea
             className="campo-entrada e-d90b65"
             rows={6}
             value={borradorActual}
             onChange={(e) =>
              setBorradoresSnapshot((prev) => ({
               ...prev,
               [pieza.id]: e.target.value,
              }))
             }
             placeholder="<div>Snapshot HTML de la pieza…</div>"
             
            />
                      </label>

                      <div
                        className="e-82e6b3"
                      >
                        <button
                          type="button"
                          className="boton-secundario"
                          onClick={() => setPiezaEditandoId(null)}
                          disabled={estaGuardando}
                        >
                          Cancelar
                        </button>
                        <button
                          type="button"
                          className="boton-primario"
                          disabled={estaGuardando}
                          onClick={() => void manejarGuardarPiezaCatalogo(pieza)}
                        >
                          {estaGuardando ? (
                            <>
                              <Loader2 size={14} className="icono-girando" />
                              <span>Guardando…</span>
                            </>
                          ) : (
                            <>
                              <Save size={14} />
                              <span>Guardar y marcar sincronizado</span>
                            </>
                          )}
                        </button>
                      </div>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )}
      </Paso>
    </div>
  );
}
