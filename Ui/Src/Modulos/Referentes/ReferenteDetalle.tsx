import {
  ArrowLeft,
  Check,
  Circle,
  ExternalLink,
  LayoutTemplate,
  Loader2,
  Sparkles,
  Star,
  Trash2,
} from "lucide-react";
import { Aviso, Ayuda } from "../../Base/componentes";
import type { ReferenteWeb } from "../../Base/tipos";
import { ComponentesUi } from "../Frontend/ComponentesUi";
import { LandingsUi } from "../Frontend/LandingsUi";
import { TemplatesExtraidas } from "../Frontend/TemplatesExtraidas";
import { TokensUi } from "../Frontend/TokensUi";
import {
  CONTEXTOS_APP,
  etiquetaContexto,
  obtenerMetricasReferente,
  PESTANAS_DETALLE,
  type EstadoPlantillaTarjeta,
  type TabDetalle,
} from "./ReferentesTipos";

interface PropsReferenteDetalle {
  referenteActivo: ReferenteWeb;
  tabDetalle: TabDetalle;
  setTabDetalle: (tab: TabDetalle) => void;
  errorAnalisisPorId: Record<number, string>;
  analizandoId: number | null;
  creandoPlantillaId: number | null;
  guardandoId: number | null;
  eliminandoId: number | null;
  estadoPlantilla?: EstadoPlantillaTarjeta;
  puedeGenerarPlantilla: boolean;
  puedeEliminar: boolean;
  onVolver: () => void;
  onGuardar: (ref: ReferenteWeb) => void;
  onAnalisis: (id: number) => void;
  onEliminar: (id: number) => void;
  onCambiarContexto: (ref: ReferenteWeb, nuevoContexto: string) => void;
  onCrearPlantilla: (id: number) => void;
}

