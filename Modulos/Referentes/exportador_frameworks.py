"""Genera variantes exportables de un template extraido en HTML/CSS, React, Vue y Svelte."""

import json
import re
from typing import Any

FRAMEWORKS_SOPORTADOS = ("html", "react", "vue", "svelte")


def _slug_proyecto(nombre: str) -> str:
    limpio = re.sub(r"[^a-zA-Z0-9_-]+", "-", (nombre or "").strip().lower()).strip("-")
    return limpio or "template-extraido"


def _generar_tokens_css(tokens: dict[str, Any]) -> str:
    paleta = tokens.get("paleta_sugerida") or {}
    tipografia = tokens.get("tipografia_sugerida") or {}
    fondo = str(paleta.get("fondo") or "#0D043A")
    texto = str(paleta.get("texto") or "#F8FAFC")
    primario = str(paleta.get("primario") or "#206FE3")
    acento = str(paleta.get("acento") or "#F9AFED")
    fuente_principal = str(tipografia.get("principal") or "Inter, sans-serif")
    fuente_secundaria = str(tipografia.get("secundaria") or "Space Grotesk, sans-serif")
    return "\n".join(
        [
            ":root {",
            f"  --color-fondo: {fondo};",
            f"  --color-texto: {texto};",
            f"  --color-primario: {primario};",
            f"  --color-acento: {acento};",
            f"  --fuente-principal: {fuente_principal};",
            f"  --fuente-secundaria: {fuente_secundaria};",
            "}",
            "",
        ]
    )


def _package_json(slug: str, framework: str) -> str:
    if framework == "react":
        deps = {"react": "^19.0.0", "react-dom": "^19.0.0"}
        dev_deps = {"@types/react": "^19.0.0", "@types/react-dom": "^19.0.0", "@vitejs/plugin-react": "^4.3.4", "typescript": "^5.7.0", "vite": "^6.0.0"}
    elif framework == "vue":
        deps = {"vue": "^3.5.0"}
        dev_deps = {"@vitejs/plugin-vue": "^5.2.0", "vite": "^6.0.0"}
    else:
        deps = {}
        dev_deps = {"@sveltejs/vite-plugin-svelte": "^5.0.0", "svelte": "^5.0.0", "vite": "^6.0.0"}
    return json.dumps(
        {
            "name": slug,
            "private": True,
            "version": "0.1.0",
            "type": "module",
            "scripts": {"dev": "vite", "build": "vite build", "preview": "vite preview"},
            "dependencies": deps,
            "devDependencies": dev_deps,
        },
        indent=2,
        ensure_ascii=False,
    )


