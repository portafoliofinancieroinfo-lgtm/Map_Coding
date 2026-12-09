"""Interfaz de procesamiento multimedia con FFmpeg y Faster-Whisper usando cola_gpu."""

from functools import cache
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
from typing import Any

from Backend import cola_gpu, rutas
from Modulos.Multimedia import encuadre as encuadre_rostro


def verificar_ffmpeg() -> bool:
    """Indica si el binario ffmpeg esta disponible en el PATH."""
    return shutil.which("ffmpeg") is not None


def verificar_faster_whisper() -> bool:
    """Indica si el paquete faster_whisper esta disponible para importar."""
    return importlib.util.find_spec("faster_whisper") is not None


def estado_multimedia() -> dict[str, Any]:
    """Devuelve el estado de disponibilidad de FFmpeg, Faster-Whisper y cola_gpu."""
    ruta_ffmpeg = shutil.which("ffmpeg")
    ffmpeg_ok = ruta_ffmpeg is not None
    whisper_ok = verificar_faster_whisper()
    return {
        "ffmpeg_disponible": ffmpeg_ok,
        "ruta_ffmpeg": ruta_ffmpeg,
        "faster_whisper_disponible": whisper_ok,
        "motor_gpu_activo": cola_gpu.cola_gpu.motor_activo,
        "listo": ffmpeg_ok and whisper_ok,
    }


def _formatear_tiempo_ass(segundos: float) -> str:
    """Convierte segundos a formato de tiempo ASS (H:MM:SS.CC)."""
    total_cs = max(0, int(round(segundos * 100)))
    horas, resto = divmod(total_cs, 360000)
    minutos, resto = divmod(resto, 6000)
    segs, cs = divmod(resto, 100)
    return f"{horas}:{minutos:02d}:{segs:02d}.{cs:02d}"


def generar_subtitulos_ass(
    segmentos: list[dict[str, Any]],
    ruta_ass: Path,
    color_primario: str = "&H00FFFFFF",
    color_acento: str = "&H00EDF9AF",
) -> Path:
    """Genera un archivo de subtitulos .ass real con estilos M13."""
    destino = Path(ruta_ass)
    destino.parent.mkdir(parents=True, exist_ok=True)

    encabezado = "\n".join(
        [
            "[Script Info]",
            "Title: Map_Studio Subtitulos M13",
            "ScriptType: v4.00+",
            "PlayResX: 1080",
            "PlayResY: 1920",
            "ScaledBorderAndShadow: yes",
            "",
            "[V4+ Styles]",
            (
                "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
                "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
                "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
                "Alignment, MarginL, MarginR, MarginV, Encoding"
            ),
            (
                f"Style: M13_Base,Space Grotesk,64,{color_primario},{color_acento},"
                "&H003A040D,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,60,60,220,1"
            ),
            (
                f"Style: M13_Acento,Space Grotesk,68,{color_acento},{color_primario},"
                "&H003A040D,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,60,60,220,1"
            ),
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        ]
    )

    lineas_eventos: list[str] = []
    for seg in segmentos:
        inicio = float(seg.get("inicio", seg.get("start", 0.0)))
        fin = float(seg.get("fin", seg.get("end", inicio + 2.0)))
        if fin <= inicio:
            fin = inicio + 0.5
        texto_raw = str(seg.get("texto", seg.get("text", ""))).strip()
        if not texto_raw:
            continue
        texto_ass = texto_raw.replace("\r\n", "\n").replace("\n", "\\N")
        estilo = "M13_Acento" if seg.get("acento") else "M13_Base"
        lineas_eventos.append(
            f"Dialogue: 0,{_formatear_tiempo_ass(inicio)},{_formatear_tiempo_ass(fin)},"
            f"{estilo},,0,0,0,,{texto_ass}"
        )

    contenido = encabezado + ("\n" + "\n".join(lineas_eventos) if lineas_eventos else "") + "\n"
    destino.write_text(contenido, encoding="utf-8")
    return destino


