# Copia adaptada de Map_editor/motor/mapa.py (Sanjo). shortcut: copia, no dependencia; si Map_editor cambia, re-sincronizar a mano.
#!/usr/bin/env python3
"""Instalador y mantenimiento del mapa visual. Solo biblioteca estándar, sin red.

Desde el repositorio:  python Plantilla/motor/mapa.py instalar RUTA_PROYECTO [--carpeta Map_editor]
Ya instalado:          python Map_editor/motor/mapa.py [actualizar|validar|cambios|revisado|indice|auditar|abrir]
"""
import argparse
import base64
import contextlib
import fnmatch
import hashlib
import html
import io
import json
import os
import posixpath
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import webbrowser
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, quote, urlparse

MOTOR_DIR = Path(__file__).resolve().parent
AQUI = MOTOR_DIR.parent  # solo para instalar/abrir; Map_Coding usa el mapa virtual RAIZ/.agentes
MOTOR = ("motor/lienzo.js", "motor/lienzo.css", "motor/mapa.py", "motor/AGENTES.md", "Abrir mapa.exe")  # se sobrescriben al reinstalar
PROPIOS = ("motor/index.html", "motor/tokens.css", "motor/estilos.css", "objetos/objetos.css")
EJEMPLOS = (
    "objetos/01-ejemplo.js",
    "pantallas/00-app.js",
    "pantallas/01-plantas.js",
    "pantallas/02-riego.js",
    "pantallas/03-ajustes.js",
)  # solo en instalación nueva
COMPONENTES = (".jsx", ".tsx", ".vue", ".svelte", ".html")
OMITIR = {"node_modules", "dist", "build", "out", "vendor", "__pycache__", "venv", "env", "site-packages"}


class Fallo(Exception):
    pass


def leer(ruta):
    """Texto UTF-8 de un archivo propio del mapa; si no lo es, se aborta antes que corromperlo."""
    try:
        return ruta.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        raise Fallo("%s no está en UTF-8" % ruta)


def escribir(ruta, texto):
    if os.path.islink(str(ruta)):
        raise Fallo("%s es un enlace; no se escribe a través de él" % ruta)
    datos = texto.encode("utf-8")
    if not ruta.exists() or ruta.read_bytes() != datos:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(datos)


def a_json(valor):
    return json.dumps(valor, ensure_ascii=False, indent=2) + "\n"


def relativa_segura(ruta):
    return not (re.match(r"[\\/]|[A-Za-z]:", ruta) or "\\" in ruta or ".." in ruta.split("/"))


def es_virtual(mapa):
    """Map_Coding analiza cualquier carpeta sin instalar Map_editor: el «mapa» es RAIZ/.agentes (no existe)."""
    return mapa.name == ".agentes" and not (mapa / "motor").exists()


def leer_config(mapa):
    archivo = mapa / "motor" / "mapa.json"
    if es_virtual(mapa):
        # Map_Coding solo escribe en RAIZ/.agentes; allí puede haber un mapa.json opcional (ignorar, tokens, rutas_obsoletas)
        config = {"proyecto": mapa.resolve().parent.name, "raiz": "..", "tokens": None, "ignorar": [], "url_app": None}
        propio = mapa / "mapa.json"
        if propio.is_file():
            config.update(json.loads(leer(propio).lstrip("\ufeff")))
        return config
    if not archivo.is_file():
        raise Fallo("%s no es un mapa instalado (falta motor/mapa.json). Usa: instalar RUTA_PROYECTO" % mapa)
    try:
        c = json.loads(leer(archivo).lstrip("\ufeff"))
        textos = lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v)
        c.setdefault("tokens", None)
        c.setdefault("ignorar", [])
        c.setdefault("url_app", None)
        url_app = c["url_app"]
        url_valida = url_app is None or (
            isinstance(url_app, str)
            and re.match(r"^http://(127\.0\.0\.1|localhost)(:\d+)?/?$", url_app.strip(), re.I) is not None
        )
        valido = (isinstance(c["proyecto"], str) and isinstance(c["raiz"], str)
                  and not re.match(r"[\\/]|[A-Za-z]:", c["raiz"]) and (c["tokens"] is None or textos(c["tokens"]))
                  and textos(c["ignorar"]) and url_valida)
    except (ValueError, KeyError, TypeError, AttributeError):
        valido = False
    if not valido:
        raise Fallo("%s inválido: se espera proyecto, raiz (relativa), tokens (null o lista), ignorar (lista), url_app (null o http://127.0.0.1|localhost)" % archivo)
    return c


# ---------------------------------------------------------------- archivos del anfitrión

def es_enlace(ruta):
    """Symlink o junction de Windows."""
    real = os.path.join(os.path.realpath(os.path.dirname(ruta)), os.path.basename(ruta))
    return os.path.islink(ruta) or os.path.normcase(os.path.realpath(ruta)) != os.path.normcase(real)


def recorrer(mapa, config):
    """(ruta relativa con "/", Path) de cada archivo del anfitrión, sin carpetas omitidas ni ignorados."""
    raiz = (mapa / config["raiz"]).resolve()
    if not raiz.is_dir():
        raise Fallo("La raíz del proyecto no existe: %s" % raiz)
    ignorado = lambda rel: any(fnmatch.fnmatchcase(rel, p) for p in config["ignorar"])
    for carpeta, subcarpetas, nombres in os.walk(str(raiz)):
        subcarpetas[:] = [
            d for d in subcarpetas
            if not d.startswith(".") and d.lower() not in OMITIR
            and not es_enlace(os.path.join(carpeta, d))
            and not os.path.isfile(os.path.join(carpeta, d, "pyvenv.cfg"))
            and Path(carpeta, d).resolve() != mapa
        ]
        for nombre in nombres:
            ruta = Path(carpeta, nombre)
            rel = ruta.relative_to(raiz).as_posix()
            if (not nombre.startswith(".") and not es_enlace(str(ruta)) and ruta.is_file() and not ignorado(rel)
                    # nombres no representables en UTF-8 (posible en Linux) no caben en el mapa
                    and rel.encode("utf-8", "ignore").decode("utf-8") == rel):
                yield rel, ruta


def archivos_interfaz(mapa, config):
    """{ruta relativa con "/": Path} de los .css y componentes del proyecto anfitrión."""
    raiz = (mapa / config["raiz"]).resolve()
    salida = {rel: ruta for rel, ruta in recorrer(mapa, config) if ruta.suffix.lower() in COMPONENTES + (".css",)}
    for rel in config["tokens"] or []:
        ruta = raiz / rel
        if not relativa_segura(rel) or not rel.lower().endswith(".css") or raiz not in ruta.resolve().parents:
            raise Fallo("motor/mapa.json, tokens: '%s' debe ser un .css relativo y dentro del proyecto" % rel)
        if ruta.is_file():
            salida[posixpath.normpath(rel)] = ruta
        else:
            print("aviso: token CSS inexistente: %s" % rel)
    return dict(sorted(salida.items()))


def variables_css(ruta):
    texto = ruta.read_bytes().decode("utf-8-sig", "replace")
    texto = re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
    pares = {}
    for nombre, valor in re.findall(r"(?<=[{;])\s*(--[\w-]+)\s*:([^;{}]*)(?=[;}])", texto):
        pares.setdefault(nombre, " ".join(valor.split()))
    return pares


# ---------------------------------------------------------------- módulos, pantallas y validación

REMOTO = re.compile(r"^(https?:|//)", re.I)
URL_REMOTA = re.compile(r"(url\(\s*['\"]?|@import\s+['\"]|image-set\([^;]*?['\"])\s*(https?:|//)", re.I)


class Revisor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.errores, self.en_style = [], False

    def handle_starttag(self, etiqueta, atributos):
        if etiqueta in ("script", "iframe", "object", "embed", "meta",
                        "noscript", "noembed", "noframes", "xmp", "plaintext"):
            self.errores.append("etiqueta <%s> prohibida" % etiqueta)
        self.en_style = etiqueta == "style"
        for nombre, valor in atributos:
            junto = re.sub(r"[\x00-\x20]", "", valor or "")
            if nombre.startswith("on"):
                self.errores.append("atributo %s prohibido" % nombre)
            if "javascript:" in junto.lower():
                self.errores.append("javascript: prohibido")
            remoto = nombre in ("src", "href", "xlink:href", "poster", "data", "action", "formaction",
                                "background", "to", "from") and REMOTO.match(junto)
            if nombre in ("srcset", "values"):
                remoto = any(REMOTO.match(x.strip()) for x in re.split("[,;]", valor or ""))
            if remoto or URL_REMOTA.search(valor or ""):
                self.errores.append("recurso remoto en %s" % nombre)

    def handle_endtag(self, etiqueta):
        self.en_style = False

    def handle_data(self, texto):
        if self.en_style and URL_REMOTA.search(texto):
            self.errores.append("recurso remoto en <style>")


def errores_html(texto):
    revisor = Revisor()
    try:
        revisor.feed(texto)
        revisor.close()
    except Exception as e:  # HTMLParser puede fallar con declaraciones malformadas
        return ["html ilegible: %s" % e]
    return revisor.errores


def parsear_llamada(texto, permitidas):
    hueco = re.compile(r"(\s+|/\*.*?\*/|//[^\n]*)*", re.S)
    texto = texto.lstrip("\ufeff")
    nombres = "|".join(re.escape(n) for n in permitidas)
    inicio = re.compile(r"MAPA\.(%s)\(\s*" % nombres).match(texto, hueco.match(texto).end())
    if not inicio:
        esperado = " o ".join("MAPA.%s(<JSON>);" % n for n in permitidas)
        raise ValueError("se esperaba %s" % esperado)

    def no_estricto(c):
        raise ValueError("%s no es JSON estricto" % c)

    datos, fin = json.JSONDecoder(parse_constant=no_estricto).raw_decode(texto, inicio.end())
    cierre = re.compile(r"\s*\)\s*;?").match(texto, fin)
    if not cierre or hueco.match(texto, cierre.end()).end() != len(texto):
        raise ValueError("contenido inesperado después del JSON")
    return inicio.group(1), datos


def parsear_modulo(texto):
    return parsear_llamada(texto, ("modulo",))[1]


def revisar_modulos(mapa, archivos):
    """Valida archivos objetos/*.js. Devuelve (errores, avisos, [(archivo, objeto)])."""
    raiz = mapa / leer_config(mapa)["raiz"]
    errores, avisos, objetos, vistos = [], [], [], {}
    texto = lambda d, k: isinstance(d.get(k), str) and d[k].strip() != ""
    for archivo in archivos:
        donde = "objetos/" + archivo.name
        try:
            m = parsear_modulo(leer(archivo))
        except (ValueError, Fallo, OSError, RecursionError) as e:
            errores.append("%s: %s" % (donde, e))
            continue
        if not (isinstance(m, dict) and texto(m, "id") and texto(m, "nombre") and isinstance(m.get("objetos"), list)):
            errores.append("%s: el módulo necesita id, nombre y objetos (lista)" % donde)
            continue
        for i, o in enumerate(m["objetos"]):
            if not isinstance(o, dict) or not texto(o, "id"):
                errores.append("%s: objeto #%d sin id" % (donde, i + 1))
                continue
            quien = "%s [%s]" % (donde, o["id"])
            fallos = []
            if o["id"] in vistos:
                fallos.append("id repetido (ya está en %s)" % vistos[o["id"]])
            vistos.setdefault(o["id"], donde)
            if not texto(o, "nombre"):
                fallos.append("falta nombre")
            for k in ("origen", "nota"):
                if k in o and not isinstance(o[k], str):
                    fallos.append("%s debe ser texto" % k)
            if "apps" in o and not (isinstance(o["apps"], list) and all(isinstance(a, str) for a in o["apps"])):
                fallos.append("apps debe ser una lista de textos")
            variantes = o.get("variantes")
            if not isinstance(variantes, list) or not variantes:
                fallos.append("necesita al menos una variante")
                variantes = []
            for v in variantes:
                if not (isinstance(v, dict) and texto(v, "nombre") and isinstance(v.get("html"), str)):
                    fallos.append("cada variante necesita nombre y html")
                else:
                    fallos += ["variante '%s': %s" % (v["nombre"], e) for e in errores_html(v["html"])]
            origen = o.get("origen")
            if isinstance(origen, str) and origen:
                if not relativa_segura(origen):
                    fallos.append('origen debe ser relativo al proyecto y con "/": %s' % origen)
                elif not (raiz / origen).exists():
                    avisos.append("%s: el origen no existe: %s" % (quien, origen))
            errores += ["%s: %s" % (quien, f) for f in fallos]
            objetos.append((archivo.name, o))
    return errores, avisos, objetos


def revisar_pantallas(mapa, archivos):
    """Valida archivos pantallas/*.js. Devuelve (errores, avisos, [(archivo, tipo, datos)])."""
    raiz = mapa / leer_config(mapa)["raiz"]
    errores, avisos, registros = [], [], []
    vistos_pan, vistos_dlg = {}, {}
    texto = lambda d, k: isinstance(d.get(k), str) and d[k].strip() != ""
    for archivo in archivos:
        donde = "pantallas/" + archivo.name
        try:
            tipo, datos = parsear_llamada(leer(archivo), ("app", "pantalla"))
        except (ValueError, Fallo, OSError, RecursionError) as e:
            errores.append("%s: %s" % (donde, e))
            continue
        if not isinstance(datos, dict):
            errores.append("%s: se esperaba un objeto JSON" % donde)
            continue
        if tipo == "app":
            fallos = []
            for k in ("nombre", "inicio", "marco"):
                if k in datos and not isinstance(datos[k], str):
                    fallos.append("%s debe ser texto" % k)
            if isinstance(datos.get("marco"), str):
                fallos += ["marco: %s" % e for e in errores_html(datos["marco"])]
            errores += ["%s: %s" % (donde, f) for f in fallos]
            registros.append((archivo.name, tipo, datos))
            continue

        if not texto(datos, "id"):
            errores.append("%s: falta id de pantalla" % donde)
            continue
        quien = "%s [%s]" % (donde, datos["id"])
        fallos = []
        if datos["id"] in vistos_pan:
            fallos.append("id repetido (ya está en %s)" % vistos_pan[datos["id"]])
        vistos_pan.setdefault(datos["id"], donde)
        if not texto(datos, "nombre"):
            fallos.append("falta nombre")
        if not isinstance(datos.get("html"), str):
            fallos.append("falta html")
        else:
            fallos += errores_html(datos["html"])
        for k in ("grupo", "nota", "origen"):
            if k in datos and not isinstance(datos[k], str):
                fallos.append("%s debe ser texto" % k)
        origen = datos.get("origen")
        if isinstance(origen, str) and origen:
            if not relativa_segura(origen):
                fallos.append('origen debe ser relativo al proyecto y con "/": %s' % origen)
            elif not (raiz / origen).exists():
                avisos.append("%s: el origen no existe: %s" % (quien, origen))
        if "dialogos" in datos:
            dlgs = datos["dialogos"]
            if not isinstance(dlgs, list):
                fallos.append("dialogos debe ser una lista")
                dlgs = []
            for d in dlgs:
                if not isinstance(d, dict) or not texto(d, "id") or not texto(d, "nombre") or not isinstance(d.get("html"), str):
                    fallos.append("cada diálogo necesita id, nombre y html")
                    continue
                if d["id"] in vistos_dlg:
                    fallos.append("diálogo '%s' repetido (ya está en %s)" % (d["id"], vistos_dlg[d["id"]]))
                vistos_dlg.setdefault(d["id"], donde)
                fallos += ["diálogo '%s': %s" % (d["id"], e) for e in errores_html(d["html"])]
        errores += ["%s: %s" % (quien, f) for f in fallos]
        registros.append((archivo.name, tipo, datos))
    return errores, avisos, registros


def modulos(mapa):
    return sorted((p for p in (mapa / "objetos").glob("*.js") if p.is_file()), key=lambda p: p.name)


def pantallas(mapa):
    carpeta = mapa / "pantallas"
    if not carpeta.is_dir():
        return []
    return sorted((p for p in carpeta.glob("*.js") if p.is_file()), key=lambda p: p.name)


def origen_de(objeto):
    o = objeto.get("origen")
    return posixpath.normpath(o) if isinstance(o, str) and o else None


# ---------------------------------------------------------------- archivos compartidos entre apps

CODIGO = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts")
IMPORTABLES = CODIGO + (".vue", ".svelte", ".css")
TEXTO_O_COMENTARIO = re.compile(
    r"""("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)|//[^\n]*|/\*.*?\*/""", re.S)
DESDE = re.compile(r"""\b(import|export)\b((?:(?!\b(?:import|export)\b)[\w$*{}\s,])*?)\bfrom\s*['"]([^'"\n]+)['"]""")
SUELTO = re.compile(r"""\bimport\s*['"]([^'"\n]+)['"]|\b(?:import|require)\s*\(\s*['"`]([^'"`$\n]+)['"`]""")
CSS_IMPORT = re.compile(r"""@import\s+(?:url\(\s*)?['"]?([^'")\s;]+)""")
DECLARA = r"\bexport\s+(?:declare\s+)?(?:abstract\s+)?(?:async\s+)?(?:function\b\s*\*?|class|const|let|var|type|interface|enum)\s*%s(?![\w$])"


def sin_comentarios(ruta):
    texto = ruta.read_bytes().decode("utf-8-sig", "replace")
    if ruta.suffix.lower() == ".css":  # en CSS "//" no es comentario
        return re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
    return TEXTO_O_COMENTARIO.sub(lambda m: m[1] or " ", texto)


