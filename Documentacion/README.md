# Documentacion

Fuente unica de documentacion viva, contratos funcionales, especificaciones del Sello de Originalidad, registros de decisiones de arquitectura (ADR) y planes operativos de `Map_Coding`.

## Fronteras y reglas (`AGENTS.md`)

- **Carpeta unica de documentacion:** toda la documentacion del repositorio vive en `Documentacion/`; **no debe existir `docs/`** (el medidor estructural penaliza la duplicidad `Documentacion/` + `docs/`).
- **Contrato protegido en `1_PROGRAMA.md`:** `Documentacion/1_PROGRAMA.md` es validado automaticamente por `_check_cohesion_y_poda` (`Modulos/Auditoria/auditor.py`) y **debe conservar siempre** las secciones `## Vision general` e `## Inventario detallado de pantallas y botones`. No eliminar ni renombrar esos encabezados.
- **Ubicacion por tipo de documento:**
  - Contratos vivos del sistema en la raiz de `Documentacion/`.
  - Decisiones arquitectonicas inmutables o versionadas en `Documentacion/adr/`.
  - Diagnosticos de fase, hojas de ruta y guias de prueba manual en `Documentacion/planes/`.

## Inventario de archivos y subcarpetas verificados

### Contratos principales
- `1_PROGRAMA.md` — Manual arquitectonico y funcional vivo de `Map_Coding`: vision general, fronteras modulares, espacios de `Ui/Src/App.tsx`, inventario detallado de pantallas y botones, endpoints y CLI `mapcoding`.
- `2_SELLO.md` — Especificacion del **Sello de Originalidad**: proposito, niveles de severidad (bloqueos vs. reflejos), exoneraciones mediante decisiones registradas en el Mundo y formula de puntuacion.

### `adr/` (Architecture Decision Records)
- `adr/0001-familia-maps-y-fronteras.md` — ADR-0001: division de responsabilidades en la familia Maps (`Map_Coding`, `Map_Chat`, `Map_Marketing`) y reglas estrictas de flujo unidireccional sin imports cruzados.
- `adr/0002-visor-y-mundo-con-ia.md` — ADR-0002: separacion entre Modo Visor (sin IA embebida) y Modo Con IA conectada via MCP stdio, compartiendo estado sobre SQLite en modo WAL y servidor HTTP stdlib. Historico: el servidor MCP se retiro en diciembre de 2026 y hoy la IA usa el CLI `mapcoding`.

### `planes/` (Planes y verificacion operativa)
- `planes/DIAGNOSTICO_FASE_0.md` — Linea base e inventario tecnico inicial previo a la migracion stdlib + MCP.
- `planes/PLAN_MAP_CODING_CON_IA.md` — Plan maestro de arquitectura y fases para operar `Map_Coding` como visor de UI y memoria persistente ("Mundo") para agentes IA.
- `planes/PRUEBA_MANUAL.md` — Guia paso a paso de verificacion manual end-to-end (visor local y playbook de `Mundo` con el CLI `mapcoding` desde Claude Code / Antigravity).

## Comandos de verificacion

El visor en la pestaña **Documentacion** (`Ui/Src/Modulos/Documentacion/Documentacion.tsx`) sirve los archivos `.md` de la raiz de `Documentacion/` a traves de `GET /api/documentacion/archivos` (`glob("*.md")`, sin incluir `adr/` ni `planes/`), y la auto-auditoria valida su integridad con:

```powershell
.venv\Scripts\python.exe -m pytest Tests/test_api.py -k cohesion_y_poda -q
```
