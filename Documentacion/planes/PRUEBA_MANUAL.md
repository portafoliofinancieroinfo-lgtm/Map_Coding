# Prueba Manual End-to-End — Map_Coding

Guia paso a paso para verificar manualmente el **visor local** y el playbook completo de **Mundo** operado por un agente de IA con el CLI global `mapcoding` (`Api/cli.py`). No hay servidor MCP: el agente (Claude Code, Antigravity o Gemini CLI) ejecuta los comandos desde su terminal.

---

## Prerrequisitos

- Entorno Python configurado en `.venv\` y dependencias UI instaladas en `Ui/`.
- Comando `mapcoding` disponible (`.venv\Scripts\python.exe -m pip install -e .`) o, en su lugar, `.venv\Scripts\python.exe -m Api.cli`.
- Un proyecto frontend/React local de prueba (por ejemplo el propio `c:\Proyectos\Map_Coding\Ui` o un proyecto externo) para evaluar el Sello y probar `Mundo`.

---

## Parte 1: Visor local

1. Inicia el servidor HTTP desde la raiz del repositorio:
   ```powershell
   .venv\Scripts\python.exe -m Api.servidor
   ```
   *(Opcional en desarrollo con Vite hot-reload: ejecuta `Scripts\Arrancar.bat` y abre `http://127.0.0.1:5173`.)*
2. Abre `http://127.0.0.1:8765` en el navegador.
3. Verifica el endpoint base en otra terminal:
   ```powershell
   Invoke-RestMethod http://127.0.0.1:8765/api/salud
   ```
4. **Mapa, Scorecard y Sello estatico:**
   - En **Visor Front**, carga la ruta de un proyecto y verifica que el mapa se renderiza.
   - Ejecuta el **Scorecard** del proyecto y comprueba que calcula el puntaje sin errores.
   - Pulsa **Evaluar Sello** (`POST /api/auditoria/sello`) y verifica que devuelve el puntaje de originalidad y hallazgos por regla (`P01`..`Pxx`) sin ninguna llamada a modelos externos.

---

## Parte 2: CLI `mapcoding` desde el agente de IA

1. Desde la raiz del proyecto de prueba, inicializa el estado local: `mapcoding init --url http://127.0.0.1:5173` (crea `.map/`).
2. Pide al agente ejecutar `mapcoding --json mundo resumen --proyecto-ruta <proyecto_ruta>` y comprueba que devuelve JSON con `ok: true` y codigo de salida `0`.
3. Comprueba que un error controlado sale con codigo `1` y JSON en stderr: `mapcoding --json codigo leer --ruta-app <proyecto_ruta> --ruta-relativa no_existe.py`.

---

## Parte 3: Playbook completo en `Mundo`

Con el agente apuntando a un proyecto local (`proyecto_ruta`), ejecuta el siguiente flujo en orden:

1. **Guardar referente:** `mapcoding mundo guardar-referente --proyecto-ruta <proyecto_ruta> --url <url> --nombre <titulo> --motivo <motivo>`.
   - Verifica que aparece en **Docs y Archivos -> Decisiones y Propuestas -> Referentes** y que repetir la misma URL no duplica registros.
2. **Guardar documento:** `mapcoding mundo guardar-documento --proyecto-ruta <proyecto_ruta> --titulo <titulo> --markdown-archivo nota.md --fuente-url <url>` (puedes incluir un `<script>alert(1)</script>` de prueba para confirmar que `Modulos/Mundo/saneado.py` lo elimina antes de persistir).
   - Verifica que aparece en **Documentos** con el contenido saneado.
3. **Evaluar Sello inicial:** `mapcoding --json auditoria sello --ruta-app <proyecto_ruta>` y anota el puntaje inicial y las reglas detectadas.
4. **Proponer pantalla:** `mapcoding mapa pantalla-proponer --proyecto-ruta <proyecto_ruta> --nombre <nombre> --html-archivo propuesta.html`.
   - Verifica en **Propuestas** que se guarda saneada (`html_saneado`) sin scripts ni atributos `on*`.
5. **Tomar instantanea previa:** `mapcoding --json mundo conservar-instantanea --proyecto-ruta <proyecto_ruta> --archivos <archivo> --etapa antes` y anota el `grupo` que devuelve.
6. **Editar archivo:** `mapcoding codigo editar --ruta-app <proyecto_ruta> --ruta-relativa <archivo> --buscar <texto> --reemplazar <texto>` (o la edicion propia del agente) con una mejora acotada, por ejemplo corregir un hallazgo del Sello o aplicar tokens CSS.
7. **Verificar conservacion:** `mapcoding --json mundo conservar-verificar --proyecto-ruta <proyecto_ruta> --grupo <grupo>` para confirmar que no se perdieron funciones ni estructura esperada.
8. **Repuntuar y cerrar:** vuelve a ejecutar `auditoria sello` y compara con el paso 3; luego `mapcoding sprint hecho --ruta-app <proyecto_ruta> --grupo-conservacion <grupo> --json` debe devolver un veredicto `aprobado` o `rechazado` con motivos concretos.
   - Abre **Decisiones y Propuestas** en `http://127.0.0.1:8765` para confirmar que referentes, documentos, decisiones, propuestas e instantaneas coinciden con lo trabajado.
