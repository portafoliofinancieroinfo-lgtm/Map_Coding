---
name: sprint-qa
description: Etapa 3 de un sprint con IA. Reparte el QA en tres frentes (back, front y documentacion), cada uno con su skill, y cierra con la puerta mapcoding sprint hecho, que da un si o un no claro sobre si el trabajo esta terminado.
---

# Sprint: QA

Usa esta skill para decidir si el trabajo del sprint esta hecho. El QA se reparte en tres frentes, cada uno con su propia skill, y al final la decision la toma la puerta determinista `mapcoding sprint hecho`, no tu.

## Orden
1. **Back:** `sprint-qa-back`. Pruebas, contrato de la API con datos de prueba, datos y seguridad. Va primero porque el front se prueba contra una API que ya funciona.
2. **Front:** `sprint-qa-front`. Emula la aplicacion completa: siembra datos de prueba, arranca la app, recorre cada pantalla en varios tamanos con Playwright, revisa que nada quede sobrepuesto, cortado o desbordado, y que cada flujo funcione de punta a punta.
3. **Documentacion:** `sprint-qa-docs`. Coherencia entre documentacion, front y back, deriva, README por carpeta y pendientes al dia.

Si un frente falla, corrige y vuelve a correr ese frente y los que dependen de el (un cambio en el back obliga a repetir el front).

## Puerta final
Con los tres frentes limpios, corre la puerta con todo lo que anotaste en `sprint-construir` y en los tres frentes:
```
mapcoding --json sprint hecho --ruta-app <ruta> \
  --url-app http://127.0.0.1:<puerto> \
  --grupo-conservacion <h-001> --grupo-conservacion <h-002> \
  [--experimento <slug> --comando "<comando de pruebas>"]
```
- Encadena `auto_auditoria`, `pisa` (suelo de seguridad sin fallas y `--pisa-minimo`, por defecto 80), `coherencia`, `ui` (con `--url-app`), `conservacion` (por grupo) y `experimento` (con `--experimento`).
- `areas` agrupa esos chequeos en `back`, `front` y `documentacion`, cada area con su estado; usalo para el informe.
- `veredicto` es `aprobado` o `rechazado`; el codigo de salida es `0` o `1`. Un chequeo en `error` cuenta como rechazo.
- Si se rechaza, recorre `motivos_rechazo`, corrige y vuelve al frente que corresponde. No declares el trabajo hecho mientras la puerta salga con `1`.

## Informe al usuario
Tres bloques, Front, Back y Documentacion, cada uno con: aprobado o rechazado, lo que se probo (pantallas, tamanos, endpoints, documentos), los fallos que quedaron y las capturas de los problemas de pantalla. Di que chequeos quedaron `omitidos` y por que.

## Reglas que no se rompen
- Nunca uses `--omitir` ni bajes `--pisa-minimo` para que la puerta apruebe. Solo se omite un chequeo que no aplica, y se le dice al usuario cual y por que.
- `omitido` no es `aprobado`: si falta `--url-app` o un grupo de conservacion, el front no quedo probado y asi se informa.
- Los datos de prueba nunca van a la base real del usuario.
- No toques `perfil_pisa.json`; si el perfil parece mal ajustado, usa la skill `map-coding-pisa-perfil`.
- Siguiente etapa: `sprint-revisar`.
