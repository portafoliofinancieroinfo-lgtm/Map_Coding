import { useState, type CSSProperties } from "react";
import {
  CheckCircle2,
  Download,
  Monitor,
  Palette,
  Quote,
  RotateCcw,
  Smartphone,
  Sparkles,
  Tablet,
} from "lucide-react";
import { Aviso, Ayuda, Paso } from "../../Base/componentes";
import { PALETA_LANDING_INICIAL, TEXTO_BOTON_EXPORTADO } from "../../Base/paletas";

type ViewportId = "escritorio" | "tablet" | "movil";

interface TarjetaBeneficio {
  titulo: string;
  descripcion: string;
}

interface ColoresLanding {
  fondo: string;
  texto: string;
  primario: string;
  acento: string;
}

interface EstadoLanding {
  marca: string;
  titular: string;
  subtitulo: string;
  cta: string;
  beneficios: [TarjetaBeneficio, TarjetaBeneficio, TarjetaBeneficio];
  testimonio: string;
  colores: ColoresLanding;
}

const VIEWPORTS: Array<{
  id: ViewportId;
  etiqueta: string;
  anchoLabel: string;
  anchoCss: string;
  maxAnchoCss: string;
}> = [
  {
    id: "escritorio",
    etiqueta: "Escritorio",
    anchoLabel: "100% / 1280px",
    anchoCss: "100%",
    maxAnchoCss: "1280px",
  },
  {
    id: "tablet",
    etiqueta: "Tablet",
    anchoLabel: "768px",
    anchoCss: "768px",
    maxAnchoCss: "768px",
  },
  {
    id: "movil",
    etiqueta: "Móvil",
    anchoLabel: "375px",
    anchoCss: "375px",
    maxAnchoCss: "375px",
  },
];

const ESTADO_INICIAL: EstadoLanding = {
  marca: "Impulso Digital",
  titular: "Lanza tu producto en días, no en meses",
  subtitulo:
    "Diseña páginas claras, rápidas y listas para convertir visitas en clientes desde cualquier dispositivo.",
  cta: "Comenzar ahora",
  beneficios: [
    {
      titulo: "Carga instantánea",
      descripcion:
        "Código limpio sin dependencias pesadas para ofrecer una experiencia fluida en móvil y escritorio.",
    },
    {
      titulo: "Diseño adaptable",
      descripcion:
        "Cada sección se ajusta automáticamente a pantallas pequeñas, tabletas y monitores amplios.",
    },
    {
      titulo: "Exportación directa",
      descripcion:
        "Descarga un archivo HTML y CSS autocontenido listo para publicar en cualquier servidor.",
    },
  ],
  testimonio:
    "\"Pasamos de una idea en borrador a una landing publicada en menos de una hora y duplicamos las solicitudes de demo.\" — Valeria M., Directora de Producto",
  colores: { ...PALETA_LANDING_INICIAL },
};

