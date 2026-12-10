# Modulos/Mapa

Motor autónomo de análisis estructural, indexación y verificación de proyectos implementado íntegramente con la librería estándar de Python, sin requerir la instalación local de `Map_editor` ni acceso a red.

## Fronteras y dependencias

- **Aislamiento total (stdlib pura):** no importa `Api/`, `Ui/`, `Backend/` ni ningún otro paquete de `Modulos/*`.
- **Operación local determinista:** trabaja sobre la carpeta `<RAIZ>/.agentes` (la única carpeta propia de Map_Coding en el proyecto; no escribe en `.claude` ni en otras carpetas de configuración; admite un `mapa.json` opcional) del repositorio objetivo, exponiendo tanto una interfaz programática (`ejecutar`) como un punto de entrada CLI (`python -m Modulos.Mapa`).

## Inventario de archivos

- `__init__.py`: Declara los subcomandos soportados en `COMANDOS` (`indice`, `usos`, `capas`, `disco`, `paridad`, `paridad-back`, `duplicados`, `css-muerto`, `bd`, `verificar`) y expone `ejecutar(raiz, comando, argumento=None, solo_back=False) -> tuple[int, str]`.
- `__main__.py`: Punto de entrada CLI del módulo; procesa argumentos posicionales y la bandera `--solo-back`, invoca `ejecutar(...)`, imprime la salida y propaga el código de retorno al sistema operativo.
- `motor.py`: Motor completo de inspección, mantenimiento y generación de galerías (`Fallo`, `Revisor`, `indice`, `usos`, `capas`, `disco`, `paridad`, `paridad_back`, `duplicados`, `css_muerto`, `bd`, `verificar`, `validar`, `cambios`, `auditar`, `proporciones`, `instalar`, `main`), con soporte para componentes React/TSX, variables CSS, rutas/capas Go y esquemas SQL.

## Comandos y puntos de entrada

- **Uso por línea de comandos:**
  ```powershell
  .venv\Scripts\python.exe -m Modulos.Mapa <RAIZ> {indice|usos|capas|disco|paridad|paridad-back|duplicados|css-muerto|bd|verificar} [argumento] [--solo-back]
  ```
- **Ejemplos frecuentes:**
  ```powershell
  .venv\Scripts\python.exe -m Modulos.Mapa c:\Proyectos\MiApp indice
  .venv\Scripts\python.exe -m Modulos.Mapa c:\Proyectos\MiApp usos BotonPrimario
  .venv\Scripts\python.exe -m Modulos.Mapa c:\Proyectos\MiApp verificar --solo-back
  ```
