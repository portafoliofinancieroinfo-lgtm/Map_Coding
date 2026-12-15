---
name: sprint-revisar
description: Etapa 4 de un sprint con IA. Mide de nuevo los puntajes con el CLI mapcoding, los compara con la linea base del plan y deja hallazgos, decisiones y pendientes al dia para la retrospectiva.
---

# Sprint: revisar

Usa esta skill al cerrar un sprint que paso `sprint-qa`. Tu escribes la revision y la retrospectiva; `Map_Coding` te da los numeros.

## Pasos
1. **Confirmar la puerta:** `mapcoding --json sprint hecho ...` con los mismos argumentos de QA debe salir con `0`. Si no, vuelve a `sprint-qa`.
2. **Medir de nuevo:** `mapcoding --json auditoria puntaje --ruta-app <ruta>`, `mapcoding --json auditoria pisa examen --ruta-app <ruta>` y `mapcoding --json codigo estructura --ruta-app <ruta>`.
3. **Comparar con la linea base** anotada en `sprint-planear`: para cada puntaje, valor antes, valor despues y diferencia. Si un puntaje bajo, explica con los hallazgos del comando por que.
4. **Deriva documental:** `mapcoding --json auditoria deriva` (en Map_Coding) y `mapcoding --json auditoria coherencia --ruta-app <ruta>`. Corrige la documentacion que el sprint dejo desactualizada.
5. **Memoria del proyecto:**
   - Lo que quedo abierto: `mapcoding mundo guardar-hallazgo --proyecto-ruta <ruta> --titulo ... --descripcion ... --severidad ... --archivo ...`.
   - Lo decidido en el sprint y aun no registrado: `mapcoding mundo registrar-decision ...`.
   - Revision: `mapcoding --json mundo listar --proyecto-ruta <ruta> --tipo decisiones` y `--tipo hallazgos`.
6. **Pendientes:** actualiza el archivo de pendientes del proyecto: borra lo terminado, deja lo que sigue con su "hecho cuando".
7. **Retrospectiva:** escribela con los numeros de los pasos 2 y 3 (que mejoro, que empeoro, que sigue). Hasta que exista `mapcoding sprint cerrar` (fase 4 del plan), la comparacion la haces tu con esos numeros.

## Reglas
- Ningun numero sin su comando de origen. Si no lo mediste, no lo pongas.
- No cambies umbrales ni el perfil PISA para que la comparacion se vea mejor.