export function ReferenteDetalle({
  referenteActivo,
  tabDetalle,
  setTabDetalle,
  errorAnalisisPorId,
  analizandoId,
  creandoPlantillaId,
  guardandoId,
  eliminandoId,
  estadoPlantilla,
  puedeGenerarPlantilla,
  puedeEliminar,
  onVolver,
  onGuardar,
  onAnalisis,
  onEliminar,
  onCambiarContexto,
  onCrearPlantilla,
}: PropsReferenteDetalle) {
  const {
    colores,
    fuentes,
    patrones,
    etiquetas,
    falloAnalisis,
    hayError,
    analizado,
    esUrl,
    resumen,
  } = obtenerMetricasReferente(referenteActivo, errorAnalisisPorId);
  const analizando = analizandoId === referenteActivo.id;
  const creando = creandoPlantillaId === referenteActivo.id;
  const guardando = guardandoId === referenteActivo.id;
  const eliminadoOcupado = eliminandoId === referenteActivo.id;
  const ocupado = analizando || creando;

  return (
    <div className="ref-detalle">
      <div>
        <button
          type="button"
          className="boton-secundario"
          onClick={onVolver}
        >
          <ArrowLeft size={14} />
          <span>Volver a las tarjetas</span>
        </button>
      </div>

      <header className="ref-detalle-cabecera">
        <div className="ref-detalle-info">
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <h2 className="ref-detalle-titulo">{referenteActivo.nombre}</h2>
            <span className="etiqueta-item">
              {etiquetaContexto(referenteActivo.contexto_app)}
            </span>
            {referenteActivo.scorecard && (
              <span className="etiqueta-item">
                Scorecard: {referenteActivo.scorecard.puntaje}/100
              </span>
            )}
          </div>
          {esUrl ? (
            <a
              href={referenteActivo.origen}
              target="_blank"
              rel="noreferrer"
              className="ayuda-campo"
              style={{ display: "inline-flex", alignItems: "center", gap: 4, wordBreak: "break-all" }}
            >
              <span>{referenteActivo.origen}</span>
              <ExternalLink size={12} />
            </a>
          ) : (
            <p className="ayuda-campo" style={{ wordBreak: "break-all" }}>
              {referenteActivo.origen}
            </p>
          )}
        </div>

        <div className="ref-acciones" style={{ marginTop: 0 }}>
          <button
            type="button"
            className="boton-secundario"
            disabled={guardando}
            aria-label="Favorito"
            title="Favorito"
            onClick={() => onGuardar(referenteActivo)}
          >
            <Star size={14} fill={referenteActivo.guardado ? "currentColor" : "none"} />
            <span>{referenteActivo.guardado ? "Favorito" : "Marcar favorito"}</span>
          </button>
          <button
            type="button"
            className="boton-secundario"
            disabled={ocupado}
            onClick={() => onAnalisis(referenteActivo.id)}
          >
            {analizando ? <Loader2 size={14} /> : <Sparkles size={14} color="var(--color-rosa)" />}
            <span>{analizando ? "Analizando…" : analizado ? "Re-analizar" : "Analizar"}</span>
          </button>
          {puedeEliminar && (
            <button
              type="button"
              className="boton-secundario"
              disabled={ocupado || eliminadoOcupado}
              aria-label={`Eliminar ${referenteActivo.nombre}`}
              title="Eliminar referente"
              onClick={() => onEliminar(referenteActivo.id)}
            >
              {eliminadoOcupado ? <Loader2 size={14} /> : <Trash2 size={14} />}
              <span>Eliminar</span>
            </button>
          )}
        </div>
      </header>

      <div className="grupo-chips" role="tablist" aria-label="Secciones de Front del referente">
        {PESTANAS_DETALLE.map((pestana) => (
          <button
            key={pestana.id}
            type="button"
            role="tab"
            aria-selected={tabDetalle === pestana.id}
            className={`chip-formato ${tabDetalle === pestana.id ? "activo" : ""}`}
            onClick={() => setTabDetalle(pestana.id)}
          >
            {pestana.etiqueta}
          </button>
        ))}
      </div>

      {tabDetalle === "resumen" && (
        <section className="ref-detalle-panel" aria-label="Resumen y Captura">
          <div className="ref-detalle-captura">
            {referenteActivo.captura_url ? (
              <img
                src={referenteActivo.captura_url}
                alt={`Captura de ${referenteActivo.nombre}`}
              />
            ) : colores.length > 0 ? (
              <div className="ref-captura-paleta" aria-label="Paleta del referente">
                {colores.slice(0, 5).map((hex, i) => (
                  <span key={`${hex}-${i}`} style={{ backgroundColor: hex }} title={hex} />
                ))}
              </div>
            ) : (
              <span className="ayuda-campo">Sin captura aún</span>
            )}
          </div>

          {analizando ? (
            <Aviso tipo="info">Analizando… puede tardar unos segundos.</Aviso>
          ) : hayError ? (
            <div className="aviso aviso-alerta" role="alert">
              No se pudo leer: {falloAnalisis ?? referenteActivo.estado}.
            </div>
          ) : analizado ? (
            <Aviso tipo="exito">Analizado. {resumen}</Aviso>
          ) : (
            <Aviso tipo="info">Pendiente de analizar.</Aviso>
          )}

          {referenteActivo.resumen_ia && (
            <p className="ayuda-campo" style={{ margin: 0 }}>
              {referenteActivo.resumen_ia}
            </p>
          )}

          {(referenteActivo.scorecard || referenteActivo.interconexiones) && (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 10 }}>
              {referenteActivo.scorecard && (
                <div className="ref-tarjeta" style={{ padding: 12, gap: 6 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <strong style={{ fontSize: 13 }}>Scorecard del referente</strong>
                    <span className="etiqueta-item">{referenteActivo.scorecard.puntaje}/100</span>
                  </div>
                  {referenteActivo.scorecard.criterios.length > 0 && (
                    <div className="etiqueta-lista">
                      {referenteActivo.scorecard.criterios.map((crit, idx) => (
                        <span key={idx} className="etiqueta-item">
                          {crit.ok ? <Check size={12} aria-hidden="true" /> : <Circle size={12} aria-hidden="true" />} {crit.nombre}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}
              {(referenteActivo.interconexiones ?? referenteActivo.scorecard?.interconexiones) && (
                <div className="ref-tarjeta" style={{ padding: 12, gap: 6 }}>
                  <strong style={{ fontSize: 13 }}>Interconexiones Back / Docs</strong>
                  {(referenteActivo.interconexiones ?? referenteActivo.scorecard?.interconexiones)?.front && (
                    <p className="ayuda-campo" style={{ margin: 0 }}>
                      <strong>Front:</strong>{" "}
                      {(referenteActivo.interconexiones ?? referenteActivo.scorecard?.interconexiones)?.front}
                    </p>
                  )}
                  {(referenteActivo.interconexiones ?? referenteActivo.scorecard?.interconexiones)?.back && (
                    <p className="ayuda-campo" style={{ margin: 0 }}>
                      <strong>Back:</strong>{" "}
                      {(referenteActivo.interconexiones ?? referenteActivo.scorecard?.interconexiones)?.back}
                    </p>
                  )}
                  {(referenteActivo.interconexiones ?? referenteActivo.scorecard?.interconexiones)?.documentacion && (
                    <p className="ayuda-campo" style={{ margin: 0 }}>
                      <strong>Documentación:</strong>{" "}
                      {(referenteActivo.interconexiones ?? referenteActivo.scorecard?.interconexiones)?.documentacion}
                    </p>
                  )}
                </div>
              )}
            </div>
          )}

          {etiquetas.length > 0 && (
            <div className="campo-grupo">
              <span className="campo-etiqueta">Etiquetas</span>
              <div className="etiqueta-lista">
                {etiquetas.map((et) => (
                  <span key={et} className="etiqueta-item">
                    {et}
                  </span>
                ))}
              </div>
            </div>
          )}

          {(colores.length > 0 || fuentes.length > 0 || patrones.length > 0) && (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {colores.length > 0 && (
                <div className="campo-grupo">
                  <span className="campo-etiqueta">Paleta de colores</span>
                  <div className="ref-muestras">
                    {colores.map((hex, indice) => (
                      <span key={`${indice}-${hex}`} className="ref-muestra">
                        <span
                          className="muestra-color"
                          style={{ backgroundColor: hex }}
                          title={hex}
                        />
                        <span>{hex}</span>
                      </span>
                    ))}
                  </div>
                </div>
              )}
              {(fuentes.length > 0 || patrones.length > 0) && (
                <div className="campo-grupo">
                  <span className="campo-etiqueta">Fuentes y patrones</span>
                  <div className="etiqueta-lista">
                    {fuentes.map((tip, indice) => (
                      <span key={`${indice}-${tip}`} className="etiqueta-item">
                        {tip}
                      </span>
                    ))}
                    {patrones.map((pat, indice) => (
                      <span key={`${indice}-${pat}`} className="etiqueta-item">
                        {pat}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          <div className="campo-grupo" style={{ maxWidth: 320 }}>
            <label className="campo-etiqueta" htmlFor={`ref-detalle-ctx-${referenteActivo.id}`}>
              Contexto
            </label>
            <select
              id={`ref-detalle-ctx-${referenteActivo.id}`}
              className="campo-select"
              disabled={guardando}
              value={referenteActivo.contexto_app ?? "general"}
              onChange={(evento) =>
                onCambiarContexto(referenteActivo, evento.target.value)
              }
            >
              {CONTEXTOS_APP.map((ctx) => (
                <option key={ctx.id} value={ctx.id}>
                  {ctx.etiqueta}
                </option>
              ))}
            </select>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <div>
              <button
                type="button"
                className="boton-primario"
                disabled={!analizado || ocupado || !puedeGenerarPlantilla}
                onClick={() => onCrearPlantilla(referenteActivo.id)}
              >
                {creando ? <Loader2 size={14} /> : <LayoutTemplate size={14} />}
                <span>{creando ? "Creando…" : "Usar como referencia"}</span>
              </button>
              {!analizado && (
                <Ayuda>Analiza este referente para habilitar la creación de plantilla.</Ayuda>
              )}
            </div>
            {estadoPlantilla &&
              (estadoPlantilla.ok ? (
                <Aviso tipo="exito">{estadoPlantilla.mensaje}</Aviso>
              ) : (
                <div className="aviso aviso-alerta" role="alert">
                  {estadoPlantilla.mensaje}
                </div>
              ))}
          </div>
        </section>
      )}

      {tabDetalle === "templates" && <TemplatesExtraidas />}
      {tabDetalle === "tokens" && <TokensUi />}
      {tabDetalle === "componentes" && <ComponentesUi />}
      {tabDetalle === "landings" && <LandingsUi />}
    </div>
  );
}
