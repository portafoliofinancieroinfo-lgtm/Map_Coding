# Pendientes

Fuente unica de lo que queda por hacer (regla en `AGENTS.md`). Borrar cada pendiente al terminarlo.

Formato: `P-NNN | estado | alta | que y por que | hecho cuando`

- P-001 | abierto | 2026-12-11 | Cubrir en la auditoria los temas de `brechas_de_cobertura.md` (respaldos, CVEs y licencias, pruebas de UI, metricas; hechos: i18n con `front_i18n`, migraciones con `back_migraciones`) | Cada tema tiene su chequeo en `examen_pisa.py` con test en `Tests/`
- P-002 | abierto | 2026-12-11 | Map_Coding suspende su propio `back_migraciones`: `Backend/base_datos.py` aplica `ALTER TABLE` ad hoc sin version de esquema. Versionar con `PRAGMA user_version` o carpeta `migrations/` | `back_migraciones` aprueba sobre Map_Coding y hay test de migracion
