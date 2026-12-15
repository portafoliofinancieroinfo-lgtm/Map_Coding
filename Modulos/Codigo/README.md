# Modulos/Codigo

Inspección estática de repositorios, cartografía `Front <-> API <-> Back <-> SQL`, medición y diagnóstico de estructura arquitectónica, exploración/edición controlada de archivos y generación determinista de aplicaciones por arquetipos.

## Fronteras y dependencias

- **Flujo permitido:** `Modulos/Codigo -> Backend/`.
- **Dependencias internas y base:** importa exclusivamente librería estándar, `Backend` (`base_datos`, `rutas`) y módulos hermanos dentro de `Modulos.Codigo` (`inspector_app -> cartografia`, `referentes_arquitectura -> medidor_estructura`).
- **Aislamiento:** cero imports hacia `Api/`, `Ui/` u otros submódulos de `Modulos/*`.

## Inventario de archivos

- `__init__.py`: Inicializador del submódulo `Codigo`.
- `cartografia.py`: Construye y cachea en la tabla SQLite `mapas_proyectos` el grafo de relaciones `Front <-> API <-> Back <-> SQL` de un repositorio mediante `generar_mapa_proyecto`.
- `explorador.py`: Exploración segura de árboles y lectura/edición con diff (`listar_arbol_proyecto`, `leer_archivo_proyecto`, `generar_diff_archivo`, `aplicar_edicion_archivo`), selector y validador de carpetas (`elegir_carpeta_nativa`, `validar_carpeta_proyecto`) e inspección de SQLite y entorno (`inspeccionar_bd_estudio`, `estado_entorno_tecnico`).
- `generador.py`: Catálogo de arquetipos deterministas (`listar_arquetipos_app`: `fullstack-modular`, `api-fastapi-modular`, `landing-react-ts`) y materialización de proyectos con capas desacopladas (`generar_estructura_app`).
- `inspector_app.py`: Modo Automático (`analizar_app_automatico`, `clasificar_tipo_proyecto`) que inspecciona una aplicación real para identificar stack, piezas faltantes, oportunidades de mejora y alcance.
- `medidor_estructura.py`: Analizador cuantitativo del árbol de directorios (`medir_estructura`): peso y número de archivos por carpeta, archivos sueltos, carpetas duplicadas y directorios huérfanos.
- `referentes_arquitectura.py`: Gestión en SQLite (`referentes_arquitectura`) de patrones arquitectónicos (`asegurar_catalogo_base`, `listar_referentes_arquitectura`, `crear_referencia_arquitectura`, `eliminar_referencia_arquitectura`, `comparar_arquitecturas`), estándares de documentación (`listar_estandares_documentacion`) y diagnóstico contra un patrón objetivo (`diagnosticar_estructura_proyecto`).

## Puntos de entrada relevantes

- **Rutas HTTP (en `Api/servidor.py`):**
  - `/api/codigo/*` (`referentes-arquitectura`, `estandares-documentacion`, `diagnosticar-estructura`, `puntaje-proyecto`, `arquetipos`, `generar`, `auto-analizar`, `mapa`, `explorar`, `leer-archivo`)
  - `/api/sistema/elegir-carpeta` y `/api/sistema/validar-carpeta`
  - `/api/backend/bd` y `/api/backend/entorno`
- **CLI (`mapcoding codigo ...` y `mapcoding experimento ...`):** `generar`, `auto-analizar`, `explorar`, `leer`, `editar`, `mapa`, `impacto`, `estructura`, `arquitecturas`, `bd`, `bd-auditar`, `bd-optimizar`, `limpiar-api`, `grafo-docs` y `generar-cli`; sandbox con `experimento crear|listar|verificar|promover|revertir`.
