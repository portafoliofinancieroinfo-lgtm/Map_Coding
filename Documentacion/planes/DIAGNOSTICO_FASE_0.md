# Diagnostico Fase 0 — Linea base de Map_Coding

Fecha: 2026-12-10
Rama: `fase-0-diagnostico`
Plan de referencia: `Documentacion/planes/PLAN_MAP_CODING_CON_IA.md`

---

## 1. Verificacion base (Seccion 3.2 del plan)

| Comprobacion | Comando ejecutado | Resultado | Notas |
|---|---|---|---|
| Tests Python | `.venv\Scripts\python.exe -m pytest -q` | **OK** (`43 passed`) | 100% en verde |
| Lint Python | `.venv\Scripts\python.exe -m ruff check Api Backend Modulos Tests` | **OK** (`All checks passed!`) | Sin advertencias ni errores |
| Lint UI | `npm.cmd --prefix Ui run lint` | **OK** (`0 warnings, 0 errors`, 21 archivos) | En PowerShell usar `npm.cmd` porque `npm.ps1` esta bloqueado por ExecutionPolicy |
| Typecheck UI | `npm.cmd --prefix Ui run typecheck` | **OK** (`tsc --noEmit`) | Sin errores de tipos |
| Build UI | `npm.cmd --prefix Ui run build` | **OK** (`vite build`, 2.08s) | Genera `Ui/dist/` |

---

## 2. Estado del servidor HTTP y MCP stdio

- **Servidor HTTP (`uvicorn Api.servidor:app --host 127.0.0.1 --port 8765`):**
  - `GET /` -> `200` (1166 bytes, sirve `Ui/dist/index.html`).
  - `GET /api/salud` -> `200` (39 bytes).
- **Servidor MCP por stdio (`.venv\Scripts\python.exe -m Api.mcp_stdio`):**
  - `initialize` -> `RC: 0`, responde `protocolVersion: "2024-11-05"`, `serverInfo: {"name": "map_coding_mcp", "version": "0.1.0"}`.
  - `tools/list` -> lista las 9 herramientas registradas (`analizar_referente`, `generar_app_estructurada`, `auditar_estudio`, `analizar_app_automatico`, `obtener_config_mcp_clientes`, `explorar_proyecto`, `leer_archivo_proyecto`, `editar_archivo_proyecto`, `generar_mapa_proyecto`).
  - `tools/call` (`explorar_proyecto`, `profundidad: 1`) -> `{"ok": true, "raiz": "C:\\Proyectos\\Map_Studio", ...}`.

---

## 3. Inventario FastAPI (`Api/servidor.py`, 1354 lineas)

### Resumen de primitivas FastAPI
- `Depends`: **0 usos**
- `BackgroundTasks`: **0 usos**
- `StreamingResponse`: **0 usos**
- `WebSocket`: **0 usos**
- `FileResponse`: **1 uso** (`GET /api/referentes/capturas/{nombre_archivo}`, L340-351)
- `Request` y `Response`: **2 handlers de proxy** (`proxy_inspector_vivo_puerto` L1288-1313 y `proxy_inspector_vivo_target` L1316-1338, 4 decoradores `@app.api_route`) y los 3 `@app.exception_handler`.
- `HTTPException`: usado en `obtener_captura_referente` (L344, L348, L350) y `_normalizar_alcance_puntaje` (L762).

### Configuracion, middlewares, handlers y estaticos

| Elemento | Configuracion en `Api/servidor.py` | Lineas |
|---|---|---|
| `FastAPI` + `lifespan` | `ciclo_vida` ejecuta `base_datos.inicializar_bd()` al arrancar | L36-47 |
| `TrustedHostMiddleware` | `allowed_hosts=["localhost", "127.0.0.1", "testserver"]` | L50 |
| `CORSMiddleware` | `allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"]`, `allow_credentials=True` | L51-60 |
| `exception_handler(ValueError)` | `400` `{"detail": str(exc)}` | L63-65 |
| `exception_handler(LookupError / FileNotFoundError)` | `404` `{"detail": str(exc)}` | L68-71 |
| `exception_handler(RuntimeError)` | `503` `{"detail": str(exc)}` | L74-76 |
| `StaticFiles` | Monta `Ui/dist` en `/` con `html=True` si existe | L1352-1354 |

### Rutas HTTP (51 rutas explicitas / 53 decoradores + `StaticFiles`)

