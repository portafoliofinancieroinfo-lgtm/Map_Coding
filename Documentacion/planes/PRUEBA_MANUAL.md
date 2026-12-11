# Prueba Manual End-to-End — Map_Coding

Guia paso a paso para verificar manualmente el modo **Visor sin IA**, la conexion **MCP Con IA** y el playbook completo en **Mundo**.

---

## Prerrequisitos

- Entorno Python configurado en `.venv\` y dependencias UI instaladas en `Ui/`.
- Un proyecto frontend/React local de prueba (por ejemplo el propio `c:\Proyectos\Map_Coding\Ui` o un proyecto externo) para evaluar el Sello y probar `Mundo`.

---

## Parte 1: Visor sin IA (modo estatico)

1. Inicia el servidor HTTP desde la raiz del repositorio:
   ```powershell
   .venv\Scripts\python.exe -m Api.servidor
   ```
   *(Opcional en desarrollo con Vite hot-reload: ejecuta `Arrancar.bat` y abre `http://127.0.0.1:5173`.)*
2. Abre `http://127.0.0.1:8765` en el navegador.
3. Verifica los endpoints base en otra terminal:
   ```powershell
   Invoke-RestMethod http://127.0.0.1:8765/api/salud
   Invoke-RestMethod http://127.0.0.1:8765/api/ia/estado
   ```
   - `GET /api/ia/estado` debe devolver `conectada: false`.
4. **Indicador de estado:** confirma en la cabecera de la UI (`IndicadorIa`) el texto exacto **`Sin IA, modo visor`**.
5. **Bloqueo de paneles IA:** entra en la pestana **Mundo** (o secciones que requieren agente conectado) y verifica que se muestra el aviso de modo visor (`BloqueoModoIa`) sin permitir acciones de generacion sin cliente MCP.
6. **Mapa, Scorecard y Sello estatico:**
   - En **Mapa Visual**, carga la ruta de un proyecto y verifica que el mapa se renderiza.
   - Ejecuta el **Scorecard** del proyecto y comprueba que calcula el puntaje sin errores.
   - Pulsa **Evaluar Sello** (`POST /api/auditoria/sello`) y verifica que devuelve el puntaje de originalidad y hallazgos por regla (`P01`..`Pxx`) sin ninguna llamada a modelos externos.

---

## Parte 2: Conexion MCP desde Claude / Antigravity

1. Obtencion de configuracion (opcional): si necesitas el bloque JSON listo para tu cliente, el servidor MCP expone la herramienta `obtener_config_mcp_clientes` o puedes registrar manualmente:
   - **Comando:** `c:\Proyectos\Map_Coding\.venv\Scripts\python.exe`
   - **Argumentos:** `["-m", "Api.mcp_stdio"]`
   - **Directorio de trabajo:** `c:\Proyectos\Map_Coding`
2. Conecta el cliente MCP (Claude Code, Claude Desktop o Antigravity) para que lance `.venv\Scripts\python.exe -m Api.mcp_stdio`.
3. Verifica en la UI (sin reiniciar `Api.servidor`):
   - `GET /api/ia/estado` pasa a devolver `conectada: true` con el nombre del cliente registrado en `sesiones_ia`.
   - El indicador superior cambia automaticamente de `"Sin IA, modo visor"` a **`IA conectada: <nombre_cliente>`**.
   - Los paneles bloqueados en **Mundo** quedan habilitados.

---

## Parte 3: Playbook completo en `Mundo`

Con el cliente MCP conectado y apuntando a un proyecto local (`proyecto_ruta`), ejecuta el siguiente flujo en orden desde tu asistente IA:

1. **Guardar referente (`mundo_guardar_referente`):**
   - Pide al asistente guardar una URL o referente de diseno para `proyecto_ruta`.
   - Verifica que aparece en **Mundo -> Referentes** y que repetir la misma URL no duplica registros.
2. **Guardar documento (`mundo_guardar_documento`):**
   - Guarda una nota o documento tecnico en Markdown (puedes incluir un `<script>alert(1)</script>` de prueba para confirmar que `saneado.py` lo elimina antes de persistir).
   - Verifica que aparece en **Mundo -> Documentos** con el contenido saneado.
3. **Evaluar Sello inicial (`sello_evaluar` y opcionalmente `sello_comparar_referentes`):**
   - Ejecuta `sello_evaluar` sobre `proyecto_ruta` y anota el puntaje inicial y las reglas detectadas.
4. **Proponer pantalla (`pantalla_proponer`):**
   - Genera una propuesta de pantalla/componente HTML para `proyecto_ruta`.
   - Verifica en **Mundo -> Propuestas** que se guarda saneada (`html_saneado`) sin scripts ni atributos `on*`.
5. **Tomar instantanea previa (`conservar_instantanea`):**
   - Antes de editar codigo, ejecuta `conservar_instantanea` sobre el archivo objetivo de `proyecto_ruta` para registrar su huella estructural en `mundo_instantaneas`.
6. **Editar archivo (`editar_archivo_proyecto`):**
   - Realiza una mejora acotada en el archivo objetivo (por ejemplo, corregir un hallazgo del Sello o aplicar tokens CSS).
   - Verifica en `GET /api/mcp/auditoria` que la operacion de escritura quedo registrada en `auditoria_herramientas`.
7. **Verificar conservacion (`conservar_verificar`):**
   - Ejecuta `conservar_verificar` comparando el archivo editado contra la instantanea tomada en el paso 5 para confirmar que no se perdieron piezas ni estructura esperada.
8. **Repuntuar Sello y revisar resumen (`sello_evaluar` + `mundo_resumen` / `mundo_listar`):**
   - Vuelve a ejecutar `sello_evaluar` sobre `proyecto_ruta` y compara el nuevo puntaje frente al paso 3.
   - Ejecuta `mundo_resumen` y abre la pestana **Mundo** en `http://127.0.0.1:8765` para confirmar que referentes, documentos, decisiones, propuestas e instantaneas coinciden con lo trabajado por MCP.
