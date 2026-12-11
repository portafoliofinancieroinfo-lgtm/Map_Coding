# Ui/Src/Base

Capa transversal de fundamentos de la interfaz web: cliente HTTP tipado, contratos TypeScript, tokens y hojas CSS del estudio, paletas de datos, persistencia local de preferencias y componentes primitivos reutilizables.

## Fronteras y reglas (`AGENTS.md`)

- **Aislamiento estricto hacia arriba:** `Ui/Src/Base/` **nunca importa desde `Ui/Src/Modulos/`** (ni mediante rutas relativas `../Modulos` ni `/Modulos/`). Esta regla se verifica de forma automatica en `Tests/test_arquitectura.py::test_ui_base_no_importa_modulos`.
- **Unico punto de acceso HTTP:** las llamadas a `/api/*` se centralizan en `api.ts` devolviendo `ResultadoApi<T>` sin fabricar datos simulados ni silenciar fallos.
- **Separacion entre estilos de UI y datos exportables:** los tokens visuales del estudio viven en `tokens.css`, `estudio.css` e `intuitivo.css`, mientras que las paletas que funcionan como datos (muestras WCAG, iframes, exportaciones y playgrounds) viven en `paletas.ts` y `colores.ts`.
- **Prohibidas carpetas genericas:** no crear subcarpetas `utils/`, `helpers/`, `common/` ni `misc/`.

## Inventario de archivos reales

- `api.ts` — Cliente HTTP centralizado hacia `/api/*` (`ResultadoApi<T>`), cubriendo salud del servidor, estado MCP/IA, referentes web, templates extraidos, tokens WCAG, componentes/catalogo/inspector, codigo/cartografia, auditoria, sello y mundo del proyecto.
- `tipos.ts` — Contratos e interfaces TypeScript compartidos en toda la UI (`VistaEstudio`, `SaludServidor`, `ClienteIa`, `EstadoIa`, `ReferenteWeb`, `TemplateExtraido`, tipos de cartografia, auditoria, sello y mundo).
- `componentes.tsx` — Primitivas de interfaz guiada reutilizables por los modulos: `Paso`, `Avanzado`, `Aviso` y `Ayuda`.
- `IndicadorIa.tsx` — Componente `IndicadorIa` que muestra en la barra lateral si hay clientes IA conectados por MCP (`EstadoIa`).
- `BloqueoModoIa.tsx` — Componente `BloqueoModoIa` para informar y guiar al usuario cuando una accion requiere sesion activa de agente IA por MCP.
- `preferencias.ts` — Lectura y escritura en `localStorage` del tema visual (`TemaEstudio`: `grafito`, `negro`, `esmeralda`, `purpura`), ruta de proyecto activa (`CLAVE_RUTA_PROYECTO`) y modo de red IA (`ModoRedIA`).
- `VistaDiferida.tsx` — Envoltorio de cada espacio de `App.tsx`: monta el contenido (y descarga su chunk con `React.lazy`) la primera vez que se abre y despues lo mantiene oculto para conservar su estado.
- `estilos-extraidos.css` — Clases `e-<hash>` generadas al migrar los estilos inline estaticos de la UI (P-001); cada una conserva el efecto exacto del estilo original. Ante un estilo nuevo, preferir una clase con nombre en `intuitivo.css`.
- `colores.ts` — Utilidades tipadas de color para piezas UI (`CLAVES_COLOR`, `coloresPorDefecto`, `textoSobre`, `clasesColores`, `variablesColores`).
- `paletas.ts` — Constantes de datos cromáticos (`MUESTRAS_TEMA`, `PALETA_PLAYGROUND_OSCURA`, `PALETA_PLAYGROUND_CLARA`, `PALETA_LANDING_INICIAL`, `TEXTO_BOTON_EXPORTADO`, `MUESTRA_WCAG`, `COLORES_CAMPO_DEFECTO`, `IFRAME_VISTA_PREVIA`).
- `tokens.css` — Variables CSS raiz (`:root`) y definiciones de los 4 temas del estudio (`data-tema="grafito" | "negro" | "esmeralda" | "purpura"`).
- `estudio.css` — Estilos estructurales del layout principal, barra lateral, tarjetas, tablas, controles, lienzo y grillas Bento.
- `intuitivo.css` — Estilos especificos de las primitivas guiadas (`Paso`, `Avanzado`, `Aviso`, `Ayuda`).

## Comandos de verificacion

```powershell
npm --prefix Ui run lint
npm --prefix Ui run typecheck
.venv\Scripts\python.exe -m pytest Tests/test_arquitectura.py -q
```
