---
name: sprint-qa
description: Etapa 3 de un sprint con IA. Corre la puerta mapcoding sprint hecho, que da un si o un no claro sobre si el trabajo esta terminado, y corrige cada motivo de rechazo hasta que apruebe.
---

# Sprint: QA

Usa esta skill para decidir si el trabajo del sprint esta hecho. La decision no la tomas tu: la toma la puerta determinista `mapcoding sprint hecho`. Tu trabajo es darle los datos correctos y corregir lo que rechace.

## Pasos
1. **Pruebas del proyecto:** corre tu mismo las pruebas del proyecto (unitarias y de punta a punta si existen). `Map_Coding` aun no ejecuta pruebas funcionales por su cuenta (fase 3 del plan).
2. **Correr la puerta** con todo lo que anotaste en `sprint-construir`:
   ```
   mapcoding --json sprint hecho --ruta-app <ruta> \
     [--url-app http://127.0.0.1:<puerto>] \
     --grupo-conservacion <h-001> --grupo-conservacion <h-002> \
     [--experimento <slug> --comando "<comando de pruebas>"]
   ```
   Encadena: `auto_auditoria`, `pisa` (suelo de seguridad sin fallas y `--pisa-minimo`, por defecto 80), `coherencia`, `ui` (solo con `--url-app`), `conservacion` (por grupo) y `experimento` (solo con `--experimento`).
3. **Leer el veredicto:** `veredicto` es `aprobado` o `rechazado`; el codigo de salida es `0` o `1`. Cada chequeo queda `aprobado`, `rechazado`, `error` (no pudo correr: cuenta como rechazo) u `omitido`.
4. **Si se rechaza:** recorre `motivos_rechazo` uno por uno, corrige la causa en el codigo o la documentacion y vuelve al paso 2. No declares el trabajo hecho mientras la puerta salga con `1`.
5. **Informar al usuario:** veredicto, motivos que quedaron (si los hay) y que chequeos quedaron `omitidos`, en lenguaje simple.

## Reglas que no se rompen
- Nunca uses `--omitir` ni bajes `--pisa-minimo` para que la puerta apruebe. Solo se omite un chequeo que no aplica al proyecto, y se le dice al usuario cual y por que.
- `omitido` no es `aprobado`: si falta `--url-app` o un grupo de conservacion, dilo en el informe.
- No toques `perfil_pisa.json`; si el perfil parece mal ajustado, usa la skill `map-coding-pisa-perfil`, que lo deja en manos del usuario.
- Siguiente etapa: `sprint-revisar`.