def pares_de(clausula):
    """[(nombre original, nombre visible)] de una cláusula import/export; None si arrastra todo."""
    llaves = re.search(r"\{(.*)\}", clausula, re.S)
    resto = re.sub(r"^\s*type\b|\{.*\}", "", clausula, flags=re.S).strip(" ,\r\n\t")
    if "*" in resto:
        return None
    pares = [("default", resto)] if resto else []
    for trozo in (llaves[1].split(",") if llaves else []):
        partes = re.split(r"\s+as\s+", re.sub(r"^type\s+(?!as\b)", "", trozo.strip()))
        if partes[0]:
            pares.append((partes[0], partes[-1]))
    return pares or None


def importaciones(ruta):
    """[(especificador, nombres pedidos o None = todo)]."""
    texto = sin_comentarios(ruta)
    tipo = ruta.suffix.lower()
    salida = []
    if tipo != ".css":
        for _, clausula, spec in DESDE.findall(texto):
            pares = pares_de(clausula)
            salida.append((spec, pares and [p[0] for p in pares]))
        salida += [(a or b, None) for a, b in SUELTO.findall(texto)]
    if tipo not in CODIGO:
        salida += [(spec, None) for spec in CSS_IMPORT.findall(texto)]
    return salida


def es_barril(ruta):
    """index.* de código que solo reexporta."""
    if ruta.stem.lower() != "index" or ruta.suffix.lower() not in CODIGO:
        return False
    texto = sin_comentarios(ruta)
    resto = re.sub(r"""\bexport\b[\w$*{}\s,]*?\bfrom\s*['"][^'"\n]+['"]|['"]use \w+['"]|;""", "", texto)
    return bool(DESDE.search(texto)) and not resto.strip()


def leer_json_laxo(ruta):
    """package.json o tsconfig (comentarios y comas finales); {} con aviso si no se entiende."""
    try:
        texto = TEXTO_O_COMENTARIO.sub(lambda m: m[1] or " ", ruta.read_bytes().decode("utf-8-sig"))
        datos = json.loads(re.sub(r'("(?:\\.|[^"\\])*")|,(?=\s*[}\]])', lambda m: m[1] or "", texto))
        if isinstance(datos, dict):
            return datos
    except (ValueError, RecursionError):
        pass
    print("aviso: JSON ilegible: %s" % ruta)
    return {}


def alias_de(carpeta, configs):
    """[(patrón, destino relativo a la raíz)] de compilerOptions.paths, del prefijo más largo al más corto."""
    salida = []
    for ruta in configs:  # shortcut: no sigue "extends"; añadirlo si un proyecto declara ahí sus paths
        opciones = leer_json_laxo(ruta).get("compilerOptions")
        if not isinstance(opciones, dict) or not isinstance(opciones.get("paths"), dict):
            continue
        base = posixpath.join(carpeta, str(opciones.get("baseUrl") or "."))
        for patron, destinos in opciones["paths"].items():
            if isinstance(destinos, list):
                salida += [(patron, posixpath.join(base, d)) for d in destinos if isinstance(d, str)]
    return sorted(salida, key=lambda a: -len(a[0].split("*")[0]))


def resolver(desde, spec, alias, todos):
    """Ruta relativa a la raíz del archivo importado, o None (paquete externo o inexistente)."""
    spec = spec.split("?")[0]
    relativa = posixpath.join(posixpath.dirname(desde), spec)
    bases = []
    if spec.startswith("."):
        bases.append(relativa)
    else:
        for patron, destino in alias:
            antes, estrella, despues = patron.partition("*")
            if estrella and len(spec) >= len(antes + despues) and spec.startswith(antes) and spec.endswith(despues):
                bases.append(destino.replace("*", spec[len(antes):len(spec) - len(despues)]))
            elif spec == patron:
                bases.append(destino)
        if desde.lower().endswith(".css"):  # en CSS "tokens.css" es relativo
            bases.append(relativa)
    for base in map(posixpath.normpath, bases):
        candidatos = [base] + [base + e for e in IMPORTABLES]
        candidatos += [posixpath.normpath(posixpath.join(base, "index" + e)) for e in IMPORTABLES]
        for c in candidatos:
            if c in todos:
                return c
    return None


def mas_nuevo(carpetas):
    """Fecha del archivo modificado más reciente, sin contar dependencias ni compilados."""
    ultimo = 0.0
    for carpeta in carpetas:
        for actual, subs, nombres in os.walk(str(carpeta)):
            subs[:] = [s for s in subs if s not in ("node_modules", "dist") and not s.startswith(".")]
            for n in nombres:
                ultimo = max(ultimo, os.path.getmtime(os.path.join(actual, n)))
    return ultimo


def armar_galerias(mapa, config):
    """Rearma con "npm run galeria" la galería de cada app cuyas fuentes cambiaron. Si falla, avisa y sigue; devuelve si todas quedaron al día."""
    al_dia = True
    galeria = config.get("galeria") or {}
    raiz = (mapa / config.get("raiz", "..")).resolve()
    for app, url in galeria.get("apps", {}).items():
        carpeta, salida = (raiz / app).resolve(), (mapa / "motor" / url).resolve()
        if raiz not in carpeta.parents or mapa.resolve() not in salida.parents:
            print("aviso: galería fuera del proyecto, no se arma: %s" % app)
            continue
        fuentes = [carpeta] + [raiz / f for f in galeria.get("fuentes", [])]
        if salida.is_file() and salida.stat().st_mtime >= mas_nuevo(fuentes):
            continue
        npm = shutil.which("npm")
        if not npm or not (carpeta / "node_modules").is_dir():
            print("aviso: no se armó la galería de %s: falta npm o ejecutar npm install" % app)
            al_dia = False
            continue
        print("armando la galería de %s..." % app, flush=True)
        hecho = subprocess.run([npm, "run", "galeria"], cwd=str(carpeta), capture_output=True,
                               text=True, encoding="utf-8", errors="replace")
        if hecho.returncode:
            print("aviso: falló la galería de %s:\n%s" % (app, (hecho.stdout + hecho.stderr)[-1500:]))
            al_dia = False
    return al_dia


def compartidos(mapa, config, interfaz):
    """Datos de motor/compartidos.js: apps (carpetas con package.json) y quién usa cada archivo compartido."""
    todos, paquetes, tsconfigs = dict(interfaz), {}, {}
    for rel, ruta in recorrer(mapa, config):
        carpeta = posixpath.dirname(rel) or "."
        if ruta.name == "package.json":
            paquetes[carpeta] = ruta
        elif fnmatch.fnmatchcase(ruta.name, "tsconfig*.json"):
            tsconfigs.setdefault(carpeta, []).append(ruta)
        elif ruta.suffix.lower() in IMPORTABLES:
            todos[rel] = ruta
    alias = {a: alias_de(a, sorted(tsconfigs.get(a, []))) for a in paquetes}

    def duena(rel):
        """App más profunda que contiene el archivo, o None."""
        while rel:
            rel = posixpath.dirname(rel)
            if (rel or ".") in paquetes:
                return rel or "."
        return None

    def destino_de(rel, spec, de):
        """Fuera de toda app valen los alias de la app consumidora (de)."""
        return resolver(rel, spec, alias.get(duena(rel) or de, []), todos)

    def declara(rel, nombre, de, vistos):
        if rel in vistos:
            return False
        vistos.add(rel)
        texto = sin_comentarios(todos[rel])
        if re.search(DECLARA % re.escape(nombre), texto):
            return True
        for llaves in re.findall(r"\bexport\b\s*(?:type\s*)?(\{[^}]*\})", texto):
            if nombre in [p[1] for p in pares_de(llaves) or []]:
                return True
        for verbo, clausula, spec in DESDE.findall(texto):
            if verbo == "export" and clausula.strip() == "*":
                destino = destino_de(rel, spec, de)
                if destino and declara(destino, nombre, de, vistos):
                    return True
        return False

    def finales(rel, nombres, de, vistos):
        """Archivos que aportan los nombres pedidos (None = todos), atravesando barriles index."""
        ruta = todos[rel]
        if ruta.stem.lower() != "index" or ruta.suffix.lower() not in CODIGO or (nombres is None and not es_barril(ruta)):
            return {rel}
        reexportes, estrellas = {}, []
        for verbo, clausula, spec in DESDE.findall(sin_comentarios(ruta)):
            destino = destino_de(rel, spec, de) if verbo == "export" else None
            if not destino:
                continue
            espacio = re.search(r"\*\s*as\s+([\w$]+)", clausula)
            if espacio:
                reexportes[espacio[1]] = (destino, None)
            elif clausula.strip() == "*":
                estrellas.append(destino)
            else:
                reexportes.update({visible: (destino, [original]) for original, visible in pares_de(clausula) or []})
        salida, pedidos = set(), []
        if nombres is None:
            pedidos = list(reexportes.values()) + [(d, None) for d in estrellas]
        for n in nombres or []:
            if n in reexportes:
                pedidos.append(reexportes[n])
                continue
            declaran = [d for d in estrellas if declara(d, n, de, set())]
            if declaran:
                pedidos += [(d, [n]) for d in declaran]
            elif estrellas and not declara(rel, n, de, set()):
                pedidos += [(d, None) for d in estrellas]
            else:
                salida.add(rel)
        for destino, pide in pedidos:
            clave = (destino, tuple(pide) if pide is not None else None)
            if clave not in vistos:
                vistos.add(clave)
                salida |= finales(destino, pide, de, vistos)
        return salida

    cache = {}

    def dependencias(rel, de):
        clave = (rel, duena(rel) or de)
        if clave not in cache:
            salida = set()
            for spec, nombres in importaciones(todos[rel]):
                destino = destino_de(rel, spec, de)
                if destino:
                    salida |= finales(destino, nombres, de, set())
            cache[clave] = salida - {rel}
        return cache[clave]

    def elegible(rel):
        bajo = "/" + rel.lower()
        return (bajo.endswith(COMPONENTES + (".css", ".ts")) and not bajo.endswith(".d.ts")
                and not re.search(r"\.(test|spec)\.[^/]+$|/__tests__/", bajo) and not es_barril(todos[rel]))

    def biblioteca(rel):
        """Carpeta más alta que contiene a rel y no contiene ninguna app; None si no hay."""
        partes = rel.split("/")[:-1]
        for i in range(1, len(partes) + 1):
            carpeta = "/".join(partes[:i])
            if not any(a == carpeta or a.startswith(carpeta + "/") for a in paquetes):
                return carpeta
        return None

    propios = {}
    for rel in sorted(todos):
        propios.setdefault(duena(rel), []).append(rel)
    elementos, bibliotecas, usos = set(), set(), {}
    for app in sorted(paquetes):
        directo, via, pendientes, vistos = {}, {}, [], set()
        for rel in propios.get(app, []):
            for d in dependencias(rel, app):
                directo.setdefault(d, set()).add(rel)
                if duena(d) != app:
                    pendientes.append(d)
        while pendientes:
            rel = pendientes.pop()
            if rel in vistos:
                continue
            vistos.add(rel)
            elementos.add(rel)
            if duena(rel) in (None, "."):
                bibliotecas.add(biblioteca(rel))
            for d in dependencias(rel, app):
                via.setdefault(d, set()).add(rel)
                if duena(d) != app:
                    pendientes.append(d)
        usos[app] = (directo, via)
    elementos.update(r for r in todos if any(b and r.startswith(b + "/") for b in bibliotecas))

    raiz = (mapa / config["raiz"]).resolve()
    nombres = {a: str(leer_json_laxo(paquetes[a]).get("name") or (raiz / a).name) for a in sorted(paquetes)}
    genericas = {"react", "ui", "go", "web", "frontend", "front", "client", "app", "src", "apps"}
    originales = list(nombres.values())
    for a, n in list(nombres.items()):
        if n.lower() in genericas or originales.count(n) > 1:
            # "Apps/Plataforma/Contable/Go/Ui/React" se reconoce por "Contable", no por el nombre del andamiaje
            nombres[a] = next((p for p in reversed(a.split("/")) if p.lower() not in genericas), a)
    return {
        "apps": [{"id": a, "nombre": n} for a, n in nombres.items()],
        "elementos": [
            {"origen": e, "nombre": posixpath.splitext(posixpath.basename(e))[0],
             "usos": {a: {"directo": sorted(d.get(e, ())), "via": sorted(v.get(e, ()))}
                      for a, (d, v) in usos.items() if e in d or e in v}}
            for e in sorted(elementos) if elegible(e)
        ],
        # lo que importa cada archivo de código; actualizar lo pasa a relaciones.js
        "_deps": {rel: sorted(dependencias(rel, app)) for app in sorted(paquetes) for rel in propios.get(app, [])
                  if rel.lower().endswith(CODIGO)} | {
            e: sorted(dependencias(e, de)) for e in sorted(elementos) if e.lower().endswith(CODIGO)
            for de in [next((a for a, (d, v) in usos.items() if e in d or e in v), None)] if de},
    }


# ---------------------------------------------------------------- relaciones con el código (modo desarrollador)

API_LLAMADA = re.compile(r"""\bapi\w*\s*(?:<[^>()]*>)?\s*\(\s*['"]([\w-]+)['"]|['"`]((?:/[\w-]+)*/api/[\w-]+)""")
SLOT = re.compile(r"""(?<!\[)data-slot=\s*\{?\s*['"]([\w-]+)['"]""")
RUTA_GO = re.compile(r'^\s*"([A-Za-z_]\w*)"\s*:\s*\{(.*)$')
HANDLE_GO = re.compile(r'\bHandleFunc\(\s*"([^"]+)"\s*,\s*([^)]+)\)')
TRIM_PREFIX_GO = re.compile(r'strings\.TrimPrefix\([^,]+,\s*"(/[^"]*/)"\)')
CASE_GO = re.compile(r'^\s*case\s+"([^"]+)"\s*:')
METHOD_GO = re.compile(r'\bhttp\.Method(Get|Post|Put|Patch|Delete)\b')
HANDLER_CALL_GO = re.compile(r'\b([\w.]+)\(\s*w\s*,\s*r\s*\)')
FUNC_GO = re.compile(r"^func\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)\s*[\[(]")
FUNC_PUB_GO = re.compile(r"^func\s+(?:\([^)]*\)\s*)?([A-Z]\w*)\s*[\[(]")
TYPE_PUB_GO = re.compile(r"^type\s+([A-Z]\w*)\b")
MODULO_GO = re.compile(r"^\s*module\s+(\S+)")


def leer_codigo(ruta):
    """Texto de un archivo del anfitrión: un byte raro no debe frenar el mapa."""
    return ruta.read_bytes().decode("utf-8", "replace")


DISCO_GO = re.compile(r"\bos\.(WriteFile|Create|CreateTemp|OpenFile|Mkdir|MkdirAll|Rename|ReadDir)\(")
# *sql.DB solo cuenta como parámetro o resultado (un campo que guarda la base abierta no es acceso a datos);
# r.URL.Query() no es SQL.
SQL_GO = re.compile(r"[(,]\s*(?:\w+\s+)?\*sql\.(?:DB|Tx)\b|\bpgx\w*\.|(?<!URL)\.(?:Query|QueryRow|Exec)(?:Context)?\(")
HTTP_GO = re.compile(r"\bhttp\.ResponseWriter\b|\*http\.Request\b")


def capas_go(raiz, back, rutas=None):
    """Por archivo Go (sin tests): capa (entrada, negocio, datos o mezcla) y escrituras/listados en disco.
    entrada = maneja HTTP o define rutas de /api; datos = SQL o disco; mezcla = entrada y datos en el mismo archivo."""
    rutas = rutas_go(raiz, back) if rutas is None else rutas
    con_rutas = {r["archivo"] for r in rutas.values() if r.get("archivo")}
    salida = {}
    for actual, subs, nombres in os.walk(str(raiz / back)):
        subs[:] = sorted(s for s in subs if not s.startswith(".") and s.lower() not in OMITIR and s.lower() != "testdata")
        for n in sorted(nombres):
            if not n.endswith(".go") or n.endswith("_test.go"):
                continue
            ruta = Path(actual, n)
            rel = ruta.relative_to(raiz).as_posix()
            disco, sql, http, fn = [], False, rel in con_rutas, ""
            for i, linea in enumerate(leer_codigo(ruta).splitlines(), 1):
                m = FUNC_GO.match(linea)
                if m:
                    fn = m[1]
                sql = sql or bool(SQL_GO.search(linea))
                http = http or bool(HTTP_GO.search(linea))
                for op in DISCO_GO.findall(linea):
                    disco.append({"op": op, "linea": i, "fn": fn})
            datos = sql or bool(disco)
            capa = "mezcla" if http and datos else "entrada" if http else "datos" if datos else "negocio"
            salida[rel] = {"capa": capa, "sql": sql, "disco": disco}
    return salida


def _backs_go(mapa):
    """Raíz del proyecto y backends Go: los de cada app más Sanjo_back si existe."""
    _, raiz, _, reparto = _cargar_reparto(mapa)
    backs = sorted({b for b in (_back_de_app(raiz, a["id"]) for a in reparto["apps"]) if b})
    sb = _sanjo_back_datos(raiz, backs).get("ruta")
    return raiz, backs + ([sb] if sb and sb not in backs else [])


