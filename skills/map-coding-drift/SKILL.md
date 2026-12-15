---
name: map-coding-drift
description: Detecta deriva (drift) entre la documentacion viva (READMEs, Documentacion/, adr/, planes/) y el codigo real de Map_Coding.
---

# Map_Coding Drift Report Skill (EGM)

Usa esta skill cuando necesites comprobar si `README.md`, los `README.md` por directorio, `AGENTS.md` o `Documentacion/` (`1_PROGRAMA.md`, `adr/`, `planes/`) siguen alineados con la implementación real.

## Flujo de detección
1. **Ejecutar detector determinista primero (código):**
   ```powershell
   mapcoding --json auditoria deriva
   ```
   Usa su salida para obtener al instante READMEs faltantes, conteo real de espacios UI (`Ui/Src/App.tsx`), rutas HTTP reales, citas al servidor MCP retirado (`deriva_mcp_retirado`), stack HTTP real, submodulos en `Modulos/*` y `Blocker`s objetivos.
2. **Cartografía complementaria:** si necesitas detalle de rutas o endpoints, consulta `mapcoding --json codigo mapa --ruta-app <ruta>` o `POST /api/codigo/mapa`.
3. **Contraste por documento:** para cada documento evaluado, compara contra el código real:
   - Stack y dependencias (`Backend/requirements.txt`, `Backend/requirements-dev.txt`, `Ui/package.json`).
   - Espacios de navegación y vista inicial (`Ui/Src/App.tsx`).
   - Grupos y subcomandos del CLI `mapcoding` (`Api/cli.py`, `Api/cli_front.py`).
   - Paquetes en `Modulos/*` y reglas en `Tests/test_arquitectura.py`.
   - Comandos de arranque y verificación frente a `AGENTS.md`.
4. **Clasificar hallazgos:**
   - **Blocker:** contradicción directa de arquitectura, stack, seguridad o flujo principal.
   - **Major:** conteos desactualizados, rutas/comandos incompletos o contratos ambiguos.
   - **Nit:** enlaces faltantes o glosario sin definir.
5. **Reporte accionable:** entrega cada hallazgo con `archivo:línea`, discrepancia exacta frente al código y corrección propuesta (sin aplicar cambios destructivos sin confirmar).
