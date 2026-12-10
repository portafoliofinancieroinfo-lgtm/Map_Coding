# Map_Coding

Pilar de **Documentacion, Front y Back** de la familia Maps (evolucion especializada de `Map_Studio` / `Map_editor`).

Stack: Python (servidor HTTP de libreria estandar en `Api/servidor.py`), SQLite (`Datos/map_studio.db`, esquema en `Backend/esquema.sql`), servidor MCP (`Modulos/Mcp/servidor_mcp.py`) y React 19 / TypeScript / Vite (`Ui/`).

## Familia Maps

- **Map_Coding** (este repositorio): Documentacion viva, Auto-Auditoria, Sello de originalidad, Mundo del proyecto, Referentes web, Templates multi-framework, Design Tokens WCAG, Inspector visual en vivo (`CAMBIOS MAPA`), Catalogo vivo, Cartografia Front-API-Back-SQL y servidor MCP.
- **Map_Marketing** (`http://127.0.0.1:8766`): Tendencias, Estudio Visual IA, Lienzo grafico, Clips verticales, Kanban y Publicacion.

## Vision general

La interfaz consolida 3 espacios principales en `Ui/Src/App.tsx`:

1. **Documentacion** (`documentacion`, vista inicial): visor vivo de contratos en `Documentacion/`, Auto-Auditoria del estudio y auditoria tecnica de UI propia o externa (CSS muerto, duplicados JSX, paridad de estilos, uso de componentes frente a HTML crudo y proporciones responsive).
2. **Front** (`front`): referentes web (carpeta local, Git, URL publica con Playwright), templates extraidas exportables a HTML/CSS, React, Vue y Svelte, Design Tokens con verificador WCAG 2.1, Componentes UI (Playground, **Inspector visual en vivo** mediante proxy `localhost` mismo-origen con marcadores `#n` y copia de `CAMBIOS MAPA` al portapapeles, y **Catalogo vivo** de objetos y pantallas sincronizado por hash con los archivos origen) y constructor de landings.
3. **Back** (`back`): generador determinista de apps por arquetipo, diagnostico automatico de proyectos, explorador en solo lectura con **Cartografia Front-API-Back-SQL** (cacheada en SQLite y conectada a MCP, con boton para copiar contexto al portapapeles para Antigravity / Claude / Map_Chat), comparador de referentes de arquitectura e inspector de entorno y base de datos SQLite.

## Arquitectura

Flujo unidireccional estricto: `Api/ -> Modulos/ -> Backend/` y `Ui/ -> Api/` (HTTP/JSON en `127.0.0.1:8765`).

- `Backend/`: rutas, SQLite en modo WAL, validacion, colores, formatos y configuracion. Nunca importa `Modulos/`, `Api/` ni `Ui/`.
- `Modulos/`: paquetes independientes que no se importan entre si (`Auditoria`, `Codigo`, `Mcp`, `Mundo`, `Referentes`).
- Carpetas genericas prohibidas: `utils`, `helpers`, `common`, `misc`.

Las fronteras se validan en `Tests/test_arquitectura.py`. Detalle completo en [Documentacion/1_PROGRAMA.md](Documentacion/1_PROGRAMA.md).

## Instalacion y ejecucion

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r Backend/requirements.txt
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
`Modulos/Mapa/motor.py` es copia adaptada de `Map_editor/motor/mapa.py`; no incluye `actualizar`, `validar`, `cambios`, `auditar` ni `proporciones`, que dependen de un mapa instalado.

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
Ui/             React + TypeScript + Vite (Documentacion, Front, Back)
Datos/          Datos locales (no versionar)
```
