import { useState, type ReactNode } from "react";
import { Check, Copy } from "lucide-react";

interface BloqueCodigo {
  tipo: "codigo";
  lenguaje: string;
  contenido: string;
}

interface BloqueTexto {
  tipo: "texto";
  contenido: string;
}

type SegmentoMarkdown = BloqueCodigo | BloqueTexto;

function dividirBloquesCodigo(texto: string): SegmentoMarkdown[] {
  const segmentos: SegmentoMarkdown[] = [];
  const regex = /```([A-Za-z0-9_+-]*)\n([\s\S]*?)```/g;
  let ultimoIndice = 0;
  let match: RegExpExecArray | null;

  while ((match = regex.exec(texto)) !== null) {
    if (match.index > ultimoIndice) {
      segmentos.push({
        tipo: "texto",
        contenido: texto.slice(ultimoIndice, match.index),
      });
    }
    segmentos.push({
      tipo: "codigo",
      lenguaje: match[1] || "texto",
      contenido: match[2].replace(/\n$/, ""),
    });
    ultimoIndice = regex.lastIndex;
  }

  if (ultimoIndice < texto.length) {
    segmentos.push({
      tipo: "texto",
      contenido: texto.slice(ultimoIndice),
    });
  }
  return segmentos;
}

function renderizarLineaInline(linea: string, claveBase: string): ReactNode[] {
  const partes = linea.split(/(`[^`]+`|\*\*[^*]+\*\*)/g);
  return partes.map((parte, i) => {
    if (parte.startsWith("`") && parte.endsWith("`") && parte.length >= 2) {
      return (
        <code key={`${claveBase}-c-${i}`} className="celda-mono">
          {parte.slice(1, -1)}
        </code>
      );
    }
    if (parte.startsWith("**") && parte.endsWith("**") && parte.length >= 4) {
      return <strong key={`${claveBase}-b-${i}`}>{parte.slice(2, -2)}</strong>;
    }
    return <span key={`${claveBase}-t-${i}`}>{parte}</span>;
  });
}

function TarjetaCodigo({
  lenguaje,
  contenido,
}: {
  lenguaje: string;
  contenido: string;
}) {
  const [copiado, setCopiado] = useState(false);

  async function copiar() {
    try {
      await navigator.clipboard.writeText(contenido);
      setCopiado(true);
      window.setTimeout(() => setCopiado(false), 1800);
    } catch {
      // Sin acceso al portapapeles
    }
  }

  return (
    <div className="panel-resultado e-07827b">
      <div className="barra-acciones-linea">
        <span className="etiqueta-item">{lenguaje}</span>
        <button type="button" className="boton-secundario" onClick={() => void copiar()}>
          {copiado ? <Check size={13} /> : <Copy size={13} />}
          <span>{copiado ? "Copiado" : "Copiar código"}</span>
        </button>
      </div>
      <pre className="bloque-codigo">{contenido}</pre>
    </div>
  );
}

export function MarkdownChat({ texto }: { texto: string }) {
  const segmentos = dividirBloquesCodigo(texto);

  return (
    <div className="chat-texto e-14b4b5">
      {segmentos.map((seg, idx) => {
        if (seg.tipo === "codigo") {
          return (
            <TarjetaCodigo
              key={`code-${idx}`}
              lenguaje={seg.lenguaje}
              contenido={seg.contenido}
            />
          );
        }

        const lineas = seg.contenido.split("\n");
        return (
          <div key={`txt-${idx}`} className="e-5db90c">
            {lineas.map((linea, i) => {
              const limpia = linea.trimEnd();
              if (!limpia) return <div key={`sp-${i}`} className="e-1d9069" />;
              if (limpia.startsWith("### ")) {
                return (
                  <strong key={`h3-${i}`} className="e-bb1af8">
                    {renderizarLineaInline(limpia.slice(4), `${idx}-${i}`)}
                  </strong>
                );
              }
              if (limpia.startsWith("## ") || limpia.startsWith("# ")) {
                const contenido = limpia.replace(/^#{1,3}\s+/, "");
                return (
                  <strong key={`h2-${i}`} className="e-5a872e">
                    {renderizarLineaInline(contenido, `${idx}-${i}`)}
                  </strong>
                );
              }
              if (/^[-*]\s+/.test(limpia)) {
                return (
                  <div key={`li-${i}`} className="e-154255">
                    • {renderizarLineaInline(limpia.replace(/^[-*]\s+/, ""), `${idx}-${i}`)}
                  </div>
                );
              }
              return <p key={`p-${i}`} className="e-116966">{renderizarLineaInline(limpia, `${idx}-${i}`)}</p>;
            })}
          </div>
        );
      })}
    </div>
  );
}
