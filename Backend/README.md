# Backend

Capa base de infraestructura compartida de `Map_Coding`: conexión e inicialización SQLite en modo WAL, esquema relacional, rutas canónicas hacia `Datos/`, utilidades de color WCAG, formatos visuales y validación ligera de esquemas JSON.

## Fronteras y dependencias

- **Base del flujo unidireccional:** `Api/ -> Modulos/ -> Backend/`.
- **Aislamiento estricto:** `Backend/` utiliza exclusivamente la librería estándar de Python; **nunca** importa desde `Modulos/`, `Api/` ni `Ui/`.
- **Punto compartido sin acoplar dominios:** concentra las primitivas comunes (SQLite, rutas, colores, formatos y validación) para que los paquetes de `Modulos/*` mantengan cero imports cruzados entre sí.
- **Confinamiento de datos:** toda base de datos (`Datos/map_coding.db`), caché y captura reside dentro de `Datos/`, nunca fuera de esa carpeta.

## Inventario de archivos

- `__init__.py`: Inicializador del paquete de infraestructura compartida.
- `rutas.py`: Fuente única de rutas del repositorio (`RAIZ`, `DATOS`, `EXPORTACIONES`, `REFERENTES_CACHE`, `CAPTURAS_REFERENTES`, `DB_PATH`, `ESQUEMA_PATH`) y `asegurar_directorios()`.
- `respaldo.py`: Respaldo y restauración de la BD (`python -m Backend.respaldo respaldar` crea `Datos/copias/map_coding_AAAAMMDD_HHMMSS.db`; `restaurar <archivo>` verifica integridad y guarda antes `map_coding_previo.db`).
- `base_datos.py`: Inicialización idempotente de SQLite (`inicializar_bd`) con aplicación de `esquema.sql` y migraciones versionadas con `PRAGMA user_version` (`aplicar_migraciones`), `respaldar_bd` con la API de backup de SQLite, más gestor transaccional `obtener_conexion()` con `journal_mode=WAL`, `busy_timeout=5000`, `foreign_keys=ON` y `row_factory=sqlite3.Row`.
- `esquema.sql`: Esquema DDL de las 14 tablas SQLite del estudio (`referentes_web`, `tendencias_extraidas`, `auditoria_herramientas`, `templates_extraidos`, `referentes_arquitectura`, `mapas_proyectos`, `catalogo_piezas_proyecto`, `sesiones_ia`, `mundo_referentes`, `mundo_documentos`, `mundo_hallazgos`, `mundo_decisiones`, `mundo_propuestas`, `mundo_instantaneas`) y sus índices.
- `colores.py`: Normalización hexadecimal estricta (`normalizar_hex`), luminancia relativa (`luminancia`), cálculo de contraste WCAG 2.1 AA/AAA (`calcular_contraste_wcag`) y selección automática de color de texto legible (`texto_legible_sobre`).
- `formatos.py`: Dimensiones canónicas en píxeles (`DIMENSIONES_FORMATO`: `4:5`, `9:16`, `16:9`, `landing`) y listado `FORMATOS_REDES`.
- `validacion.py`: Validador ligero de JSON Schema sin dependencias externas (`ErrorValidacion`, `validar_argumentos_esquema`, `aplicar_esquema`) compartido entre `Api/` y `Modulos/Mcp/`.
- `configuracion.py`: Módulo reservado para constantes y valores por defecto compartidos entre `Api/` y `Modulos/`.
- `requirements.txt`: Dependencias de ejecución y navegador headless (`pytest>=8.0.0`, `playwright>=1.48.0`).
- `requirements-dev.txt`: Dependencias de desarrollo, lint y cobertura (`ruff>=0.8.0`, `pytest-cov>=6.0.0`, `pyyaml>=6.0`).

## Comandos y verificación

- **Instalación de dependencias en el entorno virtual:**
  ```powershell
  .venv\Scripts\pip.exe install -r Backend\requirements.txt -r Backend\requirements-dev.txt
  ```
- **Verificación de lint y tests:**
  ```powershell
  .venv\Scripts\python.exe -m ruff check Backend
  .venv\Scripts\python.exe -m pytest -q
  ```
