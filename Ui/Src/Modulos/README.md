# Ui/Src/Modulos

Submodulos funcionales de las pantallas de `Map_Coding` montados desde `Ui/Src/App.tsx`. Cada carpeta agrupa las vistas y estilos especificos de un dominio del estudio consumiendo la capa compartida `Ui/Src/Base/`.

## Fronteras y reglas (`AGENTS.md`)

- **Dependencia hacia `Base/`:** todos los submodulos consumen cliente HTTP, tipos y primitivas desde `../../Base/*`; `Ui/Src/Base/` jamas importa de vuelta desde `Ui/Src/Modulos/`.
- **Cero componentes huerfanos:** todo archivo `.tsx` dentro de `Ui/Src/Modulos/` debe estar referenciado activamente en el arbol de la aplicacion (auditado por `_check_cohesion_y_poda` en `Modulos/Auditoria/auditor.py`).
- **Calidad estatica de estilos y JSX:** las hojas CSS locales (`mapa.css`, `referentes.css`) y los componentes `.tsx` pasan por `auditor_ui_externa` (`ui_css_muerto`, `ui_duplicados_jsx`, `ui_paridad_estilos`, `ui_usos_componentes`).
- **Prohibidas carpetas genericas:** no introducir `utils/`, `helpers/`, `common/` ni `misc/`.

## Inventario de los 8 submodulos reales

1. `Analisis/`
   - `Analisis.tsx` (`Analisis`) — Vista consolidada **Analisis** (`vista === "analisis"`): diagnostico unificado del proyecto (Scorecard 0-100, Examen PISA, Sello de Originalidad) que integra las subvistas de `Auditoria` y `Codigo`.
2. `Auditoria/`
   - `Auditoria.tsx` (`Auditoria`) — Panel de Auto-Auditoria del estudio y auditoria tecnica estatica/visual de UI (CSS muerto, duplicados JSX, paridad de estilos, uso de componentes y proporciones). Montado dentro de `Analisis/Analisis.tsx`.
3. `Codigo/`
   - `Codigo.tsx` (`Codigo`) — Explorador en solo lectura, diagnostico de proyectos, generador por arquetipo y **Cartografia Front-API-Back-SQL** (integrado en `Analisis/Analisis.tsx`).
   - `ReferentesArquitectura.tsx` (`ReferentesArquitectura`) — Comparador y catalogo de arquitecturas de referencia en el espacio **Back** (`tabBack === "arquitecturas"`).
   - `EntornoBackend.tsx` (`EntornoBackend`) — Inspector de entorno Python/sistema y base de datos SQLite en el espacio **Back** (`tabBack === "entorno"`).
4. `Documentacion/`
   - `Documentacion.tsx` (`Documentacion`) — Espacio **Documentacion** (`vista === "documentacion"`): visor vivo de contratos en `Documentacion/`, plantillas estructurales y referencias documentales.
   - `MarkdownDoc.tsx` (`MarkdownChat`) — Renderizador seguro de contenido Markdown usado por `Documentacion.tsx`.
5. `Frontend/`
   - `ComponentesUi.tsx` (`VistaUi`, `ComponentesUi`) — Playground de componentes, **Inspector visual en vivo** (con marcadores `#n` y generacion de `CAMBIOS MAPA`) y **Catalogo vivo** sincronizado por hash.
   - `TemplatesExtraidas.tsx` (`TemplatesExtraidas`) — Gestion y exportacion multi-framework (HTML/CSS, React, Vue, Svelte) de templates extraidas.
   - `TokensUi.tsx` (`TokensUi`) — Editor y verificador de Design Tokens y contraste WCAG 2.1.
   - `LandingsUi.tsx` (`LandingsUi`) — Constructor y previsualizador guiado de landings.
   *(Estos cuatro componentes se integran como subpestañas dentro del espacio **Front** orquestado por `Referentes/Referentes.tsx`).*
6. `Mapa/`
   - `MapaVisual.tsx` (`MapaVisual`) — Espacio inicial **Mapa Visual** (`vista === "mapa"`): lienzo vivo, catalogo visual de objetos/pantallas y trazabilidad de relaciones Front-Back-SQL.
   - `mapa.css` — Estilos dedicados del lienzo e interfaz tipo IDE del Mapa Visual (`.mapa-ide`, `.mapa-barra`, campos y paneles).
7. `Mundo/`
   - `Mundo.tsx` (`Mundo`) — Espacio **Mundo** (`vista === "mundo"`): memoria persistente del proyecto en SQLite (referentes guardados, documentos resumidos con fuente, hallazgos del Sello, decisiones registradas y propuestas de mejora sobre pantallas).
8. `Referentes/`
   - `Referentes.tsx` (`Referentes`) — Espacio **Front** (`vista === "front"`): alta, captura, analisis y curaduria de referentes web/locales/Git, ademas de contenedor de las vistas de `Frontend/` (`TemplatesExtraidas`, `TokensUi`, `ComponentesUi`, `LandingsUi`).
   - `referentes.css` — Estilos de muestras cromáticas y tarjetas de referentes (`.ref-muestras`, `.ref-muestra`).

## Comandos de verificacion

```powershell
npm --prefix Ui run lint
npm --prefix Ui run typecheck
npm --prefix Ui run build
.venv\Scripts\python.exe -m pytest Tests/test_arquitectura.py -q
```
