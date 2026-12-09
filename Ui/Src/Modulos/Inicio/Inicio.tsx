import { useEffect, useState } from "react";
import {
  Code2,
  Compass,
  Megaphone,
  MessageSquareText,
  PenTool,
} from "lucide-react";
import {
  obtenerEstadoMultimedia,
  obtenerEstadoPublicacion,
  obtenerMotoresIA,
} from "../../Base/api";
import { Aviso } from "../../Base/componentes";
import type { VistaEstudio } from "../../Base/tipos";

interface Revision {
  listo: boolean;
  texto: string;
  detalle: string;
}

const TAREAS: Array<{
  vista: VistaEstudio;
  titulo: string;
  texto: string;
  icono: typeof PenTool;
}> = [
  {
    vista: "asistente",
    titulo: "Chat y Agentes",
    texto: "Refina prompts, edita código con diff y confirmación, lanza /swarm, /auto_mejora y ajusta motores MCP.",
    icono: MessageSquareText,
  },
  {
    vista: "referentes_ui",
    titulo: "Referentes y Frontend",
    texto: "Tarjetas de referentes web, extracción de templates a React/Vue/Svelte, tokens WCAG, componentes y landings.",
    icono: Compass,
  },
  {
    vista: "estudio_creativo",
    titulo: "Estudio Creativo y Visual",
    texto: "Lienzo gráfico, fotos y video en nube (Gemini), análisis visual con Gemma 3, clips verticales y mis diseños.",
    icono: PenTool,
  },
  {
    vista: "marketing",
    titulo: "Marketing y Publicación",
    texto: "Planifica en Kanban, busca tendencias con fuente y fecha, guarda redes de referencia y publica en canales.",
    icono: Megaphone,
  },
  {
    vista: "codigo_arq",
    titulo: "Código y Arquitectura",
    texto: "Genera apps, compara arquitecturas recomendadas, explora repositorios, audita cohesión y revisa SQLite.",
    icono: Code2,
  },
];

interface PropsInicio {
  onIr: (vista: VistaEstudio) => void;
}

export function Inicio({ onIr }: PropsInicio) {
  const [revisiones, setRevisiones] = useState<Revision[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let vigente = true;
    void (async () => {
      const [motores, media, publicacion] = await Promise.all([
        obtenerMotoresIA(),
        obtenerEstadoMultimedia(),
        obtenerEstadoPublicacion(),
      ]);
      if (!vigente) return;
      if (!motores.ok || !media.ok || !publicacion.ok) {
        const fallo = [motores, media, publicacion].find((r) => !r.ok);
        setError(fallo && !fallo.ok ? fallo.error : "No se pudo comprobar el estado.");
        return;
      }
      const ollama = motores.datos.find((m) => m.id === "ollama");
      const conectados = Object.entries(publicacion.datos.canales)
        .filter(([, canal]) => canal.configurado)
        .map(([nombre]) => nombre);
      setRevisiones([
        ollama?.instalado
          ? {
              listo: true,
              texto: "Asistente de IA listo",
              detalle: "Se enciende solo cuando le pides ayuda para escribir. No tienes que hacer nada.",
            }
          : {
              listo: false,
              texto: "El asistente de IA no está instalado",
              detalle: "Puedes crear piezas sin él, pero no podrás pedirle que escriba textos.",
            },
        media.datos.ffmpeg_disponible
          ? {
              listo: true,
              texto: "Vídeos listos",
              detalle: media.datos.faster_whisper_disponible
                ? "Puedes recortar y poner subtítulos."
                : "Puedes recortar, pero faltan los subtítulos automáticos.",
            }
          : {
              listo: false,
              texto: "Falta un programa para trabajar con vídeos",
              detalle: "Instala FFmpeg para poder recortar clips.",
            },
        conectados.length > 0
          ? {
              listo: true,
              texto: `Publicación conectada: ${conectados.join(", ")}`,
              detalle: "Siempre puedes probar sin publicar de verdad antes de enviar.",
            }
          : {
              listo: false,
              texto: "Aún no conectaste ninguna red social",
              detalle: "Puedes preparar y probar tus publicaciones; para enviarlas de verdad falta conectar una cuenta.",
            },
      ]);
    })();
    return () => {
      vigente = false;
    };
  }, []);

  return (
    <>
      <p className="inicio-saludo">
        Map_Studio es tu mesa de trabajo unificada para crear, diseñar y lanzar proyectos digitales
        (código, UI y marketing) con IA local y en la nube. Elige uno de los 5 espacios de trabajo:
      </p>

      <div className="inicio-tarjetas">
        {TAREAS.map((tarea) => {
          const Icono = tarea.icono;
          return (
            <button
              key={tarea.vista}
              type="button"
              className="inicio-tarjeta"
              onClick={() => onIr(tarea.vista)}
            >
              <span className="inicio-tarjeta-icono">
                <Icono size={18} />
              </span>
              <span className="inicio-tarjeta-titulo">{tarea.titulo}</span>
              <span className="inicio-tarjeta-texto">{tarea.texto}</span>
            </button>
          );
        })}
      </div>

      <section className="paso" aria-labelledby="inicio-estado">
        <h2 className="paso-titulo" id="inicio-estado">¿Todo en orden?</h2>
        <p className="paso-ayuda">Así está tu estudio ahora mismo.</p>
        {error && <Aviso tipo="alerta">No pudimos revisar el estado: {error}</Aviso>}
        {!error && !revisiones && <p className="ayuda-campo">Revisando…</p>}
        {revisiones && (
          <ul className="inicio-estado">
            {revisiones.map((r) => (
              <li key={r.texto}>
                <span className={`punto ${r.listo ? "" : "pendiente"}`} aria-hidden="true" />
                <span>
                  {r.texto}
                  <small>{r.detalle}</small>
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
