# Map_Coding

Pilar de **Documentacion, Front y Back** de la familia Maps (evolucion especializada de `Map_Studio` / `Map_editor`).

Stack: Python (servidor HTTP de libreria estandar en `Api/servidor.py`), SQLite (`Datos/map_coding.db`, esquema en `Backend/esquema.sql`), servidor MCP (`Modulos/Mcp/servidor_mcp.py`) y React 19 / TypeScript / Vite (`Ui/`).

## Familia Maps

- **Map_Coding** (este repositorio): Documentacion viva, Auto-Auditoria, Sello de originalidad, Mundo del proyecto, Referentes web, Templates multi-framework, Design Tokens WCAG, Inspector visual en vivo (`CAMBIOS MAPA`), Catalogo vivo, Cartografia Front-API-Back-SQL y servidor MCP.
- **Map_Marketing** (`http://127.0.0.1:8766`): Tendencias, Estudio Visual IA, Lienzo grafico, Clips verticales, Kanban y Publicacion.

## Vision general

La interfaz consolida 6 espacios principales en `Ui/Src/App.tsx` (`ELEMENTOS_NAV`):

1. **Mapa Visual** (`mapa`, vista inicial por defecto): lienzo vivo, catalogo de objetos visuales, evaluacion de Sello y relaciones front-back-SQL.
2. **Documentacion** (`documentacion`): visor vivo de los `.md` en la raiz de `Documentacion/`, estandares documentales y referencias.
3. **Front** (`front`): referentes web (carpeta local, Git, URL publica con Playwright), templates extraidas exportables a HTML/CSS, React, Vue y Svelte, Design Tokens con verificador WCAG 2.1, Componentes UI (Playground, **Inspector visual en vivo** mediante proxy `localhost` mismo-origen con marcadores `#n` y copia de `CAMBIOS MAPA`, y **Catalogo vivo** sincronizado por hash) y constructor de landings.
4. **Back** (`back`): comparador de referentes de arquitectura e inspector de entorno y base de datos SQLite.
5. **Analisis** (`analisis`): diagnostico unificado con Scorecard 0-100, Auto-Auditoria y auditoria tecnica de UI (`Auditoria.tsx`), Cartografia/generacion/diagnostico (`Codigo.tsx`), Examen PISA y propuestas de Frontend.
6. **Mundo** (`mundo`): memoria persistente del proyecto en SQLite (referentes, documentos, hallazgos, decisiones y propuestas).

## Arquitectura

Flujo unidireccional estricto: `Api/ -> Modulos/ -> Backend/` y `Ui/ -> Api/` (HTTP/JSON en `127.0.0.1:8765`).

- `Backend/`: rutas, SQLite en modo WAL, validacion, colores, formatos y configuracion. Nunca importa `Modulos/`, `Api/` ni `Ui/`.
- `Modulos/`: paquetes independientes que no se importan entre si (`Auditoria`, `Codigo`, `Mapa`, `Mcp`, `Mundo`, `Referentes`).
- Carpetas genericas prohibidas: `utils`, `helpers`, `common`, `misc`.

Las fronteras se validan en `Tests/test_arquitectura.py`. Detalle completo en [Documentacion/1_PROGRAMA.md](Documentacion/1_PROGRAMA.md).

## Instalacion y ejecucion

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r Backend/requirements.txt -r Backend/requirements-dev.txt
cd Ui && npm ci
```

- **Desarrollo**: `Arrancar.bat` (levanta `python -m Api.servidor` en `8765` y Vite en `5173` con proxy `/api`).
- **Manual**:
  ```
  .venv\Scripts\python.exe -m Api.servidor
  cd Ui && npm run dev
  ```
- **MCP por stdio**: `.venv\Scripts\python.exe -m Api.mcp_stdio` (19 herramientas registradas para Antigravity, Claude o Gemini CLI; activa el indicador `"IA conectada"` en el visor).

## Analisis de proyectos (Mapa)

Sin instalar Map_editor en el proyecto analizado:
`python -m Modulos.Mapa RAIZ {indice|usos|capas|disco|paridad|paridad-back|duplicados|css-muerto|bd|verificar} [argumento] [--solo-back]`.
`Modulos/Mapa/motor.py` es copia adaptada de `mapa.py` de Map_editor. Suma `auditar` y `proporciones --url`; `actualizar`, `validar`, `cambios` y `revisado` los reemplaza el Catalogo vivo de la UI (sincronizado por hash).

## Verificacion y pruebas

```
.venv\Scripts\python.exe -m ruff check Api Backend Modulos Tests
.venv\Scripts\python.exe -m compileall -q Api Backend Modulos
.venv\Scripts\python.exe -m pytest --cov --cov-report=term-missing
cd Ui && npm run lint && npm run typecheck && npm run build
```

## Estructura

```
Api/            Servidor HTTP (libreria estandar), rutas HTTP y MCP stdio
Backend/        Nucleo: rutas, SQLite, configuracion
Modulos/        Auditoria (incl. Sello), Codigo, Mapa, Mcp, Mundo, Referentes
Documentacion/  Documentacion del programa
Tests/          Pruebas y validacion de arquitectura
Ui/             React + TypeScript + Vite (Mapa, Documentacion, Front, Back, Analisis, Mundo)
Datos/          Datos locales (no versionar)
```
