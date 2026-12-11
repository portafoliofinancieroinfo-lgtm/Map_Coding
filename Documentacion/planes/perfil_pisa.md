# Plan: perfil del Examen PISA adaptado a cada proyecto

## Contexto
El Examen PISA (`Modulos/Auditoria/examen_pisa.py`) tiene sus variables escritas en el codigo: umbrales (p. ej. maximo 8 estilos inline), pesos de unas 50 preguntas, patrones, limites. Esos valores no salen de la documentacion de cada proyecto, y por eso Map_Coding suspende `front_sin_inline_excesivo` con 479 estilos (ver `PENDIENTES.md`). Los detectores estan pensados para usarse con IA: la parte fija debe ser minima y el resto debe adaptarse al proyecto segun su documentacion y las buenas practicas.

Meta: un archivo **`perfil_pisa.json`** por proyecto auditado, creado al instalar o en la primera auditoria, con todas las variables del examen. El motor solo lee y aplica ese perfil, asi cada ejecucion sigue siendo reproducible.

## Separacion de funciones (el nucleo del plan)

Tres responsables, con una regla: **la IA propone, el humano aprueba, el motor aplica.**

### A. Automatico (codigo, sin IA ni aprobacion)
Recoleccion de hechos y aplicacion de reglas fijas. No requiere interpretacion.

| Funcion | Detalle |
|---|---|
| Inventario del proyecto | Lenguajes, manifiestos, si hay BD, UI, CI, tests; ya existe en `generar_mapa_proyecto` y `_iterar_archivos` |
| Medicion de lineas base | Cuantos estilos inline, `SELECT *`, assets grandes hay hoy (el dato, no el umbral) |
| Extraccion de hechos de la documentacion | Comandos de `AGENTS.md`, rutas, endpoints, nombres de carpetas prohibidas (lectura por regex) |
| Borrador del perfil | Valores por defecto actuales + lineas base medidas + `aplica` segun inventario (sin BD -> sin migraciones) |
| Validacion del esquema del perfil | Tipos, rangos, ids existentes, pesos > 0, sin variables desconocidas |
| Suelo de seguridad | Preguntas OWASP ASVS (secretos, XSS, SQLi, CORS, ejecucion insegura) con valores fijos que el perfil no puede relajar |
| Hash de fuentes y deteccion de perfil viejo | `deriva_egm` compara el hash de `AGENTS.md`/ADR/README con el del perfil |
| Aplicacion del perfil y puntaje | `ejecutar_examen_pisa(ruta, alcance, perfil)` |
| Diff entre dos versiones del perfil | Comparacion variable por variable |
| Registro | Guardar propuesta y decision en Mundo; commit del archivo lo hace el usuario |

### B. Requiere interpretacion de IA (skill `map-coding-egm-review`)
Aqui no hay una regla fija: hace falta leer y entender.

| Funcion | Detalle |
|---|---|
| Elegir umbrales y pesos por proyecto | Segun el tipo de app (panel interno, landing, API) y lo que dice su documentacion |
| Decidir `aplica` / `no aplica` en casos dudosos | Un proyecto sin UI publica no necesita SEO |
| Resolver contradicciones | Documentacion que dice una cosa y el codigo otra (Goldfish detecta, Elephant resuelve) |
| Justificar cada variable | Texto corto con la fuente (archivo y seccion) |
| Proponer preguntas nuevas | Buenas practicas que el catalogo no cubre aun |
| Priorizar los fallos reales | Cual pendiente se arregla y cual se justifica |

### C. Requiere intervencion humana (aprobacion)
| Decision | Por que |
|---|---|
| Aprobar el perfil inicial | Define que significa "bien hecho" en el proyecto |
| Aprobar cualquier cambio que baje exigencia (subir umbral, quitar pregunta, bajar peso) | Evita que la IA relaje el examen hasta aprobarlo |
| Exonerar el suelo de seguridad | Exige motivo explicito (mismo mecanismo que el Sello, `MOTIVO_MIN_PISO`) |
| Decisiones de negocio | Licencia, politica de respaldos, si se acepta deuda tecnica |
| Cambios de alcance de la herramienta | Nuevos ejes, cambios al contrato de `1_PROGRAMA.md` |

Regla de seguridad: **la aprobacion no es una herramienta MCP.** La IA solo puede llamar a `pisa_perfil_proponer`. Aprobar se hace en la UI o en la API con confirmacion explicita, nunca por una llamada que la IA pueda hacer sola.

## Aprobaciones explicadas (vibe coding)
El usuario no lee el codigo, asi que **toda aprobacion se muestra con dos textos en lenguaje simple**: "Que hace" (el efecto del cambio) y "Que deberia hacer" (el resultado esperado y como comprobarlo). Aplica a:
- Mis preguntas de aprobacion en la conversacion (plan, commits, dependencias nuevas).
- La pantalla de aprobacion del perfil en la UI: cada variable cambiada muestra, junto al diff, una frase tipo "Hoy el examen acepta hasta 8 estilos en linea; esto lo sube a 40 porque el proyecto es un panel interno. Deberia: dejar de marcar como error la UI actual, y seguir avisando si crece de 40".
- El campo `explicacion_simple` es obligatorio en cada variable que la IA propone; el validador (fase 1) rechaza propuestas sin el.

