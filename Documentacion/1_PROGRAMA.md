# 1. Programa y Arquitectura de Map_Coding

## Vision general
**Map_Coding** (evolucion especializada de `Map_Studio` / `Map_editor`) es el pilar de **Documentacion, Front y Back** de la familia Maps (`Map_Coding` + `Map_Marketing`). Opera de forma autocontenida en Windows/Linux con un servidor HTTP en libreria estandar de Python (`ThreadingHTTPServer` en `Api/servidor.py`), almacenamiento SQLite (`Datos/map_studio.db`), CLI global `mapcoding` (`Api/cli.py`, `python -m Api.cli`) con estado local por proyecto en `.map/` y una interfaz React 19 + TypeScript + Vite (`Ui/`).

El modulo de Diseno/Multimedia/Publicacion (`Map_Marketing`, `http://127.0.0.1:8766`) vive en su repositorio especializado y se enlaza desde la barra lateral.

## Arquitectura modular y fronteras
Flujo unidireccional estricto:
- `Api/` -> `Modulos/` -> `Backend/`
- `Ui/` -> `Api/` (via HTTP/JSON en `http://127.0.0.1:8765`)

Reglas obligatorias:
1. `Backend/` contiene rutas unicas, esquema SQL, conexion SQLite y configuracion compartida. Nunca importa `Modulos/`, `Api/` ni `Ui/`.
2. Los paquetes dentro de `Modulos/` (`Auditoria`, `Codigo`, `Estilos`, `Mapa`, `Mundo`, `Referentes`) nunca se importan entre si. Todo estado o utilidad compartida vive en `Backend/`.
3. Identificadores, archivos, funciones, tablas SQL y rutas en espanol sin tildes.
4. Carpetas principales en `PascalCase`; archivos Python/SQL en `minusculas`.

## Espacios de la interfaz (`Ui/Src/App.tsx`)
Organizados en `ELEMENTOS_NAV` (3 espacios enfocados, vigilados por `cohesion_y_poda` con `MAX_VISTAS_NAV = 7`):

1. **Visor Front** (`front`, vista inicial por defecto): unifica `MapaVisual` (app en vivo, marcado `#n`, comentarios de revision sobre elementos o pantalla completa, previsualizacion de propuestas visuales, catalogo de objetos y Sello de originalidad) junto con pestanas de `Referentes visuales` y `Paleta y contraste` (`TokensUi` + WCAG 2.1).
2. **Grafo Back** (`back`): grafo visual SVG interactivo de dependencias e impacto (`GrafoImpactoPanel.tsx`, `GET /api/codigo/grafo-impacto` y `POST /api/codigo/mapa`) con capas `front`, `api`, `modulo` y `sql`, `ReferentesArquitectura` (comparador visual de arquetipos) y `EntornoBackend` (inspector SQLite, auditor de BD unica/duplicados/huerfanas/plan de poda y fusion, optimizador SQLite con respaldo `.bak`, Limpiador de API para endpoints internos, SDKs sin uso, variables de entorno y APIs externas dispersas, referencias de buenas practicas y diagnostico tecnico del entorno).
3. **Docs y Archivos** (`documentacion`): unifica la documentacion viva (`Documentacion.tsx` con estandares y `1_PROGRAMA.md`), el grafo visual SVG documental y de archivos (`GrafoDocumentalPanel.tsx`, `GET /api/codigo/grafo-documental` y CLI `codigo grafo-docs`), el arbol visual de archivos y diagnostico de organizacion de carpetas (`ExploradorCodigoPanel.tsx`), y la memoria de decisiones, hallazgos y propuestas (`Mundo.tsx` + `PropuestasPisaPanel.tsx`).

## Integracion con Map_Marketing y clientes IA
- En la barra lateral se incluye un enlace rapido con `target="_blank"` a **Map_Marketing** (`http://127.0.0.1:8766`).
- Las acciones de **Copiar contexto para IA** (Cartografia, Catalogo vivo y alcance `/swarm`) y **Copiar CAMBIOS MAPA para IA** (Inspector visual en vivo) copian el bloque estructurado al portapapeles para pegarlo directamente en **Antigravity** o **Claude**.
- Los agentes de IA (Claude Code, Antigravity, Gemini CLI) operan `Map_Coding` con el CLI global `mapcoding` desde su terminal: grupos `init`, `estilos`, `front`, `codigo`, `auditoria`, `mapa`, `mundo`, `experimento` y `sprint`, todos con `--json` y codigo de salida `0`/`1`. Las skills de `skills/` les dicen que comandos correr; `mapcoding sprint hecho` es la puerta determinista que aprueba o rechaza un trabajo. `Map_Coding` nunca llama a un modelo por su cuenta.

## Inventario detallado de pantallas y botones
- **Barra lateral (`Ui/Src/App.tsx`):**
  - Navegacion principal (3 espacios): `Visor Front`, `Grafo Back`, `Docs y Archivos`.
  - Enlaces externos (`Familia Maps`): `Map_Marketing` (`http://127.0.0.1:8766`).
  - Pie lateral: estado del servidor (`Conectado` / `Sin conexión`) y selector de tema (`Grafito`, `Negro`, `Esmeralda`, `Púrpura`).
  - Cabecera superior: boton `Actualizar`.