| # | Metodo(s) | Ruta | Funcion | Entrada (`BaseModel` / Query / Path / Dict) | Primitivas |
|---|---|---|---|---|---|
| 1 | `GET` | `/api/salud` | `obtener_salud` (L252) | — | — |
| 2 | `POST` | `/api/referentes/sembrar-base` | `sembrar_referentes_base_endpoint` (L261) | — | — |
| 3 | `GET` | `/api/referentes` | `obtener_referentes` (L267) | — | — |
| 4 | `POST` (`201`) | `/api/referentes` | `crear_referente` (L273) | `ReferenteEntrada` (L79) | — |
| 5 | `PATCH` | `/api/referentes/{referente_id}` | `actualizar_referente_endpoint` (L321) | Path `referente_id`; `ReferenteActualizarEntrada` (L88) | — |
| 6 | `DELETE` | `/api/referentes/{referente_id}` | `eliminar_referente_endpoint` (L334) | Path `referente_id` | — |
| 7 | `GET` | `/api/referentes/capturas/{nombre_archivo}` | `obtener_captura_referente` (L340) | Path `nombre_archivo` | `FileResponse`, `HTTPException` |
| 8 | `POST` | `/api/referentes/{referente_id}/analizar` | `ejecutar_analisis_referente` (L354) | Path `referente_id` | — |
| 9 | `GET` | `/api/templates-extraidos` | `listar_templates_extraidos_endpoint` (L360) | — | — |
| 10 | `POST` (`201`) | `/api/templates-extraidos` | `crear_template_extraido_endpoint` (L366) | `TemplateExtraidoEntrada` (L94) | — |
| 11 | `POST` (`201`) | `/api/templates-extraidos/extraer` | `extraer_template_endpoint` (L384) | `TemplateExtraerEntrada` (L107) | — |
| 12 | `DELETE` | `/api/templates-extraidos/{template_id}` | `eliminar_template_extraido_endpoint` (L396) | Path `template_id` | — |
| 13 | `POST` | `/api/templates-extraidos/{template_id}/exportar` | `exportar_template_framework_endpoint` (L402) | Path `template_id`; `ExportarFrameworkEntrada` (L114) | — |
| 14 | `GET` | `/api/frontend/tokens` | `obtener_tokens_frontend` (L409) | — | — |
| 15 | `PUT` | `/api/frontend/tokens` | `guardar_tokens_frontend` (L415) | `dict[str, Any]` | — |
| 16 | `POST` | `/api/frontend/tokens/contraste` | `verificar_contraste_frontend` (L422) | `ContrasteWcagEntrada` (L118) | — |
| 17 | `POST` | `/api/frontend/tokens/exportar` | `exportar_tokens_frontend` (L428) | `ExportarTokensEntrada` (L123) | — |
| 18 | `POST` | `/api/frontend/exportar-kit` | `exportar_kit_web_frontend` (L434) | `dict[str, Any]` | — |
| 19 | `POST` | `/api/frontend/diseno-optimo` | `calcular_diseno_optimo_frontend` (L457) | `DisenoOptimoEntrada \| None` (L233) | — |
| 20 | `POST` | `/api/frontend/proponer-frontends` | `proponer_frontends_endpoint` (L470) | `ProponerFrontendsEntrada \| None` (L237) | — |
| 21 | `POST` | `/api/frontend/analizar-aplicacion` | `analizar_aplicacion_frontend` (L644) | `AnalizarAplicacionFrontendEntrada \| None` (L128) | — |
| 22 | `GET` | `/api/frontend/catalogo` | `obtener_catalogo_frontend` (L679) | Query `ruta_app` | — |
| 23 | `POST` | `/api/frontend/catalogo/sincronizar` | `sincronizar_catalogo_frontend` (L685) | `CatalogoRutaEntrada \| None` (L133) | — |
| 24 | `POST` | `/api/frontend/catalogo/validar` | `validar_catalogo_frontend` (L696) | `CatalogoRutaEntrada \| None` (L133) | — |
| 25 | `POST` | `/api/frontend/catalogo/pieza` | `guardar_pieza_catalogo_frontend` (L703) | `CatalogoPiezaEntrada` (L138) | — |
| 26 | `GET` | `/api/documentacion/archivos` | `listar_archivos_documentacion` (L709) | — | — |
| 27 | `GET` | `/api/codigo/referentes-arquitectura` | `listar_referentes_arquitectura_endpoint` (L724) | Query `tipo_proyecto` | — |
| 28 | `GET` | `/api/codigo/estandares-documentacion` | `listar_estandares_documentacion_endpoint` (L734) | — | — |
| 29 | `POST` | `/api/codigo/diagnosticar-estructura` | `diagnosticar_estructura_endpoint` (L740) | `DiagnosticarEstructuraEntrada \| None` (L221) | — |
| 30 | `POST` | `/api/codigo/puntaje-proyecto` | `puntaje_proyecto_endpoint` (L772) | `PuntajeProyectoEntrada \| None` (L226) | `HTTPException` (400) |
| 31 | `GET` | `/api/codigo/referentes-arquitectura/comparar` | `comparar_referentes_arquitectura_endpoint` (L1024) | Query `tipo_proyecto`, `escenario` | — |
| 32 | `POST` (`201`) | `/api/codigo/referentes-arquitectura` | `crear_referente_arquitectura_endpoint` (L1033) | `ReferenteArquitecturaEntrada` (L158) | — |
| 33 | `DELETE` | `/api/codigo/referentes-arquitectura/{ref_id}` | `eliminar_referente_arquitectura_endpoint` (L1052) | Path `ref_id` | — |
| 34 | `GET` | `/api/codigo/arquetipos` | `obtener_arquetipos_codigo` (L1058) | — | — |
| 35 | `POST` | `/api/codigo/generar` | `generar_app_codigo` (L1064) | `GenerarAppEntrada` (L171) | — |
| 36 | `POST` | `/api/codigo/auto-analizar` | `auto_analizar_codigo` (L1075) | `AutoAnalizarEntrada \| None` (L211) | — |
| 37 | `POST` | `/api/codigo/mapa` | `generar_mapa_codigo` (L1082) | `MapaProyectoEntrada \| None` (L215) | — |
| 38 | `POST` | `/api/codigo/explorar` | `explorar_proyecto_codigo` (L1093) | `ExplorarProyectoEntrada \| None` (L201) | — |
| 39 | `POST` | `/api/codigo/leer-archivo` | `leer_archivo_codigo` (L1100) | `LeerArchivoEntrada` (L206) | — |
| 40 | `POST` | `/api/sistema/elegir-carpeta` | `elegir_carpeta_sistema` (`async def`, L1106) | `CarpetaEntrada \| None` (L154) | `asyncio.to_thread` |
| 41 | `POST` | `/api/sistema/validar-carpeta` | `validar_carpeta_sistema` (L1113) | `CarpetaEntrada` (L154) | — |
| 42 | `GET` | `/api/backend/bd` | `inspeccionar_bd_backend` (L1119) | — | — |
| 43 | `GET` | `/api/backend/entorno` | `estado_entorno_backend` (L1125) | — | — |
| 44 | `POST` | `/api/auditoria/ejecutar` | `ejecutar_auditoria` (L1131) | `AuditoriaEntrada \| None` (L178) | — |
| 45 | `POST` | `/api/auditoria/ui` | `ejecutar_auditoria_ui` (L1144) | `AuditoriaUiEntrada \| None` (L190) | — |
| 46 | `GET` | `/api/mcp/herramientas` | `obtener_herramientas_mcp` (L1155) | — | — |
| 47 | `GET` | `/api/mcp/auditoria` | `obtener_auditoria_mcp` (L1161) | Query `limite` | — |
| 48 | `GET` | `/api/mcp/motores` | `listar_motores_mcp_endpoint` (L1167) | — | — |
| 49 | `PATCH` | `/api/mcp/motores/{motor_id}` | `actualizar_motor_mcp_endpoint` (L1173) | Path `motor_id`; `MotorMcpActualizarEntrada` (L150) | — |
| 50 | `POST` | `/api/inspector-vivo/sesion` | `iniciar_sesion_inspector_vivo` (L1230) | `InspectorVivoSesionEntrada` (L243) | — |
| 51a | `GET,POST,PUT,PATCH,DELETE,OPTIONS,HEAD` | `/api/inspector-vivo/proxy/{puerto:int}` | `proxy_inspector_vivo_puerto` (`async def`, L1288) | Path `puerto`; Query `target` | `Request`, `Response` |
| 51b | `GET,POST,PUT,PATCH,DELETE,OPTIONS,HEAD` | `/api/inspector-vivo/proxy/{puerto:int}/{ruta:path}` | `proxy_inspector_vivo_puerto` (`async def`, L1292) | Path `puerto`, `ruta`; Query `target` | `Request`, `Response` |
| 52a | `GET,POST,PUT,PATCH,DELETE,OPTIONS,HEAD` | `/api/inspector-vivo/proxy` | `proxy_inspector_vivo_target` (`async def`, L1316) | Query `target` / `Referer` | `Request`, `Response` |
| 52b | `GET,POST,PUT,PATCH,DELETE,OPTIONS,HEAD` | `/api/inspector-vivo/proxy/{ruta:path}` | `proxy_inspector_vivo_target` (`async def`, L1320) | Path `ruta`; Query `target` / `Referer` | `Request`, `Response` |
| 53 | `POST` | `/api/inspector-vivo/cambios` | `generar_cambios_inspector_vivo` (L1341) | `InspectorVivoCambiosEntrada` (L247) | — |

