# Pendientes

Fuente unica de lo que queda por hacer (regla en `AGENTS.md`). Borrar cada pendiente al terminarlo.

Formato: `P-NNN | estado | alta | que y por que | hecho cuando`

- P-001 | abierto | 2026-12-11 | Map_Coding suspende su propio `front_pruebas_ui`: `Ui/` no tiene pruebas. Agregar `vitest` (dev dependency) con una prueba minima de `Ui/Src/Base`, script `test` y paso en `.github/workflows/ci.yml` | `front_pruebas_ui` aprueba sobre Map_Coding y el CI corre las pruebas
- P-002 | abierto | 2026-12-11 | Invocar `Backend/base_datos.respaldar_bd` de forma real (comando o ruta que respalde `Datos/map_coding.db` en `Datos/copias/`) y probar la restauracion | Existe un punto de entrada que respalda y un test que restaura
