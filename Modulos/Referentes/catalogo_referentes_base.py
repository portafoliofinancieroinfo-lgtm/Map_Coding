"""Catalogo curado de referentes base de alta gama."""

from __future__ import annotations

from typing import Any

_REFERENTES_BASE_CURADOS: tuple[dict[str, Any], ...] = (
    {
        "nombre": "Linear Dev Dark",
        "origen": "https://linear.app",
        "tipo": "web",
        "contexto_app": "herramienta_dev",
        "etiquetas": ["dark", "minimal", "dev-tool", "atajos"],
        "resumen": {
            "colores": ["#0B0C10", "#14161D", "#5E6AD2", "#8A94A6", "#F7F8F8"],
            "fuentes": ["Inter", "JetBrains Mono"],
            "patrones": ["grid", "flex", "bento"],
            "secciones": ["header", "main", "section"],
        },
    },
    {
        "nombre": "Stripe Fintech Editorial",
        "origen": "https://stripe.com",
        "tipo": "web",
        "contexto_app": "fintech",
        "etiquetas": ["fintech", "editorial", "gradiente", "bento"],
        "resumen": {
            "colores": ["#0A2540", "#FFFFFF", "#F6F9FC", "#635BFF", "#00D4FF"],
            "fuentes": ["Plus Jakarta Sans", "Inter", "JetBrains Mono"],
            "patrones": ["bento", "grid", "hero"],
            "secciones": ["header", "main", "section", "footer"],
        },
    },
    {
        "nombre": "Vercel Minimal Mono",
        "origen": "https://vercel.com",
        "tipo": "web",
        "contexto_app": "herramienta_dev",
        "etiquetas": ["mono", "alto-contraste", "dev-tool", "grid"],
        "resumen": {
            "colores": ["#000000", "#111111", "#FFFFFF", "#0070F3", "#888888"],
            "fuentes": ["Geist", "Inter", "Geist Mono"],
            "patrones": ["grid", "hero", "flex"],
            "secciones": ["header", "main", "section", "footer"],
        },
    },
    {
        "nombre": "Notion Clean Workspace",
        "origen": "https://notion.so",
        "tipo": "web",
        "contexto_app": "saas_dashboard",
        "etiquetas": ["workspace", "claro", "saas", "editorial"],
        "resumen": {
            "colores": ["#FFFFFF", "#F7F6F3", "#191919", "#2383E2", "#EB5757"],
            "fuentes": ["Inter", "Georgia", "JetBrains Mono"],
            "patrones": ["flex", "grid", "bento"],
            "secciones": ["header", "main", "article", "section"],
        },
    },
    {
        "nombre": "Shopify Polaris Commerce",
        "origen": "https://polaris.shopify.com",
        "tipo": "web",
        "contexto_app": "ecommerce",
        "etiquetas": ["ecommerce", "design-system", "accesible", "claro"],
        "resumen": {
            "colores": ["#F1F2F4", "#FFFFFF", "#1A1C1D", "#008060", "#005BD3"],
            "fuentes": ["Inter", "JetBrains Mono"],
            "patrones": ["grid", "flex"],
            "secciones": ["header", "main", "section"],
        },
    },
    {
        "nombre": "Raycast Command UI",
        "origen": "https://raycast.com",
        "tipo": "web",
        "contexto_app": "herramienta_dev",
        "etiquetas": ["command-palette", "dark", "productividad", "dev-tool"],
        "resumen": {
            "colores": ["#0D0D10", "#18181D", "#FFFFFF", "#FF6363", "#6C5CE7"],
            "fuentes": ["Inter", "JetBrains Mono"],
            "patrones": ["bento", "grid", "flex"],
            "secciones": ["header", "main", "section", "footer"],
        },
    },
    {
        "nombre": "Supabase Studio Dark",
        "origen": "https://supabase.com/dashboard",
        "tipo": "web",
        "contexto_app": "herramienta_dev",
        "etiquetas": ["studio", "dark", "sql", "panel-lateral"],
        "resumen": {
            "colores": ["#121212", "#1C1C1C", "#3ECF8E", "#EDEDED", "#686868"],
            "fuentes": ["Inter", "JetBrains Mono"],
            "patrones": ["sidebar", "grid", "split-pane"],
            "secciones": ["aside", "header", "main", "section"],
            "interaccion_ux": {
                "patrones_interaccion": ["panel-dividido", "tabs-contextuales", "atajos-teclado"],
                "estados_detectados": ["hover", "focus-visible", "active"],
                "densidad_ritmo": "compacto-tecnico",
            },
        },
    },
    {
        "nombre": "Figma Canvas Inspector",
        "origen": "https://figma.com",
        "tipo": "web",
        "contexto_app": "herramienta_dev",
        "etiquetas": ["canvas", "inspector", "diseño", "interactivo"],
        "resumen": {
            "colores": ["#1E1E1E", "#2C2C2C", "#0D99FF", "#FFFFFF", "#B3B3B3"],
            "fuentes": ["Inter", "JetBrains Mono"],
            "patrones": ["canvas", "inspector-derecho", "toolbar-flotante"],
            "secciones": ["header", "aside", "main"],
            "interaccion_ux": {
                "patrones_interaccion": ["seleccion-directa", "zoom-pan", "inspector-propiedades"],
                "estados_detectados": ["hover", "selected", "focus-visible"],
                "densidad_ritmo": "precision-visual",
            },
        },
    },
    {
        "nombre": "shadcn Minimal Studio",
        "origen": "https://ui.shadcn.com",
        "tipo": "web",
        "contexto_app": "saas_dashboard",
        "etiquetas": ["minimal", "tokens", "accesible", "editorial"],
        "resumen": {
            "colores": ["#FFFFFF", "#F4F4F5", "#09090B", "#18181B", "#71717A"],
            "fuentes": ["Geist", "Inter", "Geist Mono"],
            "patrones": ["grid", "cards", "tabs"],
            "secciones": ["header", "main", "section"],
            "interaccion_ux": {
                "patrones_interaccion": ["preview-codigo", "selector-tema", "dialog-accesible"],
                "estados_detectados": ["hover", "focus-ring", "disabled"],
                "densidad_ritmo": "aireado-limpio",
            },
        },
    },
    {
        "nombre": "Arc Spatial Sidebar",
        "origen": "https://arc.net",
        "tipo": "web",
        "contexto_app": "herramienta_dev",
        "etiquetas": ["espacial", "sidebar", "fluido", "visual"],
        "resumen": {
            "colores": ["#11131C", "#1B1F30", "#6366F1", "#F8FAFC", "#94A3B8"],
            "fuentes": ["Plus Jakarta Sans", "Inter", "JetBrains Mono"],
            "patrones": ["sidebar-espacial", "split-view", "cards"],
            "secciones": ["aside", "main", "section"],
            "interaccion_ux": {
                "patrones_interaccion": ["split-view", "espacios-enfocados", "transicion-suave"],
                "estados_detectados": ["hover", "active", "transition"],
                "densidad_ritmo": "equilibrado-fluido",
            },
        },
    },
)


