"""Análisis de proyectos (capas, disco, paridad, duplicados, CSS muerto, usos, índice, verificar) sin instalar Map_editor."""
import contextlib
import io
from pathlib import Path

from . import motor

COMANDOS = ("indice", "usos", "capas", "disco", "paridad", "paridad-back", "duplicados", "css-muerto", "bd", "verificar", "auditar", "proporciones")


def ejecutar(raiz: str | Path, comando: str, argumento: str | None = None, solo_back: bool = False,
             estricto: bool = False) -> tuple[int, str]:
    """Corre un comando sobre la carpeta `raiz` y devuelve (código de salida, texto)."""
    if comando not in COMANDOS:
        raise ValueError("comando desconocido: %s (válidos: %s)" % (comando, ", ".join(COMANDOS)))
    carpeta = Path(raiz).resolve()
    if not carpeta.is_dir():
        raise ValueError("no es una carpeta: %s" % carpeta)
    mapa = carpeta / ".agentes"
    if comando == "usos" and not argumento:
        raise ValueError("usos necesita un componente")
    salida = io.StringIO()
    try:
        with contextlib.redirect_stdout(salida):
            if comando == "indice":
                codigo = motor.indice(mapa, argumento)
            elif comando == "usos":
                codigo = motor.usos(mapa, argumento)
            elif comando == "auditar":
                codigo = motor.auditar(mapa, estricto=estricto)
            elif comando == "proporciones":  # argumento = URL completa a auditar (no hay url_app sin mapa instalado)
                codigo = motor.proporciones(mapa, url=argumento, estricto=estricto)
            elif comando == "verificar":
                codigo = motor.verificar(mapa, solo_back=solo_back)
            else:
                codigo = getattr(motor, comando.replace("-", "_"))(mapa)
    except (motor.Fallo, OSError) as e:
        return 2, "ERROR: %s" % e
    return codigo, salida.getvalue()
