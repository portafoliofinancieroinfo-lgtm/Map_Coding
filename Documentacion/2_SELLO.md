# 2. Sello de Originalidad de Map_Coding

## Proposito del Sello de Originalidad
El **Sello de Originalidad** mide en una escala de **0 a 100** si una interfaz esta resuelta con criterio de producto real y oficio tecnico, evitando tanto fallos estructurales de usabilidad como soluciones visuales genericas de plantilla.

Dentro de `Map_Coding`, actua como el **cuarto eje del Scorecard de proyecto** (junto con `back`, `front` y `documentacion`) y opera en dos modos complementarios:

- **Modo estatico (visor y CI ligero):** analiza archivos fuente, hojas de estilo, tokens, marcado HTML/JSX y estructura de componentes sin abrir navegador ni requerir cliente IA conectado. Permite obtener diagnostico inmediato desde el modo visor o en integracion continua.
- **Modo render (con Playwright):** abre la aplicacion en navegador headless (desktop y movil) para medir geometria real, desbordes, colisiones, contraste computado y estados visibles. Cuando existe cliente IA conectado, se complementa con evaluaciones de criterio (`ia`) sobre copy, coherencia visual y adecuacion al dominio.

---

## Niveles, exoneraciones y formula

### Niveles de severidad
| Nivel | Reglas | Peso | Politica |
| :--- | :--- | :---: | :--- |
| `piso` | `P01`–`P09` | **8** | **Casi no negociable.** Si se ejecuta en CI con el flag `--estricto`, cualquier hallazgo de nivel `piso` bloquea la validacion aunque el puntaje total sea alto. Solo se exonera con un motivo explicito de al menos 20 caracteres en `mundo_decisiones` (por ejemplo, colores de marca de un tercero que no se pueden cambiar). |
| `reflejo` | `R01`–`R11` | **4** | **Exonerable.** Detecta vicios visuales y lugares comunes de plantillas genericas. Puede exonerarse si el equipo registra una justificacion tecnica o de producto en `mundo_decisiones` (visible en **Mundo -> Decisiones**). |
| `acabado` | `A01`–`A04` | **1** | **Detalle de oficio.** Senala refinamientos opticos y de microinteraccion que elevan la calidad percibida sin bloquear entregas. Tambien es exonerable. |

### Exoneracion en `mundo_decisiones`
Cuando una regla de nivel `reflejo` responde a una decision deliberada del proyecto (por ejemplo, usar tarjetas uniformes en un catalogo visual por exigencia del dominio), se registra una entrada en la tabla SQLite `mundo_decisiones` indicando el codigo de la regla (`R01`–`R11`), el contexto y el motivo. Las reglas exoneradas con decision vigente en estado `aceptada` quedan documentadas y dejan de restar puntos en el calculo. Una regla `piso` (`P01`–`P09`) solo se exonera si el campo `decision` (o el titulo) trae un motivo de al menos 20 caracteres; con uno mas corto el hallazgo sigue activo y bloquea. Las reglas `acabado` (`A01`–`A04`) se exoneran igual que las `reflejo`.

### Formula de puntaje
```text
puntaje = max(0, 100 - sum(min(ocurrencias, 3) * peso))
```

- Cada regla contabiliza sus hallazgos activos (descontando los exonerados en `mundo_decisiones`: `reflejo` y `acabado` con cualquier motivo, `piso` solo con motivo de 20 caracteres o mas).
- Se aplica un **tope de 3 ocurrencias por regla** (`min(ocurrencias, 3)`) para impedir que un mismo patron repetido en varios archivos sature la nota a `0` y oculte otros problemas.
- Cada regla multiplica sus ocurrencias acotadas por el peso de su nivel (`8`, `4` o `1`), se suman todas las penalizaciones y el total se resta de `100`, con piso en `0`.
- **Ejemplo:** 1 regla `piso` con 2 ocurrencias (`2 * 8 = 16`), 1 regla `reflejo` con 4 ocurrencias (`min(4, 3) * 4 = 12`) y 2 reglas `acabado` con 1 ocurrencia cada una (`2 * 1 = 2`) suman `30` puntos penalizados, dando un puntaje final de **70 / 100** (y bloqueo en `--estricto` por la regla `piso` activa).

---

## Catalogo completo de las 24 reglas iniciales

