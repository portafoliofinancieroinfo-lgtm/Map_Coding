---
name: map-coding-review
description: Audita y mapea proyectos (Documentacion, Front, Back y Seguridad OWASP) usando el CLI `mapcoding` (o la API local).
---

# Map_Coding Review Skill

Usa esta skill cuando necesites diagnosticar un proyecto web/backend y obtener un plan accionable basado en el Scorecard 0-100 y el Examen PISA de `Map_Coding`.

## Flujo recomendado
1. **Cartografia:** ejecuta `mapcoding --json codigo mapa --ruta-app <ruta>` (o `POST /api/codigo/mapa`) para obtener rutas front, endpoints backend, conexiones y esquemas SQL.
2. **Scorecard + Examen PISA:** ejecuta `mapcoding --json auditoria puntaje --ruta-app <ruta> --alcance documentacion,front,back` (o `POST /api/codigo/puntaje-proyecto`).
3. **Prioriza seguridad y brechas:** atiende primero los criterios reprobados de `seguridad` (OWASP ASVS), luego `sin_handler` / `sin_consumidor` y finalmente documentacion/estructura.
4. **Verifica:** ejecuta linter, typecheck, suite de tests y build, y cierra con la puerta `mapcoding --json sprint hecho --ruta-app <ruta>` (debe salir con codigo `0`).
