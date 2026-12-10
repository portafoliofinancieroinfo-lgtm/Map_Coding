"""Generacion de apps estructuradas a partir de arquetipos deterministas."""

import re
from pathlib import Path
from typing import Any

_ARQUETIPOS: list[dict[str, Any]] = [
    {
        "codigo": "fullstack-modular",
        "nombre": "Fullstack modular",
        "descripcion": "Api -> Modulos -> Backend con interfaz React + TypeScript.",
        "carpetas": ["Api", "Modulos", "Backend", "Tests", "Ui"],
    },
    {
        "codigo": "api-fastapi-modular",
        "nombre": "API FastAPI modular",
        "descripcion": "Api -> Modulos -> Backend con pruebas, sin interfaz.",
        "carpetas": ["Api", "Modulos", "Backend", "Tests"],
    },
    {
        "codigo": "landing-react-ts",
        "nombre": "Landing React + TS",
        "descripcion": "Landing con Vite + React + TypeScript.",
        "carpetas": ["Ui"],
    },
]

_RE_NOMBRE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{1,63}$")


def listar_arquetipos_app() -> list[dict[str, Any]]:
    """Devuelve los arquetipos de app disponibles."""
    return [{**a, "carpetas": list(a["carpetas"])} for a in _ARQUETIPOS]


