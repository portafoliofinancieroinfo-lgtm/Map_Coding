import { useEffect, useState } from "react";
import {
  Clapperboard,
  Code2,
  Compass,
  Kanban,
  LayoutTemplate,
  MessageSquareText,
  PenTool,
  Send,
  ShieldCheck,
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
    texto: "Habla con Ollama, Gemini o Claude, lanza /swarm, /auto_mejora o audita proyectos.",
    icono: MessageSquareText,
  },
  {
    vista: "lienzo",
    titulo: "Crear una publicación",
    texto: "Elige dónde la vas a publicar, escribe tu mensaje y descarga la imagen lista.",
    icono: PenTool,
  },
  {
    vista: "referentes",
    titulo: "Aprender de una web que me gusta",
    texto: "Pega un enlace y te mostramos sus colores y tipografías para crear un diseño parecido.",
    icono: Compass,
  },
  {
    vista: "medialab",
    titulo: "Convertir un vídeo en clip vertical",
    texto: "Para TikTok, Reels y Shorts: recorte automático y subtítulos.",
    icono: Clapperboard,
  },
  {
    vista: "flujos",
    titulo: "Planificar mis publicaciones",
    texto: "Un tablero con lo que tienes por hacer, en proceso y publicado.",
    icono: Kanban,
  },
  {
    vista: "publicacion",
    titulo: "Publicar en redes",
    texto: "Prueba o envía tus piezas y clips a Facebook, Instagram, WhatsApp, YouTube, TikTok o n8n.",
    icono: Send,
  },
  {
    vista: "plantillas",
    titulo: "Ver mis diseños guardados",
    texto: "Modelos listos para usar como punto de partida.",
    icono: LayoutTemplate,
  },
  {
    vista: "codigo",
    titulo: "Proyectos y Código",
    texto: "Genera apps estructuradas e inspecciona repositorios para detectar mejoras.",
    icono: Code2,
  },
  {
    vista: "auditoria",
    titulo: "Ejecutar auto-auditoría",
    texto: "Comprueba tests, fronteras de arquitectura, SQLite y compilación UI en un clic.",
    icono: ShieldCheck,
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
        Bienvenido. Elige lo que quieres hacer y te vamos guiando paso a paso. Nada se publica ni se
        borra sin que lo confirmes.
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
