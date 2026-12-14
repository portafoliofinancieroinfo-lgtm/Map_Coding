---
name: map-coding
description: CLI unificada de Map_Coding (`python -m Api.cli`) con salida `--json` para Front, Codigo, Auditoria, Mapa y Mundo.
---

# Map_Coding CLI (`python -m Api.cli`)

Interfaz de linea de comandos unificada para operar todos los modulos de `Map_Coding` desde terminal o agentes sin necesidad de levantar MCP.

## Reglas de uso

- Ejecutar siempre desde la raiz del workspace con el entorno virtual:
  `.venv\Scripts\python.exe -m Api.cli [--json] <grupo> <subcomando> [opciones]`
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
- `proponer [--ruta-app ...]` (propuestas de evolucion Backend: endpoints huerfanos, desacoplamiento, tests, capas)
- `proponer-docs [--ruta-app ...]` (propuestas de documentacion faltante con plantillas y reorganizacion)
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
