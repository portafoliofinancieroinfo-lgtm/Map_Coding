# Pendientes

Fuente unica de lo que queda por hacer (regla en `AGENTS.md`). Borrar cada pendiente al terminarlo.

Formato: `P-NNN | estado | alta | que y por que | hecho cuando`

- P-001 | abierto | 2026-12-11 | `front_sin_inline_excesivo` falla en Map_Coding: mas de 8 estilos inline (p. ej. `Ui/Src/App.tsx:312`, `Ui/Src/Base/SelloExoneracion.tsx:35`). Moverlos a clases CSS | La pregunta aprueba (8 o menos ocurrencias)
- P-002 | abierto | 2026-12-11 | `front_carga_diferida` falla: ningun `React.lazy`/`Suspense`/`import()` en la UI. Cargar con `lazy` los modulos de `Ui/Src/Modulos/*` (ya hay chunks por modulo en `vite.config.ts`) | La pregunta aprueba y el build sigue generando los chunks
- P-003 | abierto | 2026-12-11 | `back_consultas_sin_select_asterisco` falla: `SELECT *` en `Modulos/Codigo/referentes_arquitectura.py:193` (y lineas 198, 247, 254) y `Modulos/Mundo/decisiones.py:71`. Listar columnas explicitas | La pregunta aprueba y los tests de esos modulos pasan
- P-004 | abierto | 2026-12-11 | `back_observabilidad_logs` falla: el backend no usa `logging`. Configurar un logger en `Api/servidor.py` y registrar errores 5xx y arranque | La pregunta aprueba y `/api/metricas` sigue funcionando
- P-005 | abierto | 2026-12-11 | Investigar y documentar el criterio de los limites del Sello (`sello.py`: hero 800 px, 80 palabras visibles, 3 tamanos tipograficos) como en `planes/criterios_limites_pisa.md` | Cada limite del Sello tiene fuente y tipo en esa tabla
- P-006 | abierto | 2026-12-11 | Hacer el examen consciente de la pila: detectar lenguaje, framework y librerias del proyecto y la variable `contexto` (`publico`/`interno`) en `perfil_pisa.json`, y aplicar las reglas por pila de `planes/criterios_limites_pisa.md` (seccion Investigacion por pila). Empezar por: contexto en el perfil, medir bundle solo en `use client` (Next), exencion de `inlineCritical` (Angular), `http.server` en produccion, MyISAM | El borrador del perfil trae `contexto` y `pila` detectados; cada regla por pila tiene su test
