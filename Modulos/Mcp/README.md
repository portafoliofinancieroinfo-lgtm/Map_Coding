# Modulos/Mcp

Catálogo declarativo de herramientas Model Context Protocol (MCP), control de motores habilitados, auditoría de invocaciones y sesiones de clientes IA en SQLite, y despachador JSON-RPC 2.0 sobre `stdio`.

## Fronteras y dependencias

- **Flujo permitido:** `Modulos/Mcp -> Backend/`.
- **Inversión de dependencias:** importa únicamente librería estándar y `Backend` (`base_datos`, `rutas`, `validacion.validar_argumentos_esquema`). No importa `Api/` ni otros paquetes de `Modulos/*`.
- **Registro de ejecutores:** `Modulos/Mcp` define los esquemas de las 19 herramientas, pero solo resuelve de forma autónoma las utilidades propias del protocolo; `Api/servidor.py` inyecta los ejecutores de dominio al cargarse mediante `registrar_ejecutores_mcp` (por eso el binario `stdio` se lanza a través de `Api.mcp_stdio`).

## Inventario de archivos

- `__init__.py`: Inicializador del submódulo `Mcp`.
- `servidor_mcp.py`:
  - **Catálogo y motores:** declara las 19 herramientas MCP (`analizar_referente`, `generar_app_estructurada`, `auditar_estudio`, `analizar_app_automatico`, `obtener_config_mcp_clientes`, `explorar_proyecto`, `leer_archivo_proyecto`, `editar_archivo_proyecto`, `generar_mapa_proyecto`, `mundo_resumen`, `mundo_guardar_referente`, `mundo_guardar_documento`, `mundo_registrar_decision`, `mundo_listar`, `sello_evaluar`, `sello_comparar_referentes`, `pantalla_proponer`, `conservar_instantanea`, `conservar_verificar`) agrupadas en 4 motores (`codigo`, `referentes`, `mundo`, `general`) con estado persistido en `Datos/mcp_motores.json` (`listar_motores_mcp`, `actualizar_motor_mcp`, `listar_herramientas_mcp`).
  - **Trazabilidad y sesiones:** audita cada llamada en la tabla `auditoria_herramientas` (`registrar_auditoria_herramienta`, `listar_auditoria_herramientas`) y registra clientes conectados en `sesiones_ia` (`registrar_sesion_ia`, `actualizar_latido_sesion_ia`, `cerrar_sesion_ia`, `obtener_estado_ia`).
  - **Protocolo y configuración:** genera bloques listos para clientes MCP (`obtener_snippets_mcp`) y despacha mensajes JSON-RPC (`ejecutar_herramienta_mcp`, `manejar_mensaje_mcp`, `ejecutar_stdio_mcp`).

## Comandos y puntos de entrada

- **Arranque del servidor MCP por `stdio` (con todos los ejecutores registrados):**
  ```powershell
  .venv\Scripts\python.exe -m Api.mcp_stdio
  ```
- **Rutas HTTP asociadas (en `Api/servidor.py`):**
  - `GET /api/mcp/herramientas`
  - `GET /api/mcp/auditoria`
  - `GET /api/mcp/motores` y `PATCH /api/mcp/motores/{motor_id}`
  - `GET /api/ia/estado`
