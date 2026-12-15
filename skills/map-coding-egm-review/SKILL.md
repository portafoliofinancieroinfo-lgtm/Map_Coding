---
name: map-coding-egm-review
description: Ejecuta revisiones multi-perspectiva Goldfish (arquitectura, codigo y comprension) sobre documentacion, planes o ADRs de Map_Coding y resuelve hallazgos.
---

# Map_Coding EGM Review & Resolve Skill

Usa esta skill para auditar documentos de diseño (`Documentacion/1_PROGRAMA.md`, `Documentacion/adr/*`, `Documentacion/planes/*`) o conjuntos de `README.md` con revisores en contexto limpio (Goldfish) sin sesgo histórico.

## Lentes Goldfish recomendados
Lanza en paralelo (con contexto aislado) al menos estas 3 perspectivas:
1. **Diseño y Arquitectura (`egm-design`):** cuellos de botella (SQLite WAL multi-proceso, `ThreadingHTTPServer`), aislamiento del proxy visual, acoplamiento en `Api/servidor.py` y fronteras `Api/ -> Modulos/ -> Backend/`.
2. **Detalles de Código (`egm-codebase-details`):** exactitud de rutas, símbolos, endpoints, comandos del CLI `mapcoding`, comandos de `AGENTS.md` y reglas de `Tests/test_arquitectura.py`.
3. **Comprensión (`egm-comprehension`):** términos de dominio sin definir (`Sello`, `Examen PISA`, `Mundo`, `cohesion_y_poda`), saltos de contexto e instrucciones de arranque y del CLI accionables.

## Resolución (Elephant)
1. Consolida y deduplica los hallazgos por severidad (`Blocker`, `Major`, `Nit`).
2. Descarta falsos positivos verificando directamente el código fuente.
3. Aplica o propón correcciones respetando las convenciones de `AGENTS.md` (español sin tildes en identificadores/rutas, documentación viva en `Documentacion/`, sin tocar `Datos/`).
4. Si existe `Documentacion/1_PROGRAMA.md`, preserva obligatoriamente `## Vision general` y `## Inventario detallado de pantallas y botones`.
5. Registra con `mapcoding mundo registrar-decision --titulo ... --decision ... --motivo ...` las decisiones arquitectónicas relevantes en `Mundo`.
