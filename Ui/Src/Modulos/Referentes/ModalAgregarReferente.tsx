import type { FormEvent } from "react";
import { Plus, X } from "lucide-react";
import { Aviso } from "../../Base/componentes";
import type { ContextoAppDiseno } from "../../Base/tipos";
import { CONTEXTOS_APP } from "./ReferentesTipos";

interface PropsModalAgregarReferente {
  abierto: boolean;
  enviando: boolean;
  errorRegistro: string | null;
  origen: string;
  setOrigen: (val: string) => void;
  nombre: string;
  setNombre: (val: string) => void;
  etiquetasTexto: string;
  setEtiquetasTexto: (val: string) => void;
  contextoApp: ContextoAppDiseno;
  setContextoApp: (val: ContextoAppDiseno) => void;
  onCerrar: () => void;
  onEnvio: (evento: FormEvent<HTMLFormElement>) => void;
}

export function ModalAgregarReferente({
  abierto,
  enviando,
  errorRegistro,
  origen,
  setOrigen,
  nombre,
  setNombre,
  etiquetasTexto,
  setEtiquetasTexto,
  contextoApp,
  setContextoApp,
  onCerrar,
  onEnvio,
}: PropsModalAgregarReferente) {
  if (!abierto) return null;

  return (
    <div
      className="ref-modal-fondo"
      onClick={onCerrar}
      onKeyDown={(evento) => {
        if (evento.key === "Escape") onCerrar();
      }}
    >
      <div
        className="ref-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="ref-modal-titulo"
        onClick={(evento) => evento.stopPropagation()}
      >
        <div className="ref-modal-cabecera">
          <div>
            <h2 id="ref-modal-titulo" className="ref-modal-titulo">
              Añadir referente
            </h2>
            <p className="ayuda-campo" style={{ margin: "4px 0 0" }}>
              Solo pega el enlace o carpeta: el sistema analiza y extrae automáticamente toda la
              información y las templates completas.
            </p>
          </div>
          <button
            type="button"
            className="boton-secundario"
            aria-label="Cerrar modal"
            disabled={enviando}
            onClick={onCerrar}
          >
            <X size={15} />
          </button>
        </div>

        <form
          onSubmit={onEnvio}
          style={{ display: "flex", flexDirection: "column", gap: "12px" }}
        >
          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="ref-origen">
              Enlace o carpeta
            </label>
            <input
              id="ref-origen"
              className="campo-entrada"
              placeholder="https://ejemplo.com"
              value={origen}
              onChange={(evento) => setOrigen(evento.target.value)}
              aria-describedby="ref-origen-ayuda"
              autoFocus
            />
            <p id="ref-origen-ayuda" className="ayuda-campo">
              Ejemplos: https://linear.app, https://github.com/usuario/proyecto o
              C:\Proyectos\MiDiseño.
            </p>
          </div>

          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="ref-nombre">
              Nombre (opcional)
            </label>
            <input
              id="ref-nombre"
              className="campo-entrada"
              placeholder="Si lo dejas vacío, usaremos el nombre de la web"
              value={nombre}
              onChange={(evento) => setNombre(evento.target.value)}
            />
          </div>

          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="ref-etiquetas">
              Etiquetas (opcional, separadas por coma)
            </label>
            <input
              id="ref-etiquetas"
              className="campo-entrada"
              placeholder="saas, minimalista, oscuro, bento"
              value={etiquetasTexto}
              onChange={(evento) => setEtiquetasTexto(evento.target.value)}
            />
          </div>

          <div className="campo-grupo">
            <label className="campo-etiqueta" htmlFor="ref-contexto">
              Contexto de la aplicación
            </label>
            <select
              id="ref-contexto"
              className="campo-select"
              value={contextoApp}
              onChange={(evento) => setContextoApp(evento.target.value as ContextoAppDiseno)}
            >
              {CONTEXTOS_APP.map((ctx) => (
                <option key={ctx.id} value={ctx.id}>
                  {ctx.etiqueta}
                </option>
              ))}
            </select>
          </div>

          {enviando && (
            <Aviso tipo="info">
              Analizando y extrayendo información y templates… puede tardar unos segundos.
            </Aviso>
          )}
          {errorRegistro && (
            <div className="aviso aviso-alerta" role="alert">
              No se pudo añadir: {errorRegistro}. Revisa que el enlace o la carpeta estén bien escritos.
            </div>
          )}

          <div className="ref-modal-acciones">
            <button
              type="button"
              className="boton-secundario"
              disabled={enviando}
              onClick={onCerrar}
            >
              Cancelar
            </button>
            <button
              type="submit"
              className="boton-primario"
              disabled={enviando || !origen.trim()}
            >
              <Plus size={15} />
              <span>{enviando ? "Extrayendo…" : "Añadir referente"}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