def _construir_comando_vertical(
    origen: Path,
    salida: Path,
    ruta_ass: Path | None,
    ruta_portada: Path | None,
    filtro_recorte: str | None = None,
) -> list[str]:
    """Construye el comando FFmpeg para recorte 9:16 (1080x1920), subtitulos y portada.

    filtro_recorte reemplaza el recorte centrado (p. ej. el que sigue al rostro).
    """
    filtros = [filtro_recorte] if filtro_recorte else ["scale=1080:1920:force_original_aspect_ratio=increase", "crop=1080:1920"]
    if ruta_ass is not None:
        ruta_ass_escapada = str(ruta_ass).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        filtros.append(f"ass='{ruta_ass_escapada}'")

    comando = ["ffmpeg", "-y", "-i", str(origen)]
    if ruta_portada is not None:
        comando.extend(["-i", str(ruta_portada)])
        filtro_video = ",".join(filtros)
        comando.extend(
            [
                "-filter_complex",
                (
                    f"[0:v]{filtro_video}[vbase];"
                    "[1:v]scale=1080:1920:force_original_aspect_ratio=increase,"
                    "crop=1080:1920[vportada];"
                    "[vbase][vportada]overlay=0:0:enable='between(t,0,0.4)'[vout]"
                ),
                "-map",
                "[vout]",
                "-map",
                "0:a?",
            ]
        )
    else:
        comando.extend(["-vf", ",".join(filtros)])

    comando.extend(["-c:v", "libx264", "-preset", "medium", "-c:a", "aac", str(salida)])
    return comando


def _cola_error(exc: Exception) -> str:
    """Ultimos 500 caracteres del stderr de FFmpeg, o el propio error si no lo hay."""
    salida = getattr(exc, "stderr", None)
    texto = salida.decode("utf-8", errors="replace") if isinstance(salida, bytes) else str(exc)
    return texto.strip()[-500:]


def _decodificar_audio(ruta: str | Path) -> Any:
    """Decodifica cualquier audio/video a float32 mono 16 kHz con FFmpeg para faster-whisper.

    faster-whisper 1.2.x falla al abrir archivos con av>=19 (metadata_errors); pasarle el array evita av.
    """
    import numpy as np  # type: ignore

    try:
        resultado = subprocess.run(
            ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(ruta), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
            capture_output=True,
            check=True,
            timeout=600,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"FFmpeg no pudo leer el audio (el video puede no tener pista de audio): {_cola_error(exc)}") from exc
    return np.frombuffer(resultado.stdout, dtype=np.float32)


@cache
def _registrar_dlls_cuda() -> None:
    """En Windows pip deja cublas/cudnn en site-packages/nvidia/*/bin, fuera de la ruta de busqueda de DLL."""
    if os.name != "nt":
        return
    try:
        import nvidia  # type: ignore
    except ImportError:
        return
    for base in nvidia.__path__:
        for carpeta in Path(base).glob("*/bin"):
            os.add_dll_directory(str(carpeta))
            os.environ["PATH"] = f"{carpeta}{os.pathsep}{os.environ.get('PATH', '')}"


def _transcribir_whisper(modelo_whisper: str, audio: Any, idioma: str | None = None) -> tuple[list[Any], Any, str]:
    """Transcribe con faster-whisper en GPU y, si faltan las librerias CUDA, repite en CPU."""
    from faster_whisper import WhisperModel  # type: ignore

    _registrar_dlls_cuda()
    for dispositivo, tipo in (("cuda", "float16"), ("cpu", "int8")):
        try:
            modelo = WhisperModel(modelo_whisper, device=dispositivo, compute_type=tipo)
            segmentos, info = modelo.transcribe(audio, beam_size=5, language=idioma)
            return list(segmentos), info, dispositivo
        except RuntimeError:
            if dispositivo == "cpu":
                raise
    raise RuntimeError("sin dispositivo de transcripcion")  # inalcanzable, satisface al tipador


