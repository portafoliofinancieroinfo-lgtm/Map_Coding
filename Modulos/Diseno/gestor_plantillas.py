"""Carga y almacenamiento de plantillas JSON/HTML desde Plantillas/."""

import json
from pathlib import Path
import re
import shutil
from typing import Any

from Backend import rutas
from Modulos.Diseno import tokens


def listar_plantillas(directorio: Path | None = None) -> list[dict[str, Any]]:
    """Lista todas las plantillas JSON disponibles en Plantillas/."""
    carpeta = directorio or rutas.PLANTILLAS
    if not carpeta.exists():
        return []

    resultado: list[dict[str, Any]] = []
    for archivo in sorted(carpeta.glob("*.json")):
        try:
            contenido = json.loads(archivo.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        contenido.setdefault("codigo", archivo.stem)
        contenido["archivo"] = archivo.name
        resultado.append(contenido)
    return resultado


def cargar_plantilla(codigo: str, directorio: Path | None = None) -> dict[str, Any] | None:
    """Carga una plantilla JSON o HTML por su codigo base; un codigo con separadores o '..' no existe."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", codigo):
        return None
    carpeta = directorio or rutas.PLANTILLAS
    ruta_json = carpeta / f"{codigo}.json"
    if ruta_json.exists():
        datos = json.loads(ruta_json.read_text(encoding="utf-8"))
        datos.setdefault("codigo", codigo)
        datos["archivo"] = ruta_json.name
        return datos

    ruta_html = carpeta / f"{codigo}.html"
    if ruta_html.exists():
        return {
            "codigo": codigo,
            "archivo": ruta_html.name,
            "html": ruta_html.read_text(encoding="utf-8"),
        }
    return None


def sanitizar_codigo_plantilla(codigo: str) -> str:
    """Normaliza un codigo de plantilla para evitar rutas inseguras."""
    base = Path(codigo.strip()).stem
    limpio = re.sub(r"[^a-zA-Z0-9_-]+", "_", base).strip("_").lower()
    if not limpio:
        raise ValueError("El codigo de plantilla no puede estar vacio.")
    return limpio


def guardar_plantilla(
    codigo: str,
    datos: dict[str, Any],
    directorio: Path | None = None,
) -> dict[str, Any]:
    """Guarda una plantilla JSON de forma segura dentro de Plantillas/ y devuelve sus metadatos."""
    if not isinstance(datos, dict):
        raise TypeError("Los datos de la plantilla deben ser un diccionario.")

    codigo_limpio = sanitizar_codigo_plantilla(codigo)
    carpeta = (directorio or rutas.PLANTILLAS).resolve()
    carpeta.mkdir(parents=True, exist_ok=True)

    destino = (carpeta / f"{codigo_limpio}.json").resolve()
    if destino.parent != carpeta:
        raise ValueError("Ruta de plantilla no permitida.")

    contenido = dict(datos)
    contenido["codigo"] = codigo_limpio
    destino.write_text(
        json.dumps(contenido, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    contenido["archivo"] = destino.name
    contenido["ruta"] = str(destino)
    return contenido


def exportar_kit_web(ruta_destino: str) -> dict[str, Any]:
    """Exporta tokens_m13.css y tokens_estudio.json hacia <ruta_destino>/Map_Studio_Tokens/."""
    if not ruta_destino or not ruta_destino.strip():
        raise ValueError("La ruta de destino no puede estar vacia.")

    destino_base = Path(ruta_destino).expanduser()
    if not destino_base.exists():
        raise FileNotFoundError(f"La ruta de destino no existe: {destino_base}")
    if not destino_base.is_dir():
        raise ValueError(f"La ruta de destino debe ser una carpeta: {destino_base}")

    carpeta_salida = (destino_base / "Map_Studio_Tokens").resolve()
    carpeta_salida.mkdir(parents=True, exist_ok=True)

    ruta_css_origen = rutas.PLANTILLAS / "tokens_m13.css"
    ruta_css_destino = carpeta_salida / "tokens_m13.css"
    if ruta_css_origen.is_file():
        shutil.copy2(ruta_css_origen, ruta_css_destino)
    else:
        paleta = tokens.PALETA_M13
        lineas_css = [":root {"] + [
            f"  --m13-{clave.replace('_', '-')}: {valor};"
            for clave, valor in paleta.items()
        ] + ["}"]
        ruta_css_destino.write_text("\n".join(lineas_css) + "\n", encoding="utf-8")

    ruta_json_destino = carpeta_salida / "tokens_estudio.json"
    ruta_json_destino.write_text(
        json.dumps(tokens.obtener_tokens_estudio(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return {
        "ok": True,
        "carpeta_salida": str(carpeta_salida),
        "archivos": [str(ruta_css_destino), str(ruta_json_destino)],
    }
