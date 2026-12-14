"""Validador WCAG 2.1, exportador CSS/Tailwind y gestor de propuestas en `.map/`."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any

from Backend import colores as backend_colores
from Backend import proyecto_local, rutas

CLAVES_COLOR_OBLIGATORIAS = (
    "fondo",
    "superficie",
    "texto",
    "texto_secundario",
    "primario",
    "acento",
    "borde",
)

TIPOGRAFIA_DEFECTO = {
    "titulos": "Inter, system-ui, sans-serif",
    "cuerpo": "Inter, system-ui, sans-serif",
    "mono": "JetBrains Mono, Consolas, monospace",
}

RADIOS_DEFECTO = {
    "tarjeta_px": 12,
    "boton_px": 8,
}

_MODOS_VALIDOS = {"claro", "oscuro"}
_FORMATOS_VALIDOS = {"css", "tailwind"}
_CLAVE_VAR_CSS_RE = re.compile(r"^--[a-zA-Z0-9_-]+$")


def _normalizar_color_hex(valor: Any, nombre_campo: str) -> str:
    if not isinstance(valor, str):
        raise ValueError(f"El color '{nombre_campo}' debe ser una cadena hexadecimal.")
    r, g, b = backend_colores._hex_a_rgb(valor)
    return f"#{r:02X}{g:02X}{b:02X}"


def _limpiar_valor_css(valor: Any, nombre_campo: str) -> str:
    texto = str(valor or "").strip()
    if not texto:
        raise ValueError(f"El valor CSS '{nombre_campo}' no puede estar vacio.")
    if any(ch in texto for ch in (";", "{", "}", "\n", "\r")):
        raise ValueError(f"Caracteres no permitidos en '{nombre_campo}'.")
    return texto


def _normalizar_variables_extra(raw: Any) -> dict[str, str]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError("'variables_extra' debe ser un objeto JSON.")
    limpias: dict[str, str] = {}
    for clave, valor in raw.items():
        clave_str = str(clave).strip()
        if not _CLAVE_VAR_CSS_RE.fullmatch(clave_str):
            raise ValueError(f"Nombre de variable CSS invalido en variables_extra: '{clave}'.")
        limpias[clave_str] = _limpiar_valor_css(valor, clave_str)
    return limpias


def _normalizar_propuesta(propuesta: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(propuesta, dict):
        raise ValueError("La propuesta debe ser un objeto JSON.")

    nombre = str(propuesta.get("nombre") or "").strip()
    if not nombre:
        raise ValueError("El campo 'nombre' de la propuesta es obligatorio.")

    slug_raw = str(propuesta.get("slug") or "").strip() or nombre
    slug = proyecto_local.normalizar_slug(slug_raw)
    descripcion = str(propuesta.get("descripcion") or "").strip()
    modo = str(propuesta.get("modo") or "claro").strip().lower()
    if modo not in _MODOS_VALIDOS:
        raise ValueError(f"Modo invalido '{modo}'. Usa 'claro' o 'oscuro'.")

    colores_raw = propuesta.get("colores")
    if not isinstance(colores_raw, dict):
        raise ValueError("El campo 'colores' es obligatorio y debe ser un objeto.")

    colores_norm: dict[str, str] = {}
    for clave in CLAVES_COLOR_OBLIGATORIAS:
        if clave not in colores_raw:
            raise ValueError(f"Falta el color obligatorio '{clave}' en 'colores'.")
        colores_norm[clave] = _normalizar_color_hex(colores_raw[clave], clave)

    tipo_raw = propuesta.get("tipografia") if isinstance(propuesta.get("tipografia"), dict) else {}
    tipografia = {
        clave: _limpiar_valor_css(tipo_raw.get(clave) or defecto, f"tipografia.{clave}")
        for clave, defecto in TIPOGRAFIA_DEFECTO.items()
    }

    radios_raw = propuesta.get("radios") if isinstance(propuesta.get("radios"), dict) else {}
    radios: dict[str, int] = {}
    for clave, defecto in RADIOS_DEFECTO.items():
        val = radios_raw.get(clave, defecto)
        try:
            numero = int(val)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"El radio '{clave}' debe ser entero.") from exc
        if not (0 <= numero <= 64):
            raise ValueError(f"El radio '{clave}' debe estar entre 0 y 64 px.")
        radios[clave] = numero

    variables_extra = _normalizar_variables_extra(propuesta.get("variables_extra"))

    return {
        "slug": slug,
        "nombre": nombre,
        "descripcion": descripcion,
        "modo": modo,
        "colores": colores_norm,
        "tipografia": tipografia,
        "radios": radios,
        "variables_extra": variables_extra,
    }


def _calcular_contrastes(colores: dict[str, str]) -> dict[str, dict[str, Any]]:
    sobre_primario = backend_colores.texto_legible_sobre(colores["primario"])
    return {
        "texto_sobre_fondo": backend_colores.calcular_contraste_wcag(colores["texto"], colores["fondo"]),
        "texto_sobre_superficie": backend_colores.calcular_contraste_wcag(colores["texto"], colores["superficie"]),
        "secundario_sobre_fondo": backend_colores.calcular_contraste_wcag(
            colores["texto_secundario"], colores["fondo"]
        ),
        "texto_sobre_primario": backend_colores.calcular_contraste_wcag(sobre_primario, colores["primario"]),
    }


def _advertencias_contraste(contrastes: dict[str, dict[str, Any]]) -> list[str]:
    advertencias: list[str] = []
    for clave in ("texto_sobre_fondo", "texto_sobre_superficie", "secundario_sobre_fondo"):
        info = contrastes[clave]
        if not info["aa_normal"]:
            advertencias.append(
                f"{clave}: contraste {info['ratio']}:1 por debajo de WCAG AA (4.5:1)."
            )
    return advertencias


def validar_propuesta_estilo(propuesta: dict[str, Any], auto_corregir: bool = False) -> dict[str, Any]:
    """Valida una propuesta visual y verifica su contraste WCAG 2.1 AA."""
    norm = _normalizar_propuesta(propuesta)
    contrastes = _calcular_contrastes(norm["colores"])
    advertencias = _advertencias_contraste(contrastes)
    auto_corregida = False

    if auto_corregir and advertencias:
        fondo = norm["colores"]["fondo"]
        superficie = norm["colores"]["superficie"]
        if not contrastes["texto_sobre_fondo"]["aa_normal"] or not contrastes["texto_sobre_superficie"]["aa_normal"]:
            # Elegir el polo mas legible respecto a ambos fondos
            cand_fondo = backend_colores.texto_legible_sobre(fondo)
            cand_sup = backend_colores.texto_legible_sobre(superficie)
            norm["colores"]["texto"] = cand_fondo if cand_fondo == cand_sup else cand_fondo
            auto_corregida = True

        if not contrastes["secundario_sobre_fondo"]["aa_normal"]:
            lum_fondo = backend_colores.luminancia(backend_colores._hex_a_rgb(fondo))
            norm["colores"]["texto_secundario"] = "#334155" if lum_fondo > 0.4 else "#CBD5E1"
            auto_corregida = True

        if auto_corregida:
            contrastes = _calcular_contrastes(norm["colores"])
            advertencias = _advertencias_contraste(contrastes)

    return {
        "ok": True,
        "wcag_ok": len(advertencias) == 0,
        "auto_corregida": auto_corregida,
        "contrastes": contrastes,
        "advertencias": advertencias,
        "propuesta": norm,
    }


def generar_css_propuesta(propuesta: dict[str, Any]) -> str:
    """Genera variables CSS `:root` a partir de una propuesta normalizada."""
    norm = _normalizar_propuesta(propuesta)
    colores = norm["colores"]
    tipo = norm["tipografia"]
    radios = norm["radios"]
    on_primary = backend_colores.texto_legible_sobre(colores["primario"])

    lineas = [
        ":root {",
        f"  --map-bg: {colores['fondo']};",
        f"  --map-surface: {colores['superficie']};",
        f"  --map-text: {colores['texto']};",
        f"  --map-text-muted: {colores['texto_secundario']};",
        f"  --map-primary: {colores['primario']};",
        f"  --map-accent: {colores['acento']};",
        f"  --map-border: {colores['borde']};",
        f"  --map-on-primary: {on_primary};",
        f"  --map-font-heading: {tipo['titulos']};",
        f"  --map-font-body: {tipo['cuerpo']};",
        f"  --map-font-mono: {tipo['mono']};",
        f"  --map-radius-card: {radios['tarjeta_px']}px;",
        f"  --map-radius-btn: {radios['boton_px']}px;",
    ]
    for clave, valor in norm["variables_extra"].items():
        lineas.append(f"  {clave}: {valor};")
    lineas.append("}")
    return "\n".join(lineas) + "\n"


def generar_tailwind_propuesta(propuesta: dict[str, Any]) -> str:
    """Genera un bloque `theme.extend` en JSON/JS para Tailwind."""
    norm = _normalizar_propuesta(propuesta)
    colores = norm["colores"]
    tipo = norm["tipografia"]
    radios = norm["radios"]
    bloque = {
        "theme": {
            "extend": {
                "colors": {
                    "map-bg": colores["fondo"],
                    "map-surface": colores["superficie"],
                    "map-text": colores["texto"],
                    "map-text-muted": colores["texto_secundario"],
                    "map-primary": colores["primario"],
                    "map-accent": colores["acento"],
                    "map-border": colores["borde"],
                },
                "fontFamily": {
                    "heading": [parte.strip() for parte in tipo["titulos"].split(",") if parte.strip()],
                    "body": [parte.strip() for parte in tipo["cuerpo"].split(",") if parte.strip()],
                    "mono": [parte.strip() for parte in tipo["mono"].split(",") if parte.strip()],
                },
                "borderRadius": {
                    "map-card": f"{radios['tarjeta_px']}px",
                    "map-btn": f"{radios['boton_px']}px",
                },
            }
        }
    }
    return "module.exports = " + json.dumps(bloque, indent=2, ensure_ascii=False) + ";\n"


def guardar_propuesta(raiz: Path, propuesta: dict[str, Any], auto_corregir: bool = False) -> dict[str, Any]:
    """Valida una propuesta y la guarda en `.map/propuestas/<slug>.{json,css}`."""
    validacion = validar_propuesta_estilo(propuesta, auto_corregir=auto_corregir)
    norm = validacion["propuesta"]
    css = generar_css_propuesta(norm)
    archivos = proyecto_local.guardar_propuesta_archivo(raiz, norm["slug"], norm, css=css)
    return {
        **validacion,
        "slug": norm["slug"],
        "archivos": archivos,
    }


def listar_propuestas(raiz: Path) -> dict[str, Any]:
    """Lista las propuestas en `.map/propuestas/` indicando cual esta activa."""
    tokens = proyecto_local.leer_tokens_proyecto(raiz)
    activo = tokens.get("activo")
    items = []
    for prop in proyecto_local.listar_propuestas_archivos(raiz):
        slug = prop.get("slug", "")
        items.append(
            {
                "slug": slug,
                "nombre": prop.get("nombre", slug),
                "modo": prop.get("modo", "claro"),
                "descripcion": prop.get("descripcion", ""),
                "activa": bool(activo and slug == activo),
                "colores": prop.get("colores", {}),
            }
        )
    return {
        "ok": True,
        "raiz": str(raiz.resolve()),
        "activo": activo,
        "total": len(items),
        "propuestas": items,
    }


def exportar_propuesta(raiz: Path, slug: str, formato: str = "css") -> dict[str, Any]:
    """Exporta una propuesta guardada en `.map/propuestas/` a `css` o `tailwind`."""
    fmt = (formato or "css").strip().lower()
    if fmt not in _FORMATOS_VALIDOS:
        raise ValueError(f"Formato no soportado '{formato}'. Usa 'css' o 'tailwind'.")
    prop = proyecto_local.cargar_propuesta_archivo(raiz, slug)
    codigo = generar_css_propuesta(prop) if fmt == "css" else generar_tailwind_propuesta(prop)
    return {
        "ok": True,
        "slug": prop.get("slug") or proyecto_local.normalizar_slug(slug),
        "formato": fmt,
        "codigo": codigo,
    }


def aplicar_propuesta(
    raiz: Path,
    slug: str,
    formato: str = "css",
    archivo_salida: str = "",
) -> dict[str, Any]:
    """Activa una propuesta en `.map/tokens.json`, registra decision y opcionalmente exporta archivo."""
    fmt = (formato or "css").strip().lower()
    if fmt not in _FORMATOS_VALIDOS:
        raise ValueError(f"Formato no soportado '{formato}'. Usa 'css' o 'tailwind'.")

    prop_raw = proyecto_local.cargar_propuesta_archivo(raiz, slug)
    validacion = validar_propuesta_estilo(prop_raw, auto_corregir=False)
    norm = validacion["propuesta"]
    codigo = generar_css_propuesta(norm) if fmt == "css" else generar_tailwind_propuesta(norm)

    ahora = datetime.now(timezone.utc).isoformat()
    proyecto_local.guardar_tokens_proyecto(
        raiz,
        {
            "activo": norm["slug"],
            "actualizado_en": ahora,
            "propuesta": norm,
        },
    )
    decision = proyecto_local.registrar_decision_local(
        raiz,
        titulo=f"Estilo visual aplicado: {norm['nombre']}",
        decision=f"Activar propuesta '{norm['slug']}' (modo {norm['modo']}, formato {fmt}).",
        motivo=norm["descripcion"] or "Seleccion de propuesta visual verificada con WCAG 2.1.",
    )

    ruta_exportada = ""
    salida_limpia = (archivo_salida or "").strip()
    if salida_limpia:
        destino = rutas.resolver_ruta_segura(raiz, salida_limpia)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(codigo, encoding="utf-8")
        ruta_exportada = str(destino)

    return {
        "ok": True,
        "slug": norm["slug"],
        "formato": fmt,
        "wcag_ok": validacion["wcag_ok"],
        "advertencias": validacion["advertencias"],
        "tokens_archivo": str(proyecto_local.carpeta_map(raiz) / "tokens.json"),
        "decision_archivo": decision["archivo"],
        "archivo_salida": ruta_exportada,
        "codigo": codigo,
    }
