---
name: sprint-qa-front
description: QA de front de un sprint con IA. Emula la aplicacion completa con datos de prueba, recorre cada pantalla en varios tamanos con Playwright, comprueba que nada quede sobrepuesto, cortado o desbordado y que cada flujo funcione de punta a punta, y lo cierra con las auditorias UI del CLI mapcoding.
---

# Sprint: QA de front

Parte de `sprint-qa`. Va despues del back. La idea es usar la aplicacion como la usaria una persona, con datos, en todas sus pantallas y tamanos, y no solo leer el codigo.

`Map_Coding` no trae un motor propio de recorrido de pantallas (regla 7 de `AGENTS.md`): el recorrido lo haces tu con Playwright desde tu terminal, y `Map_Coding` aporta las auditorias deterministas (proporciones, contraste, conservacion, sello).

## 1. Preparar
1. **Datos de prueba:** usa la base de pruebas que dejo `sprint-qa-back`, nunca la real. Si no existe, creala y siembrala por la API del proyecto con: estado vacio, volumen tipico, muchos registros (para listas y tablas largas), textos muy largos, acentos y caracteres especiales, y valores limite.
2. **Arrancar la app** contra esa base y anota la URL local (`http://127.0.0.1:<puerto>`).
3. **Playwright:** si el proyecto no lo tiene, instalalo como dependencia de desarrollo del proyecto (`npm i -D @playwright/test` o `pip install playwright`) y `playwright install chromium`, avisando al usuario de lo que instalas.
4. **Inventario de pantallas:** saca las rutas del router del front y de `mapcoding --json codigo mapa --ruta-app <ruta>`. Para cada pantalla lista sus estados: vacio, con datos, con muchos datos, cargando, error de API y formulario con errores.

## 2. Recorrer cada pantalla en cada tamano
Tamanos minimos: `375x812` (movil), `768x1024` (tableta), `1366x768` (portatil) y `1920x1080` (escritorio). Por cada pantalla, estado y tamano:
1. Navega, espera a que termine de cargar y toma una captura de pagina completa. Guardalas en una carpeta del QA del sprint (`.map/qa/<fecha>/`), con nombre `pantalla-estado-tamano.png`.
2. Registra los errores de consola y las peticiones fallidas (4xx o 5xx no esperados). Ambos cuentan como fallo.
3. Corre la revision de disposicion con `page.evaluate`:
   ```js
   () => {
     const visible = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
       return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && Number(s.opacity) > 0; };
     const nombre = e => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''} "${(e.innerText || e.value || '').trim().slice(0, 30)}"`;
     const els = [...document.querySelectorAll('button, a, input, select, textarea, label, img, svg, h1, h2, h3, h4, p, li, td, th, [role]')].filter(visible);
     const sobrepuestos = [];
     for (let i = 0; i < els.length; i++) for (let j = i + 1; j < els.length; j++) {
       const a = els[i], b = els[j];
       if (a.contains(b) || b.contains(a)) continue;
       const r1 = a.getBoundingClientRect(), r2 = b.getBoundingClientRect();
       const ancho = Math.min(r1.right, r2.right) - Math.max(r1.left, r2.left);
       const alto = Math.min(r1.bottom, r2.bottom) - Math.max(r1.top, r2.top);
       if (ancho > 2 && alto > 2) sobrepuestos.push([nombre(a), nombre(b)]);
     }
     const raiz = document.documentElement;
     const desborde_horizontal = raiz.scrollWidth > raiz.clientWidth;
     const cortados = els.filter(e => { const s = getComputedStyle(e);
       return s.overflow === 'hidden' && s.textOverflow !== 'ellipsis' && e.scrollWidth > e.clientWidth + 1; }).map(nombre);
     const pequenos = els.filter(e => e.matches('button, a, input, select') && (e.getBoundingClientRect().width < 24 || e.getBoundingClientRect().height < 24)).map(nombre);
     return { sobrepuestos, desborde_horizontal, cortados, pequenos };
   }
   ```
   - `sobrepuestos`: elementos que se pisan. Miralos en la captura: un modal, un menu desplegable o un badge puesto a proposito se anota como aceptado con su motivo; todo lo demas es un fallo.
   - `desborde_horizontal`: la pagina tiene scroll lateral. Fallo.
   - `cortados`: texto recortado sin puntos suspensivos. Fallo.
   - `pequenos`: controles tactiles por debajo de 24x24 px (WCAG 2.2, 2.5.8). Fallo, salvo enlaces dentro de un parrafo.
4. **Mira las capturas tu mismo.** El script no ve todo: alineacion, jerarquia, espacios raros, contraste visible e imagenes rotas se revisan en la imagen.

## 3. Probar que las cosas funcionen
Con los datos sembrados, recorre cada flujo de las historias de punta a punta, como lo haria una persona:
- Crear, editar y borrar: lo que haces en la pantalla aparece en el back (comprueba con la API) y en las demas pantallas que lo muestran, tambien al recargar.
- Formularios: envio valido, campos obligatorios vacios, formatos invalidos y textos largos. Los errores se ven junto al campo y no se pierde lo escrito.
- Navegacion: cada enlace y boton lleva a donde dice; atras y recargar no rompen la pantalla.
- Busqueda, filtros, orden y paginacion con muchos registros.
- Estados de espera y error: corta la API (o simula un 500 con `page.route`) y comprueba que la pantalla muestra un mensaje claro y no queda en blanco.
- Teclado: se llega a cada control con Tab, el foco se ve y Enter o Espacio lo activan.

Si el proyecto ya tiene pruebas de punta a punta, agrega aqui las de los flujos nuevos para que el siguiente sprint las repita.

## 4. Auditorias deterministas de Map_Coding
1. `mapcoding --json auditoria ui --ruta-app <ruta> --url-app <url> --incluir-proporciones` (desborde o recorte por tamano, CSS muerto, duplicados).
2. `mapcoding --json auditoria sello-render --url-app <url> --ruta-app <ruta>`.
3. Contraste de los colores nuevos: `mapcoding front tokens contraste --color-a ... --color-b ...` o `mapcoding estilos validar --archivo propuesta.json`.
4. Conservacion por historia: `mapcoding --json mundo conservar-verificar --proyecto-ruta <ruta> --grupo <h-001>`.

## Resultado para el informe
Front aprobado o rechazado, y una tabla pantalla por tamano con aprobado o fallo. Cada fallo lleva su captura, que se vio y como reproducirlo. Lista aparte los sobrepuestos aceptados con su motivo. Corrige cada fallo y repite solo las pantallas afectadas, en todos los tamanos.

## Reglas
- Ningun fallo se da por bueno sin mirarlo en la captura.
- Los datos de prueba se quedan en la base de pruebas; al terminar, borra lo que creaste si el proyecto no tiene una base de pruebas desechable.
- No subas capturas con datos reales de usuarios.
