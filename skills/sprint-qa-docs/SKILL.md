---
name: sprint-qa-docs
description: QA de documentacion de un sprint con IA. Comprueba con el CLI mapcoding que la documentacion dice lo mismo que el front y el back, que no hay deriva ni referencias rotas, y que pendientes y decisiones quedaron al dia.
---

# Sprint: QA de documentacion

Parte de `sprint-qa`. Va despues del back y del front, porque documenta lo que ya funciona. Todos los comandos llevan `--json` y salen con `0` (ok) o `1` (fallo).

## Pasos
1. **Coherencia:** `mapcoding --json auditoria coherencia --ruta-app <ruta>`. Cada hallazgo (llamada del front sin handler, endpoint o comando sin documentar, referencia a un archivo que no existe) se corrige en el codigo o en la documentacion, segun cual este mal.
2. **Deriva:** en `Map_Coding`, `mapcoding --json auditoria deriva` (READMEs faltantes, rutas reales, citas al MCP retirado, perfil PISA). En otro proyecto, usa la skill `map-coding-drift`.
3. **README por carpeta:** cada carpeta nueva o cambiada en el sprint tiene su `README.md` al dia (skill `map-coding-bootstrap`).
4. **Lo nuevo esta documentado:** cada endpoint, comando, pantalla o variable de entorno nueva aparece en el README o la guia que corresponde, con un ejemplo que funciona. Copia el ejemplo y correlo: si no funciona, la documentacion esta mal.
5. **Referencias:** `mapcoding --json codigo grafo-docs --ruta-app <ruta>` para ver documentos que apuntan a archivos o carpetas que ya no existen.
6. **Pendientes y decisiones:** el archivo de pendientes del proyecto refleja lo hecho en el sprint (lo terminado sale, lo que sigue queda con su "hecho cuando") y las decisiones tomadas estan en el Mundo (`mapcoding --json mundo listar --proyecto-ruta <ruta> --tipo decisiones`).

## Resultado para el informe
Documentacion aprobada o rechazada, puntaje de coherencia, hallazgos que quedaron y documentos que se actualizaron.

## Reglas
- No reescribas ADRs ni planes historicos: se anotan como historicos, no se borran.
- Si `perfil_pisa_desactualizado` aparece, se informa al usuario; el perfil lo re-aprueba el, con `map-coding-pisa-perfil`.
