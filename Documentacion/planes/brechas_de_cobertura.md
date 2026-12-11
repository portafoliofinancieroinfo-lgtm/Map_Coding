# Brechas de cobertura de Map_Coding

Lo que Map_Coding aun no revisa a fondo de una app. Verificado contra `Modulos/Auditoria/` (`examen_pisa.py`, `auditor.py`, `auditor_ui_externa.py`, `sello.py`) y `git log`.

Los chequeos son sobre todo de presencia (regex o existencia de archivos), no de calidad real.

## Sin cubrir

| Tema | Que habria que revisar |
|---|---|
| Licencias de dependencias | Compatibilidad de licencias y existencia de un `LICENSE` propio (decision del dueno del proyecto) |

## Parcial (se revisa algo, falta profundidad)

| Tema | Que se revisa hoy | Que falta |
|---|---|---|
| Accesibilidad | `front_accesibilidad` busca `aria-*`, `alt` y `htmlFor`; contraste WCAG en tokens; regla del Sello sobre `:focus-visible` | Navegacion completa por teclado, lectores de pantalla, roles ARIA correctos |
| Autenticacion y autorizacion | `seg_back_autenticacion_y_roles`: guardias en endpoints mutantes | Sesiones, expiracion, calidad real de las guardias |
| Contrato de API | `doc_contrato_api_coherente`: OpenAPI vs rutas reales | Versionado y compatibilidad hacia atras |
| Rendimiento | Carga diferida, assets y imports pesados, rendimiento de BD, tiempos de carga en `auditor_ui_externa` | Mediciones reales bajo carga |
| Observabilidad | `back_observabilidad_logs` y `back_metricas_trazas` (logger y endpoint/libreria de metricas) | Logs estructurados con contexto, alertas, trazas distribuidas |
| CI/CD y despliegue | `back_cicd_despliegue` (workflow o Dockerfile) | Que el pipeline corra lint, tests y build |
| Internacionalizacion | `front_i18n`: libreria i18n, `Intl`/`toLocale*String` o `<html lang>` | Textos externalizados en catalogos, un idioma alterno real |
| Migraciones de BD | `back_migraciones`: carpeta `migrations/`, alembic, `PRAGMA user_version` o `schema_version` | Migraciones reversibles y que se apliquen en orden |
| Respaldos | `back_respaldos`: `Connection.backup`, `VACUUM INTO`, `pg_dump`, `mysqldump` | Que el respaldo se ejecute programado y que se pruebe la restauracion (`respaldar_bd` existe pero nada la invoca) |
| Vulnerabilidades de dependencias | `back_auditoria_dependencias`: pip-audit, npm audit, osv-scanner, dependabot o renovate | Que el pipeline falle ante una vulnerabilidad alta |
| Pruebas de UI | `front_pruebas_ui`: runner en `package.json` o archivos `.test`/`.spec` (fuera de fixtures) | Calidad y cobertura de las pruebas; E2E |
| Sello: reglas pendientes | P09, R09 y R10 quedan pendientes de IA o de render (`pendientes_ia`, `pendientes_render`) | Evaluarlas sin depender de IA o de Playwright |

## Cubierto (referencia)

Configuracion y secretos, manejo de errores, responsive, seguridad (XSS, SQLi, CORS, ejecucion insegura, rutas), validacion de entradas, dependencias fijadas, contrato API, SEO y metadatos, estado y routing, indices y paginacion, arquitectura y fronteras, documentacion y originalidad (Sello).
