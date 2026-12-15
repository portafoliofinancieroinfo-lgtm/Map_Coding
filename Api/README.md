# Api

Capa de transporte HTTP local basada en la librería estándar de Python, validación declarativa de entradas, orquestación transversal entre módulos de dominio y CLI global `mapcoding` para agentes de IA.

## Fronteras y dependencias

- **Nivel superior del flujo unidireccional:** `Api/ -> Modulos/ -> Backend/`.
- **Orquestación transversal exclusiva:** `Api/servidor.py` es el único punto del repositorio autorizado para coordinar varios paquetes de `Modulos/*` (`Auditoria`, `Codigo`, `Estilos`, `Mapa`, `Mundo`, `Referentes`): `Api/servidor.py` y `Api/rutas_*.py` para HTTP, `Api/cli.py` y `Api/sprint.py` para el CLI.
- **Sin dependencias inversas:** ningún archivo de `Modulos/`, `Backend/` ni `Ui/` puede importar desde `Api/`.
- **Seguridad de red y archivos:** el servidor HTTP solo escucha en direcciones loopback (`127.0.0.1`, `localhost`, `::1`), valida `Host`, `Origin` y `Sec-Fetch-Site`, limita el cuerpo a 2 MB por defecto y bloquea la exposición estática de `.env`, `.db`, `.pem`, `.key` y archivos ocultos.

## Inventario de archivos

- `__init__.py`: Inicializador del paquete de la capa HTTP.
- `enrutador.py`: Enrutador HTTP puro sin sockets (`Enrutador`, `Peticion`, `Respuesta`, `ErrorHttp`) con compilación de patrones tipados (`{id:int}`, `{ruta:path}`), inyección automática por firma de función, validación CORS/CSRF local, manejo uniforme de errores HTTP (`400`, `404`, `405`, `413`, `415`, `422`, `503`) y servidor de estáticos SPA (`Ui/dist`).
- `servidor.py`: Servidor HTTP multi-hilo (`ThreadingHTTPServer` + `ManejadorHttp`, `iniciar_servidor`) que declara los 71 registros de rutas `/api/*` (salud y métricas en el propio archivo; referentes, templates extraídos, tokens/frontend, catálogo vivo, documentación, código/cartografía/arquetipos, backend, auditoría/sello, estilos, mundo e inspector vivo con proxy local en `rutas_*.py`).
- `validacion.py`: Esquemas declarativos (`ESQUEMA_*_ENTRADA`) y validadores `validar_*_entrada` construidos sobre `Backend.validacion.aplicar_esquema` para normalizar payloads JSON antes de invocar a `Modulos/*`.
- `rutas_auditoria.py`, `rutas_estilos.py`, `rutas_mundo.py`, `rutas_proxy.py`, `rutas_referentes.py`: Registro de rutas HTTP por dominio; también los reusa el CLI.
- `cli.py`: CLI global `mapcoding` (`[project.scripts]` en `pyproject.toml`) con grupos `init`, `estilos`, `front`, `codigo`, `auditoria`, `mapa`, `mundo`, `experimento` y `sprint`; `--json` en cualquier posición y código de salida `0`/`1`.
- `cli_front.py`: Subgrupo `front` (referentes, templates, tokens, catálogo vivo, propuestas y análisis UI).
- `sprint.py`: Puerta de "hecho" de un sprint (`mapcoding sprint hecho`): encadena auto-auditoría, Examen PISA, coherencia, auditoría UI (si hay URL), conservación funcional y verificación del experimento, y devuelve un veredicto único. Solo orquesta verificaciones deterministas; no llama a ningún modelo.

## Comandos y puntos de entrada

- **Servidor HTTP local (puerto `8765`):**
  ```powershell
  .venv\Scripts\python.exe -m Api.servidor
  ```
- **CLI global (`mapcoding`):**
  ```powershell
  .venv\Scripts\python.exe -m Api.cli --json auditoria deriva
  .venv\Scripts\python.exe -m Api.cli --json sprint hecho --ruta-app C:\ruta\proyecto
  ```
- **Verificación de lint y tests:**
  ```powershell
  .venv\Scripts\python.exe -m ruff check Api
  .venv\Scripts\python.exe -m pytest -q
  ```