- **1. Visor Front (`Ui/Src/Modulos/Mapa/MapaVisual.tsx` + `Referentes/` + `Frontend/TokensUi.tsx`):**
  - Sub-pestanas: `App en vivo y Propuestas`, `Referentes visuales`, `Paleta y contraste`.
  - En `App en vivo y Propuestas`: modos `App en vivo`, `Objetos visuales`, `Relaciones (Codigo)`; acciones `Elegir carpeta`, `Indexar proyecto`, `Conectar en vivo`, `Marcar #n`, `+ Comentar pantalla`, `Comparar Antes/Despues`, `Evaluar Sello` (`POST /api/auditoria/sello`), `Abrir propuesta`, comparativa (`Antes vs Despues`, `Antes (En vivo)`, `Despues (Propuesta)`), `Volver a la app`, `Copiar CAMBIOS MAPA` y `Copiar CONTEXTO MAPA`.
  - En `Referentes visuales`: cargar referentes base, registrar referente, `Analizar`, marcar favorito y eliminar.
  - En `Paleta y contraste`: editar tokens, verificar contraste WCAG AA/AAA, interpolar diseno optimo (`POST /api/frontend/diseno-optimo`) y exportar CSS/Tailwind.
- **2. Grafo Back (`Ui/Src/Modulos/Codigo/GrafoImpactoPanel.tsx` + `ReferentesArquitectura.tsx` + `EntornoBackend.tsx`):**
  - Sub-pestanas: `Grafo de impacto`, `Arquitecturas de referencia`, `Entorno y Base de Datos`.
  - En `Grafo de impacto`: selector de carpeta, `Cargar grafo` (`GET /api/codigo/grafo-impacto` y `POST /api/codigo/mapa`), filtro por capa (`front`, `api`, `modulo`, `sql`), busqueda, zoom, seleccion interactiva de nodo en SVG con resaltado de impacto transitivo y boton `Copiar para IA`.
  - En `Arquitecturas de referencia`: listar, filtrar, comparar escenarios y registrar referentes.
  - En `Entorno y Base de Datos`: inspeccionar tablas SQLite, auditar bases de datos (`GET /api/backend/bd/auditar` y CLI `codigo bd-auditar`) verificando BD unica, tablas duplicadas/huerfanas, plan de poda/fusion y referencias de buenas practicas, optimizar SQLite en dry-run o con respaldo `.bak` (`POST /api/backend/bd/optimizar` y CLI `codigo bd-optimizar`), **Limpiador de API** (`Analizar APIs` via `GET /api/codigo/limpiar-api` / CLI `codigo limpiar-api` y `Copiar plan para IA` para rutas duplicadas/huerfanas/rotas/legacy, SDKs y variables sin uso y APIs externas dispersas), y diagnostico tecnico del entorno local.
- **3. Docs y Archivos (`Ui/Src/Modulos/Documentacion/Documentacion.tsx` + `Codigo/GrafoDocumentalPanel.tsx` + `Codigo/ExploradorCodigoPanel.tsx` + `Mundo/Mundo.tsx`):**
  - Sub-pestanas: `Documentación viva`, `Grafo Docs y Archivos`, `Árbol y Carpetas`, `Decisiones y Propuestas`.
  - En `Documentación viva`: `Referencias documentales` (copiar plantilla) y `Manual vivo (1_PROGRAMA.md y ADRs)` con selector de archivo `.md` y `Recargar`.
  - En `Grafo Docs y Archivos`: selector de carpeta, `Cargar grafo` (`GET /api/codigo/grafo-documental`), selector de modo (`Grafo Documental` | `Grafo de Archivos`), busqueda, zoom, seleccion interactiva de nodo en SVG con detalle lateral de conexiones/peso/propuestas y boton `Copiar resumen para IA`.
  - En `Árbol y Carpetas`: `Cargar árbol` (`POST /api/codigo/explorar`), visor de codigo en solo lectura, `Diagnosticar carpetas` (`POST /api/codigo/diagnosticar-estructura`) y `Indexar / Mapear`.
  - En `Decisiones y Propuestas`: memoria persistente del proyecto (`Referentes`, `Documentos`, `Hallazgos`, `Decisiones`, `Propuestas` y `Propuestas PISA` con `Aprobar`/`Rechazar` y `Copiar decisiones para IA`).

## Seguridad y convenciones
- Defensa DNS rebinding y CSRF local: validacion manual de cabeceras `Host`, `Origin` y `Sec-Fetch-Site` en `Api/servidor.py` restringida a `localhost` y `127.0.0.1`.
- Errores globales en `Api/servidor.py`: `ValueError` -> 400, `LookupError`/`FileNotFoundError` -> 404, `RuntimeError` -> 503.
- El explorador y editor bloquean path traversal y archivos sensibles (`.env`, `.db`, claves).
- **Raiz limpia obligatoria:** en la raiz del repositorio solo queda lo estrictamente necesario para GitHub/herramientas (`README.md`, `AGENTS.md`, `LICENSE`, `pyproject.toml`, `.gitignore`, `.dockerignore`, `.env.example`, `Dockerfile`, `llms.txt`, `perfil_pisa.json`) y el lanzador `.exe` (`Abrir Map_Coding.exe`, `Arrancar.bat`); todo lo demas se organiza en carpetas (`Scripts/`, `Documentacion/`, `Datos/`).