def disco(mapa):
    """Lista dónde el back escribe o lista carpetas en disco: en la web (Cloud Run) eso vive en /datos (bucket)
    y no en PostgreSQL. Sirve para decidir qué falta pasar a la base."""
    raiz, backs = _backs_go(mapa)
    total = 0
    for back in backs:
        por_archivo = {rel: info["disco"] for rel, info in capas_go(raiz, back).items() if info["disco"]}
        n = sum(len(v) for v in por_archivo.values())
        total += n
        print("DISCO %s (%d usos en %d archivos):" % (back, n, len(por_archivo)))
        for rel, usos in sorted(por_archivo.items()):
            print("  %s" % rel)
            por_fn = {}
            for u in usos:
                por_fn.setdefault(u["fn"] or "(paquete)", []).append(u)
            for fn, lista in sorted(por_fn.items()):
                ops = ", ".join("%s:%d" % (u["op"], u["linea"]) for u in lista)
                print("    - %s: %s" % (fn, ops))
    print("\nTOTAL: %d usos de disco. ReadDir = el estado sale de listar carpetas (regla apps.md, punto 5)." % total)
    return 0


def capas(mapa):
    """Resume cada backend por capas (entrada HTTP, negocio, datos) y señala los archivos que las mezclan."""
    raiz, backs = _backs_go(mapa)
    for back in backs:
        info = capas_go(raiz, back)
        por_capa = {}
        for rel, d in info.items():
            por_capa.setdefault(d["capa"], []).append(rel)
        resumen = ", ".join("%s %d" % (c, len(por_capa.get(c, []))) for c in ("entrada", "negocio", "datos", "mezcla"))
        print("CAPAS %s (%d archivos): %s" % (back, len(info), resumen))
        for rel in sorted(por_capa.get("mezcla", [])):
            d = info[rel]
            motivo = " + ".join(x for x, si in (("SQL", d["sql"]), ("disco", d["disco"])) if si)
            print("  mezcla: %s (entrada + %s)" % (rel, motivo))
    return 0


def rutas_go(raiz, back):
    """Rutas de las tablas de un backend en Go ("nombre": {"GET", ..., funcion}) y dónde está cada función."""
    carpeta = raiz / back
    textos = {}
    for actual, subs, nombres in os.walk(str(carpeta)):
        subs[:] = [s for s in subs if not s.startswith(".") and s.lower() not in OMITIR and s.lower() != "testdata"]
        for n in nombres:
            if n.endswith(".go") and not n.endswith("_test.go"):
                ruta = Path(actual, n)
                textos[ruta.relative_to(raiz).as_posix()] = leer_codigo(ruta).splitlines()
    definiciones = {}  # nombre -> [(archivo, línea)]: el mismo nombre puede existir en varios paquetes
    for rel, lineas in sorted(textos.items()):
        for i, linea in enumerate(lineas, 1):
            m = FUNC_GO.match(linea)
            if m:
                definiciones.setdefault(m[1], []).append((rel, i))

    def donde(fn, rel, i):
        """La función del mismo paquete (carpeta) que la tabla, salvo "paquete.Funcion"; si no, la primera con ese nombre."""
        sitios = definiciones.get(fn.split(".")[-1], []) if fn else []
        mismo = [s for s in sitios if "." not in fn and posixpath.dirname(s[0]) == posixpath.dirname(rel)]
        return (mismo or sitios or [(rel, i)])[0]
    salida = {}
    for rel, lineas in sorted(textos.items()):
        for i, linea in enumerate(lineas, 1):
            m = RUTA_GO.match(linea)
            cuerpo = m and m[2].split("//")[0]
            metodo = cuerpo and re.search(r'"(GET|POST|PUT|PATCH|DELETE)"', cuerpo)
            if not metodo:
                continue
            fn = re.search(r"\bFn:\s*([\w.]+)", cuerpo) or re.search(r",\s*([A-Za-z_][\w.]*)\s*\}", cuerpo)
            fn = fn[1] if fn and fn[1] not in ("true", "false", "func", "nil") else None
            archivo, num = donde(fn, rel, i)
            salida[m[1]] = {"metodo": metodo[1], "fn": fn, "archivo": archivo, "linea": num,
                            "escribe": bool(re.search(r"\bEscribe:\s*true", cuerpo))}
    for rel, lineas in sorted(textos.items()):
        for i, linea in enumerate(lineas, 1):
            hm = HANDLE_GO.search(linea)
            if not hm:
                continue
            bruta = hm[1].strip()
            partes = bruta.split(None, 1)
            if len(partes) == 2 and partes[0] in ("GET", "POST", "PUT", "PATCH", "DELETE"):
                metodo_h, ruta_h = partes[0], partes[1].strip()
            else:
                metodo_h, ruta_h = "HTTP", bruta
            fn_cruda = hm[2].strip()
            fm = re.match(r"^([\w.]+)", fn_cruda) if not fn_cruda.startswith("func") else None
            fn = fm[1] if fm and fm[1] not in ("nil", "true", "false") else None
            archivo, num = donde(fn, rel, i)
            salida.setdefault(ruta_h, {"metodo": metodo_h, "fn": fn, "archivo": archivo, "linea": num,
                                       "escribe": metodo_h in ("POST", "PUT", "PATCH", "DELETE")})
    for rel, lineas in sorted(textos.items()):
        idx = 0
        while idx < len(lineas):
            tm = TRIM_PREFIX_GO.search(lineas[idx])
            if not tm:
                idx += 1
                continue
            prefijo = tm[1]
            idx += 1
            while idx < len(lineas) and idx < len(lineas) and not re.search(r"\bswitch\b", lineas[idx]):
                if re.match(r"^\s*func\b", lineas[idx]):
                    break
                idx += 1
            if idx >= len(lineas) or not re.search(r"\bswitch\b", lineas[idx]):
                continue
            prof = lineas[idx].count("{") - lineas[idx].count("}")
            idx += 1
            caso_actual = None
            cuerpo_caso = []

            def cerrar_caso():
                if not caso_actual:
                    return
                accion_c, linea_c = caso_actual
                texto_c = "\n".join(cuerpo_caso)
                mm = METHOD_GO.search(texto_c)
                metodo_c = mm[1].upper() if mm else "HTTP"
                hm_c = HANDLER_CALL_GO.search(texto_c)
                fn_c = hm_c[1] if hm_c else None
                arch_c, num_c = donde(fn_c, rel, linea_c)
                salida.setdefault(prefijo + accion_c, {
                    "metodo": metodo_c, "fn": fn_c, "archivo": arch_c, "linea": num_c,
                    "escribe": metodo_c in ("POST", "PUT", "PATCH", "DELETE"),
                })

            while idx < len(lineas) and prof > 0:
                l_act = lineas[idx]
                if prof == 1:
                    cm = CASE_GO.match(l_act)
                    if cm:
                        cerrar_caso()
                        caso_actual = (cm[1], idx + 1)
                        cuerpo_caso = []
                    elif re.match(r"^\s*default\s*:", l_act):
                        cerrar_caso()
                        caso_actual = None
                        cuerpo_caso = []
                    elif caso_actual:
                        cuerpo_caso.append(l_act)
                elif caso_actual:
                    cuerpo_caso.append(l_act)
                prof += l_act.count("{") - l_act.count("}")
                idx += 1
            cerrar_caso()
    return salida


def esquemas_go(raiz, back):
    """Lista archivos .sql de un backend Go excluyendo carpetas ignoradas o de prueba."""
    carpeta = raiz / back
    salida = []
    for actual, subs, nombres in os.walk(str(carpeta)):
        subs[:] = [s for s in subs if not s.startswith(".") and s.lower() not in OMITIR and s.lower() != "testdata"]
        for n in nombres:
            if n.lower().endswith(".sql"):
                salida.append(Path(actual, n).relative_to(raiz).as_posix())
    return sorted(salida)


def _back_de_app(raiz, app_id):
    """Carpeta ancestra más profunda con go.mod para una app dada, o None."""
    partes = app_id.split("/")
    return next((d for d in ("/".join(partes[:i]) for i in range(len(partes), 0, -1))
                 if (raiz / d / "go.mod").is_file()), None)


def _leer_modulo_go(go_mod):
    """Nombre del módulo declarado en un go.mod, o None."""
    if not go_mod.is_file():
        return None
    for linea in leer_codigo(go_mod).splitlines():
        m = MODULO_GO.match(linea.split("//", 1)[0])
        if m:
            return m[1]
    return None


def _modulos_replace_go(raiz, backs):
    """Módulos Go locales referenciados con `replace mod => ruta` en los go.mod de los backs."""
    raiz = Path(raiz).resolve()
    encontrados = {}
    for back in backs:
        go_mod = raiz / back / "go.mod"
        if not go_mod.is_file():
            continue
        en_bloque = False
        for cruda in leer_codigo(go_mod).splitlines():
            linea = cruda.split("//", 1)[0].strip()
            if not linea:
                continue
            if en_bloque:
                if linea.startswith(")"):
                    en_bloque = False
                    continue
                cuerpo = linea
            elif re.match(r"^replace\s*\(", linea):
                en_bloque = ")" not in linea
                cuerpo = linea.split("(", 1)[1].rstrip(")").strip()
                if not cuerpo:
                    continue
            elif linea.startswith("replace "):
                cuerpo = linea[len("replace "):].strip()
            else:
                continue
            if "=>" not in cuerpo:
                continue
            izq, der = (p.strip() for p in cuerpo.split("=>", 1))
            mod = izq.split()[0] if izq else ""
            partes_der = der.split()
            if not mod or len(partes_der) != 1:
                continue
            destino_txt = partes_der[0]
            destino = (raiz / back / destino_txt).resolve()
            if (destino / "go.mod").is_file() and (destino == raiz or raiz in destino.parents):
                encontrados.setdefault(destino.relative_to(raiz).as_posix(), mod)
    return sorted(encontrados.items())


def _imports_go(texto):
    """Lista de (ruta_import, linea) en un archivo Go, ignorando comentarios."""
    limpio = re.sub(r"/\*.*?\*/", lambda m: "\n" * m[0].count("\n"), texto, flags=re.S)
    salida = []
    en_bloque = False
    for i, cruda in enumerate(limpio.splitlines(), 1):
        linea = cruda.split("//", 1)[0].strip()
        if not linea:
            continue
        if en_bloque:
            m = re.search(r'"([^"]+)"', linea)
            if m:
                salida.append((m[1], i))
            if ")" in linea:
                en_bloque = False
            continue
        if re.match(r"^import\s*\(", linea):
            m = re.search(r'"([^"]+)"', linea)
            if m:
                salida.append((m[1], i))
            en_bloque = ")" not in linea
            continue
        m = re.match(r'^import\s+(?:[A-Za-z_.]\w*\s+)?"([^"]+)"', linea)
        if m:
            salida.append((m[1], i))
    return salida


def _escanear_simbolos_go(raiz, carpeta_rel, incluir_tipos=False, incluir_tests=False):
    """Escanea funciones (y opcionalmente tipos) públicas en archivos Go de una carpeta."""
    carpeta = raiz / carpeta_rel
    if not carpeta.is_dir():
        return []
    salida = []
    for actual, subs, nombres in os.walk(str(carpeta)):
        subs[:] = sorted(s for s in subs if not s.startswith(".") and s.lower() not in OMITIR and s.lower() != "testdata")
        for n in sorted(nombres):
            if not n.endswith(".go") or (not incluir_tests and n.endswith("_test.go")):
                continue
            ruta = Path(actual, n)
            rel = ruta.relative_to(raiz).as_posix()
            pkg = Path(actual).relative_to(carpeta).as_posix()
            for i, linea in enumerate(leer_codigo(ruta).splitlines(), 1):
                mf = FUNC_PUB_GO.match(linea)
                if mf:
                    salida.append({"nombre": mf[1], "tipo": "func", "paquete": pkg, "archivo": rel, "linea": i})
                elif incluir_tipos:
                    mt = TYPE_PUB_GO.match(linea)
                    if mt:
                        salida.append({"nombre": mt[1], "tipo": "type", "paquete": pkg, "archivo": rel, "linea": i})
    return salida


_ESQUEMAS_NEGOCIO_BD = ("contable", "radian", "movimientos", "inventarios", "siigo")
_RE_BD_SQLITE = (
    (re.compile(r"\bAUTOINCREMENT\b", re.IGNORECASE), "sintaxis SQLite prohibida (AUTOINCREMENT)"),
    (re.compile(r"\bPRAGMA\b", re.IGNORECASE), "sintaxis SQLite prohibida (PRAGMA)"),
    (re.compile(r"\bINSERT\s+OR\b", re.IGNORECASE), "sintaxis SQLite prohibida (INSERT OR)"),
    (re.compile(r"\bREAL\b", re.IGNORECASE), "tipo SQLite prohibido (REAL; usar NUMERIC)"),
)
_RE_CREATE_SCHEMA = re.compile(r"\bCREATE\s+SCHEMA\s+(?:IF\s+NOT\s+EXISTS\s+)?([a-zA-Z_][a-zA-Z0-9_]*)", re.IGNORECASE)
_RE_CREATE_TABLE = re.compile(
    r"\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(?:([a-zA-Z_][a-zA-Z0-9_]*)\.)?([a-zA-Z_][a-zA-Z0-9_]*)\s*\(",
    re.IGNORECASE,
)
_RE_ALTER_ADD_EMPRESA = re.compile(
    r"\bALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?(?:([a-zA-Z_][a-zA-Z0-9_]*)\.)?([a-zA-Z_][a-zA-Z0-9_]*)\s+ADD\s+(?:COLUMN\s+)?(?:IF\s+NOT\s+EXISTS\s+)?empresa_id\b",
    re.IGNORECASE,
)
_RE_ALTER_RLS = re.compile(
    r"\bALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?(?:([a-zA-Z_][a-zA-Z0-9_]*)\.)?([a-zA-Z_][a-zA-Z0-9_]*)\s+ENABLE\s+ROW\s+LEVEL\s+SECURITY\b",
    re.IGNORECASE,
)
_RE_DO_BLOQUE = re.compile(r"\bDO\s+(\$[a-zA-Z_0-9]*\$)(.*?)\1", re.IGNORECASE | re.DOTALL)


def _limpiar_sql_linea(linea, en_bloque):
    """Elimina comentarios (-- y /* */) y literales de cadena '...' de una línea SQL."""
    out = []
    i = 0
    n = len(linea)
    en_cadena = False
    while i < n:
        c = linea[i]
        if en_bloque:
            if c == "*" and i + 1 < n and linea[i + 1] == "/":
                en_bloque = False
                i += 2
                out.append(" ")
            else:
                i += 1
            continue
        if en_cadena:
            if c == "'" and i + 1 < n and linea[i + 1] == "'":
                i += 2
            elif c == "'":
                en_cadena = False
                out.append(" ")
                i += 1
            else:
                i += 1
            continue
        if c == "-" and i + 1 < n and linea[i + 1] == "-":
            break
        if c == "/" and i + 1 < n and linea[i + 1] == "*":
            en_bloque = True
            i += 2
            continue
        if c == "'":
            en_cadena = True
            i += 1
            continue
        out.append(c)
        i += 1
    return "".join(out), en_bloque


def _limpiar_comentarios_sql(texto):
    """Elimina comentarios SQL (-- y /* */) conservando el resto del código."""
    out = []
    i = 0
    n = len(texto)
    en_cadena = False
    en_bloque = False
    while i < n:
        c = texto[i]
        if en_bloque:
            if c == "*" and i + 1 < n and texto[i + 1] == "/":
                en_bloque = False
                i += 2
                out.append(" ")
            else:
                if c == "\n":
                    out.append("\n")
                i += 1
            continue
        if en_cadena:
            out.append(c)
            if c == "'" and i + 1 < n and texto[i + 1] == "'":
                out.append("'")
                i += 2
            elif c == "'":
                en_cadena = False
                i += 1
            else:
                i += 1
            continue
        if c == "-" and i + 1 < n and texto[i + 1] == "-":
            while i < n and texto[i] != "\n":
                i += 1
            continue
        if c == "/" and i + 1 < n and texto[i + 1] == "*":
            en_bloque = True
            i += 2
            continue
        if c == "'":
            en_cadena = True
        out.append(c)
        i += 1
    return "".join(out)


def _cuerpo_parentesis_sql(texto, pos_abre):
    """Extrae el contenido entre paréntesis balanceados desde pos_abre ('(')."""
    prof = 0
    en_cadena = False
    i = pos_abre
    n = len(texto)
    while i < n:
        c = texto[i]
        if en_cadena:
            if c == "'" and i + 1 < n and texto[i + 1] == "'":
                i += 2
                continue
            if c == "'":
                en_cadena = False
        else:
            if c == "'":
                en_cadena = True
            elif c == "(":
                prof += 1
            elif c == ")":
                prof -= 1
                if prof == 0:
                    return texto[pos_abre + 1:i]
        i += 1
    return texto[pos_abre + 1:]


