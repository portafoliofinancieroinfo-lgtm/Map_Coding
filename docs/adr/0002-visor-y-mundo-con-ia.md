# ADR-0002: Modo Visor, Mundo del Proyecto con IA por MCP y Servidor Stdlib

- **Estado:** Aceptado
- **Fecha:** 2026-12-10
- **Contexto:** Tras la separacion inicial de la familia Maps ([ADR-0001](0001-familia-maps-y-fronteras.md)), `Map_Coding` conservaba dependencias pesadas de `FastAPI`, `uvicorn`, `pydantic`, restos de `Map_Chat`/GPU/multimedia y tablas SQL sin uso. Ademas, la aplicacion necesitaba funcionar de forma limpia tanto como visor local sin IA como estudio asistido por un cliente MCP externo (Antigravity, Claude Code, Gemini CLI) sin acoplar SDKs de modelos ni claves de API.

## Decision

### 1. Modo Visor (sin IA) vs. Modo Con IA (MCP)
- **Modo Visor (por defecto):** al iniciar `python -m Api.servidor` en `http://127.0.0.1:8765`, la UI (`Ui/Src/Base/IndicadorIa.tsx`) muestra `"Sin IA, modo visor"`. Los paneles que dependen de orquestacion con IA quedan bloqueados mediante `Ui/Src/Base/BloqueoModoIa.tsx`, mientras permanecen operativas las capacidades estaticas y locales: **Mapa Visual**, **Scorecard**, **Catalogo vivo**, consulta de **Mundo** en solo lectura y **Sello de originalidad** estatico (`POST /api/auditoria/sello`).
- **Modo Con IA:** cuando un cliente MCP se conecta por stdio (`python -m Api.mcp_stdio`), el servidor MCP registra una fila en `sesiones_ia` y actualiza su latido (`actualizar_latido_sesion_ia`). El visor consulta `GET /api/ia/estado` y cambia el indicador a `"IA conectada: <cliente>"`, desbloqueando los flujos asistidos.

### 2. Estado compartido por SQLite en modo WAL
- El servidor HTTP (`Api/servidor.py`) y el servidor MCP (`Api/mcp_stdio.py`) corren en procesos separados y comparten estado mediante `Datos/map_studio.db` con `PRAGMA journal_mode=WAL;` configurado en `Backend/base_datos.py`.
- La tabla `sesiones_ia` (`Backend/esquema.sql`) almacena `cliente`, `version_cliente`, `protocolo`, `proceso_id`, `iniciada_en` y `ultimo_latido`.

### 3. Retiro de FastAPI, uvicorn y pydantic por enrutador stdlib
- Se reemplaza la pila `FastAPI`/`uvicorn`/`pydantic` por un servidor HTTP de libreria estandar:
  - `Api/enrutador.py`: enrutamiento HTTP declarativo (`Enrutador`, `Peticion`, `Respuesta`, `ErrorHttp`), parametros de ruta/query y soporte de archivos estaticos.
  - `Api/validacion.py` y `Backend/validacion.py`: validacion de contratos de entrada por esquemas sin dependencias externas (`ErrorValidacion`, `validar_argumentos_esquema`, `aplicar_esquema`).

### 4. Principio de cero llamadas a modelos y cero claves de API
- `Map_Coding` **no** importa SDKs de proveedores LLM ni solicita, almacena o envia claves de API (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, etc.).
- Todo razonamiento generativo ocurre en el cliente MCP del usuario; `Map_Coding` expone herramientas deterministas y persistencia local por stdio (`Modulos/Mcp/servidor_mcp.py`).

### 5. Retiro de Map_Chat y de las 7 tablas muertas sin borrar datos existentes
- Se retira la integracion y enlace de `Map_Chat` en `Map_Coding`, asi como dependencias heredadas de chat/GPU/multimedia.
- Se eliminan de `Backend/esquema.sql` las 7 tablas muertas identificadas en el diagnostico inicial: `marcas`, `plantillas`, `piezas`, `tareas_flujo`, `conversaciones_chat`, `mensajes_chat` y `referencias_redes`.
- Dado que el esquema usa `CREATE TABLE IF NOT EXISTS`, las bases de datos locales existentes conservan intactos sus datos historicos sin migraciones destructivas.

