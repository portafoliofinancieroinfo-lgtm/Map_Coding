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
    <div className="panel-resultado" style={{ marginTop: 8, marginBottom: 8 }}>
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
    <div className="chat-texto" style={{ display: "flex", flexDirection: "column", gap: 6 }}>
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
          <div key={`txt-${idx}`} style={{ display: "flex", flexDirection: "column", gap: 3 }}>
            {lineas.map((linea, i) => {
              const limpia = linea.trimEnd();
              if (!limpia) return <div key={`sp-${i}`} style={{ height: 4 }} />;
              if (limpia.startsWith("### ")) {
                return (
                  <strong key={`h3-${i}`} style={{ fontSize: "13.5px", marginTop: 4 }}>
                    {renderizarLineaInline(limpia.slice(4), `${idx}-${i}`)}
                  </strong>
                );
              }
              if (limpia.startsWith("## ") || limpia.startsWith("# ")) {
                const contenido = limpia.replace(/^#{1,3}\s+/, "");
                return (
                  <strong key={`h2-${i}`} style={{ fontSize: "14.5px", marginTop: 4 }}>
                    {renderizarLineaInline(contenido, `${idx}-${i}`)}
                  </strong>
                );
              }
              if (/^[-*]\s+/.test(limpia)) {
                return (
                  <div key={`li-${i}`} style={{ paddingLeft: 12 }}>
                    • {renderizarLineaInline(limpia.replace(/^[-*]\s+/, ""), `${idx}-${i}`)}
                  </div>
                );
              }
              return <p key={`p-${i}`} style={{ margin: 0 }}>{renderizarLineaInline(limpia, `${idx}-${i}`)}</p>;
            })}
          </div>
        );
      })}
    </div>
  );
}
