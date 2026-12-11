# Pendientes

Fuente unica de lo que queda por hacer (regla en `AGENTS.md`). Borrar cada pendiente al terminarlo.

Formato: `P-NNN | estado | alta | que y por que | hecho cuando`

- P-001 | abierto | 2026-12-11 | `front_sin_inline_excesivo` falla en Map_Coding: mas de 8 estilos inline (p. ej. `Ui/Src/App.tsx:312`, `Ui/Src/Base/SelloExoneracion.tsx:35`). Moverlos a clases CSS | La pregunta aprueba (8 o menos ocurrencias)
- P-002 | abierto | 2026-12-11 | `front_carga_diferida` falla: ningun `React.lazy`/`Suspense`/`import()` en la UI. Cargar con `lazy` los modulos de `Ui/Src/Modulos/*` (ya hay chunks por modulo en `vite.config.ts`) | La pregunta aprueba y el build sigue generando los chunks
- P-003 | abierto | 2026-12-11 | `back_consultas_sin_select_asterisco` falla: `SELECT *` en `Modulos/Codigo/referentes_arquitectura.py:193` (y lineas 198, 247, 254) y `Modulos/Mundo/decisiones.py:71`. Listar columnas explicitas | La pregunta aprueba y los tests de esos modulos pasan
- P-004 | abierto | 2026-12-11 | `back_observabilidad_logs` falla: el backend no usa `logging`. Configurar un logger en `Api/servidor.py` y registrar errores 5xx y arranque | La pregunta aprueba y `/api/metricas` sigue funcionando
- P-005 | abierto | 2026-12-11 | Aplicar `Documentacion/planes/criterios_limites_pisa.md`: guardar el criterio (fuente, tipo, razon) junto a cada limite en `examen_pisa.py`/`auditor.py` y mostrarlo en el borrador del perfil; bajar `MAX_CHUNK_JS_KB` a 500; sacar `limite_archivos_recorrido` de la puntuacion; contar solo estilos inline estaticos en `front_sin_inline_excesivo`; investigar los limites del Sello | Cada limite del borrador trae `criterio`; el chequeo de inline ignora estilos con valores dinamicos
