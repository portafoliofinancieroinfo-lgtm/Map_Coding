"""Explorador seguro de proyectos, inspector de SQLite y diagnostico de entorno tecnico."""

from collections import deque
from datetime import datetime
import difflib
import importlib.util
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time
from typing import Any

from Backend import base_datos, rutas

_IGNORAR_DIRS = {".git", ".venv", "node_modules", "__pycache__", "dist", ".pytest_cache"}
_DIRECTORIOS_BLOQUEADOS_LECTURA = {"datos", ".git"}
_DIRECTORIOS_BLOQUEADOS_EDICION = {"datos", ".git", "node_modules"}
_MAX_BYTES_LECTURA = 100 * 1024
_MAX_BYTES_EDICION = 512 * 1024
_MAX_EDICIONES_POR_VENTANA = 30
_VENTANA_EDICIONES_SEG = 60.0
_HISTORIAL_EDICIONES: deque[float] = deque()
_PREFIJOS_SENSIBLES = (".env", "id_rsa", "id_ed25519", "id_ecdsa", "id_dsa")
_EXTENSIONES_SENSIBLES = {
    ".db",
    ".db-wal",
    ".db-shm",
    ".db-journal",
    ".sqlite",
    ".sqlite-wal",
    ".sqlite-shm",
    ".sqlite3",
    ".sqlite3-wal",
    ".sqlite3-shm",
    ".pem",
    ".key",
    ".p12",
    ".pfx",
}


def _resolver_raiz(ruta_app: str | None) -> Path:
    raiz = Path(ruta_app.strip()).resolve() if (ruta_app and ruta_app.strip()) else rutas.RAIZ.resolve()
    if not raiz.is_dir():
        raise ValueError(f"Directorio no valido: {raiz}")
    return raiz


def _es_enlace_reparse(ruta: Path) -> bool:
    """Detecta symlinks POSIX/Windows y puntos de union NTFS."""
    return ruta.is_symlink() or (hasattr(ruta, "is_junction") and ruta.is_junction())


def _es_archivo_sensible(ruta: Path) -> bool:
    nombre = ruta.name.lower()
    if nombre.startswith(_PREFIJOS_SENSIBLES):
        return True
    if ruta.suffix.lower() in _EXTENSIONES_SENSIBLES:
        return True
    return any(nombre.endswith(ext) for ext in _EXTENSIONES_SENSIBLES)


def _validar_ruta_relativa(
    raiz: Path,
    ruta_relativa: str,
    directorios_bloqueados: set[str],
    contexto_bloqueo: str,
) -> tuple[Path, Path, str]:
    """Resuelve ruta relativa dentro de raiz rechazando traversal, absolutas, symlinks externos y sensibles."""
    rel = (ruta_relativa or "").strip()
    if not rel:
        raise ValueError("Debes indicar una ruta relativa.")
    if "\x00" in rel or rel.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", rel):
        raise ValueError("Ruta relativa no permitida.")

    ruta_rel = Path(rel)
    if ruta_rel.is_absolute() or bool(ruta_rel.drive) or ".." in ruta_rel.parts:
        raise ValueError("Acceso denegado fuera de la raiz del proyecto.")
    if _es_archivo_sensible(ruta_rel):
        raise ValueError(f"{contexto_bloqueo} bloqueada por seguridad para archivo sensible: {ruta_rel.name}")

    actual = raiz
    for parte in ruta_rel.parts:
        actual = actual / parte
        if _es_enlace_reparse(actual):
            try:
                actual.resolve().relative_to(raiz)
            except ValueError as exc:
                raise ValueError(
                    "Acceso denegado: symlink apunta fuera de la raiz del proyecto."
                ) from exc

    objetivo = (raiz / ruta_rel).resolve()
    try:
        rel_obj = objetivo.relative_to(raiz)
    except ValueError as exc:
        raise ValueError("Acceso denegado fuera de la raiz del proyecto.") from exc

    if any(parte.lower() in directorios_bloqueados for parte in rel_obj.parts):
        raise ValueError(f"{contexto_bloqueo} bloqueada por seguridad en ruta protegida: {rel_obj.as_posix()}")

    if _es_archivo_sensible(objetivo):
        raise ValueError(f"{contexto_bloqueo} bloqueada por seguridad para archivo sensible: {objetivo.name}")
    rel_limpia = str(rel_obj).replace("\\", "/")
    return raiz, objetivo, rel_limpia


