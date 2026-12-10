# Ui

Interfaz web de `Map_Coding` construida con **React 19 + TypeScript + Vite** (`lucide-react` para iconografia y `oxlint` para linting). Provee el visor interactivo y espacio de trabajo visual conectado al backend local HTTP/JSON (`127.0.0.1:8765`).

## Fronteras y reglas (`AGENTS.md`)

- **Consumo unidireccional hacia API:** `Ui/` se comunica con el backend exclusivamente por HTTP/JSON (`/api/*`, con proxy en desarrollo hacia `http://127.0.0.1:8765`). Ningun modulo de Python (`Backend/`, `Modulos/`, `Api/`) importa desde `Ui/`.
- **UI desacoplada (`Base` vs `Modulos`):** `Ui/Src/Base/` contiene primitivas, cliente HTTP, tipos, preferencias y estilos compartidos, y **nunca importa desde `Ui/Src/Modulos/`** (validado en `Tests/test_arquitectura.py::test_ui_base_no_importa_modulos`).
- **Prohibidas carpetas genericas:** no crear `utils/`, `helpers/`, `common/` ni `misc/`.
- **Cohesion y poda:** las vistas principales en `ELEMENTOS_NAV` (`Src/App.tsx`) y el uso real de cada componente `.tsx` bajo `Src/Modulos/` son auditados automaticamente por `cohesion_y_poda` y `auditor_ui_externa` (CSS muerto, duplicados JSX, paridad de estilos y uso de componentes).

## Inventario verificado

- `package.json` / `package-lock.json` — Dependencias (`react` 19, `react-dom` 19, `lucide-react`) y scripts de desarrollo, lint (`oxlint`), typecheck (`tsc --noEmit`) y build (`tsc -b && vite build`).
- `tsconfig.json` — Configuracion estricta del compilador TypeScript para `Src/`.
- `vite.config.ts` — Servidor de desarrollo en `127.0.0.1:5173`, proxy `/api -> http://127.0.0.1:8765` y particion de bundles (`manualChunks`) por vendor y grupos de modulos (`modulo-mapa`, `modulo-front`, `modulo-back`, `modulo-documentacion`, `modulo-analisis`).
- `index.html` — Documento HTML raiz que monta `#root` mediante `Src/main.tsx`.
- `Src/` — Codigo fuente de la aplicacion:
  - `Src/main.tsx` — Punto de entrada React (`StrictMode`), carga hojas base (`tokens.css`, `estudio.css`, `intuitivo.css`) y renderiza `App`.
  - `Src/App.tsx` — Shell principal con navegacion lateral de 6 espacios (`mapa`, `documentacion`, `front`, `back`, `analisis`, `mundo`), estado de salud del servidor, `IndicadorIa` y selector de 4 temas (`grafito`, `negro`, `esmeralda`, `purpura`).
  - `Src/vite-env.d.ts` — Declaraciones de tipos de entorno de Vite.
  - `Src/Base/` — Capa base compartida (cliente HTTP, tipos, temas, paletas, estilos y primitivas UI). Ver [`Src/Base/README.md`](Src/Base/README.md).
  - `Src/Modulos/` — Los 8 submodulos funcionales de las vistas del estudio. Ver [`Src/Modulos/README.md`](Src/Modulos/README.md).

## Comandos de verificacion y desarrollo

Ejecutar desde la raiz del repositorio (`c:\Proyectos\Map_Coding`):

```powershell
npm --prefix Ui run lint
npm --prefix Ui run typecheck
npm --prefix Ui run build
```

Para levantar el servidor de desarrollo Vite (`http://127.0.0.1:5173`):

```powershell
npm --prefix Ui run dev
```