def _analizar_bd_sanjo(raiz):
    """Parsea migraciones PostgreSQL de Apps/Sanjo_back/bd/migraciones/ (esquemas, tablas, empresa_id, RLS)."""
    rel_dir = "Apps/Sanjo_back/bd/migraciones"
    mig_dir = raiz / rel_dir
    if not mig_dir.is_dir():
        return {"ruta": rel_dir, "migraciones": [], "esquemas": {}, "tablas": []}

    ups, downs = {}, {}
    for arch in sorted(mig_dir.iterdir()):
        if not arch.is_file():
            continue
        nombre = arch.name
        rel = arch.relative_to(raiz).as_posix()
        if nombre.lower().endswith(".up.sql"):
            ups[nombre[:-7]] = (arch, rel)
        elif nombre.lower().endswith(".down.sql"):
            downs[nombre[:-9]] = (arch, rel)

    nombres_mig = sorted(set(ups) | set(downs))
    migraciones = [
        {
            "nombre": nom,
            "up": ups[nom][1] if nom in ups else None,
            "down": downs[nom][1] if nom in downs else None,
        }
        for nom in nombres_mig
    ]

    esquemas_orden = []
    tablas_map = {}

    def asegurar_esquema(esq):
        if esq not in esquemas_orden:
            esquemas_orden.append(esq)

    for nom in sorted(ups):
        arch, rel = ups[nom]
        limpio = _limpiar_comentarios_sql(leer_codigo(arch))

        for m in _RE_CREATE_SCHEMA.finditer(limpio):
            asegurar_esquema(m.group(1).lower())

        for m in _RE_CREATE_TABLE.finditer(limpio):
            esq = (m.group(1) or "public").lower()
            tbl = m.group(2).lower()
            cuerpo = _cuerpo_parentesis_sql(limpio, m.end() - 1)
            tiene_emp = bool(re.search(r"(?:^|[,(\s])empresa_id\b", cuerpo, re.IGNORECASE))
            asegurar_esquema(esq)
            clave = (esq, tbl)
            if clave not in tablas_map:
                tablas_map[clave] = {
                    "esquema": esq,
                    "tabla": tbl,
                    "empresa_id": tiene_emp,
                    "rls": False,
                    "archivo": rel,
                }
            elif tiene_emp:
                tablas_map[clave]["empresa_id"] = True

        for m in _RE_ALTER_ADD_EMPRESA.finditer(limpio):
            clave = ((m.group(1) or "public").lower(), m.group(2).lower())
            if clave in tablas_map:
                tablas_map[clave]["empresa_id"] = True

        for m in _RE_ALTER_RLS.finditer(limpio):
            clave = ((m.group(1) or "public").lower(), m.group(2).lower())
            if clave in tablas_map:
                tablas_map[clave]["rls"] = True

        for m in _RE_DO_BLOQUE.finditer(limpio):
            bloque = m.group(2)
            if not re.search(r"ENABLE\s+ROW\s+LEVEL\s+SECURITY", bloque, re.IGNORECASE):
                continue
            if not re.search(r"empresa_id", bloque, re.IGNORECASE):
                continue
            m_in = re.search(r"table_schema\s+IN\s*\(([^)]+)\)", bloque, re.IGNORECASE)
            esqs_rls = {s.lower() for s in re.findall(r"'([^']+)'", m_in.group(1))} if m_in else set(_ESQUEMAS_NEGOCIO_BD)
            for (esq, tbl), info in tablas_map.items():
                if esq in esqs_rls and info["empresa_id"]:
                    info["rls"] = True

    esquemas_dict = {esq: [] for esq in esquemas_orden}
    tablas_list = []
    for info in tablas_map.values():
        esquemas_dict.setdefault(info["esquema"], []).append(info)
        tablas_list.append(info)

    return {
        "ruta": rel_dir,
        "migraciones": migraciones,
        "esquemas": esquemas_dict,
        "tablas": tablas_list,
    }


def _auditar_bd(raiz):
    """Audita migraciones PostgreSQL: pares up/down, cero sintaxis SQLite, empresa_id y RLS en tablas de negocio."""
    errores = []
    avisos = []
    bd_info = _analizar_bd_sanjo(raiz)
    mig_dir = raiz / bd_info["ruta"]
    if not mig_dir.is_dir():
        return errores, avisos

    for mig in bd_info["migraciones"]:
        if mig["up"] and not mig["down"]:
            errores.append((mig["up"], 0, f"migración {mig['nombre']} sin par .down.sql"))
        elif mig["down"] and not mig["up"]:
            avisos.append((mig["down"], 0, f"migración {mig['nombre']} .down.sql sin .up.sql"))

    for arch in sorted(mig_dir.iterdir()):
        if not arch.is_file() or not arch.name.lower().endswith(".sql"):
            continue
        rel = arch.relative_to(raiz).as_posix()
        try:
            lineas = arch.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        en_bloque = False
        for n, linea in enumerate(lineas, 1):
            limpia, en_bloque = _limpiar_sql_linea(linea, en_bloque)
            if not limpia.strip():
                continue
            for patron, desc in _RE_BD_SQLITE:
                if patron.search(limpia):
                    errores.append((rel, n, desc))

    for tbl in bd_info["tablas"]:
        if tbl["esquema"] not in _ESQUEMAS_NEGOCIO_BD:
            continue
        fq = f"{tbl['esquema']}.{tbl['tabla']}"
        if not tbl["empresa_id"]:
            errores.append((tbl["archivo"], 0, f"tabla de negocio {fq} sin columna empresa_id"))
        if not tbl["rls"]:
            errores.append((tbl["archivo"], 0, f"tabla de negocio {fq} sin ENABLE ROW LEVEL SECURITY"))

    return errores, avisos


def _sanjo_back_datos(raiz, backs):
    """Indexa paquetes, símbolos públicos y usos por app de Sanjo_back (módulo replace local)."""
    replaces = _modulos_replace_go(raiz, backs)
    elegido = next(((r, m) for r, m in replaces if m == "sanjo_back" or r.endswith("/Sanjo_back") or r == "Sanjo_back"),
                   replaces[0] if replaces else None)
    if not elegido:
        return {}
    ruta_rel, modulo = elegido
    paquetes = {}
    for s in _escanear_simbolos_go(raiz, ruta_rel, incluir_tipos=True):
        pkg = s["paquete"]
        entry = paquetes.setdefault(pkg, {"simbolos": [], "usos": {}})
        entry["simbolos"].append({"nombre": s["nombre"], "tipo": s["tipo"],
                                  "archivo": s["archivo"], "linea": s["linea"]})
    for back in sorted(backs):
        carpeta = raiz / back
        for actual, subs, nombres in os.walk(str(carpeta)):
            subs[:] = sorted(s for s in subs if not s.startswith(".") and s.lower() not in OMITIR and s.lower() != "testdata")
            for n in sorted(nombres):
                if not n.endswith(".go") or n.endswith("_test.go"):
                    continue
                ruta = Path(actual, n)
                rel = ruta.relative_to(raiz).as_posix()
                for imp, _ in _imports_go(leer_codigo(ruta)):
                    if imp == modulo:
                        pkg = "."
                    elif imp.startswith(modulo + "/"):
                        pkg = imp[len(modulo) + 1:]
                    else:
                        continue
                    entry = paquetes.setdefault(pkg, {"simbolos": [], "usos": {}})
                    entry["usos"].setdefault(back, []).append(rel)
    for entry in paquetes.values():
        entry["usos"] = {b: sorted(set(archivos)) for b, archivos in sorted(entry["usos"].items())}
    return {"modulo": modulo, "ruta": ruta_rel, "paquetes": {k: paquetes[k] for k in sorted(paquetes)}}


def _validar_frontera_sanjo_back(raiz, backs=None):
    """Verifica que ningún .go dentro de Sanjo_back importe módulos propios de las apps."""
    backs = list(backs or [])
    rutas = {r for r, _ in _modulos_replace_go(raiz, backs)}
    if (raiz / "Apps" / "Sanjo_back").is_dir():
        rutas.add("Apps/Sanjo_back")
    if not rutas:
        return []
    prohibidos = {"sanjoapp", "siigo"}
    for b in backs:
        mod = _leer_modulo_go(raiz / b / "go.mod")
        if mod and mod != "sanjo_back":
            prohibidos.add(mod)
    errores = []
    for mod_rel in sorted(rutas):
        carpeta = raiz / mod_rel
        if not carpeta.is_dir():
            continue
        for actual, subs, nombres in os.walk(str(carpeta)):
            subs[:] = sorted(s for s in subs if not s.startswith(".") and s.lower() not in OMITIR and s.lower() != "testdata")
            for n in sorted(nombres):
                if not n.endswith(".go"):
                    continue
                ruta = Path(actual, n)
                rel = ruta.relative_to(raiz).as_posix()
                for imp, lineno in _imports_go(leer_codigo(ruta)):
                    if any(imp == p or imp.startswith(p + "/") for p in prohibidos):
                        errores.append("frontera %s: %s:%d importa módulo de app (%s)" % (mod_rel, rel, lineno, imp))
    return errores


def _cargar_reparto(mapa):
    """Carga configuración, raíz, archivos de interfaz y reparto de apps/elementos compartidos."""
    config = leer_config(mapa)
    raiz = (mapa / config["raiz"]).resolve()
    archivos = archivos_interfaz(mapa, config)
    reparto = compartidos(mapa, config, archivos)
    reparto.pop("_deps", None)
    return config, raiz, archivos, reparto


def _sin_comentarios_css(texto):
    """Elimina comentarios /* ... */ conservando los saltos de línea para mantener números de línea."""
    return re.sub(r"/\*.*?\*/", lambda m: "\n" * m[0].count("\n"), texto, flags=re.S)


def _selectores_css(texto):
    """Genera (linea, selector, en_media_print) de reglas CSS válidas, saltando @keyframes y @font-face."""
    limpio = _sin_comentarios_css(texto)
    n = len(limpio)
    i, linea = 0, 1
    pila = []  # lista de etiquetas: "print", "ignorar", "regla", "bloque"
    buf, inicio_linea = [], 1

    while i < n:
        c = limpio[i]
        if c in ("'", '"'):
            q = c
            buf.append(c)
            i += 1
            while i < n:
                ch = limpio[i]
                buf.append(ch)
                if ch == "\n":
                    linea += 1
                if ch == "\\" and i + 1 < n:
                    i += 1
                    buf.append(limpio[i])
                elif ch == q:
                    i += 1
                    break
                i += 1
            continue
        if c == "\n":
            linea += 1
            if buf:
                buf.append(c)
            i += 1
            continue
        if c == ";":
            buf, inicio_linea = [], linea
            i += 1
            continue
        if c == "{":
            cab = " ".join("".join(buf).split())
            buf = []
            en_regla = pila and pila[-1] in ("regla", "ignorar")
            en_ignorar = "ignorar" in pila
            if en_ignorar or en_regla:
                pila.append("bloque")
            elif cab.startswith("@"):
                bajo = cab.lower()
                if re.match(r"^@(?:-webkit-)?keyframes\b|^@font-face\b", bajo):
                    pila.append("ignorar")
                elif re.match(r"^@media\b.*\bprint\b", bajo):
                    pila.append("print")
                else:
                    pila.append("at")
            else:
                if cab:
                    yield inicio_linea, cab, "print" in pila
                pila.append("regla")
            inicio_linea = linea
            i += 1
            continue
        if c == "}":
            if pila:
                pila.pop()
            buf, inicio_linea = [], linea
            i += 1
            continue
        if not buf and c.isspace():
            i += 1
            continue
        if not buf:
            inicio_linea = linea
        buf.append(c)
        i += 1


def relaciones(mapa, config, reparto, deps):
    """Datos de motor/relaciones.js: qué usa cada archivo del front, a qué rutas del back llama y dónde están."""
    raiz = (mapa / config["raiz"]).resolve()
    apps = reparto["apps"]
    propio = lambda rel: any(rel.startswith(a["id"] + "/") for a in apps)
    archivos = {}
    for rel in sorted(deps, key=lambda r: (propio(r), r)):  # primero lo compartido: define los data-slot
        texto = leer_codigo(raiz / rel)
        apis = set()
        for a, b in API_LLAMADA.findall(texto):
            if a:
                apis.add(a)
            elif b:
                apis.add(b[5:] if b.startswith("/api/") else b)
        archivos[rel] = {"usa": deps[rel], "api": sorted(apis),
                         "slots": sorted(set(SLOT.findall(texto)))}
    slots = {}
    for rel, info in archivos.items():
        for s in info["slots"]:
            slots.setdefault(s, rel)
    backs, salida_apps = {}, []
    for app in apps:
        back = _back_de_app(raiz, app["id"])
        if back and back not in backs:
            backs[back] = rutas_go(raiz, back)
        salida_apps.append({"id": app["id"], "nombre": app["nombre"], "back": back})
    sanjo_back = _sanjo_back_datos(raiz, backs)
    esquemas = {back: esquemas_go(raiz, back) for back in backs}
    ruta_sb = sanjo_back.get("ruta") or ("Apps/Sanjo_back" if (raiz / "Apps" / "Sanjo_back").is_dir() else None)
    if ruta_sb and ruta_sb not in esquemas:
        esquemas_sb = esquemas_go(raiz, ruta_sb)
        if esquemas_sb:
            esquemas[ruta_sb] = esquemas_sb
    simbolos_go = {
        back: [{"nombre": s["nombre"], "paquete": s["paquete"], "archivo": s["archivo"], "linea": s["linea"]}
               for s in _escanear_simbolos_go(raiz, back, incluir_tipos=False)]
        for back in sorted(backs)
    }
    bd_sanjo = _analizar_bd_sanjo(raiz)
    capas_back = {back: {rel: {"capa": d["capa"], "disco": len(d["disco"])} for rel, d in capas_go(raiz, back, rutas).items()}
             for back, rutas in backs.items()}
    return {"apps": salida_apps, "archivos": archivos, "slots": slots, "back": backs, "capas": capas_back,
            "esquemas": esquemas, "simbolos_go": simbolos_go, "sanjo_back": sanjo_back,
            "bd_sanjo": bd_sanjo, "rutas_app": config.get("rutas_app") or []}


# ---------------------------------------------------------------- comandos

def ficha(tipo, rel, nombre, cuerpo, variante):
    slug = re.sub(r"[^a-z0-9]+", "-", rel.lower()).strip("-")[-40:]
    ident = "auto-%s-%s-%s" % (tipo, slug, hashlib.sha1(rel.encode("utf-8")).hexdigest()[:8])
    return {"id": ident, "nombre": nombre, "origen": rel, "variantes": [{"nombre": variante, "html": cuerpo}]}


def muestra(nombre, valor):
    seguro = not re.search(r"https?:|//|javascript:", valor, re.I)
    fondo = "background:var(%s)" % nombre if seguro else ""
    visible = (valor if len(valor) <= 80 else valor[:77] + "...") if seguro else "(valor omitido)"
    return ('<div style="display:flex;gap:8px;align-items:center;margin:4px 0">'
            '<span style="width:24px;height:24px;border:1px solid;%s"></span>'
            "<code>%s</code><small>%s</small></div>" % (fondo, nombre, html.escape(visible)))


def pantalla_automatica(proyecto, componentes, tokens):
    items_comp = "".join(
        '<div style="border:1px solid var(--border-subtle);border-radius:var(--radius);padding:10px 12px;'
        'background:var(--bg-surface)"><strong>%s</strong><div><small style="color:var(--text-secondary)">%s</small></div></div>'
        % (html.escape(posixpath.splitext(posixpath.basename(r))[0]), html.escape(r))
        for r in componentes
    ) or "<p>No se detectaron componentes todavía.</p>"
    items_tok = "".join(
        '<div style="border:1px solid var(--border-subtle);border-radius:var(--radius);padding:10px 12px;'
        'background:var(--bg-surface)"><code>%s</code> <small>(%d variables)</small></div>'
        % (html.escape(r), len(pares))
        for r, pares in tokens.items()
    ) or "<p>No se detectaron archivos con variables CSS.</p>"
    cuerpo = (
        '<div style="display:grid;gap:14px" data-tab-grupo="auto">'
        '<div><h2 style="margin:0 0 4px">%s</h2>'
        '<p style="margin:0;color:var(--text-secondary)">Vista generada automáticamente. '
        'Crea tus pantallas en <code>pantallas/*.js</code> para recrear los módulos navegables.</p></div>'
        '<div style="display:flex;gap:8px;flex-wrap:wrap">'
        '<button type="button" class="ej-boton activo" data-tab="componentes">Componentes (%d)</button>'
        '<button type="button" class="ej-boton secundario" data-tab="tokens">Tokens CSS (%d)</button>'
        "</div>"
        '<div data-panel="componentes" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px">%s</div>'
        '<div data-panel="tokens" hidden style="display:grid;gap:8px">%s</div>'
        "</div>"
    ) % (html.escape(proyecto), len(componentes), len(tokens), items_comp, items_tok)
    return {
        "id": "auto-inicio",
        "nombre": "Resumen detectado",
        "grupo": "Automático",
        "nota": "Generada automáticamente. Desaparece al añadir pantallas propias en pantallas/.",
        "html": cuerpo,
    }


def bloque(texto, nombre, lineas):
    patron = re.compile(r"(<!-- MAPA:%s -->).*?([ \t]*<!-- /MAPA:%s -->)" % (nombre, nombre), re.S)
    nl = "\r\n" if "\r\n" in texto else "\n"
    nuevo, n = patron.subn(lambda m: m[1] + nl + "".join(x + nl for x in lineas) + m[2], texto)
    if n != 1:
        raise Fallo("motor/index.html: se esperaba un bloque <!-- MAPA:%s --> ... <!-- /MAPA:%s -->" % (nombre, nombre))
    return nuevo


def foto(archivos):
    # CRLF normalizado: cambiar de sistema o de autocrlf no es un cambio de interfaz
    return {rel: hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for rel, p in archivos.items()}