def exportar_template_framework(template: dict[str, Any], framework: str) -> dict[str, Any]:
    """Genera estructura de carpetas, archivos e instrucciones de ejecucion para un framework."""
    fw = (framework or "").strip().lower()
    if fw not in FRAMEWORKS_SOPORTADOS:
        raise ValueError(f"Framework no soportado: {framework}. Usa: {', '.join(FRAMEWORKS_SOPORTADOS)}.")

    nombre = str(template.get("nombre") or "Template")
    slug = _slug_proyecto(nombre)
    licencia = str(template.get("licencia") or "Por verificar")
    fuente_url = str(template.get("fuente_url") or "")
    html_crudo = str(template.get("html") or "<main><h1>Template</h1></main>")
    css_crudo = str(template.get("css") or "")
    js_crudo = str(template.get("js") or "")
    tokens = template.get("tokens") if isinstance(template.get("tokens"), dict) else {}
    tokens_css = _generar_tokens_css(tokens)
    cabecera_licencia = f"Fuente: {fuente_url or 'Local'} | Licencia: {licencia}"

    if fw == "html":
        archivos = {
            "index.html": (
                "<!doctype html>\n<html lang=\"es\">\n<head>\n  <meta charset=\"UTF-8\" />\n"
                f"  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />\n  <title>{nombre}</title>\n"
                "  <link rel=\"stylesheet\" href=\"styles/tokens.css\" />\n"
                "  <link rel=\"stylesheet\" href=\"styles/main.css\" />\n</head>\n<body>\n"
                f"{html_crudo}\n  <script src=\"scripts/main.js\"></script>\n</body>\n</html>\n"
            ),
            "styles/tokens.css": tokens_css,
            "styles/main.css": css_crudo or "body { margin: 0; background: var(--color-fondo); color: var(--color-texto); font-family: var(--fuente-principal); }\n",
            "scripts/main.js": js_crudo or "// Scripts del template\n",
            "README.md": f"# {nombre} (HTML/CSS plano)\n\n{cabecera_licencia}\n\n## Ejecutar\n```bash\npython -m http.server 8080\n```\n",
        }
        instrucciones = [
            "Crea la carpeta del proyecto y guarda cada archivo en su ruta.",
            "Ejecuta `python -m http.server 8080` dentro de la carpeta.",
            "Abre `http://localhost:8080` en tu navegador.",
        ]
    elif fw == "react":
        html_json = json.dumps(html_crudo)
        archivos = {
            "package.json": _package_json(slug, "react"),
            "index.html": f"<!doctype html>\n<html lang=\"es\">\n<head><meta charset=\"UTF-8\" /><title>{nombre}</title></head>\n<body><div id=\"root\"></div><script type=\"module\" src=\"/src/main.tsx\"></script></body>\n</html>\n",
            "src/main.tsx": "import { StrictMode } from 'react';\nimport { createRoot } from 'react-dom/client';\nimport './styles/tokens.css';\nimport './styles/template.css';\nimport { App } from './App';\n\ncreateRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);\n",
            "src/App.tsx": "import { TemplatePieza } from './components/TemplatePieza';\n\nexport function App() {\n  return <TemplatePieza />;\n}\n",
            "src/components/TemplatePieza.tsx": (
                "import { useEffect } from 'react';\n\n"
                f"const HTML_PIEZA = {html_json};\n\n"
                "export function TemplatePieza() {\n"
                "  useEffect(() => {\n"
                f"    {js_crudo.strip() or '// Inicializacion opcional del template'}\n"
                "  }, []);\n"
                "  return <div className=\"template-contenedor\" dangerouslySetInnerHTML={{ __html: HTML_PIEZA }} />;\n"
                "}\n"
            ),
            "src/styles/tokens.css": tokens_css,
            "src/styles/template.css": css_crudo or ".template-contenedor { min-height: 100vh; }\n",
            "README.md": f"# {nombre} (React + Vite + TypeScript)\n\n{cabecera_licencia}\n\n## Ejecutar\n```bash\nnpm install\nnpm run dev\n```\n",
        }
        instrucciones = [
            "Crea la carpeta del proyecto y guarda los archivos respetando `src/components/` y `src/styles/`.",
            "Ejecuta `npm install` para instalar React y Vite.",
            "Ejecuta `npm run dev` y abre la URL local que muestra Vite.",
        ]
    elif fw == "vue":
        html_json = json.dumps(html_crudo)
        archivos = {
            "package.json": _package_json(slug, "vue"),
            "index.html": f"<!doctype html>\n<html lang=\"es\">\n<head><meta charset=\"UTF-8\" /><title>{nombre}</title></head>\n<body><div id=\"app\"></div><script type=\"module\" src=\"/src/main.js\"></script></body>\n</html>\n",
            "src/main.js": "import { createApp } from 'vue';\nimport './styles/tokens.css';\nimport App from './App.vue';\n\ncreateApp(App).mount('#app');\n",
            "src/App.vue": "<script setup>\nimport TemplatePieza from './components/TemplatePieza.vue';\n</script>\n\n<template>\n  <TemplatePieza />\n</template>\n",
            "src/components/TemplatePieza.vue": (
                "<script setup>\nimport { onMounted } from 'vue';\n"
                f"const htmlPieza = {html_json};\n"
                "onMounted(() => {\n"
                f"  {js_crudo.strip() or '// Inicializacion opcional del template'}\n"
                "});\n</script>\n\n"
                "<template>\n  <div class=\"template-contenedor\" v-html=\"htmlPieza\" />\n</template>\n\n"
                f"<style>\n{css_crudo or '.template-contenedor { min-height: 100vh; }'}\n</style>\n"
            ),
            "src/styles/tokens.css": tokens_css,
            "README.md": f"# {nombre} (Vue 3 + Vite)\n\n{cabecera_licencia}\n\n## Ejecutar\n```bash\nnpm install\nnpm run dev\n```\n",
        }
        instrucciones = [
            "Crea la carpeta del proyecto y guarda los archivos en `src/components/` y `src/styles/`.",
            "Ejecuta `npm install` para instalar Vue 3 y Vite.",
            "Ejecuta `npm run dev` y abre el servidor local.",
        ]
    else:
        html_json = json.dumps(html_crudo)
        archivos = {
            "package.json": _package_json(slug, "svelte"),
            "index.html": f"<!doctype html>\n<html lang=\"es\">\n<head><meta charset=\"UTF-8\" /><title>{nombre}</title></head>\n<body><div id=\"app\"></div><script type=\"module\" src=\"/src/main.js\"></script></body>\n</html>\n",
            "src/main.js": "import { mount } from 'svelte';\nimport './styles/tokens.css';\nimport App from './App.svelte';\n\nmount(App, { target: document.getElementById('app') });\n",
            "src/App.svelte": "<script>\n  import TemplatePieza from './lib/TemplatePieza.svelte';\n</script>\n\n<TemplatePieza />\n",
            "src/lib/TemplatePieza.svelte": (
                "<script>\n  import { onMount } from 'svelte';\n"
                f"  const htmlPieza = {html_json};\n"
                "  onMount(() => {\n"
                f"    {js_crudo.strip() or '// Inicializacion opcional del template'}\n"
                "  });\n</script>\n\n"
                "<div class=\"template-contenedor\">{@html htmlPieza}</div>\n\n"
                f"<style>\n  {css_crudo or '.template-contenedor { min-height: 100vh; }'}\n</style>\n"
            ),
            "src/styles/tokens.css": tokens_css,
            "README.md": f"# {nombre} (Svelte + Vite)\n\n{cabecera_licencia}\n\n## Ejecutar\n```bash\nnpm install\nnpm run dev\n```\n",
        }
        instrucciones = [
            "Crea la carpeta del proyecto y guarda los archivos en `src/lib/` y `src/styles/`.",
            "Ejecuta `npm install` para instalar Svelte y Vite.",
            "Ejecuta `npm run dev` y abre el servidor local.",
        ]

    return {
        "framework": fw,
        "nombre_template": nombre,
        "estructura_carpetas": sorted(archivos.keys()),
        "archivos": archivos,
        "instrucciones": instrucciones,
        "licencia": licencia,
        "fuente_url": fuente_url,
    }
