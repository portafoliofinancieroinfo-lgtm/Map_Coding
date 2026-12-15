---
name: map-coding
description: CLI unificada de Map_Coding (`python -m Api.cli`) con salida `--json` para Front, Codigo, Auditoria, Mapa y Mundo.
---

# Map_Coding CLI (`python -m Api.cli`)

Interfaz de linea de comandos unificada para operar todos los modulos de `Map_Coding` desde terminal o agentes de IA (Claude Code, Antigravity, Gemini CLI). Es la unica interfaz para agentes: no hay servidor MCP.

## Reglas de uso

- Con el paquete instalado (`pip install -e .`) el comando es `mapcoding [--json] <grupo> <subcomando> [opciones]`; sin instalar, desde la raiz de Map_Coding: `.venv\Scripts\python.exe -m Api.cli ...`.
- `mapcoding init` crea `.map/` en el proyecto; los comandos que aceptan ruta la detectan subiendo desde el directorio actual.
- `--json` funciona en **cualquier posicion** (antes del grupo, despues del subcomando o al final).
- Codigos de salida: `0` exito, `1` error o fallo de validacion/auditoria (`ok: false`).
- Inicializa SQLite (`Datos/map_coding.db`) automaticamente antes de ejecutar cualquier comando.

## Subgrupos disponibles

### 1. `front` (delega a `Api.cli_front`)
- `referentes`: `listar`, `crear`, `analizar`, `eliminar`, `sembrar`
- `templates`: `listar`, `extraer`, `exportar`, `eliminar`
- `tokens`: `obtener`, `contraste`, `exportar`, `diseno-optimo`
- `catalogo`: `obtener`, `sincronizar`, `validar`
- `proponer`, `analizar`

Ejemplo:
```powershell
.venv\Scripts\python.exe -m Api.cli front tokens obtener --json
```

### 2. `codigo`
- `explorar [--ruta-app ...] [--profundidad 3]`
- `leer --ruta-relativa ... [--ruta-app ...]`
- `editar --ruta-relativa ... [--buscar ... --reemplazar ... | --contenido-nuevo ...]`
- `mapa [--ruta-app ...] [--filtro ...] [--forzar]`
- `generar --nombre ... --ruta-destino ... --arquetipo ... [--descripcion ...]`
- `auto-analizar [--ruta-app ...]`
- `estructura [--ruta-app ...]`
- `arquitecturas`: `listar [--tipo-proyecto ...]`, `comparar [--tipo-proyecto ...] [--escenario ...]`, `diagnosticar [--ruta-app ...]`
- `bd` (inspecciona tablas y conteos SQLite)
- `bd-auditar [--ruta ...]` (audita BDs, verifica BD unica, detecta tablas duplicadas/huerfanas, salud SQLite, plan de poda/fusion y referencias)
- `bd-optimizar --ruta-bd ... [--aplicar]` (dry-run u optimizacion segura SQLite con respaldo `.bak`, WAL, `ANALYZE`, `PRAGMA optimize` y `VACUUM`)
- `limpiar-api [--ruta ...]` (analiza APIs internas duplicadas/huerfanas/rotas/legacy, SDKs sin uso, variables API en `.env.example` y URLs externas dispersas con plan dry-run seguro)
- `entorno` (diagnostico tecnico local)
- `impacto [--ruta-app ...] [--archivo ...]` (grafo de dependencias e impacto por archivo)
- `grafo-docs [--ruta ...]` (grafo documental y de archivos/carpetas)
- `generar-cli --ruta ... [--nombre ...] [--escribir]` (genera CLI 100% stdlib `cli_<slug>.py` con `--json` y `skills/<slug>/SKILL.md`)

