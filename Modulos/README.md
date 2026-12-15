# Modulos

Capa de lógica de dominio de `Map_Coding`, dividida en 6 submódulos autónomos que implementan auditoría, análisis y generación de código, estilos WCAG en `.map/`, cartografía CLI, memoria por proyecto (`Mundo`) e ingesta de referentes visuales.

## Fronteras y dependencias

- **Capa intermedia del flujo unidireccional:** `Api/ -> Modulos/ -> Backend/`.
- **Cero imports cruzados entre `Modulos/*`:** `Auditoria`, `Codigo`, `Estilos`, `Mapa`, `Mundo` y `Referentes` **no pueden importarse entre sí**. Esta regla se valida automáticamente en `Modulos/Auditoria/auditor.py` (`fronteras_arquitectura`) y en la suite de tests.
- **Dependencias permitidas:** cada submódulo solo puede importar de la librería estándar, de sus propios archivos internos y de `Backend/` (`Modulos/Mapa` opera incluso solo con librería estándar). Ningún submódulo importa desde `Api/` ni `Ui/`.
- **Orquestación externa:** cualquier flujo que combine dos o más submódulos (por ejemplo, evaluar `Auditoria.sello` y guardar hallazgos en `Mundo.hallazgos`, o la puerta `mapcoding sprint hecho`) vive en `Api/` (`servidor.py`, `rutas_*.py`, `cli.py`, `sprint.py`).
- **Prohibidas carpetas genéricas:** no se permiten directorios `utils/`, `helpers/`, `common/` ni `misc/`.

## Inventario de archivos y submódulos

- `__init__.py`: Inicializador del paquete raíz `Modulos`.
- `Auditoria/`: Auto-auditoría del estudio y de proyectos externos, auditoría técnica de UI, examen determinista PISA (documentación, front, back, OWASP ASVS) y motor del Sello de Originalidad.
- `Codigo/`: Cartografía estructural `Front <-> API <-> Back <-> SQL`, explorador/editor con diff, generador de apps por arquetipos, auto-inspector de stack, medidor físico de estructura y referentes de arquitectura.
- `Mapa/`: Motor CLI autónomo en librería estándar (`python -m Modulos.Mapa`) para consultar `indice`, `usos`, `capas`, `disco`, `paridad`, `paridad-back`, `duplicados`, `css-muerto`, `bd` y `verificar` sobre directorios `.mapa`.
- `Estilos/`: Validación WCAG 2.1 de propuestas de estilo, guardado en `.map/propuestas/`, exportación a CSS/Tailwind y activación en `.map/tokens.json` (`mapcoding estilos ...`).
- `Mundo/`: Memoria persistente y saneada por proyecto (`referentes`, `documentos`, `hallazgos`, `decisiones`, `propuestas` e instantáneas de conservación funcional).
- `Referentes/`: Ingesta y análisis de referentes web/locales, extracción y exportación multi-framework de templates, design tokens/WCAG, catálogo vivo de piezas y proxy mismo-origen para el inspector visual en vivo.

## Comandos relevantes

- **Ejecución del motor de análisis de mapas:**
  ```powershell
  .venv\Scripts\python.exe -m Modulos.Mapa <RAIZ> indice
  ```
- **Verificación de fronteras, lint y tests:**
  ```powershell
  .venv\Scripts\python.exe -m ruff check Modulos
  .venv\Scripts\python.exe -m pytest -q
  ```
