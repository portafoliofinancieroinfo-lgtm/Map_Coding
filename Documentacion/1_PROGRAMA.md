# 1. Programa y Arquitectura de Map_Coding

## Vision general
**Map_Coding** (evolucion especializada de `Map_Studio` / `Map_editor`) es el pilar de **Documentacion, Front y Back** de la familia Maps (`Map_Coding` + `Map_Chat` + `Map_Marketing`). Opera de forma autocontenida en Windows/Linux con un backend modular en Python/FastAPI (`Api/servidor.py`), almacenamiento SQLite (`Datos/map_studio.db`), servidor MCP por stdio (`python -m Api.mcp_stdio`) y una interfaz React 19 + TypeScript + Vite (`Ui/`).

Los modulos de Chat agentico (`Map_Chat`, `http://127.0.0.1:4317`) y de Diseno/Multimedia/Publicacion (`Map_Marketing`, `http://127.0.0.1:8766`) viven en sus repositorios especializados y se enlazan desde la barra lateral.

## Arquitectura modular y fronteras
Flujo unidireccional estricto:
- `Api/` -> `Modulos/` -> `Backend/`
- `Ui/` -> `Api/` (via HTTP/JSON en `http://127.0.0.1:8765`)

Reglas obligatorias:
1. `Backend/` contiene rutas unicas, esquema SQL, conexion SQLite y configuracion compartida. Nunca importa `Modulos/`, `Api/` ni `Ui/`.
2. Los paquetes dentro de `Modulos/` (`Auditoria`, `Codigo`, `Mcp`, `Referentes`) nunca se importan entre si. Todo estado o utilidad compartida vive en `Backend/`.
3. Identificadores, archivos, funciones, tablas SQL y rutas en espanol sin tildes.
4. Carpetas principales en `PascalCase`; archivos Python/SQL en `minusculas`.

## Espacios de la interfaz (`Ui/Src/App.tsx`)
Consolidados en exactamente **3 espacios principales** en `ELEMENTOS_NAV` (vigilados por `cohesion_y_poda` con `MAX_VISTAS_NAV = 7`):

1. **Documentacion** (`documentacion`, vista inicial por defecto): visor vivo de los archivos `.md` en `Documentacion/`, pestana de Auto-Auditoria + Auditoria tecnica de UI (propia o externa), estandares de documentacion (`AGENTS.md`, `Diataxis`, `ADR`, `arc42`, `SKILL.md`, `llms.txt`) y referencias estandar.
2. **Front** (`front`): pestanas `referentes` (carpeta local, Git, URL publica con Playwright y etiqueta `contexto_app`), `templates` (extraccion y exportacion a HTML/CSS, React, Vue y Svelte), `tokens` (Design Tokens + verificador WCAG 2.1 + interpolacion de diseno optimo por contexto + exportacion CSS/Tailwind), `componentes` (Playground, Inspector visual en vivo con proxy localhost + copia de `CAMBIOS MAPA` al portapapeles, y Catalogo vivo sincronizado por hash con los archivos origen) y `landings`.
3. **Back** (`back`): pestanas `proyectos` (generador determinista de apps por arquetipo, auto-analisis, explorador en solo lectura, Cartografia Front-API-Back-SQL cacheada en SQLite, diagnostico de estructura y Scorecard unificado `back` + `front` + `documentacion_y_estructura`), `arquitecturas` (referentes en tarjetas incluyendo Screaming, VSA y FSD + comparador) y `entorno` (diagnostico tecnico + inspector SQLite).