function escaparHtml(valor: string): string {
  return valor
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function slugArchivo(marca: string): string {
  const limpio = marca
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  return limpio || "landing";
}

function generarHtmlLanding(estado: EstadoLanding): string {
  const marca = escaparHtml(estado.marca.trim() || "Mi Marca");
  const titular = escaparHtml(estado.titular.trim() || "Titular principal");
  const subtitulo = escaparHtml(estado.subtitulo.trim());
  const cta = escaparHtml(estado.cta.trim() || "Empezar");
  const testimonio = escaparHtml(estado.testimonio.trim());
  const { fondo, texto, primario, acento } = estado.colores;

  const tarjetasHtml = estado.beneficios
    .map(
      (b) => `        <article class="card">
          <h3>${escaparHtml(b.titulo.trim() || "Beneficio")}</h3>
          <p>${escaparHtml(b.descripcion.trim())}</p>
        </article>`
    )
    .join("\n");

  return `<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>${marca} — ${titular}</title>
  <style>
    :root {
      --bg: ${fondo};
      --fg: ${texto};
      --primary: ${primario};
      --accent: ${acento};
    }
    *, *::before, *::after { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      background-color: var(--bg);
      color: var(--fg);
      line-height: 1.6;
      -webkit-font-smoothing: antialiased;
    }
    .container {
      width: 100%;
      max-width: 1120px;
      margin: 0 auto;
      padding: 0 20px;
    }
    header {
      padding: 20px 0;
      border-bottom: 1px solid color-mix(in srgb, var(--fg) 14%, transparent);
    }
    .nav {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }
    .brand {
      font-weight: 700;
      font-size: 1.125rem;
      letter-spacing: -0.02em;
      color: var(--fg);
      text-decoration: none;
    }
    .brand-dot {
      display: inline-block;
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: var(--accent);
      margin-right: 8px;
    }
    .hero {
      padding: 72px 0 56px;
      text-align: center;
    }
    .hero h1 {
      margin: 0 auto 18px;
      max-width: 18ch;
      font-size: clamp(2rem, 4.5vw, 3.25rem);
      line-height: 1.12;
      letter-spacing: -0.03em;
    }
    .hero p {
      margin: 0 auto 28px;
      max-width: 58ch;
      font-size: clamp(1rem, 1.8vw, 1.1875rem);
      opacity: 0.86;
    }
    .cta {
      display: inline-block;
      padding: 14px 28px;
      border-radius: 10px;
      background-color: var(--primary);
      color: ${TEXTO_BOTON_EXPORTADO};
      font-weight: 600;
      text-decoration: none;
      border: 1px solid color-mix(in srgb, var(--accent) 55%, transparent);
      transition: transform 0.15s ease, opacity 0.15s ease;
    }
    .cta:hover {
      opacity: 0.92;
      transform: translateY(-1px);
    }
    .benefits {
      padding: 32px 0 56px;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 20px;
    }
    .card {
      padding: 24px;
      border-radius: 14px;
      background: color-mix(in srgb, var(--fg) 5%, var(--bg));
      border: 1px solid color-mix(in srgb, var(--fg) 14%, transparent);
    }
    .card h3 {
      margin: 0 0 8px;
      font-size: 1.125rem;
      color: var(--accent);
    }
    .card p {
      margin: 0;
      font-size: 0.95rem;
      opacity: 0.85;
    }
    .social-proof {
      padding: 24px 0 72px;
    }
    .quote-box {
      max-width: 760px;
      margin: 0 auto;
      padding: 28px 32px;
      border-radius: 16px;
      border-left: 4px solid var(--accent);
      background: color-mix(in srgb, var(--primary) 10%, var(--bg));
      font-size: 1.05rem;
    }
    footer {
      padding: 24px 0;
      text-align: center;
      font-size: 0.85rem;
      opacity: 0.68;
      border-top: 1px solid color-mix(in srgb, var(--fg) 12%, transparent);
    }
    @media (max-width: 900px) {
      .grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
    }
    @media (max-width: 640px) {
      .hero {
        padding: 48px 0 40px;
      }
      .grid {
        grid-template-columns: 1fr;
      }
      .quote-box {
        padding: 20px;
      }
    }
  </style>
</head>
<body>
  <header>
    <div class="container nav">
      <a class="brand" href="#inicio"><span class="brand-dot" aria-hidden="true"></span>${marca}</a>
      <a class="cta" href="#accion">${cta}</a>
    </div>
  </header>
  <main id="inicio">
    <section class="hero">
      <div class="container">
        <h1>${titular}</h1>
        <p>${subtitulo}</p>
        <a id="accion" class="cta" href="#beneficios">${cta}</a>
      </div>
    </section>
    <section id="beneficios" class="benefits">
      <div class="container grid">
${tarjetasHtml}
      </div>
    </section>
    <section class="social-proof">
      <div class="container">
        <blockquote class="quote-box">${testimonio}</blockquote>
      </div>
    </section>
  </main>
  <footer>
    <div class="container">${marca}</div>
  </footer>
</body>
</html>
`;
}

function descargarArchivoHtml(nombreArchivo: string, contenido: string): void {
  const blob = new Blob([contenido], { type: "text/html;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const enlace = document.createElement("a");
  enlace.href = url;
  enlace.download = nombreArchivo;
  document.body.appendChild(enlace);
  enlace.click();
  document.body.removeChild(enlace);
  URL.revokeObjectURL(url);
}

export function LandingsUi() {
  const [estado, setEstado] = useState<EstadoLanding>(ESTADO_INICIAL);
  const [viewport, setViewport] = useState<ViewportId>("escritorio");
  const [mensajeDescarga, setMensajeDescarga] = useState<string | null>(null);

  const viewportActivo =
    VIEWPORTS.find((v) => v.id === viewport) ?? VIEWPORTS[0];

  function actualizarCampoTexto(
    campo: "marca" | "titular" | "subtitulo" | "cta" | "testimonio",
    valor: string
  ) {
    setEstado((prev) => ({ ...prev, [campo]: valor }));
  }

  function actualizarBeneficio(
    indice: 0 | 1 | 2,
    campo: keyof TarjetaBeneficio,
    valor: string
  ) {
    setEstado((prev) => {
      const copia: [TarjetaBeneficio, TarjetaBeneficio, TarjetaBeneficio] = [
        { ...prev.beneficios[0] },
        { ...prev.beneficios[1] },
        { ...prev.beneficios[2] },
      ];
      copia[indice] = { ...copia[indice], [campo]: valor };
      return { ...prev, beneficios: copia };
    });
  }

  function actualizarColor(campo: keyof ColoresLanding, valor: string) {
    setEstado((prev) => ({
      ...prev,
      colores: { ...prev.colores, [campo]: valor },
    }));
  }

  function manejarDescargar() {
    const html = generarHtmlLanding(estado);
    const archivo = `${slugArchivo(estado.marca)}.html`;
    descargarArchivoHtml(archivo, html);
    setMensajeDescarga(`Archivo "${archivo}" generado y descargado.`);
  }

  function manejarRestablecer() {
    setEstado(ESTADO_INICIAL);
    setMensajeDescarga(null);
  }

  const esMovil = viewport === "movil";
  const esTablet = viewport === "tablet";

  const estiloMarco: CSSProperties = {
    width: viewportActivo.anchoCss,
    maxWidth: viewportActivo.maxAnchoCss,
    margin: "0 auto",
    backgroundColor: estado.colores.fondo,
    color: estado.colores.texto,
    borderRadius: "var(--radio-tarjeta)",
    border: "var(--borde-oscuro)",
    overflow: "hidden",
    transition: "width 0.2s ease, max-width 0.2s ease",
    boxShadow: "0 14px 36px color-mix(in srgb, var(--color-negro) 35%, transparent)",
  };

  const estiloGridBeneficios: CSSProperties = {
    display: "grid",
    gridTemplateColumns: esMovil
      ? "1fr"
      : esTablet
        ? "repeat(2, minmax(0, 1fr))"
        : "repeat(3, minmax(0, 1fr))",
    gap: "14px",
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
      <Paso
        numero={1}
        titulo="Contenido y paleta de la landing"
        ayuda="Edita los textos principales, las 3 tarjetas de beneficios, la prueba social y los colores."
      >
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
            gap: "12px",
          }}
        >
          <label className="campo-grupo">
            <span className="campo-etiqueta">Marca</span>
            <input
              type="text"
              className="campo-entrada"
              value={estado.marca}
              onChange={(e) => actualizarCampoTexto("marca", e.target.value)}
              placeholder="Nombre de tu marca"
            />
          </label>

          <label className="campo-grupo">
            <span className="campo-etiqueta">Texto del CTA</span>
            <input
              type="text"
              className="campo-entrada"
              value={estado.cta}
              onChange={(e) => actualizarCampoTexto("cta", e.target.value)}
              placeholder="Comenzar ahora"
            />
          </label>
        </div>

        <label className="campo-grupo">
          <span className="campo-etiqueta">Titular Hero</span>
          <input
            type="text"
            className="campo-entrada"
            value={estado.titular}
            onChange={(e) => actualizarCampoTexto("titular", e.target.value)}
            placeholder="Propuesta de valor principal"
          />
        </label>

        <label className="campo-grupo">
          <span className="campo-etiqueta">Subtítulo</span>
          <textarea
            className="campo-area"
            rows={2}
            value={estado.subtitulo}
            onChange={(e) => actualizarCampoTexto("subtitulo", e.target.value)}
            placeholder="Explica brevemente cómo ayudas a tus clientes"
          />
        </label>

        <div className="campo-grupo">
          <span className="campo-etiqueta">3 Tarjetas de beneficios</span>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
              gap: "12px",
            }}
          >
            {([0, 1, 2] as const).map((idx) => (
              <div
                key={idx}
                style={{
                  display: "flex",
                  flexDirection: "column",
                  gap: "8px",
                  padding: "12px",
                  borderRadius: "var(--radio-control)",
                  border: "var(--borde-oscuro)",
                  background:
                    "color-mix(in srgb, var(--color-fondo-profundo) 65%, transparent)",
                }}
              >
                <input
                  type="text"
                  className="campo-entrada"
                  aria-label={`Título beneficio ${idx + 1}`}
                  value={estado.beneficios[idx].titulo}
                  onChange={(e) =>
                    actualizarBeneficio(idx, "titulo", e.target.value)
                  }
                  placeholder={`Título beneficio ${idx + 1}`}
                />
                <textarea
                  className="campo-area"
                  rows={2}
                  aria-label={`Descripción beneficio ${idx + 1}`}
                  value={estado.beneficios[idx].descripcion}
                  onChange={(e) =>
                    actualizarBeneficio(idx, "descripcion", e.target.value)
                  }
                  placeholder="Descripción breve"
                />
              </div>
            ))}
          </div>
        </div>

        <label className="campo-grupo">
          <span className="campo-etiqueta">Prueba social / Testimonio</span>
          <textarea
            className="campo-area"
            rows={2}
            value={estado.testimonio}
            onChange={(e) => actualizarCampoTexto("testimonio", e.target.value)}
            placeholder="Cita de cliente o dato de respaldo"
          />
        </label>

        <div className="campo-grupo">
          <span
            className="campo-etiqueta"
            style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}
          >
            <Palette size={13} aria-hidden="true" />
            Colores
          </span>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
              gap: "10px",
            }}
          >
            {(
              [
                ["fondo", "Fondo"],
                ["texto", "Texto"],
                ["primario", "Primario"],
                ["acento", "Acento"],
              ] as const
            ).map(([clave, etiqueta]) => (
              <label
                key={clave}
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: "10px",
                  padding: "8px 10px",
                  borderRadius: "var(--radio-control)",
                  border: "var(--borde-oscuro)",
                  background:
                    "color-mix(in srgb, var(--color-fondo-profundo) 70%, transparent)",
                  fontSize: "13px",
                  cursor: "pointer",
                }}
              >
                <span>{etiqueta}</span>
                <span
                  style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}
                >
                  <code
                    style={{
                      fontFamily: "var(--fuente-mono)",
                      fontSize: "11px",
                      color: "var(--color-texto-frio)",
                    }}
                  >
                    {estado.colores[clave]}
                  </code>
                  <input
                    type="color"
                    aria-label={`Color ${etiqueta}`}
                    value={estado.colores[clave]}
                    onChange={(e) => actualizarColor(clave, e.target.value)}
                    style={{
                      width: "28px",
                      height: "24px",
                      padding: 0,
                      border: "none",
                      background: "transparent",
                      cursor: "pointer",
                    }}
                  />
                </span>
              </label>
            ))}
          </div>
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end" }}>
          <button
            type="button"
            className="boton-secundario"
            onClick={manejarRestablecer}
          >
            <RotateCcw size={15} aria-hidden="true" />
            Restablecer ejemplo
          </button>
        </div>
      </Paso>

      <Paso
        numero={2}
        titulo="Previsualización responsive en vivo"
        ayuda="Cambia el viewport para comprobar cómo se adapta la landing antes de exportarla."
      >
        <div
          role="group"
          aria-label="Selector de viewport"
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "10px",
          }}
        >
          <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
            {VIEWPORTS.map((vp) => {
              const activo = vp.id === viewport;
              const Icono =
                vp.id === "escritorio"
                  ? Monitor
                  : vp.id === "tablet"
                    ? Tablet
                    : Smartphone;
              return (
                <button
                  key={vp.id}
                  type="button"
                  className={activo ? "boton-primario" : "boton-secundario"}
                  aria-pressed={activo}
                  onClick={() => setViewport(vp.id)}
                >
                  <Icono size={15} aria-hidden="true" />
                  <span>{vp.etiqueta}</span>
                  <span
                    style={{
                      fontSize: "11px",
                      opacity: 0.85,
                      fontFamily: "var(--fuente-mono)",
                    }}
                  >
                    {vp.anchoLabel}
                  </span>
                </button>
              );
            })}
          </div>
          <Ayuda>
            Ancho activo: {viewportActivo.etiqueta} ({viewportActivo.anchoLabel})
          </Ayuda>
        </div>

        <div
          style={{
            overflowX: "auto",
            padding: "16px",
            borderRadius: "var(--radio-control)",
            border: "var(--borde-oscuro)",
            background:
              "color-mix(in srgb, var(--color-fondo-profundo) 90%, transparent)",
          }}
        >
          <div style={estiloMarco}>
            <header
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: "12px",
                padding: esMovil ? "14px 16px" : "18px 28px",
                borderBottom: `1px solid color-mix(in srgb, ${estado.colores.texto} 14%, transparent)`,
              }}
            >
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "8px",
                  fontWeight: 700,
                  fontSize: esMovil ? "15px" : "17px",
                }}
              >
                <Sparkles
                  size={16}
                  style={{ color: estado.colores.acento, flexShrink: 0 }}
                  aria-hidden="true"
                />
                <span>{estado.marca || "Mi Marca"}</span>
              </div>
              <span
                style={{
                  padding: esMovil ? "7px 12px" : "8px 16px",
                  borderRadius: "8px",
                  backgroundColor: estado.colores.primario,
                  color: "var(--color-blanco)",
                  fontSize: "12.5px",
                  fontWeight: 600,
                  whiteSpace: "nowrap",
                }}
              >
                {estado.cta || "Empezar"}
              </span>
            </header>

            <section
              style={{
                padding: esMovil ? "34px 18px 28px" : "52px 32px 40px",
                textAlign: "center",
              }}
            >
              <h3
                style={{
                  margin: "0 auto 12px",
                  maxWidth: "20ch",
                  fontSize: esMovil ? "24px" : esTablet ? "30px" : "36px",
                  lineHeight: 1.15,
                  letterSpacing: "-0.025em",
                }}
              >
                {estado.titular || "Titular principal"}
              </h3>
              <p
                style={{
                  margin: "0 auto 22px",
                  maxWidth: "56ch",
                  fontSize: esMovil ? "14px" : "16px",
                  lineHeight: 1.55,
                  opacity: 0.86,
                }}
              >
                {estado.subtitulo}
              </p>
              <span
                style={{
                  display: "inline-block",
                  padding: "12px 24px",
                  borderRadius: "10px",
                  backgroundColor: estado.colores.primario,
                  color: "var(--color-blanco)",
                  fontWeight: 600,
                  fontSize: "14px",
                  border: `1px solid color-mix(in srgb, ${estado.colores.acento} 55%, transparent)`,
                }}
              >
                {estado.cta || "Empezar"}
              </span>
            </section>

            <section style={{ padding: esMovil ? "8px 16px 26px" : "8px 28px 34px" }}>
              <div style={estiloGridBeneficios}>
                {estado.beneficios.map((beneficio, indice) => (
                  <article
                    key={indice}
                    style={{
                      padding: "16px",
                      borderRadius: "12px",
                      background: `color-mix(in srgb, ${estado.colores.texto} 6%, ${estado.colores.fondo})`,
                      border: `1px solid color-mix(in srgb, ${estado.colores.texto} 14%, transparent)`,
                    }}
                  >
                    <h4
                      style={{
                        margin: "0 0 6px",
                        fontSize: "15px",
                        color: estado.colores.acento,
                        display: "flex",
                        alignItems: "center",
                        gap: "6px",
                      }}
                    >
                      <CheckCircle2 size={15} aria-hidden="true" />
                      <span>{beneficio.titulo || `Beneficio ${indice + 1}`}</span>
                    </h4>
                    <p
                      style={{
                        margin: 0,
                        fontSize: "13px",
                        lineHeight: 1.5,
                        opacity: 0.85,
                      }}
                    >
                      {beneficio.descripcion}
                    </p>
                  </article>
                ))}
              </div>
            </section>

            <section style={{ padding: esMovil ? "0 16px 28px" : "0 28px 36px" }}>
              <blockquote
                style={{
                  margin: 0,
                  padding: esMovil ? "16px" : "20px 24px",
                  borderRadius: "12px",
                  borderLeft: `4px solid ${estado.colores.acento}`,
                  background: `color-mix(in srgb, ${estado.colores.primario} 12%, ${estado.colores.fondo})`,
                  fontSize: "14px",
                  lineHeight: 1.55,
                  display: "flex",
                  alignItems: "flex-start",
                  gap: "10px",
                }}
              >
                <Quote
                  size={18}
                  style={{ color: estado.colores.acento, flexShrink: 0, marginTop: "2px" }}
                  aria-hidden="true"
                />
                <span>{estado.testimonio}</span>
              </blockquote>
            </section>
          </div>
        </div>
      </Paso>

      <Paso
        numero={3}
        titulo="Exportar landing autocontenida"
        ayuda="Genera un único archivo HTML con CSS responsive integrado listo para desplegar."
      >
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "12px" }}>
          <button
            type="button"
            className="boton-primario"
            onClick={manejarDescargar}
          >
            <Download size={16} aria-hidden="true" />
            Descargar HTML + CSS
          </button>
          <Ayuda>
            Incluye meta viewport, variables CSS de color y media queries para tablet y móvil.
          </Ayuda>
        </div>

        {mensajeDescarga && <Aviso tipo="exito">{mensajeDescarga}</Aviso>}
      </Paso>
    </div>
  );
}