def actualizar(mapa):
    config = leer_config(mapa)
    archivos = archivos_interfaz(mapa, config)
    motor = mapa / "motor"
    index = leer(motor / "index.html")
    if config["tokens"] is None:
        tokens = {r: variables_css(p) for r, p in archivos.items() if r.lower().endswith(".css")}
        tokens = {r: v for r, v in tokens.items() if len(v) >= 3}
    else:
        rutas = [posixpath.normpath(r) for r in config["tokens"]]
        tokens = {r: variables_css(archivos[r]) for r in rutas if r in archivos}

    _, _, propios = revisar_modulos(mapa, [p for p in modulos(mapa) if not p.name.startswith("auto-")])
    cubiertos = {origen_de(o) for _, o in propios}
    usados = {o["id"] for _, o in propios}

    fichas_tokens = [
        ficha("tok", r, r, "".join(muestra(n, v) for n, v in pares.items()), "muestras")
        for r, pares in tokens.items() if pares and r not in cubiertos
    ]
    fichas_comp = []
    componentes_rel = []
    for rel in archivos:
        if rel.lower().endswith(COMPONENTES):
            componentes_rel.append(rel)
            if rel not in cubiertos:
                nombre = posixpath.splitext(posixpath.basename(rel))[0]
                cuerpo = ('<div style="border:1px dashed;padding:12px"><strong>%s</strong><br><small>%s</small>'
                          "<br><em>pendiente de dibujar</em></div>" % (html.escape(nombre), html.escape(rel)))
                fichas_comp.append(ficha("comp", rel, nombre, cuerpo, "pendiente"))

    # El bloque se calcula antes de escribir nada: un index.html sin marcadores no deja el mapa a medias
    bloque(bloque(index, "CSS", []), "OBJETOS", [])
    if "<!-- MAPA:PANTALLAS -->" in index:
        bloque(index, "PANTALLAS", [])

    for archivo, ident, titulo, fichas in (
            ("auto-00-tokens.js", "auto-tokens", "Tokens detectados", fichas_tokens),
            ("auto-90-componentes.js", "auto-componentes", "Componentes pendientes", fichas_comp)):
        destino = mapa / "objetos" / archivo
        fichas = [f for f in fichas if f["id"] not in usados]
        if fichas:
            modulo = {"id": ident, "nombre": titulo, "objetos": fichas}
            escribir(destino, "// Generado por mapa.py: no editar, se sobrescribe.\nMAPA.modulo(%s);\n"
                     % json.dumps(modulo, ensure_ascii=False, indent=1))
        elif destino.exists():
            destino.unlink()

    propios_pan = [p for p in pantallas(mapa) if not p.name.startswith("auto-")]
    auto_pan = mapa / "pantallas" / "auto-00-app.js"
    if propios_pan or config["url_app"]:  # con app en vivo, el resumen automático solo estorbaría
        if auto_pan.exists():
            auto_pan.unlink()
    else:
        pan = pantalla_automatica(config["proyecto"], componentes_rel, tokens)
        escribir(auto_pan, "// Generado por mapa.py: no editar, se sobrescribe.\nMAPA.pantalla(%s);\n"
                 % json.dumps(pan, ensure_ascii=False, indent=1))

    raiz = (mapa / config["raiz"]).resolve()
    enlaces = ['<link rel="stylesheet" href="%s">'
               % quote(Path(os.path.relpath(str(raiz / r), str(motor))).as_posix()) for r in tokens]
    scripts = ['<script src="../objetos/%s"></script>' % quote(p.name) for p in modulos(mapa)]
    index = bloque(bloque(index, "CSS", enlaces), "OBJETOS", scripts)
    if "<!-- MAPA:PANTALLAS -->" in index:
        scripts_pan = ['<script src="../pantallas/%s"></script>' % quote(p.name) for p in pantallas(mapa)]
        index = bloque(index, "PANTALLAS", scripts_pan)
    nombre = html.escape(config["proyecto"], quote=True)
    index = re.sub(r'(<html\b[^>]*?\sdata-proyecto=)"[^"]*"', lambda m: '%s"%s"' % (m[1], nombre), index, count=1)
    escribir(motor / "index.html", index)

    galerias_al_dia = armar_galerias(mapa, config)
    reparto = compartidos(mapa, config, archivos)
    deps = reparto.pop("_deps")
    galeria = config.get("galeria") or {}  # páginas propias que muestran piezas reales en Grupos
    for app in reparto["apps"]:
        if app["id"] in galeria.get("apps", {}):
            app["galeria"] = galeria["apps"][app["id"]]
    for elem in reparto["elementos"]:
        if elem["origen"] in galeria.get("piezas", []):
            elem["galeria"] = True
    escribir(motor / "compartidos.js",
             "// Generado por mapa.py: no editar, se sobrescribe.\nwindow.MAPA_COMPARTIDOS = %s;\n"
             % json.dumps(reparto, ensure_ascii=False, separators=(",", ":")))

    escribir(motor / "relaciones.js",
             "// Generado por mapa.py: no editar, se sobrescribe.\nwindow.MAPA_RELACIONES = %s;\n"
             % json.dumps(relaciones(mapa, config, reparto, deps), ensure_ascii=False, separators=(",", ":")))

    if not (motor / "estado.json").exists():
        escribir(motor / "estado.json", a_json({"archivos": foto(archivos)}))
    print("actualizar: %d CSS con tokens, %d componentes pendientes, %d pantallas"
          % (len(tokens), len(fichas_comp), len(pantallas(mapa))))
    return 0 if galerias_al_dia else 1


def validar(mapa):
    errores_obj, avisos_obj, objetos = revisar_modulos(mapa, modulos(mapa))
    errores_pan, avisos_pan, regs_pan = revisar_pantallas(mapa, pantallas(mapa))
    config = leer_config(mapa)
    raiz = (mapa / config["raiz"]).resolve()
    backs = []
    rel_js = mapa / "motor" / "relaciones.js"
    if rel_js.exists():
        try:
            crudo_rel = leer(rel_js).split("window.MAPA_RELACIONES = ", 1)[1].rstrip().rstrip(";")
            backs = list((json.loads(crudo_rel).get("back") or {}).keys())
        except (IndexError, ValueError, KeyError, TypeError):
            backs = []
    if not backs:
        _, _, _, reparto = _cargar_reparto(mapa)
        backs = sorted({b for b in (_back_de_app(raiz, a["id"]) for a in reparto["apps"]) if b})
    errores_frontera = _validar_frontera_sanjo_back(raiz, backs)
    avisos_comp = []
    comp_js = mapa / "motor" / "compartidos.js"
    if comp_js.exists():
        try:
            crudo = leer(comp_js).split("window.MAPA_COMPARTIDOS = ", 1)[1].rstrip().rstrip(";")
            for elem in json.loads(crudo).get("elementos", []):
                if not elem.get("usos"):
                    avisos_comp.append("compartidos: sin uso en ninguna app: %s" % elem["origen"])
        except (IndexError, ValueError, KeyError, TypeError):
            pass
    errores = errores_obj + errores_pan + errores_frontera
    avisos = avisos_obj + avisos_pan + avisos_comp
    for a in avisos:
        print("aviso: " + a)
    for e in errores:
        print("ERROR: " + e)
    total_pan = sum(1 for _, tipo, _ in regs_pan if tipo == "pantalla")
    print("validar: %d objetos, %d pantallas, %d errores, %d avisos"
          % (len(objetos), total_pan, len(errores), len(avisos)))
    return 1 if errores else 0


def cambios(mapa):
    ahora = foto(archivos_interfaz(mapa, leer_config(mapa)))
    antes = {}
    estado = mapa / "motor" / "estado.json"
    if estado.exists():
        try:
            antes = dict(json.loads(leer(estado))["archivos"])
        except (ValueError, KeyError, TypeError):
            raise Fallo("motor/estado.json dañado; regenéralo con: revisado")
    _, _, objetos = revisar_modulos(mapa, modulos(mapa))
    _, _, regs_pan = revisar_pantallas(mapa, pantallas(mapa))
    total = 0
    for rel in sorted(set(antes) | set(ahora)):
        if antes.get(rel) == ahora.get(rel):
            continue
        total += 1
        tipo = "nuevo" if rel not in antes else "borrado" if rel not in ahora else "modificado"
        ids = [o["id"] for _, o in objetos if origen_de(o) == rel]
        ids += [p["id"] for _, t, p in regs_pan if t == "pantalla" and origen_de(p) == rel]
        print("%s: %s -> %s" % (tipo, rel, ", ".join(ids) or "(sin objetos)"))
    print("cambios: %d archivos" % total)
    return 1 if total else 0


def revisado(mapa):
    archivos = archivos_interfaz(mapa, leer_config(mapa))
    escribir(mapa / "motor" / "estado.json", a_json({"archivos": foto(archivos)}))
    print("revisado: foto de %d archivos guardada" % len(archivos))
    return 0


def indice(mapa, filtro=None):
    """Consulta rápida de rutas de front, backend Go, dependencias y esquemas SQL sin escanear el repositorio."""
    if es_virtual(mapa):
        config, _, _, reparto = _cargar_reparto(mapa)
        deps = compartidos(mapa, config, archivos_interfaz(mapa, config))["_deps"]
        datos = json.loads(json.dumps(relaciones(mapa, config, reparto, deps)))
    else:
        rel_js = mapa / "motor" / "relaciones.js"
        if not rel_js.exists():
            raise Fallo("Falta motor/relaciones.js; ejecuta primero: actualizar")
        prefijo = "window.MAPA_RELACIONES = "
        crudo = leer(rel_js)
        if prefijo not in crudo:
            raise Fallo("motor/relaciones.js inválido; regenéralo con: actualizar")
        datos = json.loads(crudo.split(prefijo, 1)[1].rstrip().rstrip(";"))

    apps = datos.get("apps") or []
    archivos = datos.get("archivos") or {}
    slots = datos.get("slots") or {}
    back = datos.get("back") or {}
    esquemas = datos.get("esquemas") or {}
    simbolos_go = datos.get("simbolos_go") or {}
    sanjo_back = datos.get("sanjo_back") or {}
    bd_sanjo = datos.get("bd_sanjo") or {}
    rutas_app = datos.get("rutas_app") or []

    if not filtro:
        print("APPS:")
        for app in apps:
            print("  %s: front=%s | back=%s" % (app.get("nombre"), app.get("id"), app.get("back") or "-"))
        if rutas_app:
            print("RUTAS_APP:")
            for pref, arch in rutas_app:
                print("  %s -> %s" % (pref, arch))
        if esquemas:
            print("ESQUEMAS:")
            for b, lista in sorted(esquemas.items()):
                print("  %s: %s" % (b, ", ".join(lista) or "(ninguno)"))
        paquetes_sb = sanjo_back.get("paquetes") or {}
        if paquetes_sb:
            print("SANJO_BACK (%s):" % (sanjo_back.get("ruta") or "Apps/Sanjo_back"))
            for pkg, info in sorted(paquetes_sb.items()):
                usos_sb = info.get("usos") or {}
                usos_txt = ", ".join("%s (%d)" % (b, len(archs)) for b, archs in sorted(usos_sb.items())) or "-"
                print("  %s: %d símbolos | usos: %s" % (pkg, len(info.get("simbolos") or []), usos_txt))
        if simbolos_go:
            print("SIMBOLOS_GO: %s" % ", ".join("%s=%d" % (b, len(lista)) for b, lista in sorted(simbolos_go.items())))
        migs_bd = bd_sanjo.get("migraciones") or []
        esqs_bd = bd_sanjo.get("esquemas") or {}
        tbls_bd = bd_sanjo.get("tablas") or []
        if migs_bd or tbls_bd:
            resumen_esq = ", ".join("%s (%d)" % (e, len(lista)) for e, lista in esqs_bd.items())
            n_emp = sum(1 for t in tbls_bd if t.get("empresa_id"))
            n_rls = sum(1 for t in tbls_bd if t.get("rls"))
            migs_txt = ", ".join(
                "%s [%s]" % (m["nombre"], "up+down" if (m.get("up") and m.get("down")) else ("solo up" if m.get("up") else "solo down"))
                for m in migs_bd
            )
            print("BD_POSTGRES (%s):" % (bd_sanjo.get("ruta") or "Apps/Sanjo_back/bd/migraciones"))
            print("  migraciones (%d): %s" % (len(migs_bd), migs_txt or "-"))
            print("  esquemas (%d): %s" % (len(esqs_bd), resumen_esq or "-"))
            print("  tablas: %d total | %d con empresa_id | %d con RLS" % (len(tbls_bd), n_emp, n_rls))
        resumen_back = ", ".join("%s=%d" % (b, len(r)) for b, r in sorted(back.items()))
        total_sb = sum(len(info.get("simbolos") or []) for info in paquetes_sb.values())
        total_sim = sum(len(lista) for lista in simbolos_go.values())
        print("TOTALES: %d archivos front, %d slots, rutas back (%s), %d símbolos Sanjo_back, %d símbolos Go"
              % (len(archivos), len(slots), resumen_back or "0", total_sb, total_sim))
        print("Consulta puntual: python Map_editor/motor/mapa.py indice <filtro>")
        return 0

    q = filtro.strip().lower()
    front_hits = {}
    apis_relacionadas = set()
    for rel, info in sorted(archivos.items()):
        apis = info.get("api") or []
        usa = info.get("usa") or []
        if q in rel.lower() or any(q in a.lower() for a in apis) or any(q in u.lower() for u in usa):
            front_hits[rel] = info
            apis_relacionadas.update(apis)

    print("FRONT (%d):" % len(front_hits))
    for rel, info in front_hits.items():
        print("  %s" % rel)
        if info.get("usa"):
            print("    usa: %s" % ", ".join(info["usa"]))
        if info.get("api"):
            print("    api: %s" % ", ".join(info["api"]))

    back_hits = []
    for b, rutas in sorted(back.items()):
        for ruta, info in sorted(rutas.items()):
            fn = info.get("fn") or ""
            arch = info.get("archivo") or ""
            if (q in ruta.lower() or q in fn.lower() or q in arch.lower()
                    or ruta in apis_relacionadas):
                back_hits.append((b, ruta, info))

    print("BACK (%d):" % len(back_hits))
    for b, ruta, info in back_hits:
        fn_txt = " (%s)" % info["fn"] if info.get("fn") else ""
        print("  [%s] %s %s -> %s:%s%s"
              % (b, info.get("metodo"), ruta, info.get("archivo"), info.get("linea"), fn_txt))

    slot_hits = [(s, arch) for s, arch in sorted(slots.items()) if q in s.lower() or q in arch.lower()]
    if slot_hits:
        print("SLOTS (%d):" % len(slot_hits))
        for s, arch in slot_hits:
            print("  %s -> %s" % (s, arch))

    esq_hits = [(b, e) for b, lista in sorted(esquemas.items()) for e in lista if q in e.lower() or q in b.lower()]
    if esq_hits:
        print("ESQUEMAS (%d):" % len(esq_hits))
        for b, e in esq_hits:
            print("  [%s] %s" % (b, e))

    sanjo_hits = []
    mod_sb = sanjo_back.get("modulo") or "sanjo_back"
    for pkg, info in sorted((sanjo_back.get("paquetes") or {}).items()):
        sims = info.get("simbolos") or []
        if q in pkg.lower() or q in mod_sb.lower():
            sanjo_hits.append((pkg, info, sims))
        else:
            coinc = [s for s in sims if q in s.get("nombre", "").lower() or q in s.get("archivo", "").lower()]
            if coinc:
                sanjo_hits.append((pkg, info, coinc))
    if sanjo_hits:
        total_s = sum(len(syms) for _, _, syms in sanjo_hits)
        print("SANJO_BACK (%d):" % (total_s or len(sanjo_hits)))
        for pkg, info, syms in sanjo_hits:
            usos_sb = info.get("usos") or {}
            usos_txt = ", ".join("%s (%s)" % (b, ", ".join(posixpath.basename(a) for a in archs))
                                 for b, archs in sorted(usos_sb.items())) or "sin usos"
            print("  [%s/%s] usos: %s" % (mod_sb, pkg, usos_txt))
            for s in syms:
                print("    %s %s -> %s:%s" % (s.get("tipo"), s.get("nombre"), s.get("archivo"), s.get("linea")))

    go_hits = []
    for b, lista in sorted(simbolos_go.items()):
        for s in lista:
            if (q in s.get("nombre", "").lower() or q in s.get("paquete", "").lower()
                    or q in s.get("archivo", "").lower()):
                go_hits.append((b, s))
    if go_hits:
        print("SIMBOLOS_GO (%d):" % len(go_hits))
        for b, s in go_hits:
            pref = s["paquete"] + "." if s.get("paquete") not in ("", ".") else ""
            print("  [%s] %s%s -> %s:%s" % (b, pref, s.get("nombre"), s.get("archivo"), s.get("linea")))

    bd_hits = [
        t for t in (bd_sanjo.get("tablas") or [])
        if q in ("bd", "postgres", "postgresql", "rls", "empresa_id")
        or q in t.get("esquema", "").lower()
        or q in t.get("tabla", "").lower()
    ]
    if bd_hits:
        print("BD_POSTGRES (%d):" % len(bd_hits))
        for t in bd_hits:
            emp_txt = "empresa_id" if t.get("empresa_id") else "sin empresa_id"
            rls_txt = "RLS" if t.get("rls") else "sin RLS"
            print("  %s.%s [%s | %s] -> %s" % (t.get("esquema"), t.get("tabla"), emp_txt, rls_txt, t.get("archivo")))

    return 0