Nota para Fase 2: hay **26 `BaseModel`** en `Api/servidor.py` (L79-249); ademas `_registrar_herramientas_mcp_estudio()` (L1179-1227) instancia `GenerarAppEntrada`, `AutoAnalizarEntrada`, `MapaProyectoEntrada` y `AuditoriaEntrada`.

---

## 4. Inventario de dependencias (`Backend/requirements.txt`)

| Dependencia | Usada | Donde | Accion recomendada (Fase 1 / Fase 2) |
|---|---|---|---|
| `faster-whisper` | **No** | Solo texto/spec en `Backend/cola_gpu.py:1`, `Modulos/Codigo/explorador.py:156`, `Tests/test_cobertura_modulos.py:168-170`, `Ui/Src/Modulos/Codigo/EntornoBackend.tsx:77` | Quitar en Fase 1 |
| `nvidia-cublas-cu12` | **No** | 0 coincidencias en el repo | Quitar en Fase 1 |
| `nvidia-cudnn-cu12` | **No** | 0 coincidencias en el repo | Quitar en Fase 1 |
| `opencv-python-headless` | **No** | 0 coincidencias en el repo | Quitar en Fase 1 |
| `numpy` | **No** | 0 coincidencias en el repo | Quitar en Fase 1 |
| `pillow` | **No** | 0 coincidencias en el repo | Quitar en Fase 1 |
| `httpx` | **Solo `TestClient`** | Sin `import` directo en codigo producto; usado internamente por `fastapi.testclient.TestClient` en `Tests/test_api.py` y mencionado en plantilla de `generador.py:64` | Quitar en Fase 2 junto con FastAPI |
| `playwright` | **Si** | `Modulos/Auditoria/auditor_ui_externa.py`, `Modulos/Referentes/ingestor.py`, `Modulos/Codigo/explorador.py`, tests | **Conservar** |
| `fastapi` | **Si** | `Api/servidor.py`, `Tests/test_api.py` | Quitar en Fase 2 |
| `uvicorn` | **Si (CLI)** | `Arrancar.bat:20`, `README.md:39,42` | Quitar en Fase 2 |
| `pydantic` | **Si** | `Api/servidor.py` (26 `BaseModel`) | Quitar en Fase 2 |
| `pytest` | **Si** | `Tests/*`, `Modulos/Auditoria/auditor.py` | Conservar (idealmente en `requirements-dev.txt`) |