### Nivel `piso` (`P01`–`P09`, peso 8)
| Codigo | Nivel | Modo | Que detecta | Como arreglarlo |
| :--- | :--- | :--- | :--- | :--- |
| `P01` | `piso` | `render` | Desborde horizontal no intencionado (`scrollWidth > innerWidth`) en desktop o movil, o contenedores con texto recortado que impide lectura. | Reemplazar anchos fijos por contenedores fluidos, aplicar `min-w-0` en flex/grid y permitir salto de linea natural. |
| `P02` | `piso` | `render` | Contraste insuficiente entre texto/icono y fondo por debajo de WCAG AA (`4.5:1` texto normal, `3:1` texto grande o controles). | Ajustar los pares color/fondo en los tokens del proyecto y verificarlos con el comprobador WCAG antes de exportar. |
| `P03` | `piso` | `render` | Solapamiento o colision geometrica entre elementos interactivos, textos o paneles visibles en el viewport. | Revisar reglas `position: fixed/absolute`, `z-index`, alturas fijas y puntos de quiebre responsive. |
| `P04` | `piso` | `estatico` | Controles inaccesibles por teclado: `outline: none` sin estilo de foco alternativo, o `div`/`span` con manejador de clic sin rol ni `tabindex`. | Usar elementos semanticos nativos (`<button>`, `<a>`, `<input>`) y definir `:focus-visible` de alto contraste. |
| `P05` | `piso` | `estatico` | Controles de formulario, botones de solo icono o imagenes informativas sin etiqueta accesible (`<label>`, `aria-label` o `alt`). | Asociar `<label>` explicito a cada campo, agregar `aria-label` a botones iconicos y `alt` descriptivo a imagenes utiles. |
| `P06` | `piso` | `render` | Objetivos tactiles o clicables demasiado pequenos en acciones principales (por debajo de `40x40 px` en movil o controles apretados). | Asegurar `min-width` y `min-height` suficientes mediante padding del area interactiva y separacion entre botones. |
| `P07` | `piso` | `estatico` | Valores crudos repetidos (colores hexadecimales, tipografias o radios ad-hoc) por fuera del sistema de tokens o abuso de estilos inline. | Centralizar colores, tipografia y espaciado en Design Tokens / variables CSS y consumirlos de forma uniforme. |
| `P08` | `piso` | `render` | Ausencia de estados de carga, vacio o error manejados: pantallas en blanco, fallos silenciosos o trazas tecnicas crudas mostradas al usuario. | Implementar estados vacios orientativos, indicadores de carga claros y mensajes de error comprensibles y recuperables. |
| `P09` | `piso` | `render` | Tipografia base ilegible o jerarquia invertida (cuerpo menor a `12 px`, interlineado menor a `1.25` en parrafos o titulos menores que el texto base). | Establecer tamano base >= `14 px`, interlineado confortable (`1.4`–`1.6`) y escala clara entre titulos y cuerpo. |

