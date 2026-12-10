# Api

Capa de transporte HTTP local basada en la librería estándar de Python, validación declarativa de entradas, orquestación transversal entre módulos de dominio y arranque del servidor MCP por `stdio`.

## Fronteras y dependencias

- **Nivel superior del flujo unidireccional:** `Api/ -> Modulos/ -> Backend/`.
- **Orquestación transversal exclusiva:** `Api/servidor.py` es el único punto del repositorio autorizado para coordinar varios paquetes de `Modulos/*` (`Auditoria`, `Codigo`, `Mcp`, `Mundo`, `Referentes`) e inyectar los ejecutores reales en `Modulos/Mcp`.
- **Sin dependencias inversas:** ningún archivo de `Modulos/`, `Backend/` ni `Ui/` puede importar desde `Api/`.
- **Seguridad de red y archivos:** el servidor HTTP solo escucha en direcciones loopback (`127.0.0.1`, `localhost`, `::1`), valida `Host`, `Origin` y `Sec-Fetch-Site`, limita el cuerpo a 2 MB por defecto y bloquea la exposición estática de `.env`, `.db`, `.pem`, `.key` y archivos ocultos.

## Inventario de archivos

- `__init__.py`: Inicializador del paquete de la capa HTTP.
- `enrutador.py`: Enrutador HTTP puro sin sockets (`Enrutador`, `Peticion`, `Respuesta`, `ErrorHttp`) con compilación de patrones tipados (`{id:int}`, `{ruta:path}`), inyección automática por firma de función, validación CORS/CSRF local, manejo uniforme de errores HTTP (`400`, `404`, `405`, `413`, `415`, `422`, `503`) y servidor de estáticos SPA (`Ui/dist`).
- `servidor.py`: Servidor HTTP multi-hilo (`ThreadingHTTPServer` + `ManejadorHttp`, `iniciar_servidor`) que declara los 71 registros de rutas `/api/*` (salud, referentes, templates extraídos, tokens/frontend, catálogo vivo, documentación, código/cartografía/arquetipos, sistema, backend, auditoría/sello, MCP/IA, mundo e inspector vivo con proxy local) y registra los ejecutores de las 19 herramientas MCP (`_registrar_herramientas_mcp_estudio`).
- `validacion.py`: Esquemas declarativos (`ESQUEMA_*_ENTRADA`) y validadores `validar_*_entrada` construidos sobre `Backend.validacion.aplicar_esquema` para normalizar payloads JSON antes de invocar a `Modulos/*`.
- `mcp_stdio.py`: Punto de entrada ejecutable del servidor MCP por `stdio`; importa `Api.servidor` para activar todos los ejecutores del estudio, inicializa SQLite (`base_datos.inicializar_bd()`) e inicia el bucle `servidor_mcp.ejecutar_stdio_mcp()`.

## Comandos y puntos de entrada

- **Servidor HTTP local (puerto `8765`):**
  ```powershell
  .venv\Scripts\python.exe -m Api.servidor
  ```
- **Servidor MCP por `stdio`:**
  ```powershell
  .venv\Scripts\python.exe -m Api.mcp_stdio
  ```
- **Verificación de lint y tests:**
  ```powershell
  .venv\Scripts\python.exe -m ruff check Api
  .venv\Scripts\python.exe -m pytest -q
  ```
