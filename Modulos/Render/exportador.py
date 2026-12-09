"""Interfaz de exportacion PNG/WebP con Playwright por formato 4:5, 9:16, 16:9 y landing."""

from datetime import datetime, timezone
import html
import io
from pathlib import Path
from typing import Any

from Backend import colores as colores_backend, rutas

DIMENSIONES_FORMATO: dict[str, tuple[int, int]] = {
    "4:5": (1080, 1350),
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
    "landing": (1440, 900),
}


def compilar_html_pieza(datos_pieza: dict[str, Any], tokens_css: str) -> str:
    """Compila una pieza HTML/CSS autocontenida con estetica M13 + Zero + 101 + Questrade."""
    formato = str(datos_pieza.get("formato") or "4:5")
    if formato not in DIMENSIONES_FORMATO:
        raise ValueError(f"Formato no soportado: {formato}")

    ancho, alto = DIMENSIONES_FORMATO[formato]
    tema = str(datos_pieza.get("tema") or "oscuro").lower()
    if tema not in ("oscuro", "claro"):
        tema = "oscuro"

    variante = str(datos_pieza.get("variante") or "A").upper()
    if variante not in ("A", "B"):
        variante = "A"

    titular = html.escape(str(datos_pieza.get("titular") or ""))
    subtitulo = html.escape(str(datos_pieza.get("subtitulo") or ""))
    cta = html.escape(str(datos_pieza.get("cta") or ""))
    etiqueta = html.escape(str(datos_pieza.get("etiqueta") or ""))
    plantilla_codigo = html.escape(str(datos_pieza.get("plantilla_codigo") or "fusion_m13"))

    css_seguro = tokens_css.replace("</style>", "")
    es_claro = tema == "claro"
    es_horizontal = formato in ("16:9", "landing")
    es_vertical_alto = formato == "9:16"

    fondo_principal = (
        "linear-gradient(145deg, #F5F7FC 0%, #FFFFFF 55%, #E9EFFC 100%)"
        if es_claro
        else "radial-gradient(circle at 85% 15%, rgba(32, 111, 227, 0.36) 0%, transparent 45%), "
        "radial-gradient(circle at 12% 88%, rgba(249, 175, 237, 0.18) 0%, transparent 42%), "
        "linear-gradient(155deg, var(--m13-fondo-abismo, #0D043A) 0%, var(--m13-azul-profundo, #032787) 100%)"
    )
    color_texto = "var(--questrade-texto-oscuro, #0D043A)" if es_claro else "var(--questrade-texto-claro, #FFFFFF)"
    color_subtexto = "rgba(13, 4, 58, 0.78)" if es_claro else "rgba(184, 195, 232, 0.92)"
    fondo_tarjeta = "rgba(255, 255, 255, 0.86)" if es_claro else "rgba(13, 4, 58, 0.54)"
    borde_tarjeta = "rgba(3, 39, 135, 0.16)" if es_claro else "var(--questrade-borde-sutil, rgba(184, 195, 232, 0.28))"
    fondo_kicker = "rgba(32, 111, 227, 0.12)" if es_claro else "rgba(112, 144, 232, 0.18)"
    color_kicker = "#032787" if es_claro else "var(--m13-acento-magenta, #F9AFED)"
    fondo_cta = "var(--m13-azul-primario, #206FE3)" if variante == "A" else "var(--m13-acento-magenta, #F9AFED)"
    color_cta = "#FFFFFF" if variante == "A" else "#0D043A"

    # Colores elegidos por el usuario: solo '#RRGGBB' valido llega al CSS.
    colores = {
        k: hexa
        for k in colores_backend.CLAVES_COLOR_PIEZA
        if (hexa := colores_backend.normalizar_hex((datos_pieza.get("colores") or {}).get(k)))
    }
    if "fondo" in colores:
        fondo_principal = colores["fondo"]
    if "texto" in colores:
        color_texto = colores["texto"]
        color_subtexto = f"color-mix(in srgb, {colores['texto']} 80%, transparent)"
    if "acento" in colores:
        color_kicker = colores["acento"]
        fondo_kicker = f"color-mix(in srgb, {colores['acento']} 18%, transparent)"
    cta_personalizado = colores.get("primario") if variante == "A" else colores.get("acento")
    if cta_personalizado:
        fondo_cta = cta_personalizado
        color_cta = colores_backend.texto_legible_sobre(cta_personalizado)

    color_pulso = colores.get("acento", "var(--m13-acento-magenta, #F9AFED)")
    tam_titular = "76px" if formato == "16:9" else ("72px" if formato == "landing" else ("74px" if es_vertical_alto else "68px"))
    tam_subtitulo = "30px" if formato in ("16:9", "9:16") else "28px"
    padding_lienzo = "76px 88px" if es_horizontal else ("110px 76px" if es_vertical_alto else "84px 76px")
    alineacion = "center" if variante == "B" and not es_horizontal else "flex-start"
    texto_alineado = "center" if variante == "B" and not es_horizontal else "left"

    bloque_etiqueta = f'<div class="kicker">{etiqueta}</div>' if etiqueta else ""
    bloque_subtitulo = f'<p class="subtitulo">{subtitulo}</p>' if subtitulo else ""
    bloque_cta = f'<div class="cta">{cta}</div>' if cta else ""

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width={ancho}, initial-scale=1.0" />
  <title>{titular or "Map_Studio Pieza"}</title>
  <style>
{css_seguro}
    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }}
    html, body {{
      width: {ancho}px;
      height: {alto}px;
      overflow: hidden;
      font-family: var(--zero-fuente-cuerpo, Inter, system-ui, sans-serif);
      color: {color_texto};
      background: {fondo_principal};
    }}
    .lienzo {{
      position: relative;
      width: 100%;
      height: 100%;
      padding: {padding_lienzo};
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }}
    .reticula {{
      position: absolute;
      inset: 0;
      background-image:
        linear-gradient(to right, rgba(184, 195, 232, 0.08) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(184, 195, 232, 0.08) 1px, transparent 1px);
      background-size: 64px 64px;
      pointer-events: none;
    }}
    .cabecera {{
      position: relative;
      z-index: 1;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-family: var(--zero-fuente-mono, "JetBrains Mono", Consolas, monospace);
      font-size: 18px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: {color_subtexto};
    }}
    .marca {{
      display: inline-flex;
      align-items: center;
      gap: 12px;
    }}
    .pulso {{
      width: 12px;
      height: 12px;
      border-radius: 999px;
      background: {color_pulso};
      box-shadow: 0 0 18px color-mix(in srgb, {color_pulso} 75%, transparent);
    }}
    .tarjeta {{
      position: relative;
      z-index: 1;
      display: flex;
      flex-direction: column;
      align-items: {alineacion};
      text-align: {texto_alineado};
      gap: 28px;
      padding: 52px;
      border-radius: 28px;
      background: {fondo_tarjeta};
      border: 1px solid {borde_tarjeta};
      backdrop-filter: blur(12px);
    }}
    .kicker {{
      display: inline-flex;
      align-items: center;
      padding: 10px 20px;
      border-radius: 999px;
      background: {fondo_kicker};
      border: 1px solid {borde_tarjeta};
      color: {color_kicker};
      font-family: var(--zero-fuente-mono, "JetBrains Mono", Consolas, monospace);
      font-size: 20px;
      font-weight: 600;
      letter-spacing: 0.06em;
      text-transform: uppercase;
    }}
    .titular {{
      font-family: var(--zero-fuente-titulos, "Space Grotesk", Inter, system-ui, sans-serif);
      font-size: {tam_titular};
      line-height: 1.04;
      font-weight: 700;
      letter-spacing: -0.03em;
      max-width: {"1120px" if es_horizontal else "100%"};
    }}
    .subtitulo {{
      font-size: {tam_subtitulo};
      line-height: 1.38;
      color: {color_subtexto};
      max-width: {"920px" if es_horizontal else "100%"};
    }}
    .pie {{
      position: relative;
      z-index: 1;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 24px;
    }}
    .cta {{
      display: inline-flex;
      align-items: center;
      padding: 20px 36px;
      border-radius: 16px;
      background: {fondo_cta};
      color: {color_cta};
      font-family: var(--zero-fuente-titulos, "Space Grotesk", Inter, system-ui, sans-serif);
      font-size: 26px;
      font-weight: 700;
      letter-spacing: -0.01em;
    }}
    .meta {{
      font-family: var(--zero-fuente-mono, "JetBrains Mono", Consolas, monospace);
      font-size: 18px;
      color: {color_subtexto};
    }}
  </style>