def bd(mapa):
    """Muestra migraciones versionadas, esquemas PostgreSQL, tablas, empresa_id y RLS de Sanjo_back."""
    cfg = leer_config(mapa)
    raiz = (mapa / cfg.get("raiz", "..")).resolve()
    info = _analizar_bd_sanjo(raiz)
    migs = info["migraciones"]
    esqs = info["esquemas"]
    tbls = info["tablas"]

    print("BD PostgreSQL (%s):" % info["ruta"])
    print("MIGRACIONES (%d):" % len(migs))
    if not migs:
        print("  (ninguna)")
    for m in migs:
        up_txt = m["up"] or "FALTA .up.sql"
        down_txt = m["down"] or "FALTA .down.sql"
        print("  %s: up=%s | down=%s" % (m["nombre"], up_txt, down_txt))

    print("ESQUEMAS Y TABLAS (%d esquemas, %d tablas):" % (len(esqs), len(tbls)))
    for esq, lista in esqs.items():
        print("  %s (%d tablas):" % (esq, len(lista)))
        for t in lista:
            emp_txt = "empresa_id: si" if t["empresa_id"] else "empresa_id: no"
            rls_txt = "RLS: si" if t["rls"] else "RLS: no"
            print("    - %s.%s [%s | %s]" % (esq, t["tabla"], emp_txt, rls_txt))

    n_emp = sum(1 for t in tbls if t["empresa_id"])
    n_rls = sum(1 for t in tbls if t["rls"])
    print("RESUMEN: %d esquemas, %d tablas (%d con empresa_id, %d con RLS habilitado)"
          % (len(esqs), len(tbls), n_emp, n_rls))
    return 0


_TAGS_GLOBALES_CSS = re.compile(r"^(button|input|select|textarea|label|h[1-6]|table|ul|ol)(?=[\s:,>+~]|$)")
_RE_KEYFRAMES_CSS = re.compile(r"@(?:-[a-z]+-)?keyframes\s+([A-Za-z_][\w-]*)", re.I)
_RE_STARTING_STYLE_CSS = re.compile(r"@starting-style\b", re.I)
_RE_TRANSITION_CSS = re.compile(
    r"(?<![\w-])transition(?:-(?:property|duration|timing-function|delay|behavior))?\s*:",
    re.I,
)
_RE_ANIMATION_CSS = re.compile(
    r"(?<![\w-])animation(?:-(?:name|duration|timing-function|delay|iteration-count|direction|fill-mode|play-state|timeline|range))?\s*:",
    re.I,
)
_RE_REDUCED_MOTION_CSS = re.compile(r"@media\b[^{]*prefers-reduced-motion\s*:\s*reduce", re.I)


def _detectar_animaciones_css(raiz, archivos_css):
    """Escanea archivos .css y resume @keyframes, @starting-style, transition/animation y prefers-reduced-motion."""
    raiz_path = Path(raiz)
    keyframes = set()
    starting_style = 0
    transitions = 0
    animations = 0
    reduced_motion = False

    for item in archivos_css:
        ruta = item if isinstance(item, Path) else (raiz_path / item)
        if not ruta.is_file():
            continue
        limpio = _sin_comentarios_css(leer_codigo(ruta))
        keyframes.update(_RE_KEYFRAMES_CSS.findall(limpio))
        starting_style += len(_RE_STARTING_STYLE_CSS.findall(limpio))
        transitions += len(_RE_TRANSITION_CSS.findall(limpio))
        animations += len(_RE_ANIMATION_CSS.findall(limpio))
        if not reduced_motion and _RE_REDUCED_MOTION_CSS.search(limpio):
            reduced_motion = True

    return {
        "keyframes": sorted(keyframes),
        "starting_style": starting_style,
        "transitions": transitions,
        "animations": animations,
        "reduced_motion": reduced_motion,
    }


def paridad(mapa):
    """Compara Tailwind/CSS base, fuentes y componentes compartidos entre apps del proyecto."""
    _, raiz, archivos, reparto = _cargar_reparto(mapa)
    apps = reparto["apps"]
    elementos = reparto["elementos"]

    print("PARIDAD ENTRE APPS (%d):" % len(apps))
    for app in apps:
        print("  - %s (%s)" % (app["nombre"], app["id"]))

    print("\nTAILWIND Y CSS:")
    fuentes_por_app = {}
    for app in apps:
        aid = app["id"]
        prefijo = aid + "/"
        css_app = [rel for rel in sorted(archivos) if rel.startswith(prefijo) and rel.lower().endswith(".css")]
        modos_tw = set()
        reverts = []
        globales = []
        fuentes = set()

        for rel in css_app:
            txt = leer_codigo(archivos[rel])
            limpio = _sin_comentarios_css(txt)
            if re.search(r'@import\s+["\']tailwindcss["\']', limpio):
                modos_tw.add("completo (preflight)")
            elif re.search(r'@import\s+["\']tailwindcss/', limpio):
                modos_tw.add("sin preflight")
            for num, linea in enumerate(limpio.splitlines(), 1):
                if "revert-layer" in linea:
                    reverts.append("%s:%d" % (rel, num))
            for num, cab, en_print in _selectores_css(txt):
                if en_print:
                    continue
                for parte in cab.split(","):
                    sel = parte.strip()
                    if "[data-slot" in sel:
                        continue
                    if _TAGS_GLOBALES_CSS.match(sel):
                        globales.append("%s:%d (%s)" % (rel, num, sel))
            for fam in re.findall(r"@font-face\b[^}]*font-family\s*:\s*[\"']?([^;\"'}\n]+)", limpio, re.I):
                fuentes.add(fam.strip())

        for rel in sorted(archivos):
            if rel.startswith(prefijo):
                txt = leer_codigo(archivos[rel])
                for fam in re.findall(r"family=([^&\"'\s]+)", txt):
                    fuentes.add(unquote(fam.split(":")[0]).replace("+", " ").strip())
                for pkg in re.findall(r"@fontsource/([\w-]+)", txt):
                    fuentes.add(pkg.strip())
        idx_html = raiz / aid / "index.html"
        if idx_html.is_file():
            txt_idx = leer_codigo(idx_html)
            for fam in re.findall(r"family=([^&\"'\s]+)", txt_idx):
                fuentes.add(unquote(fam.split(":")[0]).replace("+", " ").strip())

        fuentes_por_app[app["nombre"]] = sorted(fuentes)
        tw_txt = ", ".join(sorted(modos_tw)) if modos_tw else "sin tailwind"
        print("  [%s] tailwind: %s | revert-layer: %d | selectores globales: %d"
              % (app["nombre"], tw_txt, len(reverts), len(globales)))
        for r in reverts[:10]:
            print("    revert-layer: %s" % r)
        for g in globales[:15]:
            print("    global: %s" % g)
        if len(globales) > 15:
            print("    ... (+%d selectores globales más)" % (len(globales) - 15))

    print("\nFUENTES:")
    conjuntos_f = {tuple(v) for v in fuentes_por_app.values()}
    for nombre, fams in fuentes_por_app.items():
        print("  [%s] %s" % (nombre, ", ".join(fams) if fams else "(ninguna en index.html/CSS)"))
    if len(apps) > 1 and len(conjuntos_f) > 1:
        print("  AVISO: las apps no cargan las mismas fuentes.")

    print("\nANIMACIONES:")
    bloques_anim = []
    for app in apps:
        prefijo = app["id"] + "/"
        css_app = [rel for rel in sorted(archivos) if rel.startswith(prefijo) and rel.lower().endswith(".css")]
        bloques_anim.append((app["nombre"], css_app))
    css_sanjo_front = [
        rel for rel in sorted(archivos)
        if (rel == "Apps/Sanjo_front" or rel.startswith("Apps/Sanjo_front/")) and rel.lower().endswith(".css")
    ]
    if css_sanjo_front or (raiz / "Apps" / "Sanjo_front").is_dir():
        bloques_anim.append(("Sanjo_front", css_sanjo_front))
    for nombre, lista_css in bloques_anim:
        res_anim = _detectar_animaciones_css(raiz, lista_css)
        kfs = res_anim["keyframes"]
        if kfs:
            muestra = ", ".join(kfs[:8]) + (" ..." if len(kfs) > 8 else "")
            kf_txt = "%d (%s)" % (len(kfs), muestra)
        else:
            kf_txt = "0"
        rm_txt = "sí" if res_anim["reduced_motion"] else "no"
        print(
            "  [%s] @keyframes: %s | @starting-style: %d | transition: %d | animation: %d | prefers-reduced-motion: %s"
            % (nombre, kf_txt, res_anim["starting_style"], res_anim["transitions"], res_anim["animations"], rm_txt)
        )

    asimetricos = [e for e in elementos if 1 <= len(e.get("usos") or {}) < len(apps)]
    print("\nCOMPARTIDOS ASIMETRICOS (%d):" % len(asimetricos))
    nombres_apps = {a["id"]: a["nombre"] for a in apps}
    for elem in asimetricos:
        usados_ids = set(elem["usos"].keys())
        si = [nombres_apps.get(a["id"], a["id"]) for a in apps if a["id"] in usados_ids]
        no = [nombres_apps.get(a["id"], a["id"]) for a in apps if a["id"] not in usados_ids]
        print("  %s -> usa: [%s] | falta en: [%s]" % (elem["origen"], ", ".join(si), ", ".join(no)))
    return 0


_NOMBRES_COMP_GENERICOS = {"App", "Page", "Index", "Layout", "Panel", "Hoja", "Importar", "Demo", "Root", "Route"}
_JSX_TAG = re.compile(r"(?:^|[\s({\[?:,>])<([A-Za-z][A-Za-z0-9._]*)([^<>]{0,300})")
_JSX_CLASS = re.compile(r'\bclass(?:Name)?\s*=\s*"([^"]+)"')


def _shingles_jsx(texto):
    """Lista de tokens JSX normalizados (tag o tag:c1.c2) y sus 3-gramas."""
    limpio = re.sub(r"//[^\n]*|/\*.*?\*/", "", texto, flags=re.S)
    tokens = []
    for m in _JSX_TAG.finditer(limpio):
        tag, attrs = m[1], m[2]
        cm = _JSX_CLASS.search(attrs)
        if cm:
            clases = [c for c in cm[1].split() if not c.startswith("{")][:3]
            tokens.append("%s:%s" % (tag, ".".join(sorted(clases))) if clases else tag)
        else:
            tokens.append(tag)
    if len(tokens) < 15:
        return len(tokens), set()
    return len(tokens), {tuple(tokens[i:i + 3]) for i in range(len(tokens) - 2)}


def duplicados(mapa):
    """Detecta componentes con el mismo nombre exportado o estructura JSX repetida entre apps."""
    _, _, archivos, reparto = _cargar_reparto(mapa)
    apps = reparto["apps"]
    nombres_apps = {a["id"]: a["nombre"] for a in apps}

    por_nombre = {}
    shingles_app = []
    for app in apps:
        prefijo = app["id"] + "/"
        for rel in sorted(archivos):
            if not rel.startswith(prefijo) or not rel.lower().endswith((".tsx", ".jsx")):
                continue
            txt = leer_codigo(archivos[rel])
            for fn in re.findall(r"\bexport\s+(?:default\s+)?function\s+([A-Z]\w*)", txt):
                if fn not in _NOMBRES_COMP_GENERICOS:
                    por_nombre.setdefault(fn, {}).setdefault(app["id"], []).append(rel)
            cnt, sh = _shingles_jsx(txt)
            if sh:
                shingles_app.append((app["id"], rel, cnt, sh))

    rep_nombre = {n: mapa_a for n, mapa_a in sorted(por_nombre.items()) if len(mapa_a) >= 2}
    print("DUPLICADOS POR NOMBRE (%d):" % len(rep_nombre))
    for fn, por_a in rep_nombre.items():
        detalle = " | ".join("%s: %s" % (nombres_apps.get(a, a), ", ".join(r)) for a, r in sorted(por_a.items()))
        print("  %s -> %s" % (fn, detalle))

    pares = []
    for i in range(len(shingles_app)):
        app_a, rel_a, _, sh_a = shingles_app[i]
        for j in range(i + 1, len(shingles_app)):
            app_b, rel_b, _, sh_b = shingles_app[j]
            if app_a == app_b:
                continue
            union = len(sh_a | sh_b)
            sim = len(sh_a & sh_b) / union if union else 0.0
            if sim >= 0.50:
                pares.append((sim, rel_a, rel_b))
    pares.sort(reverse=True)
    print("\nSIMILITUD ESTRUCTURAL JSX >= 50%% (%d):" % len(pares))
    for sim, rel_a, rel_b in pares:
        print("  %s <-> %s (%.0f%%)" % (rel_a, rel_b, sim * 100))
    return 0


def css_muerto(mapa):
    """Lista clases e IDs definidos en CSS de cada app que no aparecen en su código ni compartidos."""
    config, raiz, archivos, reparto = _cargar_reparto(mapa)
    apps = reparto["apps"]
    elem_dirs = sorted({posixpath.dirname(e["origen"]) for e in reparto["elementos"]})
    # carpetas raíz compartidas (ej. Apps/Sanjo_front)
    comp_raices = []
    for d in elem_dirs:
        if not any(d == a["id"] or d.startswith(a["id"] + "/") for a in apps):
            if not any(d == prev or d.startswith(prev + "/") for prev in comp_raices):
                comp_raices.append(d)

    todos_cod = []
    for rel, ruta in recorrer(mapa, config):
        if ruta.suffix.lower() in (".tsx", ".jsx", ".ts", ".js", ".html"):
            todos_cod.append((rel, ruta))

    for app in apps:
        aid = app["id"]
        prefijo = aid + "/"
        corpus_partes = []
        for rel, ruta in todos_cod:
            if rel.startswith(prefijo) or any(rel == c or rel.startswith(c + "/") for c in comp_raices):
                corpus_partes.append(leer_codigo(ruta))
        corpus = "\n".join(corpus_partes)
        tokens = set(re.findall(r"(?<![\w-])([A-Za-z_][\w-]*)(?![\w-])", corpus))

        print("CSS MUERTO [%s]:" % app["nombre"])
        total_app = 0
        for rel in sorted(archivos):
            if not rel.startswith(prefijo) or not rel.lower().endswith(".css"):
                continue
            base = posixpath.basename(rel).lower()
            if base in ("tokens.css", "rejilla.css"):
                continue
            vistos = {}
            txt = leer_codigo(archivos[rel])
            for num, cab, _ in _selectores_css(txt):
                cab_sin_ps = re.sub(r"::?(?:where|is|has|not)\(", " ", cab)
                for m in re.finditer(r"([.#])([A-Za-z_][\w-]*)", cab_sin_ps):
                    pref, nombre = m[1], m[2]
                    if pref == "#" and re.fullmatch(r"[0-9a-fA-F]{3,8}", nombre):
                        continue
                    clave_s = pref + nombre
                    if nombre not in tokens and clave_s not in vistos:
                        vistos[clave_s] = num
            muertos = sorted(vistos.items(), key=lambda kv: (kv[1], kv[0]))
            total_app += len(muertos)
            print("  %s (%d sin uso):" % (rel, len(muertos)))
            for sel, num in muertos[:60]:
                print("    L%d: %s" % (num, sel))
            if len(muertos) > 60:
                print("    ... (+%d más)" % (len(muertos) - 60))
        if total_app == 0:
            print("  (sin selectores muertos)")
    return 0


_TAGS_NATIVOS = {"button", "input", "label", "textarea", "select", "dialog", "table", "form", "a"}


def usos(mapa, componente):
    """Muestra qué apps importan un componente compartido y cuántas veces usan el tag HTML crudo."""
    _, _, archivos, reparto = _cargar_reparto(mapa)
    apps = reparto["apps"]
    nombres_apps = {a["id"]: a["nombre"] for a in apps}
    q = componente.strip().lower()
    coinciden = [e for e in reparto["elementos"] if q in e["origen"].lower() or q in e["nombre"].lower()]

    print("COMPONENTES COMPARTIDOS QUE COINCIDEN CON '%s' (%d):" % (componente, len(coinciden)))
    for elem in coinciden:
        print("  %s" % elem["origen"])
        for app in apps:
            aid = app["id"]
            uso = elem["usos"].get(aid)
            if not uso:
                print("    [%s] (sin uso)" % app["nombre"])
                continue
            partes = []
            if uso.get("directo"):
                partes.append("directo: %s" % ", ".join(uso["directo"]))
            if uso.get("via"):
                partes.append("via: %s" % ", ".join(uso["via"]))
            print("    [%s] %s" % (app["nombre"], " | ".join(partes)))

    if q in _TAGS_NATIVOS:
        patron = re.compile(r"<%s(?:\s|>|/)" % re.escape(q))
        print("\nUSO CRUDO <%s> EN JSX:" % q)
        for app in apps:
            aid = app["id"]
            prefijo = aid + "/"
            hits = []
            total = 0
            for rel in sorted(archivos):
                if rel.startswith(prefijo) and rel.lower().endswith((".tsx", ".jsx")):
                    sin_com = re.sub(r"//[^\n]*|/\*.*?\*/", "", leer_codigo(archivos[rel]), flags=re.S)
                    c = len(patron.findall(sin_com))
                    if c:
                        total += c
                        hits.append("%s (%d)" % (rel, c))
            print("  [%s] %d ocurrencia(s) en %d archivo(s)" % (nombres_apps.get(aid, aid), total, len(hits)))
            for h in hits:
                print("    %s" % h)
    return 0