def listar_arbol_proyecto(ruta_app: str | None = None, profundidad: int = 3) -> dict[str, Any]:
    """Lista carpetas y archivos del proyecto sin entrar en directorios ignorados."""
    raiz = _resolver_raiz(ruta_app)
    prof_max = max(1, min(profundidad, 5))
    entradas: list[dict[str, Any]] = []

    def _recorrer(carpeta: Path, nivel: int) -> None:
        if nivel > prof_max or len(entradas) >= 400:
            return
        try:
            hijos = sorted(carpeta.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except OSError:
            return
        for hijo in hijos:
            if hijo.name in _IGNORAR_DIRS:
                continue
            if _es_enlace_reparse(hijo) and not hijo.resolve().is_relative_to(raiz):
                continue
            rel = str(hijo.relative_to(raiz)).replace("\\", "/")
            es_dir = hijo.is_dir()
            entradas.append({"ruta": rel, "tipo": "dir" if es_dir else "archivo", "nivel": nivel})
            if es_dir and nivel < prof_max:
                _recorrer(hijo, nivel + 1)

    _recorrer(raiz, 1)
    return {"raiz": str(raiz), "entradas": entradas}


def leer_archivo_proyecto(ruta_app: str | None, ruta_relativa: str) -> dict[str, Any]:
    """Lee un archivo de texto del proyecto bloqueando path traversal y archivos sensibles."""
    raiz = _resolver_raiz(ruta_app)
    _raiz, objetivo, rel_limpia = _validar_ruta_relativa(
        raiz,
        ruta_relativa,
        _DIRECTORIOS_BLOQUEADOS_LECTURA,
        "Lectura",
    )
    if not objetivo.is_file():
        raise FileNotFoundError(f"Archivo no encontrado: {rel_limpia}")

    tamano = objetivo.stat().st_size
    if tamano > _MAX_BYTES_LECTURA:
        contenido = objetivo.read_bytes()[:_MAX_BYTES_LECTURA].decode("utf-8", errors="replace")
        truncado = True
    else:
        contenido = objetivo.read_text(encoding="utf-8", errors="replace")
        truncado = False

    return {
        "ruta": rel_limpia,
        "tamano_bytes": tamano,
        "truncado": truncado,
        "contenido": contenido,
    }


def inspeccionar_bd_estudio() -> dict[str, Any]:
    """Devuelve esquema de tablas, columnas y conteo de filas de SQLite."""
    with base_datos.obtener_conexion() as conn:
        tablas_raw = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        tablas: list[dict[str, Any]] = []
        for fila in tablas_raw:
            nombre = str(fila["name"])
            if not re.fullmatch(r"[A-Za-z0-9_]+", nombre):
                continue
            cols = [
                {"nombre": str(c["name"]), "tipo": str(c["type"]), "pk": bool(c["pk"])}
                for c in conn.execute("SELECT name, type, pk FROM pragma_table_info(?)", (nombre,)).fetchall()
            ]
            consulta_conteo = 'SELECT COUNT(*) FROM "' + nombre + '"'
            total = conn.execute(consulta_conteo).fetchone()[0]
            tablas.append({"nombre": nombre, "filas": int(total), "columnas": cols})
    return {"db_path": str(rutas.DB_PATH), "tablas": tablas}


def _leer_claves_env_example() -> list[str]:
    ejemplo = rutas.RAIZ / ".env.example"
    if not ejemplo.is_file():
        return []
    claves: list[str] = []
    for linea in ejemplo.read_text(encoding="utf-8", errors="replace").splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith("#") or "=" not in limpia:
            continue
        clave = limpia.split("=", 1)[0].strip()
        if clave and clave not in claves:
            claves.append(clave)
    return claves


def _leer_claves_env_presentes() -> set[str]:
    import os

    presentes = {k for k, v in os.environ.items() if v and v.strip()}
    archivo_env = rutas.RAIZ / ".env"
    if archivo_env.is_file():
        for linea in archivo_env.read_text(encoding="utf-8", errors="replace").splitlines():
            limpia = linea.strip()
            if not limpia or limpia.startswith("#") or "=" not in limpia:
                continue
            k, v = limpia.split("=", 1)
            if v.strip():
                presentes.add(k.strip())
    return presentes


def estado_entorno_tecnico() -> dict[str, Any]:
    """Diagnostica herramientas, runtime Python y estado booleano de variables .env."""
    herramientas = {
        "ffmpeg": shutil.which("ffmpeg") is not None,
        "git": shutil.which("git") is not None,
        "node": shutil.which("node") is not None,
        "npm": shutil.which("npm") is not None,
        "playwright": importlib.util.find_spec("playwright") is not None,
    }
    presentes = _leer_claves_env_presentes()
    variables_env = [
        {"clave": clave, "configurada": clave in presentes}
        for clave in _leer_claves_env_example()
    ]
    return {
        "python": sys.version.split()[0],
        "sistema": platform.platform(),
        "raiz": str(rutas.RAIZ),
        "herramientas": herramientas,
        "variables_env": variables_env,
    }


def validar_carpeta_proyecto(ruta: str | None) -> dict[str, Any]:
    """Valida que la ruta de proyecto no este vacia, exista y sea un directorio."""
    texto = (ruta or "").strip()
    if not texto:
        return {"valida": False, "ruta": "", "error": "La ruta de carpeta esta vacia."}
    objetivo = Path(texto).expanduser()
    try:
        resuelta = objetivo.resolve()
    except OSError as exc:
        return {"valida": False, "ruta": texto, "error": f"Ruta invalida: {exc}"}
    if not resuelta.exists() or not resuelta.is_dir():
        return {"valida": False, "ruta": str(resuelta), "error": f"La carpeta no existe: {resuelta}"}
    return {"valida": True, "ruta": str(resuelta), "error": None}


def elegir_carpeta_nativa(ruta_inicial: str | None = None) -> dict[str, Any]:
    """Abre el selector nativo de carpetas del sistema operativo y devuelve la ruta elegida."""
    inicial = str(rutas.RAIZ)
    if ruta_inicial and ruta_inicial.strip():
        candidato = Path(ruta_inicial.strip())
        if candidato.is_dir():
            inicial = str(candidato)

    seleccionada = ""
    uso_fallback = False
    try:
        import tkinter as tk
        from tkinter import filedialog

        raiz_tk = tk.Tk()
        raiz_tk.withdraw()
        try:
            raiz_tk.attributes("-topmost", True)
        except tk.TclError:
            pass
        seleccionada = filedialog.askdirectory(
            title="Elegir carpeta del proyecto",
            initialdir=inicial,
        ) or ""
        raiz_tk.destroy()
    except Exception:  # noqa: BLE001 - fallback si tkinter no esta disponible o falla en hilo
        uso_fallback = True

    if uso_fallback and platform.system().lower() == "windows":
        script_ps = (
            "Add-Type -AssemblyName System.Windows.Forms; "
            "$d = New-Object System.Windows.Forms.FolderBrowserDialog; "
            "$d.Description = 'Elegir carpeta del proyecto'; "
            f"$d.SelectedPath = '{inicial.replace(chr(39), chr(39) * 2)}'; "
            "if ($d.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { Write-Output $d.SelectedPath }"
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script_ps],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        if proc.returncode == 0:
            seleccionada = proc.stdout.strip()

    limpia = seleccionada.strip()
    if not limpia:
        return {"cancelado": True, "ruta": "", "existe": False}
    validacion = validar_carpeta_proyecto(limpia)
    return {"cancelado": False, "ruta": validacion["ruta"], "existe": validacion["valida"]}


def _resolver_archivo_editable(ruta_app: str | None, ruta_relativa: str) -> tuple[Path, Path, str]:
    raiz = _resolver_raiz(ruta_app)
    datos_res = rutas.DATOS.resolve()
    if raiz.is_relative_to(datos_res) or any(
        parte.lower() in {".git", "node_modules"} for parte in raiz.parts
    ):
        raise ValueError(f"Edicion bloqueada por seguridad en carpeta protegida: {raiz}")
    return _validar_ruta_relativa(
        raiz,
        ruta_relativa,
        _DIRECTORIOS_BLOQUEADOS_EDICION,
        "Edicion",
    )


def generar_diff_archivo(
    ruta_app: str | None,
    ruta_relativa: str,
    buscar: str | None = None,
    reemplazar: str | None = None,
    contenido_nuevo: str | None = None,
) -> dict[str, Any]:
    """Calcula el diff unificado de una edicion propuesta sin escribir en disco."""
    try:
        _raiz, objetivo, rel = _resolver_archivo_editable(ruta_app, ruta_relativa)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if buscar is None and contenido_nuevo is None:
        return {"ok": False, "error": "Indica 'buscar' y 'reemplazar', o 'contenido_nuevo'."}

    if buscar is not None:
        if buscar == "":
            return {"ok": False, "error": "El parametro 'buscar' no puede estar vacio."}
        if not objetivo.is_file():
            return {"ok": False, "error": f"Archivo no encontrado: {rel}"}
        if objetivo.stat().st_size > _MAX_BYTES_EDICION:
            return {"ok": False, "error": f"El archivo supera el limite editable de {_MAX_BYTES_EDICION // 1024} KB."}
        original = objetivo.read_text(encoding="utf-8", errors="replace")
        if buscar not in original:
            return {
                "ok": False,
                "error": "No se encontro el fragmento exacto en el archivo. Leelo primero con leer_archivo_proyecto.",
            }
        nuevo_texto = original.replace(buscar, "" if reemplazar is None else str(reemplazar), 1)
    else:
        if objetivo.is_file() and objetivo.stat().st_size > _MAX_BYTES_EDICION:
            return {"ok": False, "error": f"El archivo supera el limite editable de {_MAX_BYTES_EDICION // 1024} KB."}
        original = objetivo.read_text(encoding="utf-8", errors="replace") if objetivo.is_file() else ""
        nuevo_texto = str(contenido_nuevo)

    if len(nuevo_texto.encode("utf-8")) > _MAX_BYTES_EDICION:
        return {
            "ok": False,
            "error": f"El contenido nuevo supera el limite editable de {_MAX_BYTES_EDICION // 1024} KB.",
        }

    diff_lineas = list(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            nuevo_texto.splitlines(keepends=True),
            fromfile=f"a/{rel}",
            tofile=f"b/{rel}",
            lineterm="",
        )
    )
    diff_str = "\n".join(linea.rstrip("\r\n") for linea in diff_lineas)
    return {
        "ok": True,
        "ruta": rel,
        "diff": diff_str,
        "nuevo_contenido": nuevo_texto,
        "cambios": nuevo_texto != original,
    }