## Integracion con Map_Chat y Map_Marketing
- En la barra lateral se incluyen enlaces rapidos con `target="_blank"` a **Map_Chat** (`http://127.0.0.1:4317`) y **Map_Marketing** (`http://127.0.0.1:8766`).
- Las acciones de **Copiar contexto para IA** (Cartografia, Catalogo vivo y alcance `/swarm`) y **Copiar CAMBIOS MAPA para IA** (Inspector visual en vivo) copian el bloque estructurado al portapapeles para pegarlo directamente en **Antigravity**, **Claude** o **Map_Chat**.
- El servidor MCP (`Modulos/Mcp/servidor_mcp.py`, entrypoint `python -m Api.mcp_stdio`) expone las 9 herramientas de `Map_Coding`: `analizar_referente`, `generar_app_estructurada`, `auditar_estudio`, `analizar_app_automatico`, `obtener_config_mcp_clientes`, `explorar_proyecto`, `leer_archivo_proyecto`, `editar_archivo_proyecto` y `generar_mapa_proyecto`.

## Inventario detallado de pantallas y botones
- **Barra lateral (`Ui/Src/App.tsx`):**
  - Navegacion principal: `Documentación`, `Front`, `Back`.
  - Enlaces externos (`Familia Maps`): `Map_Chat` (`http://127.0.0.1:4317`), `Map_Marketing` (`http://127.0.0.1:8766`).
  - Pie lateral: estado del servidor (`Conectado` / `Sin conexión`) y selector de tema (`Grafito`, `Negro`, `Esmeralda`, `Púrpura`).
  - Cabecera superior: boton `Actualizar`.
- **1. Documentación (`Ui/Src/Modulos/Documentacion/Documentacion.tsx` + `Auditoria.tsx`):**
  - Sub-pestanas: `Manual del programa`, `Auto-Auditoría`, `Referencias`.
  - Acciones: selector de archivo `.md`, boton `Recargar`, y en Auto-Auditoría boton `Ejecutar auditoria` (checks de pytest, fronteras, SQLite, `cohesion_y_poda`, build UI y auditoria profunda opcional).
- **2. Front (`Ui/Src/Modulos/Frontend/` + `Referentes/`):**
  - Sub-pestanas: `Referencias externas · Web`, `Templates extraídas`, `Design Tokens y WCAG`, `Componentes UI`, `Landings`.
  - En `Referencias externas · Web`: registrar referente, `Analizar`, guardar/etiquetar.
  - En `Templates extraídas`: extraer desde URL/carpeta, exportar a HTML/React/Vue/Svelte, eliminar.
  - En `Design Tokens y WCAG`: editar tokens, verificar contraste WCAG AA/AAA, interpolar diseno optimo (`POST /api/frontend/diseno-optimo`), exportar CSS/Tailwind.
  - En `Componentes UI`: `Playground`, `Inspector en vivo` (`Iniciar sesión`, `Copiar CAMBIOS MAPA para IA`), `Catálogo vivo` (`Sincronizar`, `Validar`, `Editar snapshot`, `Copiar contexto para IA`).
- **3. Back (`Ui/Src/Modulos/Codigo/`):**
  - Sub-pestanas: `Proyectos y Código`, `Referencias externas · Arquitecturas`, `Entorno y Base de Datos`.
  - En `Proyectos y Código`: `Generar app`, `Auto-analizar` (`Copiar alcance /swarm para IA`), `Explorar`, `Generar Mapa` (`Copiar contexto para IA`), `Diagnosticar estructura` (`POST /api/codigo/diagnosticar-estructura`) y `Scorecard` (`POST /api/codigo/puntaje-proyecto` con ejes `back`, `front`, `documentacion_y_estructura`).
  - En `Referencias externas · Arquitecturas`: listar, filtrar, comparar escenarios y registrar referentes.
  - En `Entorno y Base de Datos`: inspeccionar tablas SQLite, variables de entorno y probar endpoints locales.

## Seguridad y convenciones
- Defensa DNS rebinding: `TrustedHostMiddleware` restringido a `localhost`, `127.0.0.1` y `testserver`.
- Errores globales en `Api/servidor.py`: `ValueError` -> 400, `LookupError`/`FileNotFoundError` -> 404, `RuntimeError` -> 503.
- El explorador y editor bloquean path traversal y archivos sensibles (`.env`, `.db`, claves).