## Formato del perfil
Archivo `perfil_pisa.json` en la raiz del proyecto auditado (visible y versionable; el recorrido del examen ignora carpetas ocultas).

```json
{
  "version_esquema": 1,
  "estado": "aprobado",
  "generado_en": "2026-12-11",
  "fuentes": {"AGENTS.md": "sha256:...", "Documentacion/1_PROGRAMA.md": "sha256:..."},
  "variables": {"limite_archivos_recorrido": 800, "limite_asset_kb": 500},
  "preguntas": {
    "front_sin_inline_excesivo": {
      "aplica": true, "umbral": 40, "peso": 3,
      "fuente": "AGENTS.md#convenciones",
      "justificacion": "Panel interno con maquetacion en linea; se acepta hasta 40 mientras se migra a clases.",
      "explicacion_simple": "Hace: sube de 8 a 40 los estilos en linea permitidos. Deberia: no marcar error con la UI actual y avisar si crece.",
      "aprobado_por": "usuario", "aprobado_en": "2026-12-11"
    }
  },
  "suelo": ["seg_doc_sin_secretos_repo", "seg_back_sql_parametrizado"]
}
```

## Variables que hoy estan fijas en el codigo y pasan al perfil
- Umbrales: estilos inline (8), assets (500 KB), limite de archivos recorridos (800), limites de `_buscar_patron`.
- Por pregunta (~50): `aplica`, `peso`, y los parametros propios de cada una.
- Conjuntos: carpetas ignoradas, carpetas prohibidas, nombres de lockfiles, archivos de CI, extensiones por eje.
- Se quedan fijos (suelo y mecanica): la formula del puntaje, el esquema de salida de `_pregunta`, las expresiones regulares de seguridad.

## Fases (un commit por fase, con tests)

1. **Esquema y borrador (automatico).** `Modulos/Auditoria/perfil_pisa.py`: cargar, validar, generar borrador con lineas base, diff y hash de fuentes. Tests de validacion y de borrador.
2. **El motor lee el perfil.** `ejecutar_examen_pisa(..., perfil=None)`: con `None` usa los valores actuales, asi nada cambia para los tests existentes. Mover umbrales, pesos y `aplica` a lecturas del perfil, pregunta por pregunta, empezando por `front_sin_inline_excesivo`.
3. **API y MCP.** `GET/POST /api/pisa/perfil` (borrador, ver, aprobar con confirmacion) en `Api/rutas_auditoria.py`; herramientas MCP `pisa_perfil_borrador` (automatica) y `pisa_perfil_proponer` (IA). Sin herramienta MCP de aprobar.
4. **Skill nueva `map-coding-pisa-perfil`.** Flujo: borrador automatico -> Goldfish lee la documentacion -> Elephant resuelve y completa justificaciones -> `pisa_perfil_proponer`. Registro de la decision en Mundo.
5. **UI.** En `Analisis`, vista del perfil con diff contra la version aprobada y boton Aprobar (actualizar `Documentacion/1_PROGRAMA.md`, inventario de botones, para que `cohesion_y_poda` no falle).
6. **Deriva.** `deriva_egm.py` avisa cuando las fuentes cambiaron y el perfil no. Una linea en el informe.
7. **Perfil de Map_Coding y cierre.** Generar y aprobar el perfil propio; con eso se resuelve P-001 (estilos inline) sin tocar 479 estilos. Documentar en ADR `Documentacion/adr/` la decision.

## Verificacion
- `.venv\Scripts\python.exe -m pytest -q` y `ruff check Api Backend Modulos Tests` en cada fase.
- Fase 2: la suite existente pasa sin perfil (compatibilidad).
- Tests nuevos: perfil invalido rechazado; perfil que intenta relajar el suelo rechazado; aprobacion exige confirmacion; deriva detecta fuente modificada.
- `npm --prefix Ui run lint`, `typecheck`, `build` y `test` tras la fase 5.
- Auditar Map_Coding con el perfil y confirmar que cada variable lleva fuente y justificacion.

## Riesgos y decisiones abiertas
- **La IA relaja el examen.** Mitigacion: suelo fijo, aprobacion solo humana y diff visible.
- **Perfil viejo.** Mitigacion: hash de fuentes y aviso de deriva.
- **Cambio de contrato en la UI.** Fase 5 toca `1_PROGRAMA.md`; validar con `cohesion_y_poda`.
- **A confirmar contigo:** ubicacion del archivo (raiz vs `Documentacion/`), si el suelo admite exoneracion con motivo o es absoluto, y quien puede aprobar si hay mas de una persona.