def _slug_paquete(nombre: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", nombre.lower()).strip("_") or "app"


def _archivos_base(nombre: str, arq: str, descripcion: str, guia: str, modulo_extra: str) -> dict[str, str]:
    paquete = _slug_paquete(nombre)
    ar: dict[str, str] = {
        "README.md": f"# {nombre}\n\n{descripcion}\n\nArquetipo: `{arq}`.\n",
        ".env.example": "# Variables de entorno de la app\nAPP_ENV=local\n",
        ".gitignore": ".env\n__pycache__/\n.venv/\nnode_modules/\ndist/\n",
    }
    if arq != "landing-react-ts":
        ar.update({
            "Backend/__init__.py": '"""Capa Backend: configuracion y datos, sin importar Modulos ni Api."""\n',
            "Backend/configuracion.py": f'"""Configuracion compartida."""\n\nNOMBRE_APP = "{nombre}"\n',
            "Modulos/__init__.py": '"""Modulos de dominio; no se importan entre si."""\n',
            f"Modulos/{paquete.capitalize()}/__init__.py": '"""Modulo inicial."""\n',
            f"Modulos/{paquete.capitalize()}/servicio.py": modulo_extra,
            "Api/__init__.py": "",
            "Api/servidor.py": (
                f'"""Servidor FastAPI de {nombre}; orquesta los Modulos."""\n\n'
                "from fastapi import FastAPI\n\n"
                f"from Modulos.{paquete.capitalize()} import servicio\n\n"
                f'app = FastAPI(title="{nombre}")\n\n\n'
                '@app.get("/api/salud")\ndef salud() -> dict:\n'
                '    return {"estado": "ok", "mensaje": servicio.saludar()}\n'
            ),
            "requirements.txt": "fastapi\nuvicorn\npytest\nhttpx\n",
            "Tests/__init__.py": "",
            "Tests/test_api.py": (
                "from fastapi.testclient import TestClient\n\nfrom Api.servidor import app\n\n\n"
                "def test_salud() -> None:\n"
                '    assert TestClient(app).get("/api/salud").json()["estado"] == "ok"\n'
            ),
            "Documentacion/arquitectura.md": guia,
        })
    if arq in ("fullstack-modular", "landing-react-ts"):
        ar.update({
            "Ui/package.json": (
                '{\n  "name": "%s-ui",\n  "private": true,\n  "version": "0.1.0",\n  "type": "module",\n'
                '  "scripts": {"dev": "vite", "build": "tsc && vite build"},\n'
                '  "dependencies": {"react": "^18.3.1", "react-dom": "^18.3.1"},\n'
                '  "devDependencies": {"@types/react": "^18.3.3", "@types/react-dom": "^18.3.0", '
                '"@vitejs/plugin-react": "^4.3.1", "typescript": "^5.5.3", "vite": "^5.4.0"}\n}\n'
            ) % paquete,
            "Ui/index.html": (
                '<!doctype html>\n<html lang="es"><head><meta charset="UTF-8" />'
                f"<title>{nombre}</title></head>\n"
                '<body><div id="root"></div><script type="module" src="/src/main.tsx"></script></body></html>\n'
            ),
            "Ui/vite.config.ts": (
                'import { defineConfig } from "vite";\nimport react from "@vitejs/plugin-react";\n\n'
                "export default defineConfig({ plugins: [react()] });\n"
            ),
            "Ui/tsconfig.json": (
                '{\n  "compilerOptions": {"target": "ES2020", "module": "ESNext", "moduleResolution": "bundler", '
                '"jsx": "react-jsx", "strict": true, "noEmit": true, "skipLibCheck": true},\n'
                '  "include": ["src"]\n}\n'
            ),
            "Ui/src/main.tsx": (
                'import React from "react";\nimport { createRoot } from "react-dom/client";\n'
                'import { App } from "./App";\n\n'
                'createRoot(document.getElementById("root")!).render(<React.StrictMode><App /></React.StrictMode>);\n'
            ),
            "Ui/src/App.tsx": (
                f'export function App() {{\n  return <main><h1>{nombre}</h1><p>{descripcion.replace("<", "").replace("{", "").replace("}", "")}</p></main>;\n}}\n'
            ),
        })
        if arq == "landing-react-ts":
            ar["Ui/README.md"] = f"# {nombre}\n\nLanding Vite + React + TS.\n"
    return ar


def _plantilla_modulo(nombre: str) -> str:
    return (
        f'"""Servicio inicial de {nombre}."""\n\n\n'
        f'def saludar() -> str:\n    return "Hola desde {nombre}"\n'
    )


def _plantilla_guia(nombre: str, arq: str, descripcion: str) -> str:
    return (
        f"# Arquitectura de {nombre}\n\n{descripcion}\n\n"
        f"- Arquetipo: `{arq}`\n- Flujo: Api -> Modulos -> Backend\n"
        "- Backend no importa Modulos ni Api; los Modulos no se importan entre si.\n"
        "- Solo Api orquesta entre Modulos.\n- Prohibido crear carpetas utils/helpers/common/misc.\n"
    )


def generar_estructura_app(
    nombre: str,
    ruta_destino: str,
    arquetipo: str,
    descripcion: str,
) -> dict[str, Any]:
    """Crea la app en <ruta_destino>/<nombre> usando plantillas deterministas."""
    nombre = (nombre or "").strip()
    if not _RE_NOMBRE.match(nombre):
        raise ValueError("Nombre invalido: usa letras, numeros, guion o guion bajo (2-64, empieza con letra).")
    if arquetipo not in {a["codigo"] for a in _ARQUETIPOS}:
        raise ValueError(f"Arquetipo desconocido: {arquetipo}")
    if not (ruta_destino or "").strip():
        raise ValueError("ruta_destino es obligatoria.")
    base = Path(ruta_destino).expanduser()
    if not base.is_absolute():
        raise ValueError("ruta_destino debe ser una ruta absoluta.")
    proyecto = base / nombre
    if proyecto.exists() and any(proyecto.iterdir()):
        raise ValueError(f"La carpeta ya existe y no esta vacia: {proyecto}")
    descripcion = (descripcion or "").strip() or "Aplicacion generada con Map_Studio."

    guia = _plantilla_guia(nombre, arquetipo, descripcion)
    modulo = _plantilla_modulo(nombre)

    archivos = _archivos_base(nombre, arquetipo, descripcion, guia, modulo)
    creados: list[str] = []
    proyecto.mkdir(parents=True, exist_ok=True)
    for rel, contenido in archivos.items():
        destino = proyecto / rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(contenido, encoding="utf-8")
        creados.append(rel)
    return {
        "ok": True,
        "ruta_proyecto": str(proyecto),
        "arquetipo": arquetipo,
        "proveedor_usado": "plantilla",
        "archivos_creados": sorted(creados),
        "resumen_ia": "",
    }