def paridad_back(mapa):
    """Compara símbolos públicos homólogos entre backends Go y muestra lo que ya vive en Sanjo_back."""
    _, raiz, _, reparto = _cargar_reparto(mapa)
    apps = reparto["apps"]
    backs = sorted({b for b in (_back_de_app(raiz, a["id"]) for a in apps) if b})
    if len(backs) < 2:
        print("PARIDAD BACK: se necesitan al menos 2 backends Go (encontrados: %d)" % len(backs))
        return 0

    por_clave = {}
    for back in backs:
        for s in _escanear_simbolos_go(raiz, back, incluir_tipos=True):
            clave = (s["paquete"].lower(), s["nombre"].lower())
            por_clave.setdefault(clave, {}).setdefault(back, []).append(s)

    sanjo_back = _sanjo_back_datos(raiz, backs)
    paquetes_sb = sanjo_back.get("paquetes") or {}
    sanjo_por_nombre = {}
    for pkg, info in sorted(paquetes_sb.items()):
        for s in info.get("simbolos") or []:
            sanjo_por_nombre.setdefault(s["nombre"].lower(), []).append((pkg, s))

    solo_apps = {}
    en_ambos_y_sanjo = {}
    for (pkg_norm, nom_norm), por_back in sorted(por_clave.items()):
        if len(por_back) < 2:
            continue
        if nom_norm in sanjo_por_nombre:
            en_ambos_y_sanjo.setdefault(pkg_norm, []).append((nom_norm, por_back))
        else:
            solo_apps.setdefault(pkg_norm, []).append((nom_norm, por_back))

    total_solo_apps = sum(len(v) for v in solo_apps.values())
    total_sb_sim = sum(len(info.get("simbolos") or []) for info in paquetes_sb.values())
    print("PARIDAD BACK (%d backends: %s):" % (len(backs), ", ".join(backs)))

    print("\nHOMOLOGOS EN AMBAS APPS SIN SANJO_BACK (%d):" % total_solo_apps)
    if not solo_apps:
        print("  (ninguno)")
    for pkg_norm, items in sorted(solo_apps.items()):
        print("  [%s] (%d):" % (pkg_norm, len(items)))
        for _, por_back in items:
            muestra_s = next(iter(por_back.values()))[0]
            sitios = " | ".join(
                "%s:%s" % (s_list[0]["archivo"], s_list[0]["linea"])
                for _, s_list in sorted(por_back.items())
            )
            print("    - %s (%s): %s" % (muestra_s["nombre"], muestra_s["tipo"], sitios))

    print("\nYA EN SANJO_BACK (%d paquetes, %d símbolos):" % (len(paquetes_sb), total_sb_sim))
    if not paquetes_sb:
        print("  (sin módulo Sanjo_back)")
    for pkg, info in sorted(paquetes_sb.items()):
        sims = info.get("simbolos") or []
        dups = [s["nombre"] for s in sims if any(s["nombre"].lower() == n for items in en_ambos_y_sanjo.values() for n, _ in items)]
        dup_txt = " | aún en ambas apps: %s" % ", ".join(sorted(set(dups))) if dups else ""
        print("  - %s (%d símbolos)%s" % (pkg, len(sims), dup_txt))

    if en_ambos_y_sanjo:
        total_dup_sb = sum(len(v) for v in en_ambos_y_sanjo.values())
        print("\nHOMOLOGOS PRESENTES EN AMBAS APPS Y EN SANJO_BACK (%d):" % total_dup_sb)
        for pkg_norm, items in sorted(en_ambos_y_sanjo.items()):
            for nom_norm, por_back in items:
                muestra_s = next(iter(por_back.values()))[0]
                sb_pkgs = ", ".join(sorted({p for p, _ in sanjo_por_nombre[nom_norm]}))
                print("  - [%s] %s -> ya en sanjo_back/%s" % (pkg_norm, muestra_s["nombre"], sb_pkgs))

    return 0


def verificar(mapa, solo_back=False):
    """Ejecuta builds de front, tests de backend Go (y replace locales), actualizar y validar."""
    _, raiz, _, reparto = _cargar_reparto(mapa)
    apps = reparto["apps"]
    backs = sorted({b for b in (_back_de_app(raiz, a["id"]) for a in apps) if b})
    replaces = [r for r, _ in _modulos_replace_go(raiz, backs)]
    objetivos_go = sorted(set(backs) | set(replaces))
    fallos = 0

    def correr(etiqueta, cmd, cwd):
        nonlocal fallos
        t0 = time.monotonic()
        hecho = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True,
                               encoding="utf-8", errors="replace", shell=(os.name == "nt" and cmd[0] == "npm"))
        dt = time.monotonic() - t0
        if hecho.returncode == 0:
            print("[OK] %s (%.1fs)" % (etiqueta, dt))
        else:
            fallos += 1
            print("[FALLO] %s (%.1fs)" % (etiqueta, dt))
            salida = (hecho.stdout + "\n" + hecho.stderr).strip().splitlines()
            for linea in salida[-15:]:
                print("  " + linea)

    if not solo_back:
        npm = shutil.which("npm")
        for app in apps:
            carpeta = raiz / app["id"]
            pkg = carpeta / "package.json"
            if not pkg.is_file() or not (carpeta / "node_modules").is_dir():
                print("[OMITIDO] build %s (falta package.json o node_modules)" % app["nombre"])
                continue
            scripts = leer_json_laxo(pkg).get("scripts") or {}
            if "build" not in scripts or not npm:
                print("[OMITIDO] build %s (sin script build o npm)" % app["nombre"])
                continue
            correr("build %s" % app["nombre"], ["npm" if os.name == "nt" else npm, "run", "build"], carpeta)

    go_bin = shutil.which("go")
    for back in objetivos_go:
        if not go_bin:
            print("[OMITIDO] go test %s (falta go)" % back)
            continue
        correr("go test %s" % back, [go_bin, "test", "./..."], raiz / back)

    pasos = () if es_virtual(mapa) else (("actualizar", actualizar), ("validar", validar), ("auditar", lambda m: auditar(m, estricto=True)))
    for nombre, fn in pasos:
        t0 = time.monotonic()
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = fn(mapa)
        except Exception as e:
            fallos += 1
            print("[FALLO] %s (%.1fs): %s" % (nombre, time.monotonic() - t0, e))
            continue
        dt = time.monotonic() - t0
        lineas = [l.strip() for l in buf.getvalue().splitlines() if l.strip()]
        resumen = lineas[-1] if lineas else "ok"
        if rc == 0:
            print("[OK] %s (%.1fs): %s" % (nombre, dt, resumen))
        else:
            fallos += 1
            print("[FALLO] %s (%.1fs): %s" % (nombre, dt, resumen))
            for l in lineas[-15:]:
                print("  " + l)

    return 1 if fallos else 0


_OMITIR_AUDITORIA = {".git", "node_modules", "dist", "Testdata", "testdata", "__pycache__"}
_IGNORAR_RUTAS_MD = (
    "Datos_local", "Empresas", "Datos/", "Diseno/", "galeria/",
    "node_modules/", "dist/", ".exe", ".db", ".env",
)
_PREFIJOS_RUTA_MD = ("Apps/", "Saas/", "Map_editor/", "Marketing/", ".claude/", ".github/")
_RE_MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
_RE_MD_BACKTICK = re.compile(r"`([^`\r\n]+)`")
_RE_EMOJI_UI = re.compile(r"[\U0001F300-\U0001FAFF\u26A0\u2705\u274C\u2728\u2757\u2753]")


def _iterar_archivos_auditoria(raiz, extensiones):
    for dirpath, dirnames, filenames in os.walk(raiz):
        dirnames[:] = sorted(d for d in dirnames if d not in _OMITIR_AUDITORIA)
        for fn in sorted(filenames):
            if os.path.splitext(fn)[1].lower() in extensiones:
                yield Path(dirpath) / fn


def _es_plantilla_o_ignorable_md(ruta):
    if not ruta or any(c in ruta for c in ("<", ">", "*", "…", "...")):
        return True
    if "AAAA-MM" in ruta or "<" in ruta:
        return True
    return any(tok in ruta for tok in _IGNORAR_RUTAS_MD)


def _auditar_markdown(raiz):
    """Valida enlaces locales y rutas del proyecto en archivos Markdown."""
    hallazgos = []
    for archivo in _iterar_archivos_auditoria(raiz, {".md"}):
        rel = archivo.relative_to(raiz).as_posix()
        try:
            lineas = archivo.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        en_bloque = False
        for n, linea in enumerate(lineas, 1):
            st = linea.strip()
            if st.startswith("```"):
                en_bloque = not en_bloque
                continue
            if en_bloque:
                continue
            for m in _RE_MD_LINK.finditer(linea):
                destino = m.group(1).strip()
                if destino.startswith(("http://", "https://", "mailto:", "#", "sidecar://", "file://")):
                    continue
                limpio = destino.split("#", 1)[0].split("?", 1)[0].strip()
                if not limpio or _es_plantilla_o_ignorable_md(limpio):
                    continue
                objetivo = (archivo.parent / limpio).resolve()
                if not objetivo.exists():
                    hallazgos.append((rel, n, limpio, "enlace Markdown roto"))
            for m in _RE_MD_BACKTICK.finditer(linea):
                txt = m.group(1).strip()
                if not txt.startswith(_PREFIJOS_RUTA_MD):
                    continue
                limpio = txt.split("#", 1)[0].split("?", 1)[0].rstrip(".,;:")
                if _es_plantilla_o_ignorable_md(limpio):
                    continue
                objetivo = (raiz / limpio).resolve()
                if not objetivo.exists():
                    hallazgos.append((rel, n, limpio, "ruta en backticks inexistente"))
    return hallazgos