### 3. `auditoria`
- `auto-auditoria [--ruta-app ...] [--incluir-ui] [--incluir-ui-profunda] [--url-app ...]`
- `ui [--ruta-app ...] [--url-app ...] [--incluir-proporciones]`
- `sello [--ruta-app ...] [--guardar-hallazgos]`
- `sello-render --url-app ... [--ruta-app ...]`
- `pisa`:
  - `examen [--ruta-app ...] [--alcance doc,front,back,seguridad]`
  - `borrador [--ruta-app ...]`
  - `proponer --perfil-json <json|@archivo.json> [--ruta-app ...]`
  - `listar-propuestas [--ruta-app ...]`
  - `aplicar --id <N> --decision <aprobada|rechazada> --huella <hash>`
- `deriva [--raiz ...]`
- `puntaje [--ruta-app ...] [--alcance ...]`
- `coherencia [--ruta-app ...]` (Docs <-> Front <-> Back <-> CLI)

### 4. `mapa`
- Comandos del motor `Modulos.Mapa`: `indice [filtro]`, `usos <componente>`, `capas`, `disco`, `paridad`, `paridad-back`, `duplicados`, `css-muerto`, `bd`, `verificar [--solo-back]`, `auditar [--estricto]`, `proporciones [url] [--estricto]` (todos aceptan `--raiz ...`).
- `pantalla-proponer --nombre ... (--html ... | --html-archivo ...) [--proyecto-ruta ...] [--origen-archivo ...] [--nota ...]`

### 5. `mundo`
- `resumen [--proyecto-ruta ...]`
- `listar --tipo <referentes|documentos|hallazgos|decisiones|propuestas> [--proyecto-ruta ...] [--filtro ...] [--limite 50]`
- `guardar-referente --url ... --nombre ... [--proyecto-ruta ...] [--contexto-app ...] [--motivo ...] [--resumen ...] [--etiquetas ...]`
- `guardar-documento --titulo ... (--markdown ... | --markdown-archivo ...) [--proyecto-ruta ...] [--fuente-url ...] [--tipo ...] [--referente-id ...]`
- `registrar-decision --titulo ... --decision ... [--proyecto-ruta ...] [--motivo ...]`
- `guardar-hallazgo --titulo ... [--proyecto-ruta ...] [--descripcion ...] [--severidad ...] [--estado ...] [--archivo ...] [--etiquetas ...]`
- `guardar-propuesta --titulo ... (--html ... | --html-archivo ...) [--proyecto-ruta ...] [--resumen ...]`
- `conservar-instantanea --archivos ... [--proyecto-ruta ...] [--etapa antes|despues] [--grupo ...]`
- `conservar-verificar --grupo ... [--proyecto-ruta ...] [--retirados ...]`

### 6. `experimento`
- `crear --nombre ... [--ruta-app ...] [--descripcion ...]` (sandbox con git worktree o snapshot)
- `listar [--ruta-app ...]`
- `verificar --slug ... [--ruta-app ...] [--comando "..."]...`
- `promover --slug ... [--ruta-app ...] [--forzar]`
- `revertir --slug ... [--ruta-app ...]`

### 7. `sprint`
- `hecho [--ruta-app ...] [--url-app ...] [--grupo-conservacion ...]... [--retirados ...] [--experimento <slug>] [--comando "..."]... [--pisa-minimo 80] [--omitir a,b]`
  Puerta de "hecho": encadena auto-auditoria, Examen PISA (suelo de seguridad y puntaje minimo), coherencia, auditoria UI (si hay `--url-app`), conservar-verificar (por grupo) y verificacion del experimento. Devuelve `veredicto` (`aprobado`/`rechazado`), `motivos_rechazo` y el estado de cada chequeo (`aprobado`, `rechazado`, `error`, `omitido`); sale con `0` solo si se aprueba.

### 8. `init` y `estilos`
- `init [--ruta ...] [--nombre ...] [--url ...]` (crea `.map/`)
- `estilos validar|guardar|listar|exportar|aplicar` (propuestas de estilo WCAG en `.map/propuestas/`)

