"""Encuadre 9:16 que sigue al rostro: detecta caras en fotogramas muestreados y genera el recorte de FFmpeg."""

import json
import subprocess
from pathlib import Path

ANCHO_SALIDA = 1080
ALTO_SALIDA = 1920
_ANCHO_MUESTRA = 640
_MAX_MUESTRAS = 120  # limita el coste en videos largos
_MAX_PUNTOS = 12  # puntos de la trayectoria que viajan en la expresion de FFmpeg
_VENTANA_SUAVIZADO = 5
_ZONA_MUERTA_PX = 80  # si la cara casi no se mueve, el encuadre queda fijo


def sondear_video(ruta: str | Path) -> tuple[int, int, float]:
    """Ancho, alto y duracion (s) del video con ffprobe."""
    try:
        resultado = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=width,height:format=duration",
                "-of", "json", str(ruta),
            ],
            capture_output=True,
            check=True,
            timeout=60,
        )
        datos = json.loads(resultado.stdout)
        flujo = datos["streams"][0]
        return int(flujo["width"]), int(flujo["height"]), float(datos.get("format", {}).get("duration") or 0.0)
    except (subprocess.SubprocessError, OSError, KeyError, IndexError, ValueError) as exc:
        raise RuntimeError(f"No se pudo leer el video con ffprobe: {exc}") from exc


def detectar_centros(ruta: str | Path, ancho: int, alto: int, duracion: float) -> tuple[list[float], list[float | None]]:
    """Muestrea el video y devuelve (tiempos, centro horizontal normalizado 0-1 del rostro mayor o None)."""
    import cv2  # type: ignore
    import numpy as np  # type: ignore

    fps = min(2.0, _MAX_MUESTRAS / max(duracion, 1.0))
    alto_muestra = 2 * round(alto * _ANCHO_MUESTRA / ancho / 2)
    try:
        crudo = subprocess.run(
            [
                "ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(ruta),
                "-vf", f"fps={fps},scale={_ANCHO_MUESTRA}:{alto_muestra},format=gray",
                "-f", "rawvideo", "-",
            ],
            capture_output=True,
            check=True,
            timeout=600,
        ).stdout
    except (subprocess.SubprocessError, OSError) as exc:
        raise RuntimeError(f"No se pudieron muestrear los fotogramas: {exc}") from exc

    tamano = _ANCHO_MUESTRA * alto_muestra
    cantidad = len(crudo) // tamano
    cascada = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    if cascada.empty():
        raise RuntimeError("OpenCV no encontro el detector de rostros.")

    tiempos: list[float] = []
    centros: list[float | None] = []
    for indice in range(cantidad):
        cuadro = np.frombuffer(crudo, dtype=np.uint8, count=tamano, offset=indice * tamano).reshape(alto_muestra, _ANCHO_MUESTRA)
        caras = cascada.detectMultiScale(cuadro, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
        tiempos.append(indice / fps)
        if len(caras):
            x, _y, ancho_cara, alto_cara = max(caras, key=lambda c: c[2] * c[3])
            centros.append(float(x + ancho_cara / 2) / _ANCHO_MUESTRA)
        else:
            centros.append(None)
    return tiempos, centros


def trayectoria(
    tiempos: list[float],
    centros: list[float | None],
    ancho: int,
    alto: int,
    duracion: float,
) -> list[tuple[float, float]] | None:
    """Puntos (t, x del recorte en px) tras escalar a 1080x1920, o None si no hay rostro o no hay margen."""
    import numpy as np  # type: ignore

    conocidos = [(t, c) for t, c in zip(tiempos, centros) if c is not None]
    if not conocidos:
        return None
    factor = max(ANCHO_SALIDA / ancho, ALTO_SALIDA / alto)
    ancho_escalado = round(ancho * factor)
    margen = ancho_escalado - ANCHO_SALIDA
    if margen <= 0:
        return None  # el video ya es tan estrecho como la salida: no hay donde desplazar el recorte

    t_conocidos = np.array([t for t, _ in conocidos])
    c_conocidos = np.array([c for _, c in conocidos])
    serie = np.interp(np.array(tiempos), t_conocidos, c_conocidos)  # huecos: interpola; extremos: constante
    mitad = _VENTANA_SUAVIZADO // 2
    relleno = np.pad(serie, mitad, mode="edge")
    suave = np.convolve(relleno, np.ones(_VENTANA_SUAVIZADO) / _VENTANA_SUAVIZADO, mode="valid")
    x = np.clip(suave * ancho_escalado - ANCHO_SALIDA / 2, 0, margen)

    if float(x.max() - x.min()) < _ZONA_MUERTA_PX:
        return [(0.0, round(float(np.median(x)), 1))]
    if len(x) > _MAX_PUNTOS:
        elegidos = np.linspace(0, len(x) - 1, _MAX_PUNTOS).round().astype(int)
    else:
        elegidos = np.arange(len(x))
    puntos = [(round(float(tiempos[i]), 3), round(float(x[i]), 1)) for i in elegidos]
    puntos[0] = (0.0, puntos[0][1])
    if duracion > puntos[-1][0]:
        puntos.append((round(duracion, 3), puntos[-1][1]))
    return puntos


def expresion_x(puntos: list[tuple[float, float]]) -> str:
    """Expresion de FFmpeg para x(t) con interpolacion lineal entre puntos (constante si hay uno)."""
    if len(puntos) == 1:
        return f"{puntos[0][1]:g}"
    expr = f"{puntos[-1][1]:g}"
    for i in range(len(puntos) - 2, -1, -1):
        (t0, x0), (t1, x1) = puntos[i], puntos[i + 1]
        if t1 <= t0:
            continue
        tramo = f"{x0:g}+({x1:g}-{x0:g})*(t-{t0:g})/({t1:g}-{t0:g})"
        expr = f"if(lt(t,{t1:g}),{tramo},{expr})"
    return expr


def filtro_rostro(ruta: str | Path) -> tuple[str | None, str]:
    """Filtros scale+crop que siguen al rostro; (None, motivo) si hay que usar el recorte centrado."""
    try:
        ancho, alto, duracion = sondear_video(ruta)
        tiempos, centros = detectar_centros(ruta, ancho, alto, duracion)
    except (RuntimeError, ImportError) as exc:
        return None, f"No se pudo seguir el rostro ({exc}); se uso el recorte centrado."
    puntos = trayectoria(tiempos, centros, ancho, alto, duracion)
    if puntos is None:
        return None, "No se detecto ningun rostro o el video no admite desplazamiento; se uso el recorte centrado."
    factor = max(ANCHO_SALIDA / ancho, ALTO_SALIDA / alto)
    escala = f"scale={round(ancho * factor)}:{round(alto * factor)}"
    detectados = sum(1 for c in centros if c is not None)
    nota = f"Rostro detectado en {detectados} de {len(centros)} muestras; {len(puntos)} punto(s) de seguimiento."
    return f"{escala},crop={ANCHO_SALIDA}:{ALTO_SALIDA}:x='{expresion_x(puntos)}'", nota
