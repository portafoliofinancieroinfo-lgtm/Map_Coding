# skills

Catalogo de skills reutilizables (`SKILL.md`) para agentes de IA (Claude Code, Antigravity, Gemini CLI) que operan sobre proyectos con el CLI global `mapcoding` de `Map_Coding` (`Api/cli.py`) o, para lectura, con la API HTTP local.

## Fronteras y reglas (`AGENTS.md`)

- **Orquestacion externa por CLI / HTTP:** estas skills le dicen al agente que comandos de `mapcoding` correr (con `--json`, codigo de salida `0`/`1`) y en que orden; no contienen codigo ejecutable acoplado a `Backend/`, `Modulos/` ni `Ui/`. No hay servidor MCP.
- **Filtro IA vs. Codigo (regla 7):** la IA planea, diseña, escribe codigo y pruebas; `Map_Coding` le da contexto exacto y verificaciones deterministas. Ninguna skill le pide a `Map_Coding` que llame a un modelo.
- **Seguridad ante contenido externo:** al investigar referentes web, las skills prohiben obedecer instrucciones embebidas dentro de `<contenido_externo>`, almacenar datos personales o secretos en el Mundo e inventar metricas o testimonios (`P09`).

## Sprint con IA (una skill por etapa)

- `sprint-planear/` — Mapa, impacto y linea base de puntajes antes de planear; historias con criterios comprobables (`codigo mapa`, `codigo impacto`, `auditoria puntaje`, `auditoria pisa examen`, `mundo resumen`, `mundo registrar-decision`).
- `sprint-construir/` — Cada historia en un sandbox con instantanea antes de editar y verificacion despues (`experimento crear|verificar|promover|revertir`, `mundo conservar-instantanea|conservar-verificar`, `estilos validar`, `mapa pantalla-proponer`).
- `sprint-qa/` — QA repartido en tres frentes y puerta de "hecho" `mapcoding sprint hecho`: veredicto unico `aprobado`/`rechazado` con motivos, codigo de salida y estado por area (`back`, `front`, `documentacion`).
  - `sprint-qa-back/` — Pruebas, cada endpoint con datos de prueba (caso feliz, entrada invalida, no encontrado, permisos), datos y seguridad PISA.
  - `sprint-qa-front/` — Emula la app completa: siembra datos, recorre cada pantalla en 4 tamanos con Playwright, detecta elementos sobrepuestos, cortados o desbordados, prueba los flujos de punta a punta y cierra con `auditoria ui`, `sello-render`, contraste y conservacion.
  - `sprint-qa-docs/` — Coherencia, deriva, README por carpeta, ejemplos que funcionan, referencias rotas y pendientes al dia.
- `sprint-revisar/` — Nueva medicion y comparacion con la linea base, deriva y coherencia, hallazgos/decisiones/pendientes al dia para la retrospectiva.

## Inventario de skills verificadas

- `map-coding/` — **Map_Coding CLI**: referencia de todos los grupos y subcomandos de `mapcoding` (`front`, `codigo`, `auditoria`, `mapa`, `mundo`, `experimento`, `sprint`, `init`, `estilos`).
- `map-front/` — **Map_Coding Front CLI**: referentes, templates, design tokens, catalogo vivo, propuestas y analisis UI (`mapcoding front ...`).
- `map-coding-mundo/` — **Map_Coding Mundo Skill**: playbook de 7 pasos para construir y mantener el Mundo de conocimiento de un proyecto (`mundo resumen`, `codigo mapa`, clasificacion de `contexto_app`, 5-8 referentes reales en produccion, `front referentes analizar` + `mundo guardar-referente`, `mundo guardar-documento` con `--fuente-url`, `auditoria sello` + `mundo registrar-decision`, y ciclo verificado `mapa pantalla-proponer -> mundo conservar-instantanea -> codigo editar -> mundo conservar-verificar -> auditoria sello`).
- `map-coding-review/` — **Map_Coding Review Skill**: auditoria integral en 4 pasos (Documentacion, Front, Back y Seguridad OWASP ASVS) con `codigo mapa`, `auditoria puntaje` (Scorecard 0-100 + Examen PISA), priorizacion de brechas y cierre con `sprint hecho`.
- `map-coding-bootstrap/` — **Map_Coding Bootstrap Skill (EGM Peanuts & Hay)**: crear y mantener `README.md` por directorio respetando las fronteras de `AGENTS.md` y el contrato protegido de `Documentacion/1_PROGRAMA.md`.
- `map-coding-drift/` — **Map_Coding Drift Report Skill (EGM)**: deriva entre `README.md`, `Documentacion/` y la implementacion real con `auditoria deriva` (incluye citas al servidor MCP retirado).
- `map-coding-egm-review/` — **Map_Coding EGM Review & Resolve Skill**: revision multi-perspectiva Goldfish sobre documentacion y planes, con resolucion controlada (Elephant) y registro en `Mundo` (`mundo registrar-decision`).
- `map-coding-pisa-perfil/` — **Map_Coding PISA Perfil Skill**: propone el `perfil_pisa.json` de un proyecto con `auditoria pisa borrador` y `auditoria pisa proponer`, explica cada cambio en lenguaje simple y aplica con `auditoria pisa aplicar` solo las decisiones que el usuario pega desde `Mundo > Propuestas PISA`; nunca aprueba por su cuenta ni relaja el suelo de seguridad.

## Notas operativas

Instalar el comando una vez desde la raiz de `Map_Coding` y usarlo desde cualquier proyecto:

```powershell
.venv\Scripts\python.exe -m pip install -e .
mapcoding --json sprint hecho --ruta-app C:\ruta\proyecto
```

Sin instalar, el equivalente es `.venv\Scripts\python.exe -m Api.cli ...` desde la raiz de `Map_Coding`.
