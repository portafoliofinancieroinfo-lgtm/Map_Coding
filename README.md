# Map_Studio

Estudio local autocontenido de diseno, generacion y automatizacion de piezas graficas, landings y multimedia.

Stack: Python + FastAPI (`Api/servidor.py`), SQLite (`Datos/map_studio.db`, esquema en `Backend/esquema.sql`) y React 19 / TypeScript / Vite (`Ui/`).

## Vision general

La interfaz tiene `Inicio` y cuatro modulos:

1. **Chats y Agentes**: chat multi-turno persistente con streaming SSE y Tool Calling, comandos `/auto`, `/auto_mejora`, `/plan`, `/swarm`, proveedores IA (Ollama, Gemini, Claude) y servidor MCP.
2. **Frontend y UI**: referentes (carpeta local, git, URL publica con Playwright), Design Tokens con verificador WCAG 2.1 y exportacion CSS/Tailwind, playground y constructor de landings.
3. **Diseno y Marketing**: lienzo grafico, Brand Kits, Media Lab (FFmpeg, Faster-Whisper, encuadre 9:16), Kanban y calendario editorial, publicacion multi-canal (simulacion por defecto).
4. **Backend y Codigo**: generador de apps, inspector automatico, explorador de codigo de solo lectura, auto-auditoria, inspector SQLite y diagnostico de entorno.

## Arquitectura

Flujo unidireccional: `Api/ -> Modulos/ -> Backend/` y `Ui/ -> Api/` (HTTP/JSON en `127.0.0.1:8765`).

- `Backend/`: rutas, SQLite, cola GPU, colores, formatos y configuracion. Nunca importa `Modulos/`, `Api/` ni `Ui/`.
- `Modulos/`: paquetes independientes que no se importan entre si (`Auditoria`, `Codigo`, `Diseno`, `Flujos`, `Ia`, `Mcp`, `Multimedia`, `Publicacion`, `Redaccion`, `Referentes`, `Render`).
- Carpetas genericas prohibidas: `utils`, `helpers`, `common`, `misc`.

Las fronteras se validan en `Tests/test_arquitectura.py`. Detalle completo en [Documentacion/1_PROGRAMA.md](Documentacion/1_PROGRAMA.md).

## Requisitos previos

- Python 3.12 y Node.js 22 (npm).
- Opcionales: FFmpeg, Playwright Chromium, Ollama (`http://127.0.0.1:11434`, modelo por defecto `qwen2.5:7b`), n8n (`http://localhost:5678`), Docker.

## Instalacion y configuracion

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r Backend/requirements.txt
cd Ui
npm ci
```

Copia `.env.example` a `.env` y completa solo lo que necesites (`META_*`, `WA_*`, `YOUTUBE_ACCESS_TOKEN`, `TIKTOK_ACCESS_TOKEN`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `N8N_WEBHOOK_URL`). Nunca versiones `.env` ni `Datos/`.

## Modos de ejecucion

- **Desarrollo**: `Arrancar.bat` (crea `.venv` si falta, levanta uvicorn con `--reload` en 8765 y Vite en 5173 con proxy `/api`).
- **Manual**:
  ```
  .venv\Scripts\python.exe -m uvicorn Api.servidor:app --host 127.0.0.1 --port 8765
  cd Ui && npm run dev
  ```
- **Produccion local (Windows)**: `npm run build` en `Ui/` y abrir `Abrir Map_Studio.exe`; sirve `Ui/dist` en `http://127.0.0.1:8765`.
- **MCP por stdio**: `.venv\Scripts\python.exe -m Api.mcp_stdio`.

## Docker

```
docker build -t map-studio .
docker build --build-arg INSTALL_PLAYWRIGHT=0 -t map-studio:ligero .
docker run -d --name map-studio -p 8765:8765 -v map_studio_datos:/app/Datos --env-file .env map-studio
```

Abre `http://localhost:8765`. El volumen `/app/Datos` conserva la base SQLite. La imagen ligera omite Chromium (no hay referentes por URL publica). El contenedor corre como usuario no root y tiene `HEALTHCHECK` sobre `/api/salud`. El servidor solo acepta los hosts `localhost` y `127.0.0.1`.

## Verificacion y pruebas

```
pip install -r Backend/requirements-dev.txt
.venv\Scripts\python.exe -m ruff check Api Backend Modulos Tests
.venv\Scripts\python.exe -m pytest --cov --cov-report=term-missing
cd Ui && npm run lint && npm run build
```

- CI: `.github/workflows/ci.yml` corre lint, pruebas con cobertura y build de la UI en cada push y pull request.

- Salud: `GET http://127.0.0.1:8765/api/salud`.
- Auto-auditoria (pytest, fronteras, integridad SQLite, build UI): `/api/auditoria/ejecutar`.

## Estructura

```
Api/            FastAPI, rutas HTTP y MCP stdio
Backend/        Nucleo: rutas, SQLite, cola GPU, configuracion
Modulos/        Paquetes funcionales independientes
Plantillas/     Plantillas de diseno
Documentacion/  Documentacion del programa
Tests/          Pruebas y validacion de arquitectura
Ui/             React + TypeScript + Vite
Datos/          Datos locales (no versionar)
```
