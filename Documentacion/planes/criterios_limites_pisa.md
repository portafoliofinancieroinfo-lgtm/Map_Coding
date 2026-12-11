# Criterios de los limites del Examen PISA

Cada limite numerico debe poder responder: de donde sale, por que ese valor y cuando se ajusta. Tipos de fuente: **norma** (estandar publicado), **referencia de herramienta** (valor por defecto de una herramienta conocida), **heuristica propia** (decision nuestra, sin norma; se declara como tal). Investigacion hecha el 2026-12-11.

| Limite | Valor hoy | Fuente y tipo | Decision |
|---|---|---|---|
| `limite_asset_kb` (peso de un asset o chunk) | 500 KB | [Vite](https://v4.vite.dev/config/build-options): aviso por defecto de 500 kB sin comprimir, "relacionado con el tiempo de ejecucion". Referencia de herramienta; su origen exacto no esta documentado. | **Mantener 500.** Ajustar solo con la documentacion del proyecto. |
| `MAX_CHUNK_JS_KB` | 750 KB | Sin fuente: es mas laxo que la referencia de Vite. | **Bajar a 500** para alinearlo (Map_Coding: mayor chunk 223 KB, aprueba). Aplicado. |
| `MAX_TOTAL_BUNDLE_KB` | 2048 KB | [web.dev](https://web.dev/articles/performance-budgets-101): presupuesto de 170 KB comprimidos para recursos criticos; [Lighthouse](https://developer.chrome.com/docs/lighthouse/performance/total-byte-weight): objetivo total 1600 KiB, falla sobre 5000 KiB (transferido, comprimido). Un bundle sin comprimir de 2048 KB equivale a unos 600 KB comprimidos, dentro del objetivo. Heuristica propia anclada a normas. | **Mantener 2048**, documentado como heuristica. |
| `MAX_FUENTE_KB` (archivo de fuente) | 150 KB | No se encontro presupuesto en KB; [web.dev](https://web.dev/articles/reduce-webfont-size) solo recomienda WOFF2 y subconjuntos. | **Mantener 150 como heuristica propia** y marcar "sin fundamento externo". |
| `limite_inline_max` (estilos inline) | 8 | [Guia CSP](https://content-security-policy.com/examples/allow-inline-style): los estilos inline obligan a `unsafe-inline`, nonce o hash, y debilitan la proteccion. Consenso de las fuentes: valores que cambian en ejecucion (posiciones calculadas) son legitimos; los estaticos van en clases. `2_SELLO.md` regla `P07` ya lo trata como defecto. | **El numero no tiene fundamento; el criterio correcto no es contar.** Contar solo los estilos estaticos (sin `{variable}` dentro) y mantener un tope bajo. Aplicado: cuenta solo estaticos (los de valor dinamico no cuentan; un objeto multilinea se asume estatico). Sobre Map_Coding quita unos 20 de 479: la deuda real sigue siendo cercana a 460. |
| `limite_archivos_recorrido` | 800 | Tope operativo del escaner, no mide calidad. | Ya no puntua: es solo un tope de seguridad del escaner, marcado `operativo`. |
| `MAX_VISTAS_NAV` | 7 | Heuristica de carga cognitiva, sin norma de navegacion. | **Mantener como heuristica propia.** |
| Contraste de texto | 4.5:1 | WCAG 2.1 AA. | Norma. No se ajusta. |
| Sello: hero 800 px, 80 palabras, 3 tamanos tipograficos | varios | **No investigado todavia.** | Pendiente de investigar antes de defenderlos (ver `PENDIENTES.md` si se registra). |

## Regla para el perfil
El borrador del perfil muestra el `criterio` de cada variable (`CRITERIOS_VARIABLES`). Un perfil solo puede subir un limite con el criterio de esta tabla mas la documentacion del proyecto. Un limite sin fuente no se puede usar como argumento ni a favor ni en contra: hay que fundamentarlo primero.