### 6. Nuevo modulo `Modulos/Mundo/`
- Se crea `Modulos/Mundo/` como paquete hermano independiente (sin imports cruzados con `Auditoria`, `Codigo`, `Mcp` o `Referentes`) compuesto por:
  - `referentes.py`, `documentos.py`, `hallazgos.py`, `decisiones.py`, `propuestas.py`, `conservacion.py`, `resumen.py` y `saneado.py`.
- Su persistencia vive en 6 tablas nuevas en `Backend/esquema.sql`: `mundo_referentes`, `mundo_documentos`, `mundo_hallazgos`, `mundo_decisiones`, `mundo_propuestas` y `mundo_instantaneas`.

### 7. Sello de originalidad (`Modulos/Auditoria/sello.py`)
- Se incorpora un motor determinista (`REGLAS_SELLO`) para evaluar originalidad, accesibilidad y calidad visual de proyectos frontend/UI sin depender de IA.
- Expone evaluacion estatica (`POST /api/auditoria/sello`), evaluacion con render (`POST /api/auditoria/sello-render`) y las herramientas MCP `sello_evaluar` y `sello_comparar_referentes`.

## Riesgos y mitigaciones

1. **Inyeccion de instrucciones y XSS en contenido externo:**
   - *Riesgo:* documentos, referentes o propuestas HTML de origen externo pueden contener etiquetas activas, eventos inline o instrucciones maliciosas.
   - *Mitigacion:* `Modulos/Mundo/saneado.py` aplica `limpiar_texto_invisible`, `sanear_html_o_markdown` (elimina `<script>`, `<iframe>`, `<object>`, `<embed>`, `<meta>`, atributos `on*` y esquemas `javascript:`/`vbscript:`), `contiene_secreto`, `envolver_contenido_externo` y marca `confianza = 'externo'` en `mundo_referentes` y `mundo_documentos`.
2. **Escritura de archivos y perdida de estructura en ediciones asistidas:**
   - *Riesgo:* una herramienta MCP de edicion (`editar_archivo_proyecto`) podria salir del directorio del proyecto o degradar piezas existentes.
   - *Mitigacion:* confinamiento de rutas al proyecto raiz (`Path.resolve()`), registro en `auditoria_herramientas`, y flujo de conservacion en `Modulos/Mundo/conservacion.py` (`guardar_instantanea` + `verificar_conservacion` mediante `extraer_huella_archivo`) expuesto via `conservar_instantanea` y `conservar_verificar`.
3. **SSRF en ingesta de referentes y proxy visual:**
   - *Riesgo:* peticiones a IPs privadas, loopback o metadatos cloud (`169.254.169.254`) al analizar URLs externas o usar el proxy mismo-origen.
   - *Mitigacion:* `Modulos/Referentes/ingestor.py` exige direcciones globales (`ipaddress.ip_address(host).is_global`), `Modulos/Mundo/saneado.py` valida esquemas con `normalizar_url_externa`, y `Modulos/Referentes/proxy_vivo.py` (`validar_url_local`) restringe el proxy en vivo exclusivamente a `localhost` / `127.0.0.1`.

## Consecuencias
- **Positivas:** cero dependencias de frameworks web externos y cero claves de API; operacion segura en modo visor sin IA; memoria persistente por proyecto en `Modulos/Mundo/` y ciclo verificable de propuesta, instantanea, edicion, conservacion y repuntuacion del Sello.
- **Trade-offs:** la orquestacion entre `Modulos/Mundo`, `Modulos/Auditoria` y `Modulos/Codigo` requiere coordinacion explicita desde `Api/servidor.py` y `Modulos/Mcp/servidor_mcp.py` para respetar la regla de cero imports cruzados entre modulos.
