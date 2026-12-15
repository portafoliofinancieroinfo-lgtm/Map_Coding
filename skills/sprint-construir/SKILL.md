---
name: sprint-construir
description: Etapa 2 de un sprint con IA. Construye cada historia en un sandbox, con instantanea de conservacion antes de editar y verificacion objetiva despues, usando el CLI mapcoding.
---

# Sprint: construir

Usa esta skill para implementar las historias de `sprint-planear`. Tu escribes el codigo y las pruebas; `Map_Coding` aisla el cambio, guarda como estaba cada pantalla y comprueba que no se perdio nada. Todos los comandos llevan `--json` y salen con `0` (ok) o `1` (fallo).

## Por cada historia
1. **Abrir un sandbox (recomendado):** `mapcoding --json experimento crear --ruta-app <ruta> --nombre <h-001-slug> --descripcion "..."`. Anota el `slug`. Trabaja dentro de la ruta del sandbox que devuelve.
2. **Instantanea antes de editar:** `mapcoding --json mundo conservar-instantanea --proyecto-ruta <ruta> --archivos <archivo1> <archivo2> --etapa antes --grupo <h-001>`. Incluye cada pantalla o componente que vas a tocar. Anota el `grupo`.
3. **Front (si la historia tiene UI):**
   - Colores: `mapcoding front tokens contraste --color-a ... --color-b ...` o `mapcoding estilos validar --archivo propuesta.json` (WCAG 2.1 AA).
   - Propuesta visual previa: `mapcoding mapa pantalla-proponer --proyecto-ruta <ruta> --nombre ... --html-archivo ...` para que el usuario la vea en el visor.
4. **Implementar y probar:** escribe el codigo y las pruebas de cada criterio (`H-001.C1`...), citando el id del criterio en el nombre o docstring de la prueba.
5. **Verificar conservacion:** `mapcoding --json mundo conservar-verificar --proyecto-ruta <ruta> --grupo <h-001>`. Si reporta `perdidos` que quitaste a proposito, repite con `--retirados <valor>`; si no fue a proposito, restauralo.
6. **Verificar el sandbox:** `mapcoding --json experimento verificar --ruta-app <ruta> --slug <slug>` (o con `--comando "..."` repetible para los comandos de prueba del proyecto).
7. **Promover o revertir:** solo si el paso 6 sale con `0`, `mapcoding experimento promover --ruta-app <ruta> --slug <slug>`. Si no se puede arreglar, `mapcoding experimento revertir --ruta-app <ruta> --slug <slug>`. Nunca uses `--forzar` para promover con chequeos fallidos.

## Reglas
- Anota para QA, por historia: `grupo` de conservacion, `slug` del experimento y comandos de prueba usados.
- Toda escritura queda dentro de la carpeta del proyecto; no edites `perfil_pisa.json` a mano.
- Siguiente etapa: `sprint-qa`.
