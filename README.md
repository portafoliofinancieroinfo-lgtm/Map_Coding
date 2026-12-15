# Map_Coding

Pilar de **Documentacion, Front y Back** de la familia Maps (evolucion especializada de `Map_Studio` / `Map_editor`).

Stack: Python (servidor HTTP de libreria estandar en `Api/servidor.py`), SQLite (`Datos/map_coding.db`, esquema en `Backend/esquema.sql`), CLI global `mapcoding` (`Api/cli.py`, estado local por proyecto en `.map/`) y React 19 / TypeScript / Vite (`Ui/`).

## Familia Maps

- **Map_Coding** (este repositorio): Documentacion viva, Auto-Auditoria, Sello de originalidad, Mundo del proyecto, Referentes web, Templates multi-framework, Design Tokens WCAG, Inspector visual en vivo (`CAMBIOS MAPA`), Catalogo vivo, Cartografia Front-API-Back-SQL y CLI `mapcoding` para agentes de IA.
- **Map_Marketing** (`http://127.0.0.1:8766`): Tendencias, Estudio Visual IA, Lienzo grafico, Clips verticales, Kanban y Publicacion.

## Vision general

La interfaz consolida 3 espacios principales en `Ui/Src/App.tsx` (`ELEMENTOS_NAV`):

1. **Visor Front** (`front`, vista inicial por defecto): lienzo en vivo con proxy `localhost` mismo-origen, marcado `#n`, comentarios de revision sobre elementos o pantalla completa, previsualizacion de propuestas visuales, catalogo de objetos, evaluacion de Sello, referentes web y paleta/contraste WCAG 2.1.
2. **Grafo Back** (`back`): grafo visual SVG interactivo de dependencias e impacto (`Front -> API -> Back -> SQL`), comparador de referentes de arquitectura e inspector de entorno y base de datos SQLite.
3. **Docs y Archivos** (`documentacion`): documentacion viva (`1_PROGRAMA.md`, ADRs y estandares), arbol visual de archivos con diagnostico de organizacion de carpetas y memoria de decisiones, hallazgos y propuestas.

## Arquitectura

Flujo unidireccional estricto: `Api/ -> Modulos/ -> Backend/` y `Ui/ -> Api/` (HTTP/JSON en `127.0.0.1:8765`).

- `Backend/`: rutas, SQLite en modo WAL, validacion, colores, formatos y configuracion. Nunca importa `Modulos/`, `Api/` ni `Ui/`.
- `Modulos/`: paquetes independientes que no se importan entre si (`Auditoria`, `Codigo`, `Estilos`, `Mapa`, `Mundo`, `Referentes`).
- Carpetas genericas prohibidas: `utils`, `helpers`, `common`, `misc`.

Las fronteras se validan en `Tests/test_arquitectura.py`. Detalle completo en [Documentacion/1_PROGRAMA.md](Documentacion/1_PROGRAMA.md).

## Instalacion y ejecucion

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r Backend/requirements.txt -r Backend/requirements-dev.txt
cd Ui && npm ci
```

- **Desarrollo**: `Scripts\Arrancar.bat` (levanta `python -m Api.servidor` en `8765` y Vite en `5173` con proxy `/api`).
- **Manual**:
  ```
  .venv\Scripts\python.exe -m Api.servidor
  cd Ui && npm run dev
  ```
- **CLI para agentes de IA**: `pip install -e .` deja el comando `mapcoding` (equivale a `.venv\Scripts\python.exe -m Api.cli`). `mapcoding init` crea `.map/` en el proyecto analizado; todos los comandos aceptan `--json` y salen con codigo `0` (ok) o `1` (fallo). Claude Code, Antigravity o Gemini CLI lo invocan desde su terminal siguiendo las skills de `skills/`.
- **Puerta de "hecho" de un sprint**: `mapcoding sprint hecho --ruta-app RUTA --json` encadena las verificaciones y devuelve un veredicto unico (ver `skills/sprint-qa/SKILL.md`).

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
Api/            Servidor HTTP (libreria estandar), rutas HTTP y CLI `mapcoding`
Backend/        Nucleo: rutas, SQLite, configuracion
Modulos/        Auditoria (incl. Sello), Codigo, Estilos, Mapa, Mundo, Referentes
Documentacion/  Documentacion del programa
Tests/          Pruebas y validacion de arquitectura
Ui/             React + TypeScript + Vite (Visor Front, Grafo Back, Docs y Archivos)
Datos/          Datos locales (no versionar)
```
