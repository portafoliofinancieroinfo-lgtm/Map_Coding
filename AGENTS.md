# AGENTS.md — Map_Coding

Contrato operativo para agentes de codigo en `Map_Coding` (`c:\Proyectos\Map_Coding`).

## Proposito del repositorio
Pilar de **Documentacion, Front y Back** de la familia Maps (`Map_Coding` + `Map_Chat` + `Map_Marketing`).
- Backend local: servidor HTTP stdlib + SQLite WAL (`Api/servidor.py`, `Api/enrutador.py`, `Datos/map_coding.db`, puerto `8765`).
- Servidor MCP por stdio: `.venv\Scripts\python.exe -m Api.mcp_stdio`.
- Interfaz web: React 19 + TypeScript + Vite en `Ui/`.

## Comandos reales de verificacion
- **Tests backend/API/arquitectura:**
  `.venv\Scripts\python.exe -m pytest -q`
- **Lint Python:**
  `.venv\Scripts\python.exe -m ruff check Api Backend Modulos Tests`
- **Lint y typecheck UI (`Ui/`):**
  `npm --prefix Ui run lint` y `npm --prefix Ui run typecheck`
- **Build UI (`Ui/`):**
  `npm --prefix Ui run build`

## Reglas estrictas de fronteras
1. **Flujo unidireccional:** `Api/ -> Modulos/ -> Backend/`.
2. **Backend aislado:** `Backend/` nunca importa `Modulos/`, `Api/` ni `Ui/`.
3. **Cero imports cruzados entre `Modulos/*`:** `Modulos/Auditoria`, `Modulos/Codigo`, `Modulos/Mapa`, `Modulos/Mcp`, `Modulos/Mundo` y `Modulos/Referentes` no se importan entre si. La orquestacion transversal vive en `Api/servidor.py` y las utilidades compartidas en `Backend/`.
4. **UI desacoplada:** `Ui/Src/Base/` nunca importa desde `Ui/Src/Modulos/`.
5. **Prohibidas carpetas genericas:** no crear `utils/`, `helpers/`, `common/` ni `misc/`.

## Convenciones de nombres y seguridad
- Identificadores, archivos Python/SQL, rutas API y tablas en **espanol sin tildes**.
- Carpetas principales en `PascalCase`; archivos Python/SQL en `minusculas`.
- Documentacion viva: conservar `## Vision general` e `## Inventario detallado de pantallas y botones` en `Documentacion/1_PROGRAMA.md` (validado por `cohesion_y_poda`).
- Toda la documentacion vive en `Documentacion/` (no existe `docs/`): decisiones en `Documentacion/adr/` y planes de trabajo en `Documentacion/planes/`.
- Nunca exponer `.env`, `.db` ni claves privadas fuera de `Datos/`.
