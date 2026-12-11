# 1. Programa y Arquitectura de Map_Coding

## Vision general
**Map_Coding** (evolucion especializada de `Map_Studio` / `Map_editor`) es el pilar de **Documentacion, Front y Back** de la familia Maps (`Map_Coding` + `Map_Marketing`). Opera de forma autocontenida en Windows/Linux con un servidor HTTP en libreria estandar de Python (`ThreadingHTTPServer` en `Api/servidor.py`), almacenamiento SQLite (`Datos/map_studio.db`), servidor MCP por stdio (`python -m Api.mcp_stdio`) y una interfaz React 19 + TypeScript + Vite (`Ui/`).

El modulo de Diseno/Multimedia/Publicacion (`Map_Marketing`, `http://127.0.0.1:8766`) vive en su repositorio especializado y se enlaza desde la barra lateral.

## Arquitectura modular y fronteras
Flujo unidireccional estricto:
- `Api/` -> `Modulos/` -> `Backend/`
- `Ui/` -> `Api/` (via HTTP/JSON en `http://127.0.0.1:8765`)

Reglas obligatorias:
1. `Backend/` contiene rutas unicas, esquema SQL, conexion SQLite y configuracion compartida. Nunca importa `Modulos/`, `Api/` ni `Ui/`.
2. Los paquetes dentro de `Modulos/` (`Auditoria`, `Codigo`, `Mapa`, `Mcp`, `Mundo`, `Referentes`) nunca se importan entre si. Todo estado o utilidad compartida vive en `Backend/`.
3. Identificadores, archivos, funciones, tablas SQL y rutas en espanol sin tildes.
4. Carpetas principales en `PascalCase`; archivos Python/SQL en `minusculas`.

## Espacios de la interfaz (`Ui/Src/App.tsx`)
Organizados en `ELEMENTOS_NAV` (vigilados por `cohesion_y_poda` con `MAX_VISTAS_NAV = 7`):

1. **Mapa Visual** (`mapa`, vista inicial por defecto): lienzo vivo, catalogo de objetos visuales y relaciones front-back-SQL.
2. **Documentacion** (`documentacion`): visor vivo de los archivos `.md` en `Documentacion/`, pestana de Auto-Auditoria + Auditoria tecnica de UI (propia o externa), estandares de documentacion (`AGENTS.md`, `Diataxis`, `ADR`, `arc42`, `SKILL.md`, `llms.txt`) y referencias estandar.
3. **Front** (`front`): pestanas `referentes` (carpeta local, Git, URL publica con Playwright y etiqueta `contexto_app`), `templates` (extraccion y exportacion a HTML/CSS, React, Vue y Svelte), `tokens` (Design Tokens + verificador WCAG 2.1 + interpolacion de diseno optimo por contexto + exportacion CSS/Tailwind), `componentes` (Playground, Inspector visual en vivo con proxy localhost + copia de `CAMBIOS MAPA` al portapapeles, y Catalogo vivo sincronizado por hash con los archivos origen) y `landings`.
4. **Back** (`back`): pestanas `arquitecturas` (referentes en tarjetas incluyendo Screaming, VSA y FSD + comparador) y `entorno` (diagnostico tecnico + inspector SQLite).
5. **Analisis** (`analisis`): diagnostico unificado con Scorecard 0-100 (ejes Documentación y Estructura, Front, Back, Seguridad OWASP y Originalidad / Sello), Examen PISA y propuestas de Frontend.
6. **Mundo** (`mundo`): memoria persistente del proyecto en SQLite con tarjetas de conteo, modo solo lectura cuando no hay IA conectada y 5 pestanas (`Referentes`, `Documentos`, `Hallazgos`, `Decisiones`, `Propuestas`).

## Integracion con Map_Marketing y clientes IA
- En la barra lateral se incluye un enlace rapido con `target="_blank"` a **Map_Marketing** (`http://127.0.0.1:8766`).
- Las acciones de **Copiar contexto para IA** (Cartografia, Catalogo vivo y alcance `/swarm`) y **Copiar CAMBIOS MAPA para IA** (Inspector visual en vivo) copian el bloque estructurado al portapapeles para pegarlo directamente en **Antigravity** o **Claude**.
- El servidor MCP (`Modulos/Mcp/servidor_mcp.py`, entrypoint `python -m Api.mcp_stdio`) expone 22 herramientas de `Map_Coding` (incluyendo `analizar_referente`, `generar_app_estructurada`, `auditar_estudio`, `analizar_app_automatico`, `obtener_config_mcp_clientes`, `explorar_proyecto`, `leer_archivo_proyecto`, `editar_archivo_proyecto`, `generar_mapa_proyecto`, herramientas de `mundo_*`, `sello_*`, `pantalla_proponer` y `conservar_*`).

## Inventario detallado de pantallas y botones
- **Barra lateral (`Ui/Src/App.tsx`):**
  - Navegacion principal: `Mapa Visual`, `Documentación`, `Front`, `Back`, `Análisis`, `Mundo`.
  - Enlaces externos (`Familia Maps`): `Map_Marketing` (`http://127.0.0.1:8766`).
  - Pie lateral: estado del servidor (`Conectado` / `Sin conexión`), indicador de estado IA (`IA conectada: <cliente>` / `Sin IA, modo visor`) y selector de tema (`Grafito`, `Negro`, `Esmeralda`, `Púrpura`).
  - Cabecera superior: boton `Actualizar`.
