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
    <div style={{ display: "grid", gap: "16px" }}>
      <Paso
        numero={1}
        titulo="Catalogo vivo sincronizado con origen"
        ayuda="Sincroniza objetos y pantallas desde el codigo fuente, valida cambios respecto al hash guardado y actualiza snapshots HTML."
      >
        <form
          onSubmit={(e) => void manejarSincronizarCatalogo(e)}
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: "10px",
            alignItems: "flex-end",
          }}
        >
          <label className="campo-grupo" style={{ flex: "1 1 260px", margin: 0 }}>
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
          <div style={{ marginTop: "10px" }}>
            <Aviso tipo="alerta">{errorCatalogo}</Aviso>
          </div>
        )}
        {avisoCatalogo && !errorCatalogo && (
          <div style={{ marginTop: "10px" }}>
            <Aviso tipo="exito">{avisoCatalogo}</Aviso>
          </div>
        )}

        {catalogoVivo && (
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))",
              gap: "10px",
              marginTop: "14px",
            }}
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
                style={{
                  padding: "10px 12px",
                  borderRadius: "10px",
                  border: "1px solid color-mix(in srgb, var(--color-pizarra) 22%, transparent)",
                  backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 45%, transparent)",
                  display: "grid",
                  gap: "2px",
                }}
              >
                <span style={{ fontSize: "11px", opacity: 0.74 }}>{metrica.etiqueta}</span>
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
            <div style={{ display: "grid", gap: "10px", marginTop: "14px" }}>
              {validacionCatalogo.errores.length > 0 && (
                <div
                  role="alert"
                  style={{
                    padding: "12px",
                    borderRadius: "10px",
                    border: "1px solid color-mix(in srgb, var(--color-peligro) 45%, transparent)",
                    backgroundColor: "color-mix(in srgb, var(--color-peligro) 12%, transparent)",
                    display: "grid",
                    gap: "6px",
                  }}
                >
                  <strong
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: "6px",
                      fontSize: "13px",
                      color: "var(--color-peligro-pastel)",
                    }}
                  >
                    <AlertCircle size={15} />
                    Errores de validacion ({validacionCatalogo.errores.length})
                  </strong>
                  <ul style={{ margin: 0, paddingLeft: "18px", fontSize: "12px" }}>
                    {validacionCatalogo.errores.map((err, idx) => (
                      <li key={`err-${idx}`}>{err}</li>
                    ))}
                  </ul>
                </div>
              )}

              {validacionCatalogo.avisos.length > 0 && (
                <div
                  role="status"
                  style={{
                    padding: "12px",
                    borderRadius: "10px",
                    border: "1px solid color-mix(in srgb, var(--color-aviso) 45%, transparent)",
                    backgroundColor: "color-mix(in srgb, var(--color-aviso) 12%, transparent)",
                    display: "grid",
                    gap: "6px",
                  }}
                >
                  <strong
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: "6px",
                      fontSize: "13px",
                      color: "var(--color-aviso-pastel)",
                    }}
                  >
                    <AlertTriangle size={15} />
                    Avisos de validacion ({validacionCatalogo.avisos.length})
                  </strong>
                  <ul style={{ margin: 0, paddingLeft: "18px", fontSize: "12px" }}>
                    {validacionCatalogo.avisos.map((av, idx) => (
                      <li key={`av-${idx}`}>{av}</li>
                    ))}
                  </ul>
                </div>
              )}

              {validacionCatalogo.cambios.length > 0 && (
                <div
                  style={{
                    padding: "10px 12px",
                    borderRadius: "10px",
                    border: "1px solid color-mix(in srgb, var(--color-pizarra) 24%, transparent)",
                    backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 45%, transparent)",
                    display: "grid",
                    gap: "6px",
                    fontSize: "12px",
                  }}
                >
                  <strong>Cambios detectados ({validacionCatalogo.cambios.length})</strong>
                  <div style={{ display: "grid", gap: "4px" }}>
                    {validacionCatalogo.cambios.map((cambio) => (
                      <div
                        key={`${cambio.id}-${cambio.estado}`}
                        style={{
                          display: "flex",
                          flexWrap: "wrap",
                          alignItems: "center",
                          justifyContent: "space-between",
                          gap: "8px",
                        }}
                      >
                        <span>
                          <strong>{cambio.nombre}</strong> — <code>{cambio.archivo_origen}</code>
                        </span>
                        <span style={{ opacity: 0.85 }}>{cambio.estado}</span>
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
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "12px",
            marginBottom: "14px",
          }}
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
            className="campo-grupo"
            style={{
              flex: "1 1 240px",
              maxWidth: "360px",
              margin: 0,
              position: "relative",
            }}
          >
            <span className="campo-etiqueta" style={{ display: "inline-flex", gap: "6px" }}>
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
            <span style={{ display: "inline-flex", alignItems: "center", gap: "8px" }}>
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
          <div style={{ display: "grid", gap: "12px" }}>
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
                    style={{
                      display: "flex",
                      flexWrap: "wrap",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: "10px",
                    }}
                  >
                    <div
                      style={{
                        display: "flex",
                        flexWrap: "wrap",
                        alignItems: "center",
                        gap: "8px",
                        minWidth: 0,
                      }}
                    >
                      <strong style={{ fontSize: "14px" }}>{pieza.nombre}</strong>
                      <span
                        style={{
                          padding: "2px 8px",
                          borderRadius: "999px",
                          fontSize: "11px",
                          fontWeight: 600,
                          textTransform: "uppercase",
                          backgroundColor: "color-mix(in srgb, var(--color-pizarra) 16%, transparent)",
                          color: "var(--color-texto-frio)",
                        }}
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
                        <span style={{ fontSize: "12px", opacity: 0.78 }}>
                          Grupo: <strong>{pieza.grupo}</strong>
                        </span>
                      )}
                    </div>

                    <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
                      <button
                        type="button"
                        className="boton-secundario"
                        onClick={() => alternarEditorSnapshot(pieza)}
                        style={{ padding: "6px 10px", fontSize: "12px" }}
                      >
                        <Code2 size={14} />
                        <span>{estaEditando ? "Ocultar snapshot" : "Editar snapshot"}</span>
                      </button>

                      {requiereAtencion && (
                        <button
                          type="button"
                          className="boton-primario"
                          onClick={() => void manejarCopiarPiezaParaIA(pieza)}
                          style={{ padding: "6px 10px", fontSize: "12px" }}
                        >
                          <Copy size={14} />
                          <span>Copiar contexto para IA</span>
                        </button>
                      )}
                    </div>
                  </div>

                  <div
                    style={{
                      display: "flex",
                      flexWrap: "wrap",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: "8px",
                      fontSize: "12px",
                      opacity: 0.84,
                    }}
                  >
                    <code
                      style={{
                        wordBreak: "break-all",
                        padding: "3px 7px",
                        borderRadius: "6px",
                        backgroundColor: "color-mix(in srgb, var(--color-fondo-profundo) 65%, transparent)",
                      }}
                    >
                      {pieza.archivo_origen}
                    </code>
                    {pieza.actualizado_en && (
                      <span style={{ fontSize: "11px", opacity: 0.72 }}>
                        Actualizado: {pieza.actualizado_en}
                      </span>
                    )}
                  </div>

                  {estaEditando && (
                    <div
                      style={{
                        display: "grid",
                        gap: "10px",
                        paddingTop: "8px",
                        borderTop: "1px solid color-mix(in srgb, var(--color-pizarra) 18%, transparent)",
                      }}
                    >
                      <label className="campo-grupo" style={{ margin: 0 }}>
                        <span className="campo-etiqueta">html_snapshot</span>
                        <textarea
                          className="campo-entrada"
                          rows={6}
                          value={borradorActual}
                          onChange={(e) =>
                            setBorradoresSnapshot((prev) => ({
                              ...prev,
                              [pieza.id]: e.target.value,
                            }))
                          }
                          placeholder="<div>Snapshot HTML de la pieza…</div>"
                          style={{
                            fontFamily: "monospace",
                            fontSize: "12px",
                            lineHeight: 1.45,
                          }}
                        />
                      </label>

                      <div
                        style={{
                          display: "flex",
                          flexWrap: "wrap",
                          justifyContent: "flex-end",
                          gap: "8px",
                        }}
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
