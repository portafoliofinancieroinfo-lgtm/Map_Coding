# AGENTS.md — Map_Coding

Contrato operativo para agentes de codigo en `Map_Coding` (`c:\Proyectos\Map_Coding`).

## Proposito del repositorio
Pilar de **Documentacion, Front y Back** de la familia Maps (`Map_Coding` + `Map_Chat` + `Map_Marketing`).
- Backend local: servidor HTTP stdlib + SQLite WAL (`Api/servidor.py`, `Api/enrutador.py`, `Datos/map_coding.db`, puerto `8765`).
- CLI global para agentes de IA: `mapcoding` (`Api/cli.py`, equivale a `.venv\Scripts\python.exe -m Api.cli`), con salida `--json`, codigo de salida `0`/`1` y estado local por proyecto en `.map/` (`mapcoding init`). No hay servidor MCP: los agentes invocan el CLI desde su terminal siguiendo `skills/`.
- Puerta de "hecho" de un sprint: `mapcoding sprint hecho --ruta-app RUTA --json` (veredicto unico con codigo de salida; skills `sprint-planear`, `sprint-construir`, `sprint-qa` y `sprint-revisar`).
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
3. **Cero imports cruzados entre `Modulos/*`:** `Modulos/Auditoria`, `Modulos/Codigo`, `Modulos/Estilos`, `Modulos/Mapa`, `Modulos/Mundo` y `Modulos/Referentes` no se importan entre si. La orquestacion transversal vive en `Api/` (`Api/servidor.py`, `Api/rutas_*.py`, `Api/cli.py`, `Api/sprint.py`) y las utilidades compartidas en `Backend/`.
4. **UI desacoplada:** `Ui/Src/Base/` nunca importa desde `Ui/Src/Modulos/`.
5. **Prohibidas carpetas genericas:** no crear `utils/`, `helpers/`, `common/` ni `misc/`.
6. **Raiz limpia obligatoria:** en la raiz del repositorio solo queda lo estrictamente necesario para GitHub/herramientas (`README.md`, `AGENTS.md`, `LICENSE`, `pyproject.toml`, `.gitignore`, `.dockerignore`, `.env.example`, `Dockerfile`, `llms.txt`, `perfil_pisa.json`) y el lanzador unico (`Abrir Map_Coding.exe`); todo lo demas vive en carpetas (`Scripts/`, `Documentacion/`, `Datos/`).
7. **Filtro IA vs. Codigo:** no agregar modulos heuristicos que la IA haga mejor sola; implementar solo piezas deterministas, medibles o interactivas (cartografia, validacion WCAG, proxy/visor en vivo, persistencia `.map/`).

## Convenciones de nombres y seguridad
- Identificadores, archivos Python/SQL, rutas API y tablas en **espanol sin tildes**.
- Carpetas principales en `PascalCase`; archivos Python/SQL en `minusculas`.
- Documentacion viva: conservar `## Vision general` e `## Inventario detallado de pantallas y botones` en `Documentacion/1_PROGRAMA.md` (validado por `cohesion_y_poda`).
- Toda la documentacion vive en `Documentacion/` (no existe `docs/`): decisiones en `Documentacion/adr/` y planes de trabajo en `Documentacion/planes/`.
- Nunca exponer `.env`, `.db` ni claves privadas fuera de `Datos/`.

## Pendientes y continuidad del trabajo
- **Una sola fuente de verdad:** todo lo que queda por hacer vive en `Documentacion/planes/PENDIENTES.md`. No dejar pendientes solo en el chat ni dispersos en varios archivos.
- **Cada pendiente** lleva: id (`P-001`), que hacer y por que, "hecho cuando" comprobable, estado (`abierto`, `en curso`, `bloqueado`) y fecha de alta.
- **Los `TODO` en codigo** deben citar el id (`TODO(P-001): ...`); un `TODO` sin id no se acepta.
- **Al cerrar una sesion** (o antes de un commit grande): actualizar `PENDIENTES.md` con lo hecho, lo que sigue y las decisiones o bloqueos. Al terminar un pendiente, borrarlo del archivo; el historial queda en git.
- **Al empezar una sesion**, leer `PENDIENTES.md` antes de tocar codigo.
- Mantenerlo corto: un pendiente vigente por linea de trabajo, sin notas viejas que confundan.
