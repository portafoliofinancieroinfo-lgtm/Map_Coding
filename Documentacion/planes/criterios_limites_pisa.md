# Criterios de los limites del Examen PISA

Cada limite numerico debe poder responder: de donde sale, por que ese valor y cuando se ajusta. Tipos de fuente: **norma** (estandar publicado), **referencia de herramienta** (valor por defecto de una herramienta conocida), **heuristica propia** (decision nuestra, sin norma; se declara como tal). Investigacion hecha el 2026-12-11.

| Limite | Valor hoy | Fuente y tipo | Decision |
|---|---|---|---|
| `limite_asset_kb` (peso de un asset o chunk) | 500 KB | [Vite](https://v4.vite.dev/config/build-options): aviso por defecto de 500 kB sin comprimir, "relacionado con el tiempo de ejecucion". Referencia de herramienta; su origen exacto no esta documentado. | **Mantener 500.** Ajustar solo con la documentacion del proyecto. |
| `MAX_CHUNK_JS_KB` | 750 KB | Sin fuente: es mas laxo que la referencia de Vite. | **Bajar a 500** para alinearlo (Map_Coding: mayor chunk 223 KB, aprueba). Aplicado. |
| `MAX_TOTAL_BUNDLE_KB` | 2048 KB | [web.dev](https://web.dev/articles/performance-budgets-101): presupuesto de 170 KB comprimidos para recursos criticos; [Lighthouse](https://developer.chrome.com/docs/lighthouse/performance/total-byte-weight): objetivo total 1600 KiB, falla sobre 5000 KiB (transferido, comprimido). Un bundle sin comprimir de 2048 KB equivale a unos 600 KB comprimidos, dentro del objetivo. Heuristica propia anclada a normas. | **Mantener 2048**, documentado como heuristica. |
| `MAX_FUENTE_KB` (archivo de fuente) | 150 KB | No se encontro presupuesto en KB; [web.dev](https://web.dev/articles/reduce-webfont-size) solo recomienda WOFF2 y subconjuntos. | **Mantener 150 como heuristica propia** y marcar "sin fundamento externo". |
| `limite_inline_max` (estilos inline) | 8 | [Guia CSP](https://content-security-policy.com/examples/allow-inline-style): los estilos inline obligan a `unsafe-inline`, nonce o hash, y debilitan la proteccion. Consenso de las fuentes: valores que cambian en ejecucion (posiciones calculadas) son legitimos; los estaticos van en clases. `2_SELLO.md` regla `P07` ya lo trata como defecto. | **El numero no tiene fundamento; el criterio correcto no es contar.** Contar solo los estilos estaticos (sin `{variable}` dentro) y mantener un tope bajo. Aplicado: cuenta solo estaticos (objeto con todos sus valores literales, una o varias lineas; los que llevan un valor calculado no cuentan). Map_Coding migro 432 a clases (`estilos-extraidos.css`); quedan 47 con algun valor calculado, legitimos segun este criterio. |
| `limite_archivos_recorrido` | 800 | Tope operativo del escaner, no mide calidad. | Ya no puntua: es solo un tope de seguridad del escaner, marcado `operativo`. |
| `MAX_VISTAS_NAV` | 7 | Heuristica de carga cognitiva, sin norma de navegacion. | **Mantener como heuristica propia.** |
| Contraste de texto | 4.5:1 | WCAG 2.1 AA. | Norma. No se ajusta. |
| Sello: hero 800 px, 80 palabras, 3 tamanos tipograficos | varios | **No investigado todavia.** | Pendiente de investigar antes de defenderlos (ver `PENDIENTES.md` si se registra). |

## Regla para el perfil
El borrador del perfil muestra el `criterio` de cada variable (`CRITERIOS_VARIABLES`). Un perfil solo puede subir un limite con el criterio de esta tabla mas la documentacion del proyecto. Un limite sin fuente no se puede usar como argumento ni a favor ni en contra: hay que fundamentarlo primero.

## Investigacion por pila (2026-12-11)
Informe de investigacion profunda "Limites de Calidad por Pila" (Downloads, no versionado). Revisado con espiritu critico: lo que sigue es lo que se adopta, con la fuerza real de cada fuente. Comprobado aparte: la afirmacion de NN/g sobre los "7 items" ([NN/g](https://www.nngroup.com/videos/number-items-navigation-menu/): "no es 7, pese al mito") y las Soft Navigations de Chrome 151 ([web.dev](https://web.dev/articles/vitals-spa-faq), [Chrome](https://developer.chrome.com/docs/web-platform/soft-navigations)).

### Variable nueva: contexto del proyecto
El informe separa **publico** (usuarios en movil y red lenta) de **interno/local** (localhost, panel, Electron). Casi todos los limites de red cambian: en local, el presupuesto de transferencia y la compresion HTTP son falsos positivos; siguen valiendo la interactividad (INP <= 200 ms) y la seguridad. El perfil debe declarar `contexto: publico | interno` (Map_Coding: interno/local) y los limites de red se evaluan segun el.

### Reglas por pila que se adoptan (fuente fuerte: documentacion oficial o norma)
| Si el proyecto usa... | Regla | Fuente |
|---|---|---|
| Cualquier SPA publica | JS inicial <= 170 KB comprimidos (~415-567 KB sin comprimir); el aviso de Vite (500 kB sin comprimir) es el techo, no el objetivo. En interno, 500-750 kB sin comprimir es aceptable. | [web.dev](https://web.dev/articles/performance-budgets-101), [Vite](https://vite.dev/config/build-options) |
| Next.js App Router | `largePageDataBytes` (128 kB) no aplica; el presupuesto cliente se mide solo sobre lo que alcanza `"use client"`. | [Next.js](https://nextjs.org/docs/messages/large-page-data) |
| Angular | Defecto de `angular.json`: initial 500 kB / 1 MB; en publico movil, 250/500 kB o main 170/250 kB. `inlineCritical` no cuenta como estilo inline (con nonce o hash). | [angular.dev](https://angular.dev/tools/cli/build), [web.dev](https://web.dev/articles/performance-budgets-with-the-angular-cli) |
| CSP estricta (`style-src 'self'`) | Cero `style=""` estaticos sin nonce/hash; se eximen valores dinamicos y plantillas de correo. CSS-in-JS en runtime (styled-components) choca con CSP. | [OWASP CSP](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html) |
| Python `http.server` | Prohibido en produccion (solo controles basicos de seguridad). Sirve para desarrollo y herramientas locales. | [Python](https://docs.python.org/3/library/http.server.html) |
| Cualquier backend | Logs estructurados en JSON, sin secretos ni PII (CWE-93). En Fastify v5 el logger viene desactivado: exigir `logger: true`. | [OWASP Logging](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html), [Fastify](https://fastify.dev/docs/latest/Reference/Logging/) |
| SQLite | WAL solo en disco local (no sobre red); respaldo con la Online Backup API (incluye `-wal`); migraciones complejas con tabla temporal e `integrity_check`. | [SQLite WAL](https://www.sqlite.org/wal.html), [Backup](https://www.sqlite.org/backup.html) |
| MySQL | Motor InnoDB (no MyISAM) y `mysqldump --single-transaction`. | Informe (fuente secundaria: reforzar con la documentacion de MySQL antes de implementar) |
| SPA publica con graficos, editores o mapas (chart.js, echarts, monaco, codemirror, leaflet, mapbox) | No van en el chunk inicial: importacion dinamica. Se exige la ubicacion, no un peso. | Heuristica (el informe no encontro pesos verificados) |
| Electron / localhost | El limite de transferencia no aplica (assets empaquetados); cuenta la fluidez (60 fps, trabajo pesado fuera del hilo principal). | [Electron](https://electronjs.org/docs/latest/tutorial/performance) |

### Reclasificaciones respecto a lo decidido antes
- **Vistas de navegacion (7):** el limite no es una norma; NN/g lo refuta para menus. Se conserva solo como **decision de diseno de Map_Coding** (consolidar espacios), no como criterio externo ni valido para otros proyectos. En otros proyectos el chequeo correcto es de visibilidad y contraste, no de conteo.
- **`MAX_CHUNK_JS_KB` 500:** coherente con el informe para publico. Para un proyecto interno el informe tolera hasta 750; el 500 sigue siendo un buen valor por defecto.
- **Bundle total 2048 KB:** el informe no lo contradice; confirma el factor sin comprimir/comprimido (gzip ~0,30-0,41x). Pasa a depender del contexto.

### Limites sin fuente fiable (siguen siendo heuristica; solo advertencia, nunca bloqueo)
Peso por imagen (orientativo: hero > 150-200 KB), numero de fuentes (> 4 WOFF2), `SELECT *` (sin norma; eximir migraciones), umbral de metricas y trazas por framework (exigir desde >= 2 servicios), numero de pruebas UI (cobertura orientativa 60/75/90 %, [Google](https://testing.googleblog.com/2020/08/code-coverage-best-practices.html)), peso en KB de librerias de graficos/editores/mapas.

### Cautelas sobre el informe
- Varias cifras de pesos de librerias (moment, lodash, joi, axios) vienen de blogs secundarios; sirven de orden de magnitud, no para fallar un examen por un numero exacto.
- Etiquetas "NORMA" generosas: WOFF2 en web.dev es una recomendacion, y Core Web Vitals son umbrales de Google, no de un organismo de estandares.
- Los datos de HTTP Archive (medianas) describen lo habitual, no lo recomendable.

### Reglas por pila sin chequeo automatico (decision al cerrar P-006)
No se implementan como regla del examen porque el codigo fuente no basta para decidirlas; las aplica la IA al proponer el perfil, citando este documento:
- **Next.js `use client`:** el examen no mide el bundle, solo busca patrones; el presupuesto cliente se evalua con `next build --analyze`.
- **Angular `inlineCritical`:** el CSS critico lo genera la compilacion, no esta en el codigo fuente, asi que no cuenta como estilo inline.
- **SQLite WAL sobre red:** depende de donde se despliega el archivo, no del codigo.
- **Logs JSON estructurados:** `back_observabilidad_logs` detecta que hay logger; el formato JSON se revisa al proponer el perfil.
Implementado: chunk JS de hasta 750 KB en proyectos `interno` (`MAX_CHUNK_JS_INTERNO_KB`).

### `SELECT *` (aplicado al cerrar P-003)
Sin norma en SQLite, PostgreSQL ni MySQL; heuristica. El examen solo marca `SELECT *` en **listados** (varias filas): el dano real es traer columnas anchas y acoplarse al esquema. Leer una fila (por id, `LIMIT 1` o `fetchone`) para serializarla entera esta exento. Map_Coding tenia unos 40; 15 eran listados y ahora usan columnas explicitas (mismo resultado).

### Limites del Sello (`sello.py`), cerrado P-005
Se busco fuente y no se encontro para ninguno; son **heuristicas propias** del detector de "plantilla generica", no normas. Se conservan como advertencia de diseno, nunca como criterio de accesibilidad:
| Limite | Valor | Razon | Fuente |
|---|---|---|---|
| Hero (R09) | > 800 px de alto a 1280x800 | Un hero mayor que la ventana oculta el contenido bajo el pliegue | Sin fuente |
| Texto en primera pantalla (R10) | > 80 palabras | Mucho texto sin jerarquia es sintoma de plantilla; se tolera mas en documentacion | Sin fuente |
| Escala tipografica (A01) | < 3 tamanos distintos | Menos de tres niveles no marcan jerarquia (titulo, cuerpo, apoyo) | Sin fuente; no confundir con WCAG 1.4.12 (espaciado ajustable, que no fija cantidades de tamanos) |
Regla: estos tres no pueden usarse para suspender por accesibilidad ni para justificar un cambio de perfil.
