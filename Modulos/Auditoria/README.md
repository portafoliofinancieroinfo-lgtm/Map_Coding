# Modulos/Auditoria

Motor determinista de auditoría arquitectónica, cohesión y poda, diagnóstico técnico de UI, Examen PISA (documentación, frontend, backend y OWASP ASVS) y evaluación del Sello de Originalidad sobre `Map_Coding` o proyectos externos.

## Fronteras y dependencias

- **Flujo permitido:** `Modulos/Auditoria -> Backend/`.
- **Dependencias internas y base:** importa únicamente librería estándar, `Backend` (`base_datos`, `rutas`, `colores.calcular_contraste_wcag`), `playwright` de forma opcional para inspecciones con navegador headless y módulos propios dentro de `Modulos.Auditoria`.
- **Aislamiento:** no importa desde `Api/`, `Ui/` ni ningún otro paquete de `Modulos/*`. Es consumido desde `Api/servidor.py` y `Api/validacion.py`.

## Inventario de archivos

- `__init__.py`: Inicializador del submódulo `Auditoria`.
- `auditor.py`: Ejecuta `ejecutar_auto_auditoria` sobre `Map_Coding` (`pytest`, `fronteras_arquitectura`, `salud_datos`, `cohesion_y_poda`, `ui_build`) o sobre un proyecto externo (`estructura_proyecto`, `pytest_externo`, `ui_build_externo` y checks de UI), bloqueando carpetas prohibidas (`utils`, `helpers`, `common`, `misc`) y evitando recursión mediante `MAP_STUDIO_AUDITORIA_ANIDADA`.
- `auditor_ui_externa.py`: Auditoría técnica de UI (`validar_url_local`, `ejecutar_auditoria_ui`, `auditar_ui_proyecto`) para detectar CSS muerto, JSX duplicado, desviaciones de paridad, usos de componentes y desbordes de proporciones en URLs loopback locales.
- `deriva_egm.py`: Detector determinista de cobertura de `README.md` (Peanuts & Hay) y deriva documental frente al código real (`detectar_deriva_egm`, CLI `python -m Modulos.Auditoria.deriva_egm`).
- `perfil_pisa.py`: Perfil del Examen PISA por proyecto (`perfil_pisa.json`): `generar_borrador` (valores por defecto, líneas base y hash de fuentes), `validar_perfil` (suelo de seguridad no relajable; todo cambio exige `justificacion` y `explicacion_simple`), `comparar_perfiles`, `cargar_perfil` y `guardar_perfil`; el borrador incluye `pila` detectada y `contexto` (`publico`/`interno`). Plan en `Documentacion/planes/perfil_pisa.md`.
- `propuestas_perfil.py`: Propuestas pendientes de perfil PISA (tabla `pisa_propuestas`): `proponer`, `listar` y `aplicar` (aprobada escribe `perfil_pisa.json`, rechazada solo descarta; ambas borran la propuesta y exigen la huella). Decide el usuario en `Mundo > Propuestas PISA`.
- `examen_pisa.py`: Implementa `ejecutar_examen_pisa` para puntuar de forma determinista documentación, calidad frontend, robustez backend y controles de seguridad basados en OWASP ASVS.
- `frases_genericas.py`: Define `FRASES_GENERICAS`, catálogo de frases vacías o de relleno en español e inglés penalizadas durante la revisión de originalidad.
- `sello.py`: Motor del Sello de Originalidad (`evaluar_sello`, `evaluar_sello_render`, `comparar_referentes_sello`) que evalúa identidad cromática, contraste WCAG, tipografía, ausencia de clichés/plantillas genéricas y afinidad visual frente a referentes.

## Puntos de entrada relevantes

- **Rutas HTTP (orquestadas en `Api/servidor.py`):**
  - `POST /api/auditoria/ejecutar`
  - `POST /api/auditoria/ui`
  - `POST /api/auditoria/sello`
  - `POST /api/auditoria/sello-render`
  - `POST /api/codigo/puntaje-proyecto` (combina diagnóstico estructural con `examen_pisa`)
- **CLI (`mapcoding auditoria ...`):** `auto-auditoria`, `ui`, `sello`, `sello-render`, `pisa examen|borrador|proponer|listar-propuestas|aplicar`, `deriva`, `puntaje` y `coherencia`. La puerta `mapcoding sprint hecho` (en `Api/sprint.py`) encadena varias de estas auditorias.
