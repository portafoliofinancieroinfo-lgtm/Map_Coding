# Modulos/Referentes

Ingesta y análisis visual de referentes web o repositorios locales, extracción y exportación multi-framework de templates, gestión de design tokens con contraste WCAG, catálogo vivo de piezas UI y proxy mismo-origen para inspección visual en vivo.

## Fronteras y dependencias

- **Flujo permitido:** `Modulos/Referentes -> Backend/`.
- **Dependencias internas y base:** importa únicamente librería estándar, `Backend` (`base_datos`, `rutas`, `colores`, `formatos`), `playwright` opcional para capturas/escaneo navegador y referencias internas (`tokens.py -> ingestor`).
- **Aislamiento y almacenamiento:** cero imports hacia `Api/`, `Ui/` u otros paquetes de `Modulos/*`. Todas las capturas PNG y cachés de referentes se almacenan bajo `Datos/CapturasReferentes` y `Datos/ReferentesCache`; el proxy vivo solo acepta orígenes loopback locales.

## Inventario de archivos

- `__init__.py`: Inicializador del submódulo `Referentes`.
- `ingestor.py`: Registro, siembra base idempotente (`sembrar_referentes_base`), escaneo local/remoto, captura PNG y extracción de paletas/tipografías sobre `referentes_web` y `tendencias_extraidas` (`registrar_referente`, `listar_referentes`, `actualizar_referente`, `eliminar_referente`, `analizar_referente`), así como extracción y CRUD completo de `templates_extraidos` (`extraer_template_local`, `extraer_template_web`, `extraer_y_guardar_template`, `crear_template_extraido`, `listar_templates_extraidos`, `obtener_template_extraido`, `eliminar_template_extraido`).
- `tokens.py`: Definición y persistencia de design tokens (`obtener_tokens_estudio`, `cargar_tokens_personalizados`, `guardar_tokens_personalizados`), verificación WCAG apoyada en `Backend.colores`, exportación a CSS Variables o Tailwind (`exportar_tokens_codigo`), interpolación por tipo de aplicación (`interpolar_diseno_optimo`) y generación de variantes interactivas (`proponer_frontends_interactivos`).
- `exportador_frameworks.py`: Transforma un template extraído en una estructura de archivos e instrucciones lista para HTML/CSS, React, Vue o Svelte (`exportar_template_framework`).
- `catalogo_vivo.py`: Sincronización, validación de deriva por hash contra archivo fuente y CRUD en `catalogo_piezas_proyecto` de objetos y pantallas (`sincronizar_catalogo_proyecto`, `validar_catalogo_proyecto`, `listar_catalogo_proyecto`, `guardar_pieza_catalogo`).
- `proxy_vivo.py`: Validación de URLs loopback, registro de sesiones por puerto, reenvío HTTP local eliminando cabeceras de bloqueo de iframe, inyección del script selector DOM y formateo de bloques `CAMBIOS MAPA` (`validar_url_local`, `registrar_sesion_puerto`, `resolver_url_por_puerto`, `obtener_script_inspector`, `reenviar_peticion_local`, `formatear_cambios_mapa`).

## Puntos de entrada relevantes

- **Rutas HTTP (en `Api/servidor.py`):**
  - `/api/referentes*` y `/api/templates-extraidos*`
  - `/api/frontend/{tokens,tokens/contraste,tokens/exportar,exportar-kit,diseno-optimo,proponer-frontends,analizar-aplicacion}`
  - `/api/frontend/catalogo*`
  - `/api/inspector-vivo/{sesion,proxy,cambios}`
- **CLI (`mapcoding front ...`):** `referentes listar|crear|analizar|eliminar|sembrar`, `templates ...`, `tokens ...`, `catalogo ...`, `proponer` y `analizar`.
