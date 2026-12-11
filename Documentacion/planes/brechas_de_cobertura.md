# Brechas de cobertura de Map_Coding

Lo que Map_Coding aun no revisa (o revisa solo en parte) de una app. Verificado contra `Modulos/Auditoria/` (`examen_pisa.py`, `auditor.py`, `auditor_ui_externa.py`, `sello.py`) y los commits recientes (`git log`).

Los chequeos son sobre todo de presencia (regex o existencia de archivos), no de calidad real.

## Sin cubrir (sin rastro en el codigo)

| Tema | Que habria que revisar |
|---|---|
| Respaldos | Copia y restauracion de la base de datos |
| Vulnerabilidades y licencias de dependencias | Auditoria de CVEs (pip-audit, npm audit) y licencias (hoy solo se revisan lockfiles y versiones fijadas) |
| Pruebas de UI / E2E | Existencia y calidad de pruebas de interfaz (hoy `back_tests` solo mira que existan tests) |
| Metricas y trazas | Metricas y trazas (hoy solo se revisa que haya logging) |

## Parcial (se revisa algo, falta profundidad)

| Tema | Que se revisa hoy | Que falta |
|---|---|---|
| Accesibilidad | `front_accesibilidad` busca `aria-*`, `alt` y `htmlFor`; contraste WCAG en tokens; regla del Sello sobre `:focus-visible` | Navegacion completa por teclado, lectores de pantalla, roles ARIA correctos |
| Autenticacion y autorizacion | `seg_back_autenticacion_y_roles`: guardias en endpoints mutantes | Sesiones, expiracion, calidad real de las guardias |
| Contrato de API | `doc_contrato_api_coherente`: OpenAPI vs rutas reales | Versionado y compatibilidad hacia atras |
| Rendimiento | Carga diferida, assets y imports pesados, rendimiento de BD, tiempos de carga en `auditor_ui_externa` | Mediciones reales bajo carga |
| Observabilidad | `back_observabilidad_logs` (logger configurado) | Logs estructurados con contexto, alertas |
| CI/CD y despliegue | `back_cicd_despliegue` (workflow o Dockerfile) | Que el pipeline corra lint, tests y build |
| Internacionalizacion | `front_i18n`: libreria i18n, `Intl`/`toLocale*String` o `<html lang>` | Textos externalizados en catalogos, un idioma alterno real |
| Migraciones de BD | `back_migraciones`: carpeta `migrations/`, alembic, `PRAGMA user_version` o `schema_version` | Migraciones reversibles y que realmente se apliquen en orden |
| Sello: reglas pendientes | P09, R09 y R10 quedan como pendientes de IA o de render (`pendientes_ia`, `pendientes_render`) | Evaluarlas sin depender de IA o de Playwright |

## Cubierto (referencia)

Configuracion y secretos, manejo de errores, responsive, seguridad (XSS, SQLi, CORS, ejecucion insegura, rutas), validacion de entradas, dependencias fijadas, contrato API, SEO y metadatos, estado y routing, indices y paginacion, arquitectura y fronteras, documentacion y originalidad (Sello).

## Nota

Una primera version de este documento listaba como "sin cubrir" rendimiento, observabilidad, autenticacion, CI/CD, SEO, estado/routing, contrato API y dependencias. Estaba desactualizada: esos chequeos se anadieron en los commits `f946c3f` a `8323d61`.