def _auditar_estructura(raiz):
    """Verifica reglas estructurales y de seguridad en el repositorio."""
    errores = []
    avisos = []
    apps = raiz / "Apps"
    if apps.is_dir():
        for dirpath, dirnames, filenames in os.walk(apps):
            dirnames[:] = sorted(d for d in dirnames if d not in _OMITIR_AUDITORIA)
            rel_dir = Path(dirpath).relative_to(raiz).as_posix()
            for d in dirnames:
                if d.lower() in ("utils", "helpers"):
                    avisos.append((f"{rel_dir}/{d}", 0, f"carpeta genérica prohibida: {d}"))
                if d == "Ui" and Path(dirpath).name == "Comun":
                    errores.append((f"{rel_dir}/Ui", 0, "Comun/Ui prohibido: usar Apps/Sanjo_front/Ui"))
            for fn in sorted(filenames):
                if fn.lower().endswith(".bat"):
                    errores.append((f"{rel_dir}/{fn}", 0, "archivo .bat prohibido dentro de Apps/ (usar Sanjo.exe)"))

    git_bin = shutil.which("git")
    if git_bin and (raiz / ".git").exists():
        res = subprocess.run([git_bin, "ls-files"], cwd=str(raiz), capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode == 0:
            for ruta in res.stdout.splitlines():
                r_norm = ruta.replace("\\", "/")
                base = posixpath.basename(r_norm).lower()
                if (base == ".env" or base.startswith(".env.")) and base != ".env.example":
                    errores.append((r_norm, 0, "archivo .env rastreado en Git"))
                elif base in ("siigo.enc", ".llave"):
                    errores.append((r_norm, 0, f"secreto {base} rastreado en Git"))
                elif base.endswith(".db") and "/testdata/" not in r_norm.lower():
                    errores.append((r_norm, 0, "base .db fuera de Testdata/ rastreada en Git"))
    return errores, avisos


def _auditar_codigo(raiz, rutas_obsoletas):
    """Detecta referencias a rutas obsoletas y emojis Unicode en UI React."""
    avisos = []
    omitir_archivos = {
        "Map_editor/motor/mapa_test.py",
        "Map_editor/motor/estado.json",
        "Map_editor/motor/mapa.json",
    }
    ext_codigo = {".go", ".ts", ".tsx", ".jsx", ".js", ".json", ".yml", ".yaml", ".py"}
    for archivo in _iterar_archivos_auditoria(raiz, ext_codigo):
        rel = archivo.relative_to(raiz).as_posix()
        if rel in omitir_archivos:
            continue
        try:
            lineas = archivo.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        es_jsx = archivo.suffix.lower() in (".tsx", ".jsx")
        for n, linea in enumerate(lineas, 1):
            for ob in rutas_obsoletas:
                if ob and ob in linea:
                    avisos.append((rel, n, f"referencia obsoleta '{ob}'"))
            if es_jsx:
                codigo = linea.split("//", 1)[0]
                if _RE_EMOJI_UI.search(codigo):
                    avisos.append((rel, n, "emoji Unicode en UI React (usar icono lucide-react/SVG)"))
    return avisos


def auditar(mapa, estricto=False):
    """Audita Markdown, estructura de carpetas/secretos y código del proyecto."""
    cfg = leer_config(mapa)
    raiz = (mapa / cfg.get("raiz", "..")).resolve()
    rutas_obsoletas = cfg.get("rutas_obsoletas") or []

    md_avisos = _auditar_markdown(raiz)
    est_errores, est_avisos = _auditar_estructura(raiz)
    cod_avisos = _auditar_codigo(raiz, rutas_obsoletas)
    bd_errores, bd_avisos = _auditar_bd(raiz)

    def imprimir(titulo, items, etiqueta):
        if not items:
            return
        print(f"=== {titulo} ({len(items)}) ===")
        for item in items[:30]:
            rel, n, *resto = item
            ubic = f"{rel}:{n}" if n else rel
            print(f"  {etiqueta}: {ubic} -> {' - '.join(str(x) for x in resto)}")
        if len(items) > 30:
            print(f"  ... y {len(items) - 30} más")

    imprimir("Errores de estructura/seguridad", est_errores, "ERROR")
    imprimir("Errores de base de datos (PostgreSQL)", bd_errores, "ERROR")
    imprimir("Avisos de estructura", est_avisos, "aviso")
    imprimir("Avisos de base de datos (PostgreSQL)", bd_avisos, "aviso")
    imprimir("Avisos de Markdown (.md)", md_avisos, "aviso")
    imprimir("Avisos de código/higiene", cod_avisos, "aviso")

    total_err = len(est_errores) + len(bd_errores)
    total_av = len(est_avisos) + len(md_avisos) + len(cod_avisos) + len(bd_avisos)
    print(
        f"auditar: {total_err} errores, {total_av} avisos "
        f"({len(md_avisos)} md, {len(est_errores) + len(est_avisos)} estructura, {len(cod_avisos)} codigo, {len(bd_errores) + len(bd_avisos)} bd)"
    )
    if total_err > 0 or (estricto and total_av > 0):
        return 1
    return 0


def abrir(mapa):
    leer_config(mapa)
    webbrowser.open((mapa / "motor" / "index.html").as_uri())
    return 0


_RESOLUCIONES_DEFECTO = (
    (375, 812),
    (768, 1024),
    (1280, 720),
    (1440, 900),
    (1920, 1080),
)

_JS_AUDITAR_PROPORCIONES = r"""(() => {
  const vw = window.innerWidth || document.documentElement.clientWidth || 0;
  const vh = window.innerHeight || document.documentElement.clientHeight || 0;
  const doc = document.documentElement;
  const scrollW = Math.max(doc ? doc.scrollWidth : 0, document.body ? document.body.scrollWidth : 0);
  const clientW = doc ? doc.clientWidth : vw;
  const overflowX = Math.max(0, Math.round(scrollW - clientW));

  const visible = (el) => {
    if (!el || el.nodeType !== 1) return false;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 1 && r.height > 1;
  };

  const etiqueta = (el) => {
    const tag = el.tagName.toLowerCase();
    const id = el.id ? '#' + el.id : '';
    const aria = el.getAttribute('aria-label');
    let cls = '';
    if (typeof el.className === 'string' && el.className.trim()) {
      cls = '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.');
    }
    const base = id || (tag + cls);
    return aria ? `${base} [${aria.slice(0, 28)}]` : base;
  };

  const selZonas = [
    'header', 'nav', 'aside', 'main', 'footer', 'section',
    '[role="dialog"]', '#izquierda', '#panel', '.rejilla', '.caja-tabla',
    '.cp-panel', '.cp-bloque', '.cp-pie'
  ].join(',');

  const zonas = [];
  const vistos = new Set();
  for (const el of document.querySelectorAll(selZonas)) {
    if (zonas.length >= 20 || vistos.has(el) || !visible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 40 || r.height < 24) continue;
    vistos.add(el);
    zonas.push({
      etiqueta: etiqueta(el),
      x: Math.round(r.left),
      y: Math.round(r.top),
      w: Math.round(r.width),
      h: Math.round(r.height),
      pctW: vw ? Math.round((r.width / vw) * 1000) / 10 : 0,
      pctH: vh ? Math.round((r.height / vh) * 1000) / 10 : 0,
      aspecto: r.height > 0 ? Math.round((r.width / r.height) * 100) / 100 : 0
    });
  }

  const pares = [];
  const padresVistos = new Set();
  for (const p of document.querySelectorAll('main, body, .wrap, .hero, .cp-panel, [data-slot]')) {
    if (padresVistos.has(p) || !visible(p)) continue;
    padresVistos.add(p);
    const hijos = Array.from(p.children).filter((h) => visible(h) && h.getBoundingClientRect().width >= 80);
    if (hijos.length >= 2 && hijos.length <= 4) {
      const rects = hijos.map((h) => ({ el: h, r: h.getBoundingClientRect() }));
      const mismaFila = rects.every((x) => Math.abs(x.r.top - rects[0].r.top) < 40);
      const sumaW = rects.reduce((a, x) => a + x.r.width, 0);
      if (mismaFila && sumaW > vw * 0.55) {
        pares.push({
          contenedor: etiqueta(p),
          partes: rects.map((x) => ({
            etiqueta: etiqueta(x.el),
            w: Math.round(x.r.width),
            pct: Math.round((x.r.width / sumaW) * 1000) / 10
          }))
        });
      }
    }
    if (pares.length >= 6) break;
  }

  const ocultaDesborde = (el) => {
    let cur = el.parentElement;
    while (cur && cur !== document.documentElement) {
      const ox = getComputedStyle(cur).overflowX;
      if (ox === 'auto' || ox === 'scroll' || ox === 'clip' || ox === 'hidden') return true;
      cur = cur.parentElement;
    }
    return false;
  };

  const desbordes = [];
  const aplastados = [];
  let conTransicion = 0;
  let conKeyframes = 0;
  for (const el of document.querySelectorAll('body *')) {
    if (!visible(el)) continue;
    const cs = getComputedStyle(el);
    if (
      cs.transitionProperty !== 'none' &&
      (cs.transitionDuration || '').split(',').some((d) => parseFloat(d) > 0)
    ) {
      conTransicion += 1;
    }
    if ((cs.animationName || 'none').split(',').some((n) => n.trim() !== '' && n.trim() !== 'none')) {
      conKeyframes += 1;
    }
    const r = el.getBoundingClientRect();
    if (desbordes.length < 15 && (r.right > vw + 2 || r.left < -2) && !ocultaDesborde(el)) {
      const fuera = Math.round(Math.max(r.right - vw, -r.left, 0));
      if (fuera > 2) {
        desbordes.push({
          etiqueta: etiqueta(el),
          fueraPx: fuera,
          w: Math.round(r.width),
          texto: (el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 40)
        });
      }
    }
    if (aplastados.length < 10 && el.matches('button, input, select, textarea, a')) {
      if (cs.position !== 'fixed' && (r.width < 22 || r.height < 18)) {
        aplastados.push({
          etiqueta: etiqueta(el),
          w: Math.round(r.width),
          h: Math.round(r.height)
        });
      }
    }
  }

  return {
    titulo: document.title || '',
    viewport: { w: vw, h: vh },
    scrollWidth: Math.round(scrollW),
    overflowX,
    zonas,
    pares,
    desbordes,
    aplastados,
    animaciones: { conTransicion, conKeyframes }
  };
})()"""


def _buscar_navegador():
    """Encuentra Edge o Chrome instalado en el sistema."""
    candidatos = []
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA", "")
        candidatos.extend([
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.join(local, r"Microsoft\Edge\Application\msedge.exe") if local else "",
            os.path.join(local, r"Google\Chrome\Application\chrome.exe") if local else "",
        ])
    for exe in ("msedge", "chrome", "google-chrome", "chromium"):
        encontrado = shutil.which(exe)
        if encontrado:
            candidatos.append(encontrado)
    for ruta in candidatos:
        if ruta and Path(ruta).is_file():
            return ruta
    return None


def _parsear_resoluciones(texto):
    """Convierte '375x812,1280x720' en [(375, 812), (1280, 720)]."""
    if not texto:
        return list(_RESOLUCIONES_DEFECTO)
    lista = []
    for parte in texto.split(","):
        trozo = parte.strip().lower()
        if not trozo:
            continue
        m = re.match(r"^(\d+)x(\d+)$", trozo)
        if not m:
            raise Fallo("Resolución inválida %r (usa ANCHOxALTO, ej. 1280x720)" % parte.strip())
        w, h = int(m.group(1)), int(m.group(2))
        if w < 200 or h < 200 or w > 7680 or h > 4320:
            raise Fallo("Resolución fuera de rango en %r" % parte.strip())
        lista.append((w, h))
    if not lista:
        raise Fallo("Indica al menos una resolución válida")
    return lista


class _CdpCliente:
    """Cliente WebSocket mínimo (RFC 6455) para Chrome DevTools Protocol en 127.0.0.1."""

    def __init__(self, ws_url, timeout=15):
        u = urlparse(ws_url)
        host = u.hostname or "127.0.0.1"
        port = u.port or 80
        path = u.path + ("?" + u.query if u.query else "")
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        clave = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {clave}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            trozo = self.sock.recv(4096)
            if not trozo:
                raise Fallo("Conexión CDP cerrada durante el handshake")
            buf += trozo
        cabecera, resto = buf.split(b"\r\n\r\n", 1)
        if b"101 " not in cabecera.split(b"\r\n", 1)[0]:
            raise Fallo("Handshake CDP rechazado: %s" % cabecera.decode("latin-1", "replace"))
        self._buf = resto
        self._seq = 0

    def close(self):
        with contextlib.suppress(OSError):
            self.sock.close()

    def _leer_exacto(self, n):
        while len(self._buf) < n:
            trozo = self.sock.recv(65536)
            if not trozo:
                raise Fallo("Conexión CDP cerrada inesperadamente")
            self._buf += trozo
        datos = self._buf[:n]
        self._buf = self._buf[n:]
        return datos

    def _enviar_frame(self, texto, opcode=0x1):
        payload = texto.encode("utf-8") if isinstance(texto, str) else texto
        n = len(payload)
        cab = bytearray([0x80 | opcode])
        if n < 126:
            cab.append(0x80 | n)
        elif n < 65536:
            cab.append(0x80 | 126)
            cab.extend(struct.pack("!H", n))
        else:
            cab.append(0x80 | 127)
            cab.extend(struct.pack("!Q", n))
        mascara = os.urandom(4)
        cab.extend(mascara)
        enmascarado = bytes(b ^ mascara[i & 3] for i, b in enumerate(payload))
        self.sock.sendall(bytes(cab) + enmascarado)

    def _leer_frame(self):
        while True:
            b1, b2 = self._leer_exacto(2)
            opcode = b1 & 0x0F
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack("!H", self._leer_exacto(2))[0]
            elif n == 127:
                n = struct.unpack("!Q", self._leer_exacto(8))[0]
            if b2 & 0x80:
                mascara = self._leer_exacto(4)
                datos = bytes(b ^ mascara[i & 3] for i, b in enumerate(self._leer_exacto(n)))
            else:
                datos = self._leer_exacto(n)
            if opcode == 0x8:
                raise Fallo("Navegador cerró el canal CDP")
            if opcode == 0x9:
                self._enviar_frame(datos, opcode=0xA)
                continue
            if opcode in (0x1, 0x2):
                return datos.decode("utf-8", "replace")

    def llamar(self, method, params=None):
        self._seq += 1
        cid = self._seq
        msg = {"id": cid, "method": method}
        if params:
            msg["params"] = params
        self._enviar_frame(json.dumps(msg))
        while True:
            resp = json.loads(self._leer_frame())
            if resp.get("id") == cid:
                if "error" in resp:
                    raise Fallo("Error CDP en %s: %s" % (method, resp["error"].get("message", resp["error"])))
                return resp.get("result", {})


def _formatear_proporciones(reportes, destino):
    """Genera un resumen legible en texto de las métricas por resolución."""
    lineas = [f"=== Auditoría de proporciones y responsive: {destino} ==="]
    total_desbordes = 0
    for rep in reportes:
        vp = rep["viewport"]
        ov = rep["overflowX"]
        desb = rep["desbordes"]
        aplast = rep["aplastados"]
        estado = "OK" if ov <= 2 and not desb else f"ALERTA (overflowX={ov}px, desbordes={len(desb)})"
        lineas.append(f"\n[{vp['w']}x{vp['h']}] {estado} | scrollWidth={rep['scrollWidth']}px")
        if rep["pares"]:
            lineas.append("  Reparto en fila:")
            for par in rep["pares"]:
                partes = " / ".join(f"{p['etiqueta']} {p['pct']}%" for p in par["partes"])
                lineas.append(f"    {par['contenedor']}: {partes}")
        if rep["zonas"]:
            lineas.append("  Zonas principales:")
            for z in rep["zonas"][:12]:
                lineas.append(
                    f"    {z['etiqueta']}: {z['w']}x{z['h']}px "
                    f"({z['pctW']}% ancho x {z['pctH']}% alto, aspecto {z['aspecto']})"
                )
        if desb:
            total_desbordes += len(desb)
            lineas.append("  Desbordes fuera de viewport:")
            for d in desb[:10]:
                txt = f" '{d['texto']}'" if d.get("texto") else ""
                lineas.append(f"    ! {d['etiqueta']} (+{d['fueraPx']}px, ancho {d['w']}px){txt}")
        if aplast:
            lineas.append("  Controles pequeños/aplastados:")
            for a in aplast[:6]:
                lineas.append(f"    ? {a['etiqueta']} ({a['w']}x{a['h']}px)")
        anim = rep.get("animaciones")
        if isinstance(anim, dict):
            lineas.append(
                f"  Animaciones en vivo: {anim.get('conTransicion', 0)} con transición, "
                f"{anim.get('conKeyframes', 0)} con keyframes"
            )
    return "\n".join(lineas), total_desbordes


def proporciones(mapa, ruta="/", url=None, resoluciones=None, como_json=False, estricto=False, espera=1.2):
    """Abre la URL real en navegador headless vía CDP y audita proporciones y desbordes por resolución."""
    cfg = leer_config(mapa)
    base = (url or cfg.get("url_app") or "").strip().rstrip("/")
    if not base:
        raise Fallo("No hay --url ni url_app configurada en motor/mapa.json")
    ruta_limpia = ruta if ruta.startswith("/") else "/" + ruta
    destino = base if ruta_limpia == "/" and url else base + ruta_limpia

    try:
        urllib.request.urlopen(destino, timeout=3).close()
    except (urllib.error.URLError, OSError) as e:
        raise Fallo("No responde %s (%s). Enciende la app o pasa --url" % (destino, e))

    navegador = _buscar_navegador()
    if not navegador:
        raise Fallo("No se encontró Edge ni Chrome instalado para auditar proporciones")

    res_lista = _parsear_resoluciones(resoluciones)
    perfil = tempfile.mkdtemp(prefix="mapa-cdp-")
    cmd = [
        navegador,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--remote-debugging-port=0",
        f"--user-data-dir={perfil}",
        "about:blank",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    cdp = None
    try:
        ws_url = None
        limite = time.monotonic() + 10
        puerto_archivo = Path(perfil) / "DevToolsActivePort"
        while time.monotonic() < limite:
            if puerto_archivo.is_file():
                lineas_p = puerto_archivo.read_text(encoding="utf-8", errors="replace").splitlines()
                if lineas_p and lineas_p[0].strip().isdigit():
                    puerto = int(lineas_p[0].strip())
                    with urllib.request.urlopen(f"http://127.0.0.1:{puerto}/json/list", timeout=2) as r:
                        tabs = json.loads(r.read().decode("utf-8"))
                    for t in tabs:
                        if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                            ws_url = t["webSocketDebuggerUrl"]
                            break
                    if ws_url:
                        break
            if proc.poll() is not None:
                break
            time.sleep(0.15)
        if not ws_url:
            raise Fallo("No se pudo conectar al puerto CDP de %s" % Path(navegador).name)

        cdp = _CdpCliente(ws_url)
        cdp.llamar("Page.enable")
        w0, h0 = res_lista[0]
        cdp.llamar("Emulation.setDeviceMetricsOverride", {
            "width": w0, "height": h0, "deviceScaleFactor": 1, "mobile": False,
            "screenWidth": w0, "screenHeight": h0,
        })
        cdp.llamar("Page.navigate", {"url": destino})
        fin_carga = time.monotonic() + max(2.0, float(espera) + 2.0)
        while time.monotonic() < fin_carga:
            ev_ready = cdp.llamar("Runtime.evaluate", {
                "expression": "document.readyState === 'complete' && (document.body ? document.body.innerText.trim().length > 0 : false)",
                "returnByValue": True,
            })
            if ev_ready.get("result", {}).get("value") is True:
                break
            time.sleep(0.2)
        time.sleep(max(0.2, float(espera) * 0.5))

        reportes = []
        for idx, (w, h) in enumerate(res_lista):
            if idx > 0:
                cdp.llamar("Emulation.setDeviceMetricsOverride", {
                    "width": w, "height": h, "deviceScaleFactor": 1, "mobile": False,
                    "screenWidth": w, "screenHeight": h,
                })
                time.sleep(0.35)
            ev = cdp.llamar("Runtime.evaluate", {"expression": _JS_AUDITAR_PROPORCIONES, "returnByValue": True})
            val = ev.get("result", {}).get("value")
            if not isinstance(val, dict):
                raise Fallo("No se pudo evaluar el DOM en %dx%d" % (w, h))
            reportes.append(val)
    finally:
        if cdp:
            cdp.close()
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
        shutil.rmtree(perfil, ignore_errors=True)

    hay_alerta = any(r["overflowX"] > 2 or r["desbordes"] for r in reportes)
    if como_json:
        print(json.dumps({"url": destino, "reportes": reportes}, ensure_ascii=False, indent=2))
    else:
        texto, _ = _formatear_proporciones(reportes, destino)
        print(texto)
    return 1 if (estricto and hay_alerta) else 0


def instalar(proyecto, carpeta):
    if (AQUI / "motor" / "mapa.json").exists():
        raise Fallo("instalar se ejecuta desde el repositorio (Plantilla/motor/mapa.py), no desde un mapa instalado")
    raiz = Path(proyecto).resolve()
    if not raiz.is_dir():
        raise Fallo("No existe la carpeta del proyecto: %s" % raiz)
    destino = (raiz / carpeta).resolve()
    if raiz not in destino.parents:
        raise Fallo("--carpeta debe quedar dentro del proyecto: %s" % carpeta)
    if destino.exists() and not destino.is_dir():
        raise Fallo("%s existe y no es una carpeta" % destino)
    nuevo = not (destino / "motor" / "mapa.json").exists()
    if nuevo and destino.exists() and any(destino.iterdir()):
        raise Fallo("%s no está vacía y no es un mapa (sin motor/mapa.json); no se toca nada" % destino)
    if not nuevo:
        leer_config(destino)

    copias = []
    for rel in MOTOR + PROPIOS + (EJEMPLOS if nuevo else ()):
        origen, final = AQUI / rel, destino / rel
        if not origen.is_file():
            raise Fallo("Plantilla incompleta: falta %s" % origen)
        if destino not in final.resolve().parents:
            raise Fallo("%s es un enlace que sale del mapa; no se toca nada" % final)
        if rel in MOTOR or not os.path.lexists(str(final)):
            copias.append((final, origen.read_bytes()))

    destino.mkdir(parents=True, exist_ok=True)
    if nuevo:  # primero: si algo falla a medias, reinstalar sigue reconociendo el mapa
        config = {"proyecto": raiz.name, "raiz": Path(os.path.relpath(str(raiz), str(destino))).as_posix(),
                  "tokens": None, "ignorar": [], "solo_lectura": True}
        escribir(destino / "motor" / "mapa.json", a_json(config))
    for final, datos in copias:
        if final.is_file() and final.read_bytes() == datos:
            continue
        final.parent.mkdir(parents=True, exist_ok=True)
        final.write_bytes(datos)
    print("%s en %s" % ("Instalado" if nuevo else "Motor actualizado", destino))
    return actualizar(destino)


def main(argv=None):
    for salida in (sys.stdout, sys.stderr):
        if hasattr(salida, "reconfigure"):
            salida.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="Mapa visual: instalación y mantenimiento")
    sub = parser.add_subparsers(dest="cmd")
    p = sub.add_parser("instalar", help="instala o actualiza el motor en un proyecto")
    p.add_argument("ruta")
    p.add_argument("--carpeta", default="Map_editor")
    comandos = {"actualizar": actualizar, "validar": validar, "cambios": cambios,
                "revisado": revisado, "abrir": abrir, "bd": bd,
                "paridad": paridad, "paridad-back": paridad_back,
                "duplicados": duplicados, "css-muerto": css_muerto,
                "disco": disco, "capas": capas}
    for nombre in comandos:
        sub.add_parser(nombre)
    p_ver = sub.add_parser("verificar", help="ejecuta builds de front, go test (incl. replace), actualizar y validar")
    p_ver.add_argument("--solo-back", action="store_true", help="omite npm run build del front")
    p_ind = sub.add_parser("indice", help="consulta rutas de front, back y esquemas SQL")
    p_ind.add_argument("filtro", nargs="?", default=None, help="texto para filtrar rutas, archivos o funciones")
    p_usos = sub.add_parser("usos", help="muestra dónde se importa un componente compartido o tag crudo")
    p_usos.add_argument("componente", help="nombre o parte de la ruta del componente (ej. dialog, label)")
    p_aud = sub.add_parser("auditar", help="audita Markdown, estructura, secretos y referencias obsoletas")
    p_aud.add_argument("--estricto", action="store_true", help="falla con código 1 si hay avisos además de errores")
    p_prop = sub.add_parser("proporciones", help="audita proporciones de zonas y desbordes responsive en varias resoluciones")
    p_prop.add_argument("ruta", nargs="?", default="/", help="ruta relativa sobre url_app (ej. /siigo/)")
    p_prop.add_argument("--url", default=None, help="URL completa a auditar en lugar de url_app")
    p_prop.add_argument("--resoluciones", default=None, help="lista ANCHOxALTO separada por comas (ej. 375x812,1280x720)")
    p_prop.add_argument("--espera", type=float, default=1.2, help="segundos de espera tras cargar la página")
    p_prop.add_argument("--json", action="store_true", dest="como_json", help="imprime salida en JSON")
    p_prop.add_argument("--estricto", action="store_true", help="falla con código 1 si detecta overflowX o desbordes")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "instalar":
            return instalar(args.ruta, args.carpeta)
        if args.cmd == "verificar":
            return verificar(AQUI, solo_back=args.solo_back)
        if args.cmd == "indice":
            return indice(AQUI, args.filtro)
        if args.cmd == "usos":
            return usos(AQUI, args.componente)
        if args.cmd == "auditar":
            return auditar(AQUI, estricto=args.estricto)
        if args.cmd == "proporciones":
            return proporciones(
                AQUI,
                ruta=args.ruta,
                url=args.url,
                resoluciones=args.resoluciones,
                como_json=args.como_json,
                estricto=args.estricto,
                espera=args.espera,
            )
        if args.cmd:
            return comandos[args.cmd](AQUI)
        return max([actualizar(AQUI), validar(AQUI), cambios(AQUI)])
    except (Fallo, OSError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
