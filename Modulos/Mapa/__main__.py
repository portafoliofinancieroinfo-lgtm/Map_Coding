"""python -m Modulos.Mapa RAIZ COMANDO [argumento] [--solo-back] [--estricto]"""
import sys

from . import COMANDOS, ejecutar

if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    args = [a for a in sys.argv[1:] if a not in ("--solo-back", "--estricto")]
    if len(args) < 2 or args[1] not in COMANDOS:
        sys.exit("uso: python -m Modulos.Mapa RAIZ {%s} [argumento] [--solo-back] [--estricto]" % "|".join(COMANDOS))
    codigo, texto = ejecutar(args[0], args[1], args[2] if len(args) > 2 else None, "--solo-back" in sys.argv, "--estricto" in sys.argv)
    print(texto, end="")
    sys.exit(codigo)