---

## 5. Inventario de tablas SQL (`Backend/esquema.sql` — 14 tablas)

| Tabla | Usada | Donde | Accion recomendada |
|---|---|---|---|
| `marcas` | **No** | Solo `Backend/esquema.sql:3-9` y asercion de esquema en `Tests/test_api.py:302` | Retirar de `esquema.sql` en Fase 1 (actualizar asercion del test) |
| `plantillas` | **No** | Solo `Backend/esquema.sql:11-19` | Retirar de `esquema.sql` en Fase 1 |
| `piezas` | **No** | Solo `Backend/esquema.sql:21-32` | Retirar de `esquema.sql` en Fase 1 |
| `tareas_flujo` | **No** | `Backend/esquema.sql:58-71` y migracion residual en `Backend/base_datos.py:22,25` | Retirar de `esquema.sql` en Fase 1 |
| `conversaciones_chat` | **No** | Solo `Backend/esquema.sql:73-81` | Retirar de `esquema.sql` en Fase 1 |
| `mensajes_chat` | **No** | Solo `Backend/esquema.sql:83-93` | Retirar de `esquema.sql` en Fase 1 |
| `referencias_redes` | **No** | Solo `Backend/esquema.sql:123-131` (y parametro muerto en `inspector_app.py:234,326`) | Retirar de `esquema.sql` en Fase 1 |
| `referentes_web` | **Si** | `Backend/base_datos.py:27-36`, `Modulos/Referentes/ingestor.py` | Conservar |
| `tendencias_extraidas` | **Si** | `Modulos/Referentes/ingestor.py:518,521` | Conservar |
| `auditoria_herramientas` | **Si** | `Modulos/Mcp/servidor_mcp.py:369,393` | Conservar |
| `templates_extraidos` | **Si** | `Modulos/Referentes/ingestor.py` | Conservar |
| `referentes_arquitectura` | **Si** | `Modulos/Codigo/referentes_arquitectura.py` | Conservar |
| `mapas_proyectos` | **Si** | `Modulos/Codigo/cartografia.py` | Conservar |
| `catalogo_piezas_proyecto` | **Si** | `Modulos/Referentes/catalogo_vivo.py` | Conservar |

