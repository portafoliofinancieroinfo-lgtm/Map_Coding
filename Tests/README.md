# Tests

Suite automatizada de pruebas unitarias, de integracion HTTP en proceso, de seguridad, de contrato CI y de fronteras arquitectonicas de `Map_Coding`.

## Fronteras y reglas (`AGENTS.md`)

- **Aislamiento total de datos reales:** tal como establece `conftest.py`, ninguna prueba debe tocar `Datos/map_coding.db` ni lanzar subprocesos recursivos de `pytest`; el estado SQLite de cada test se aisla en rutas temporales (`tmp_path` + `monkeypatch`).
- **Guardian de fronteras:** `test_arquitectura.py` hace cumplir automaticamente el aislamiento de `Backend/`, cero imports cruzados entre `Modulos/*`, el desacoplamiento `Ui/Src/Base/` -> `Ui/Src/Modulos/`, la prohibicion de carpetas genericas (`utils`, `helpers`, `common`, `misc`) y los checks estaticos de UI.
- **Convenciones:** archivos y funciones de prueba en espanol sin tildes (`test_*.py`), verificados tambien por `ruff`.

## Inventario de suites y fixtures verificados

### Configuracion base
- `__init__.py` — Marcador del paquete de pruebas automatizadas.
- `conftest.py` — Fixtures compartidas y salvaguardas para aislar SQLite temporalmente sin modificar `Datos/map_coding.db`.

### Suites de prueba (`test_*.py`)
- `test_api.py` — Pruebas integrales de los endpoints HTTP de `Api/servidor.py` ejecutadas en memoria sobre `Enrutador` (salud, referentes, templates, tokens, codigo, mapa, auditoria, `cohesion_y_poda`, Examen PISA y exportaciones).
- `test_arquitectura.py` — Verificacion AST/estatica de fronteras entre `Api/`, `Modulos/`, `Backend/` y `Ui/Src/Base/`, ausencia de carpetas genericas y auditoria estatica de UI sin regresiones.
- `test_ci.py` — Validacion del contrato de integracion continua (workflow de GitHub Actions, `pyproject.toml` y scripts obligatorios en `Ui/package.json`).
- `test_ciclo_mejora.py` — Flujo completo de mejora verificada de pantallas: instantanea `antes`, propuesta, edicion segura de archivo de proyecto, verificacion de conservacion y reevaluacion del Sello.
- `test_cobertura_modulos.py` — Pruebas unitarias con mocks sobre rutas criticas de `Modulos/*`.
- `test_sprint_hecho.py` — Puerta de "hecho" de un sprint (`mapcoding sprint hecho`): veredicto, motivos, chequeos omitidos y codigo de salida.
- `test_enrutador.py` — Pruebas unitarias del enrutador HTTP puro stdlib (`Api/enrutador.py`: rutas dinamicas, `Peticion`, `Respuesta`, `ErrorHttp`, `ErrorValidacion`).
- `test_mapa.py` — Pruebas del motor de analisis estatico `Modulos.Mapa` (`indice`, deteccion de capas, rutas y handlers sobre proyectos fixture).
- `test_medidor_estructura.py` — Pruebas del medidor estructural de repositorios (peso, archivos sueltos en raiz, carpetas duplicadas como `docs/` + `Documentacion/`, carpetas huerfanas y vacias).
- `test_mundo.py` — Pruebas unitarias y de integridad sobre tablas `mundo_*` (`Backend/esquema.sql`) y operaciones de `Modulos/Mundo/`.
- `test_seguridad_abuso.py` — Pruebas de resistencia frente a prompt injection (`<contenido_externo>`), path traversal, SSRF y entradas HTTP malformadas.
- `test_sello.py` — Pruebas unitarias y comparativas del motor del Sello de Originalidad sobre proyectos sinteticos.
- `test_validacion.py` — Pruebas unitarias de las reglas de entrada y saneamiento en `Backend/validacion.py`.

### Fixtures (`fixtures/`)
- `fixtures/sello/` — Proyectos minimos de referencia usados por `test_sello.py` para calibrar el Sello de Originalidad:
  - `fixtures/sello/plantilla_generica/` (`App.tsx`, `estilos.css`) — Caso sintetico con patrones genericos penalizables.
  - `fixtures/sello/proyecto_cuidado/` (`App.tsx`, `tokens.css`) — Caso sintetico con tokens propios e intencionalidad de diseno que aprueba el Sello.

## Comandos de verificacion

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m ruff check Api Backend Modulos Tests
```