</head>
<body data-formato="{formato}" data-tema="{tema}" data-variante="{variante}" data-plantilla="{plantilla_codigo}">
  <main class="lienzo">
    <div class="reticula"></div>
    <header class="cabecera">
      <span class="marca"><span class="pulso"></span>MAP_STUDIO // M13</span>
      <span>{plantilla_codigo} · {variante} · {formato}</span>
    </header>
    <section class="tarjeta">
      {bloque_etiqueta}
      <h1 class="titular">{titular}</h1>
      {bloque_subtitulo}
    </section>
    <footer class="pie">
      {bloque_cta}
      <span class="meta">ZERO · 101 · QUESTRADE</span>
    </footer>
  </main>
</body>
</html>"""


def exportar_pieza_html(
    html_contenido: str,
    nombre_archivo: str,
    formato: str = "4:5",
    tipo_imagen: str = "png",
    directorio_salida: Path | None = None,
    device_scale_factor: int = 1,
) -> dict[str, Any]:
    """Prepara o ejecuta el renderizado headless con Playwright segun formato."""
    if formato not in DIMENSIONES_FORMATO:
        raise ValueError(f"Formato no soportado: {formato}")
    ext = tipo_imagen.lower().lstrip(".")
    if ext not in ("png", "webp"):
        raise ValueError(f"Tipo de imagen no soportado: {tipo_imagen}")
    if device_scale_factor < 1:
        raise ValueError("device_scale_factor debe ser mayor o igual a 1")

    nombre_limpio = Path(nombre_archivo).name
    if not nombre_limpio or nombre_limpio in (".", ".."):
        raise ValueError("nombre_archivo invalido")

    ancho, alto = DIMENSIONES_FORMATO[formato]
    carpeta = directorio_salida or rutas.EXPORTACIONES
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta_salida = carpeta / f"{nombre_limpio}.{ext}"

    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        return {
            "renderizado": False,
            "estado": "playwright_no_instalado",
            "formato": formato,
            "dimensiones": {"ancho": ancho, "alto": alto},
            "archivo": ruta_salida.name,
            "ruta_prevista": str(ruta_salida),
        }

    with sync_playwright() as p:
        navegador = p.chromium.launch(headless=True)
        try:
            pagina = navegador.new_page(
                viewport={"width": ancho, "height": alto},
                device_scale_factor=device_scale_factor,
            )
            pagina.set_content(html_contenido, wait_until="load")
            if ext == "png":
                pagina.screenshot(path=str(ruta_salida), type="png")
            else:
                from PIL import Image  # type: ignore

                png_bytes = pagina.screenshot(type="png")
                with Image.open(io.BytesIO(png_bytes)) as img:
                    img.save(ruta_salida, format="WEBP", quality=92)
        finally:
            navegador.close()

    return {
        "renderizado": True,
        "estado": "completado",
        "formato": formato,
        "dimensiones": {"ancho": ancho, "alto": alto},
        "archivo": ruta_salida.name,
        "ruta_salida": str(ruta_salida),
    }


def listar_exportaciones(directorio_salida: Path | None = None) -> list[dict[str, Any]]:
    """Lista los archivos exportados en EXPORTACIONES ordenados por fecha descendente."""
    carpeta = directorio_salida or rutas.EXPORTACIONES
    if not carpeta.exists():
        return []

    archivos = [
        item
        for item in carpeta.iterdir()
        if item.is_file() and item.suffix.lower() in (".png", ".webp")
    ]
    archivos.sort(key=lambda item: item.stat().st_mtime, reverse=True)

    resultado: list[dict[str, Any]] = []
    for item in archivos:
        stat = item.stat()
        resultado.append(
            {
                "nombre": item.name,
                "extension": item.suffix.lower().lstrip("."),
                "tamano_bytes": stat.st_size,
                "modificado_en": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
            }
        )
    return resultado