- **1. Mapa Visual (`Ui/Src/Modulos/Mapa/MapaVisual.tsx`):**
  - Modos de lienzo: `Vista en vivo`, `Objetos visuales`, `Relaciones (Codigo)`.
  - Acciones: `Elegir carpeta`, `Actualizar mapa`, `Conectar en vivo`, `Marcar #n`, `Evaluar Sello` (`POST /api/auditoria/sello`, visible tambien en modo visor sin IA, con tarjeta de puntaje 0-100, desglose `piso`/`reflejo`/`acabado` y hallazgos clicables `archivo:linea`), `Abrir propuesta` (previsualiza en el lienzo una propuesta guardada en `mundo_propuestas` dentro de un iframe aislado), `Volver a la app` (cierra la previsualizacion de la propuesta activa y regresa al lienzo del mapa), `Copiar CAMBIOS MAPA` y `Copiar CONTEXTO MAPA`.
- **2. Documentación (`Ui/Src/Modulos/Documentacion/Documentacion.tsx` + `Auditoria.tsx`):**
  - Sub-pestanas: `Manual del programa`, `Auto-Auditoría`, `Referencias`.
  - Acciones: selector de archivo `.md`, boton `Recargar`, y en Auto-Auditoría boton `Ejecutar auditoria` (checks de pytest, fronteras, SQLite, `cohesion_y_poda`, build UI y auditoria profunda opcional).
- **3. Front (`Ui/Src/Modulos/Frontend/` + `Referentes/`):**
  - Sub-pestanas: `Referencias externas · Web`, `Templates extraídas`, `Design Tokens y WCAG`, `Componentes UI`, `Landings`.
  - En `Referencias externas · Web`: registrar referente, `Analizar`, guardar/etiquetar.
  - En `Templates extraídas`: extraer desde URL/carpeta, exportar a HTML/React/Vue/Svelte, eliminar.
  - En `Design Tokens y WCAG`: editar tokens, verificar contraste WCAG AA/AAA, interpolar diseno optimo (`POST /api/frontend/diseno-optimo`), exportar CSS/Tailwind.
  - En `Componentes UI`: `Playground`, `Inspector en vivo` (`Iniciar sesión`, `Copiar CAMBIOS MAPA para IA`), `Catálogo vivo` (`Sincronizar`, `Validar`, `Editar snapshot`, `Copiar contexto para IA`).
- **4. Back (`Ui/Src/Modulos/Codigo/`):**
  - Sub-pestanas: `Proyectos y Código`, `Referencias externas · Arquitecturas`, `Entorno y Base de Datos`.
  - En `Proyectos y Código`: `Generar app` (con bloqueo en modo visor y boton `Copiar configuracion MCP` si no hay IA conectada), `Auto-analizar` (`Copiar alcance /swarm para IA`), `Explorar`, `Generar Mapa` (`Copiar contexto para IA`), `Diagnosticar estructura` (`POST /api/codigo/diagnosticar-estructura`) (ahora con **medicion de carpetas**: archivos, peso y profundidad por carpeta, archivos sueltos en la raiz, familias de carpetas duplicadas como `docs/` y `Documentacion/`, carpetas sin referencias o vacias y archivos pesados; descuenta puntos del eje de estructura) y `Scorecard` (`POST /api/codigo/puntaje-proyecto` con ejes `back`, `front`, `documentacion_y_estructura`).
  - En `Referencias externas · Arquitecturas`: listar, filtrar, comparar escenarios y registrar referentes.
  - En `Entorno y Base de Datos`: inspeccionar tablas SQLite, variables de entorno y probar endpoints locales.
- **5. Análisis (`Ui/Src/Modulos/Analisis/Analisis.tsx`):**
  - Scorecard 0-100 (`POST /api/codigo/puntaje-proyecto`): tarjetas de `Puntaje Global`, `Documentación y Estructura`, `Front`, `Back`, `Seguridad (OWASP)` y el cuarto eje `Originalidad (Sello)` con desglose por nivel (`piso`, `reflejo`, `acabado`) y lista de hallazgos (`id`, `nivel`, `archivo:linea`, `como_arreglar`).
  - Examen PISA y propuestas de Frontend interactivas.
- **6. Mundo (`Ui/Src/Modulos/Mundo/Mundo.tsx`):**
  - Sub-pestanas: `Referentes`, `Documentos`, `Hallazgos`, `Decisiones`, `Propuestas` y `Propuestas PISA` (`Ui/Src/Modulos/Mundo/PropuestasPisaPanel.tsx`).
  - Tarjetas de resumen: `Referentes`, `Documentos`, `Hallazgos abiertos`, `Decisiones`, `Propuestas`.
  - Banner informativo de modo solo lectura (`BloqueoModoIa`) cuando no hay IA conectada, manteniendo visibles las pestanas y registros guardados.
  - Acciones: boton `Actualizar` (`GET /api/mundo/resumen` y `GET /api/mundo/{tipo}`) y boton `Eliminar` con confirmacion inline (`DELETE /api/mundo/{tipo}/{id}`).
  - Pestana `Propuestas PISA` (`GET /api/pisa/propuestas`): botones `Actualizar propuestas`, `Aprobar`/`Rechazar` por propuesta (solo marcan en pantalla) y `Copiar decisiones para IA`, que copia el texto con ids, huellas y decisiones para pegarlo en el chat; la IA aplica con `pisa_propuestas_aplicar` y borra la propuesta.

## Seguridad y convenciones
- Defensa DNS rebinding y CSRF local: validacion manual de cabeceras `Host`, `Origin` y `Sec-Fetch-Site` en `Api/servidor.py` restringida a `localhost` y `127.0.0.1`.
- Errores globales en `Api/servidor.py`: `ValueError` -> 400, `LookupError`/`FileNotFoundError` -> 404, `RuntimeError` -> 503.
- El explorador y editor bloquean path traversal y archivos sensibles (`.env`, `.db`, claves).
