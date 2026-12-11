# ADR-0003: Perfil del Examen PISA por proyecto, propuesto por IA y decidido por el usuario

- **Estado:** Aceptado
- **Fecha:** 2026-12-11
- **Contexto:** el Examen PISA tenia umbrales, pesos y reglas fijas en `Modulos/Auditoria/examen_pisa.py` (por ejemplo, maximo 8 estilos inline), sin relacion con la documentacion de cada proyecto. Map_Coding suspendia su propio examen por un numero arbitrario. Los detectores estan pensados para usarse con IA, asi que la parte fija debe ser minima y el resto adaptarse al proyecto.

## Decision

### 1. Un archivo `perfil_pisa.json` por proyecto
- Contiene las variables del examen (umbrales, pesos, que preguntas aplican), la justificacion y una explicacion simple de cada cambio, y el hash de las fuentes documentales (`AGENTS.md`, `README.md`, `Documentacion/1_PROGRAMA.md`).
- El examen lo lee solo si su estado es `aprobado` (`examen_pisa._leer_perfil_aprobado`); si falta o esta danado, usa los valores por defecto. Cada ejecucion sigue siendo reproducible.

### 2. Separacion de funciones
- **Automatico (codigo):** borrador con valores por defecto y lineas base medidas, validacion, comparacion de versiones, aplicacion del perfil, suelo de seguridad fijo y aviso de deriva (`deriva_egm.py`, tipo `perfil_pisa_desactualizado`).
- **IA (skill `map-coding-pisa-perfil`):** leer la documentacion, elegir umbrales, justificar y explicar en lenguaje simple. Solo propone con `pisa_perfil_proponer`.
- **Usuario:** decide en la pestana `Mundo > Propuestas PISA` y copia el texto de decisiones al chat. La IA aplica con `pisa_propuestas_aplicar` (id, decision y huella) y la propuesta se borra.

### 3. El suelo de seguridad no se relaja
- Las preguntas del eje `seguridad` no se pueden desactivar ni bajar de peso, ni por validacion (`validar_perfil`) ni al aplicar el perfil.

### 4. Aprobacion solo por el usuario
- No existe herramienta MCP ni endpoint que apruebe. La unica autoridad es el texto que el usuario pega en el chat; la huella impide aplicar una propuesta distinta de la que vio.

## Consecuencias
- El examen deja de depender de numeros arbitrarios, pero un perfil laxo puede ocultar deuda: por eso cada cambio exige justificacion visible y el usuario aprueba cada propuesta.
- Los chequeos siguen siendo de presencia (regex y archivos), no de calidad real.
- Cuando la documentacion cambia, el perfil queda marcado como desactualizado hasta que se revise.
- Limite conocido: la herramienta `pisa_propuestas_aplicar` no distingue si el texto de decisiones lo escribio el usuario; la regla depende de la skill y de que la IA no decida por su cuenta.