def aplicar_edicion_archivo(
    ruta_app: str | None,
    ruta_relativa: str,
    buscar: str | None = None,
    reemplazar: str | None = None,
    contenido_nuevo: str | None = None,
) -> dict[str, Any]:
    """Aplica la edicion propuesta en disco tras validacion de ruta, rate limit y copia previa."""
    ahora = time.monotonic()
    while _HISTORIAL_EDICIONES and (ahora - _HISTORIAL_EDICIONES[0]) > _VENTANA_EDICIONES_SEG:
        _HISTORIAL_EDICIONES.popleft()
    if len(_HISTORIAL_EDICIONES) >= _MAX_EDICIONES_POR_VENTANA:
        return {
            "ok": False,
            "error": "Limite de tasa de ediciones alcanzado (maximo 30 en 60 segundos).",
        }

    previa = generar_diff_archivo(
        ruta_app=ruta_app,
        ruta_relativa=ruta_relativa,
        buscar=buscar,
        reemplazar=reemplazar,
        contenido_nuevo=contenido_nuevo,
    )
    if not previa.get("ok"):
        return previa
    if not previa.get("cambios"):
        return {
            "ok": True,
            "ruta": previa["ruta"],
            "diff": previa["diff"],
            "aplicado": False,
            "copia_ruta": None,
        }

    _raiz, objetivo, rel = _resolver_archivo_editable(ruta_app, ruta_relativa)
    copia_ruta_str: str | None = None
    if objetivo.is_file():
        copias_dir = rutas.DATOS / "copias"
        copias_dir.mkdir(parents=True, exist_ok=True)
        marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        copia_ruta = copias_dir / f"{marca}_{objetivo.name}"
        shutil.copy2(objetivo, copia_ruta)
        copia_ruta_str = str(copia_ruta)

    objetivo.parent.mkdir(parents=True, exist_ok=True)
    objetivo.write_text(str(previa["nuevo_contenido"]), encoding="utf-8")
    _HISTORIAL_EDICIONES.append(time.monotonic())
    return {
        "ok": True,
        "ruta": rel,
        "diff": previa["diff"],
        "aplicado": True,
        "copia_ruta": copia_ruta_str,
    }