def procesar_clip_vertical(
    ruta_video: str,
    quemar_subtitulos: bool = True,
    ruta_portada: str | None = None,
    modelo_whisper: str = "small",
    idioma: str | None = None,
    encuadre: str = "centro",
    modelo_ollama_previo: str | None = None,
) -> dict[str, Any]:
    """Prepara y ejecuta el recorte 9:16 (1080x1920) con subtitulos ASS y portada opcional."""
    if not ruta_video or not ruta_video.strip():
        raise ValueError("La ruta del video no puede estar vacia.")

    if encuadre not in ("centro", "rostro"):
        raise ValueError("encuadre debe ser 'centro' o 'rostro'.")
    origen = Path(ruta_video)
    if not origen.is_file():
        raise FileNotFoundError(f"No existe el archivo de video: {origen}")

    portada_path: Path | None = None
    if ruta_portada and ruta_portada.strip():
        portada_path = Path(ruta_portada)
        if not portada_path.is_file():
            raise FileNotFoundError(f"No existe la portada indicada: {portada_path}")

    rutas.asegurar_directorios()
    salida_video = rutas.EXPORTACIONES / f"{origen.stem}_vertical_9x16.mp4"
    ruta_ass = rutas.EXPORTACIONES / f"{origen.stem}_subtitulos.ass" if quemar_subtitulos else None
    comando = _construir_comando_vertical(
        origen=origen,
        salida=salida_video,
        ruta_ass=ruta_ass,
        ruta_portada=portada_path,
    )

    if not verificar_ffmpeg():
        return {
            "ok": False,
            "estado": "ffmpeg_no_instalado",
            "ruta_salida": str(salida_video),
            "ruta_subtitulos": str(ruta_ass) if ruta_ass else None,
            "comando_ffmpeg": comando,
            "comando_texto": subprocess.list2cmdline(comando),
        }

    encuadre_aplicado, nota_encuadre = "centro", None
    if encuadre == "rostro":
        filtro_recorte, nota_encuadre = encuadre_rostro.filtro_rostro(origen)
        if filtro_recorte:
            encuadre_aplicado = "rostro"
            comando = _construir_comando_vertical(
                origen=origen,
                salida=salida_video,
                ruta_ass=ruta_ass,
                ruta_portada=portada_path,
                filtro_recorte=filtro_recorte,
            )

    if quemar_subtitulos and ruta_ass is not None:
        with cola_gpu.cola_gpu.turno_gpu("faster_whisper", modelo_ollama_previo=modelo_ollama_previo):
            if not verificar_faster_whisper():
                return {
                    "ok": False,
                    "estado": "faster_whisper_no_instalado",
                    "ruta_salida": str(salida_video),
                    "ruta_subtitulos": str(ruta_ass),
                    "comando_ffmpeg": comando,
                    "comando_texto": subprocess.list2cmdline(comando),
                }

            segmentos_raw, _info, _dispositivo = _transcribir_whisper(modelo_whisper, _decodificar_audio(origen), idioma)
            segmentos = [
                {
                    "inicio": float(getattr(seg, "start", 0.0)),
                    "fin": float(getattr(seg, "end", 0.0)),
                    "texto": str(getattr(seg, "text", "")).strip(),
                }
                for seg in segmentos_raw
                if str(getattr(seg, "text", "")).strip()
            ]
            generar_subtitulos_ass(segmentos, ruta_ass)

    try:
        subprocess.run(comando, check=True, capture_output=True, timeout=3600)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"FFmpeg fallo al generar el clip: {_cola_error(exc)}") from exc
    return {
        "ok": True,
        "estado": "completado",
        "encuadre": encuadre_aplicado,
        "nota_encuadre": nota_encuadre,
        "ruta_salida": str(salida_video),
        "ruta_subtitulos": str(ruta_ass) if ruta_ass else None,
        "comando_ffmpeg": comando,
        "comando_texto": subprocess.list2cmdline(comando),
    }
