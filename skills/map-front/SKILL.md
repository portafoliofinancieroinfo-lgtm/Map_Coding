---
name: map-front
description: Opera la CLI de Front de Map_Coding (referentes, templates, design tokens, catalogo vivo, propuestas y analisis UI) con salida JSON.
---

# Map_Coding Front CLI Skill

Usa esta skill cuando necesites operar el modulo de Front y Referentes de `Map_Coding` desde terminal siguiendo el patron CLI-Anything, con salida estructurada (`--json`) y codigos de salida claros (`0` exito, `1` error).

## Ejecucion
```powershell
.venv\Scripts\python.exe -m Api.cli_front [--json] <subcomando> ...
```
El flag `--json` puede colocarse antes o despues del subcomando.

## Subcomandos principales
- **Referentes:** `referentes listar`, `referentes crear --nombre ... --origen ...`, `referentes analizar <id>`, `referentes eliminar <id>`, `referentes sembrar`.
- **Templates:** `templates listar`, `templates extraer --origen ...`, `templates exportar <id> --framework react`, `templates eliminar <id>`.
- **Tokens:** `tokens obtener`, `tokens contraste --color-a #FFFFFF --color-b #0D043A`, `tokens exportar --formato css|tailwind`, `tokens diseno-optimo --contexto-app herramienta_dev`.
- **Catalogo vivo:** `catalogo obtener [--ruta-app ...]`, `catalogo sincronizar [--ruta-app ...]`, `catalogo validar [--ruta-app ...]`.
- **Propuestas y analisis:** `proponer [--ruta-app ...] [--contexto-app ...]`, `analizar [--ruta-app ...] [--contexto-app ...]`.