---

## 6. Restos de Chat / GPU / Ollama encontrados

- **`Backend/cola_gpu.py`** (completo, L1-68) y **`Backend/configuracion.py`** (`MODELO_REDACCION_DEFECTO` L3, `URL_OLLAMA` L4): solo leidos en `Modulos/Codigo/explorador.py:13,168` (`motor_gpu_activo`), `Tests/test_cobertura_modulos.py:17,150-175`, `Ui/Src/App.tsx:95`, `Ui/Src/Base/tipos.ts:13`, `Ui/Src/Base/api.ts:128`.
- **`Modulos/Mcp/servidor_mcp.py`**: `_NUCLEO_OLLAMA` (L177-187) y `herramientas_para_ollama()` (L327-352), solo probada en `Tests/test_api.py:310,317,377-386`.
- **`Modulos/Auditoria/auditor.py`**: L133 (`"Selector IA duplicado..."` en `_check_cohesion_y_poda`) y L238/292 (`proveedor: str = "ollama"`, `funcion_ia`).
- **`Modulos/Codigo/inspector_app.py`**: L164-190 (`_enriquecer_con_ia` stub muerto + `proveedor="ollama"`, `usar_ia=True`) y L234/326 (`construir_auto_mejora_tres_partes` sin llamadores).
- **`Modulos/Codigo/generador.py`**: L137-205 (`proveedor="ollama"`, `modelo`, `funcion_ia`).
- **`Ui/Src/Modulos/Auditoria/Auditoria.tsx`**: L19,41,59,170-186 (selector de proveedor `ollama` / `gemini` / `claude`).
- **`Ui/Src/Base/preferencias.ts`** y **`Ui/Src/Base/tipos.ts`**: `ProveedorCodigo`, `CLAVE_MODELO_OLLAMA`, `leerModeloOllama`, `guardarModeloOllama`.
- **`Ui/Src/App.tsx`**: L239-247 enlace a `Map_Chat` (`http://127.0.0.1:4317`); L248-256 enlace a `Map_Marketing` (`http://127.0.0.1:8766`).
- **Textos de UX (no logica de chat propio):** `Codigo.tsx:154` y `ComponentesUi.tsx` (`Copiado para Antigravity / Claude / Map_Chat`, `CAMBIOS MAPA`), `MarkdownChat` en `Documentacion.tsx` / `MarkdownDoc.tsx`.

---

## 7. Fronteras y Tests (`Tests/test_arquitectura.py` y `Tests/test_api.py`)

- **`Tests/test_arquitectura.py` (94 lineas):** descubre submodulos de `Modulos/` **dinamicamente** via `rglob` (no tiene lista fija), valida AST de imports (`Backend/` aislado, cero imports cruzados entre `Modulos/*`, `Ui/Src/Base/` aislado), prohibe `utils/helpers/common/misc` y ejecuta `auditor_ui_externa.auditar_ui_proyecto(RAIZ)`.
- **`Tests/test_api.py` (1422 lineas):** usa `with TestClient(app) as cliente:` (`fastapi.testclient.TestClient`, `Host: testserver`) en 19 de 25 tests; los otros 6 llaman directamente a `Modulos/`.

---

## 8. Decisiones pendientes para el usuario (Supuestos S1-S3)

Antes de iniciar la **Fase 1**, confirma por favor:
1. **S1:** ¿Confirmas que Map_Coding **nunca** llama a un modelo ni guarda claves de modelos (es solo visor + memoria/sensores/verificador por MCP)?
2. **S2:** ¿Confirmas retirar `Map_Chat` como dependencia y quitar su enlace de la barra lateral en `Ui/Src/App.tsx` (dejando `Map_Marketing`), asi como retirar `Backend/cola_gpu.py`, `herramientas_para_ollama()`, las dependencias sin uso (`faster-whisper`, `nvidia-*`, `opencv-python-headless`, `numpy`, `pillow`) y las 7 tablas muertas de `Backend/esquema.sql` (`marcas`, `plantillas`, `piezas`, `tareas_flujo`, `conversaciones_chat`, `mensajes_chat`, `referencias_redes`)?
3. **S3:** ¿Confirmas que el visor HTTP y el servidor MCP por `stdio` compartan estado mediante **SQLite (modo WAL)** en `Datos/map_studio.db`?