### Nivel `reflejo` (`R01`–`R11`, peso 4)
| Codigo | Nivel | Modo | Que detecta | Como arreglarlo |
| :--- | :--- | :--- | :--- | :--- |
| `R01` | `reflejo` | `estatico` | "Carditis" uniforme: todo el contenido encerrado en rejillas identicas de tarjetas con borde y sombra pesada sin diferenciacion funcional. | Alternar tablas compactas, listas estructuradas, bloques editoriales y agrupacion por espaciado limpio. |
| `R02` | `reflejo` | `estatico` | Gradientes genericos purpura/azul o neon aplicados por defecto sobre fondos oscuros o botones CTA sin vinculo con la marca. | Adoptar una paleta sobria propia del dominio con un acento primario definido y superficies contrastadas sin ruido. |
| `R03` | `reflejo` | `estatico` | Cabecera hero generica de relleno (pildora superior + titular centrado + parrafo largo + dos botones simetricos) en vistas de trabajo u operacion. | Abrir directamente sobre el espacio operativo, metricas o flujo principal en herramientas y paneles internos. |
| `R04` | `reflejo` | `estatico` | Proliferacion de insignias (`badges`) y pildoras de colores en cada fila o tarjeta, saturando el escaneo visual. | Reservar las etiquetas de estado para datos realmente accionables (alertas, estados criticos o filtros activos). |
| `R05` | `reflejo` | `render` | Uso indiscriminado de `backdrop-filter: blur` o sombras difusas apiladas que diluyen la jerarquia entre planos. | Definir 2 o 3 niveles claros de superficie con bordes sutiles y limitar el desenfoque a capas flotantes reales. |
| `R06` | `reflejo` | `estatico` | Muletilla iconografica: colocar un icono decorativo delante de cada titulo, item de lista o etiqueta sin aportar reconocimiento. | Mantener iconos solo en acciones, navegacion principal o indicadores de estado donde aceleren la lectura. |
| `R07` | `reflejo` | `render` | Ritmo visual plano: toda la vista comparte el mismo padding, peso tipografico y densidad sin zonas de reposo ni punto focal claro. | Crear contraste de densidad entre cabecera, area principal y paneles auxiliares, dejando aire alrededor del foco primario. |
| `R08` | `reflejo` | `ia` | Microcopy generico o promocional vacio ("Potencia tu productividad", "Todo en un clic", textos de relleno) en pantallas de uso diario. | Reescribir textos con vocabulario concreto del dominio, verbos accionables y mensajes breves sin adornos vacios. |
| `R09` | `reflejo` | `estatico` | Animaciones gratuitas en bucle, rebotes continuos o transiciones lentas en reposo que distraen de la tarea. | Restringir el movimiento a transiciones breves de respuesta al usuario y respetar `prefers-reduced-motion`. |
| `R10` | `reflejo` | `render` | Falta de jerarquia cromatica en acciones: varios botones compiten con el mismo peso visual o la vista carece de un acento univoco. | Dejar una unica accion primaria destacada por seccion y degradar las demas a estilos secundarios o de texto. |
| `R11` | `reflejo` | `ia` | Desalineacion entre la estetica visual y el `contexto_app` real (por ejemplo, una consola tecnica disfrazada de landing comercial). | Ajustar densidad, escala tipografica, paleta y composicion al tipo real de aplicacion y a su frecuencia de uso. |

### Nivel `acabado` (`A01`–`A04`, peso 1)
| Codigo | Nivel | Modo | Que detecta | Como arreglarlo |
| :--- | :--- | :--- | :--- | :--- |
| `A01` | `acabado` | `render` | Inconsistencia en radios de borde concentricos o desalineacion optica entre contenedores padre, hijos internos y lineas base. | Calcular radios internos coherentes (`radio_exterior - padding`) y alinear iconos y textos sobre la misma linea visual. |
| `A02` | `acabado` | `estatico` | Cifras dinamicas, tablas numericas o KPIs sin `font-variant-numeric: tabular-nums`, produciendo saltos horizontales al cambiar valores. | Aplicar `tabular-nums` en contadores, puntajes, importes, horas y columnas numericas. |
| `A03` | `acabado` | `render` | Truncamientos torpes (`...` en titulos cortos), botones cuya etiqueta salta a dos lineas o palabras huerfanas en encabezados clave. | Ajustar redaccion compacta, usar `white-space: nowrap` en controles cortos y `text-wrap: balance` en titulares. |
| `A04` | `acabado` | `estatico` | Microestados de interaccion incompletos (`:hover`, `:active`, `:disabled`, cursor inadecuado o cambios bruscos sin transicion). | Completar los estados interactivos en botones, filas clicables y enlaces con transiciones suaves de `120`–`200 ms`. |

---

## Afinidad con referentes (`sello_comparar_referentes`)
La funcion **`sello_comparar_referentes`** calcula un indice de afinidad **informativo de 0 a 100** entre la aplicacion evaluada y los referentes visuales registrados en el proyecto (pestana **Front -> Referentes** y memoria en **Mundo -> Referentes**).

- **Que compara:** tokens cromaticos, escala tipografica, densidad espacial, distribucion de superficies y patrones estructurales declarados en los referentes del mismo `contexto_app`.
- **Caracter estrictamente informativo:** esta metrica **no suma ni resta puntos** al Sello de Originalidad (`0–100`) ni bloquea ejecuciones en CI con `--estricto`.
- **Para que sirve:** orienta al equipo sobre si la interfaz mantiene el nivel de oficio y lenguaje visual de sus referentes elegidos, ayudando a detectar tanto desviaciones no buscadas (puntaje muy bajo frente a referentes clave) como clones demasiado literales que conviene diferenciar.
