# 1. Programa y Arquitectura de Map_Studio

## Vision general
Map_Studio es un estudio local de diseno, generacion y automatizacion de piezas graficas, landings y multimedia. Opera de forma autocontenida en Windows, combinando un backend modular en Python/FastAPI, almacenamiento SQLite y herramientas locales de IA y renderizado.

## Arquitectura modular y fronteras
Flujo unidireccional estricto:
- `Api/` -> `Modulos/` -> `Backend/`
- `Ui/` -> `Api/` (via HTTP/JSON en `localhost:8765`)

Reglas obligatorias:
1. `Backend/` contiene rutas unicas, esquema SQL, conexion SQLite y gestion de VRAM. Nunca importa `Modulos/` ni `Api/`.
2. Los paquetes dentro de `Modulos/` (`Diseno`, `Referentes`, `Redaccion`, `Render`, `Multimedia`, `Flujos`, `Mcp`, `Ia`, `Publicacion`) nunca se importan entre si. Todo estado o utilidad compartida vive en `Backend/`.
3. Identificadores, archivos, funciones, tablas SQL y rutas en espanol sin tildes.
4. Carpetas principales en `PascalCase`; archivos Python/SQL en `minusculas`.

## Sistema visual y referentes de diseno
- **Paleta M13:** `#0D043A` (fondo abismo), `#032787` (azul profundo), `#206FE3` (azul primario), `#7090E8` (acento suave), `#B8C3E8` (superficie tenue), `#F9AFED` (acento magenta), `#FFFFFF` (blanco editorial).
- **Layouts 101 GenAI:** composiciones modulares orientadas a kits de redes, grillas bento y jerarquias claras por formato (`4:5`, `9:16`, `16:9`, `landing`).
- **Tipografia Zero:** titulos geometricos de alto impacto y cuerpo tecnico limpio con jerarquia marcada.
- **Contraste Questrade:** legibilidad estricta entre fondos oscuros/claros y tarjetas de contenido con bordes definidos.

## Conectores locales
- **Ollama (`http://127.0.0.1:11434`):** generacion de guiones, copy estructurado y analisis de tendencias con modelos locales.
- **n8n local (`http://localhost:5678`):** webhooks para automatizacion de flujos Kanban (`idea`, `guion_ia`, `diseno`, `aprobado`, `publicado`).
- **Playwright:** renderizado headless a PNG/WebP segun formato de salida (`4:5`, `9:16`, `16:9`, `landing`).
- **FFmpeg + Faster-Whisper:** transcodificacion, extraccion de audio y transcripcion local.
- **Servidor MCP:** exposicion de herramientas del estudio (`Modulos/Mcp/servidor_mcp.py`; para clientes MCP por stdio: `python -m Api.mcp_stdio` con el venv del proyecto).

## Convenciones de API y UI
- Errores: `ValueError` responde 400, `LookupError`/`FileNotFoundError` 404 y `RuntimeError` 503 (p. ej. Playwright ausente u Ollama caido) mediante manejadores globales en `Api/servidor.py`.
- Constantes compartidas: `Backend/configuracion.py` (modelo de redaccion, URL de Ollama) y `Backend/formatos.py` (formatos de pieza).
- La interfaz nunca inventa datos: si el backend falla muestra el error. Solo el indicador "API Backend" distingue en linea/offline.

## Interfaz guiada (principio de diseno)

Lo correcto debe ser lo mas facil: la UI se disena para quien no sabe de diseno ni de informatica.

- Entrada en `Inicio` ("Que quieres hacer hoy?"): tarjetas de tareas en lenguaje llano y un estado en frases (IA, videos, redes conectadas).
- Cada tarea es una secuencia de pasos numerados (`Paso`), con un unico boton principal. Lo tecnico o poco usado va plegado en `Avanzado`; los mensajes usan `Aviso` (con `role="alert"` en errores).
- Componentes compartidos: `Ui/Src/Base/componentes.tsx` y `intuitivo.css`. Cada vista tiene su CSS (`lienzo.css`, `medialab.css`, ...).
- Nombres de navegacion: consolidados en **6 espacios principales** (Inicio + 5 espacios con pestanas internas, vigilados por el check `cohesion_y_poda` en Auto-Auditoria y `/auto_mejora` con tope `MAX_VISTAS_NAV = 7`):
  1. **Inicio** (`inicio`): resumen de estado y accesos a los 5 espacios.
  2. **Chat y Agentes** (`asistente`): chat multi-turno persistente con selector automatico/manual de modelos Ollama locales, refinador de prompts con plan a secas y verificacion cruzada en nube (`Modulos/Codigo/refinador_prompts.py`), selector nativo de carpeta de proyecto con validacion, bucle SSE con diff previo y confirmacion para editar archivos, `/auto`, `/auto_mejora`, `/plan`, `/swarm`, proveedores IA (Ollama/Gemini/Claude) y panel **Ajustes** integrado para activar/desactivar motores MCP.
  3. **Referentes y Frontend** (`referentes_ui`): pestanas para referentes web en tarjetas, extractor de **Templates extraidas** con exportacion a **HTML/CSS plano, React, Vue y Svelte**, editor de Design Tokens con verificador WCAG, playground de componentes UI y constructor de landings responsive.
  4. **Estudio Creativo** (`estudio_creativo`): pestanas para lienzo grafico con Brand Kits, **Estudio Visual IA** (fotos/video en nube Gemini y analisis visual local con `gemma3:4b`), clips verticales y mis disenos.
  5. **Marketing y Publicacion** (`marketing`): pestanas para Kanban + calendario editorial, publicacion a canales con galeria de activos y buscador de **Tendencias y Redes**.
  6. **Codigo y Arquitectura** (`codigo_arq`): pestanas para generador de apps estructuradas, **Arquitecturas** (referentes en tarjetas + comparador), auto-auditoria (incluyendo `cohesion_y_poda`) y entorno/SQLite.
- Seguridad de uso: publicar de verdad exige casillas de confirmacion y por defecto se prueba sin publicar; borrar pide confirmacion.
- Sin jerga en lo principal (tokens, payload, webhook, MCP, VRAM...); si hace falta, en `Avanzado`.
- No verificado: apariencia en pantallas pequenas ni lectores de pantalla.

## Seguridad y limitaciones conocidas
- La API solo atiende peticiones con Host `localhost`/`127.0.0.1` (defensa contra DNS rebinding); los codigos de plantilla solo admiten `[A-Za-z0-9_-]`; los webhooks n8n deben ser `http(s)`.
- Publicacion real: el archivo (`ruta_archivo`) solo puede estar en la carpeta de exportaciones de Map_Studio (png/jpg/webp o mp4/mov/webm, max 256 MB). El texto de limites por canal esta en la seccion Publicacion.
- El servidor MCP por stdio (`python -m Api.mcp_stdio`) expone las 6 herramientas del estudio; las notificaciones JSON-RPC no reciben respuesta.
- Encuadre por rostro (`Modulos/Multimedia/encuadre.py`): muestrea el video (max 120 fotogramas), detecta caras con OpenCV (Haar frontal, `opencv-python-headless` 4.x), suaviza la trayectoria y recorta 9:16 siguiendo a la cara mayor. Limitaciones: solo rostros frontales, un solo sujeto (el mas grande) y sin seguimiento vertical; si no detecta ninguna cara cae al recorte centrado y lo indica en `nota_encuadre`. Probado con video sintetico (mecanica de FFmpeg y respaldo); falta validarlo con un video real con personas. `encuadre` acepta `centro` (por defecto en la API) o `rostro` (por defecto en Media Lab).

## Arranque
- **`Abrir Map_Studio.exe`** (codigo en `Abrir_Map_Studio.cs`): levanta la API en `http://127.0.0.1:8765` sin ventana y abre el navegador; la API sirve la interfaz compilada de `Ui/dist`.
- **`Arrancar.bat`**: modo desarrollo; API con `--reload` en el 8765 y Vite en `Ui/` (CORS permite `localhost:5173`).

## Publicacion (`Modulos/Publicacion`)
Canales: `facebook`, `instagram`, `whatsapp`, `youtube`, `tiktok` y `n8n` (`GET /api/publicacion/estado`, `POST /api/publicacion/enviar`). Las credenciales van en `.env` (plantilla en `.env.example`). Con `simular` o sin credenciales no se envia nada y se devuelve el `payload_previsto` (sin secretos ni rutas completas).

Subida del archivo (`ruta_archivo`, solo desde Exportaciones):
- **Facebook:** imagen o video local por multipart (`/photos`, `/videos`); tambien admite una URL https publica.
- **Instagram:** Reel de video local (subida resumable) o por URL https; las imagenes exigen URL https publica (la API no admite subir imagenes locales) y no admite webp. Espera a que el Reel se procese antes de publicar.
- **WhatsApp:** sube el archivo a `/media` y envia el mensaje con su id; requiere `destino` o `WA_DESTINO_DEFAULT`.
- **YouTube:** solo video, subida resumable; se publica como `private`.
- **TikTok:** solo video, subida por trozos; se publica como `SELF_ONLY`.
- **n8n:** envia el nombre del archivo en el JSON del webhook, sin subirlo.
Instagram, YouTube y TikTok exigen archivo para publicar de verdad.

Pendiente de validar con credenciales reales: los flujos de subida estan probados con la red simulada, no contra las APIs de cada plataforma (que ademas pueden exigir permisos o auditoria de la app, p. ej. TikTok).

## La IA se llama solo cuando hace falta
Ollama no tiene que estar encendido de antemano: las funciones que usan el modelo lo arrancan solas si esta parado (`_asegurar_ia` en `Api/servidor.py`, hasta 25 s la primera vez). Son: generar copy, iterar pieza, auto-iterar estudio, generar plantilla desde un referente y la herramienta MCP `generar_copy_marca`. Si Ollama no esta instalado, cada funcion aplica su respaldo o devuelve su error habitual.
No arrancan la IA: el estado de Ollama, la validacion de marca (reglas deterministas), el analisis de referentes (Playwright y reglas), el render, el recorte de video y la publicacion. Whisper se carga solo durante la transcripcion. Los modelos se descargan de la VRAM solos tras 5 min sin uso (`keep_alive`) y el boton del panel sigue sirviendo para iniciarlo a mano.

## Iniciar motores de IA local desde la app
En el inspector del Lienzo (seccion "Asistente IA") hay un panel con cada motor, su estado (`Activo`, `Detenido`, `No instalado`) y un boton **Iniciar**. Lo atiende `Modulos/Ia/motores.py` (`GET /api/ia/motores`, `POST /api/ia/motores/{id}/iniciar`). El motor se arranca en segundo plano y sigue vivo aunque se cierre el estudio; Ollama tarda unos 15-20 s en responder la primera vez.

Por defecto solo existe Ollama (`ollama serve`). Para anadir otro motor (LM Studio, llama.cpp, etc.) crea `Datos/motores_ia.json`:
```json
[
  {
    "id": "lmstudio",
    "nombre": "LM Studio",
    "comando": ["lms", "server", "start"],
    "url_salud": "http://127.0.0.1:1234/v1/models"
  }
]
```
Los comandos salen solo de esta lista, nunca de la peticion HTTP, y `url_salud` debe ser local (`127.0.0.1` o `localhost`). Un `id` repetido reemplaza al de defecto. El panel solo inicia motores; no los detiene.

## Modelos de IA local (Ollama)
| Modelo | Uso | Tamano | Notas |
|---|---|---|---|
| `qwen2.5:7b` | Redaccion: copy de piezas, iteracion con reglas de marca, sintesis de plantillas desde referentes y auto-mejora. Es el modelo por defecto del codigo. | 4,4 GB | Mejor espanol y respeta limites de palabras. ~1,8 s por respuesta con el modelo cargado. |
| `gemma3:4b` | Vision (instalado, **aun sin uso en el codigo**: los referentes se analizan con Playwright y reglas, y el modelo solo redacta). | 3,3 GB | Acepta imagenes. ~1,0 s por respuesta con el modelo cargado; redaccion en espanol algo menos precisa. |

Instalacion:
```
ollama pull qwen2.5:7b
ollama pull gemma3:4b
```

Los dos modelos no caben a la vez en los 6 GB de VRAM: hay que descargar uno (`keep_alive=0`) antes de cargar el otro.

Transcripcion: Faster-Whisper con modelo `small` (paquete Python `faster-whisper`, no se instala con Ollama; el modelo se descarga en el primer uso). El audio lo decodifica FFmpeg. En GPU necesita `nvidia-cublas-cu12` y `nvidia-cudnn-cu12` (ya en `requirements.txt` para Windows); `procesador.py` registra sus DLL y, si faltan, repite en CPU. Media Lab envia al backend el modelo (`tiny`/`base`/`small`/`medium`) y el idioma.

## Modulo Referentes (`Modulos/Referentes`)
Permite registrar multiples repositorios web locales o URLs de referencia, escanear archivos HTML/CSS reales para extraer tokens de color, fuentes tipograficas y estructura de secciones, y preparar insumos para el agente de tendencias con IA local orientado a generar nuevas plantillas en `Plantillas/`.

Origenes soportados:
- **Carpeta local:** escanea los archivos CSS/HTML/TSX.
- **Repositorio Git (`https://`):** clona superficialmente en `Datos/ReferentesCache/` y escanea.
- **URL http(s) publica:** abre la pagina con Playwright y lee los estilos ya renderizados (colores por frecuencia de uso, fuentes, secciones, grid/flex). Se rechazan `localhost` e IPs privadas. Si el sitio muestra una pagina anti-bot (p. ej. Cloudflare), el referente queda como `pendiente_red` con el motivo.

Al generar una plantilla, `formatos`, `paleta` (fondo = color mas oscuro, texto = mas claro con contraste minimo 4,5, primario/acento = los mas saturados), `tipografia` y `slots` se calculan en codigo; el modelo (`qwen2.5:7b`) solo redacta `nombre` y `descripcion`.

## Nuevas tablas y endpoints por modulo
- **Chats y Agentes:** tablas `conversaciones_chat`, `mensajes_chat` (`Modulos/Codigo/historial_chat.py`) y `auditoria_herramientas` (`Modulos/Mcp/servidor_mcp.py`, 15 herramientas registradas y 3 motores activables en `Datos/mcp_motores.json`); endpoints `GET/POST/PATCH/DELETE /api/chat/conversaciones*`, `POST /api/chat/stream` (SSE con Tool Calling y precalculo de diff en `Modulos/Codigo/agente_stream.py`), `POST /api/chat/confirmar/{id}`, `POST /api/chat/refinar`, `POST /api/chat/verificar`, `GET /api/codigo/modelos-ollama`, `POST /api/sistema/elegir-carpeta`, `POST /api/sistema/validar-carpeta`, `GET/PATCH /api/mcp/motores*`, `GET /api/mcp/auditoria` y `POST /api/codigo/asistente`.
- **Frontend y UI:** tablas `referentes_web` (con `etiquetas_json`, `captura_archivo`, `guardado`) y `templates_extraidos`; endpoints `PATCH /api/referentes/{id}`, `GET /api/referentes/capturas/{archivo}`, `GET/POST/DELETE /api/templates-extraidos*`, `POST /api/templates-extraidos/extraer`, `POST /api/templates-extraidos/{id}/exportar` (`html`/`react`/`vue`/`svelte` en `Modulos/Referentes/exportador_frameworks.py`), y `GET/PUT /api/frontend/tokens*` (`Modulos/Diseno/tokens.py`).
- **Diseno y Marketing:** tabla `referencias_redes`; endpoints `GET/POST /api/multimedia/visual/estado|imagen|video|analizar-imagen` (`Modulos/Multimedia/generador_visual.py`), `GET /api/diseno/tendencias` y `GET/POST/DELETE /api/diseno/referencias-redes*` (`Modulos/Diseno/tendencias_redes.py`), `GET/POST/DELETE /api/diseno/marcas`, `GET/POST/DELETE /api/diseno/piezas`, `GET /api/diseno/activos` (`Modulos/Diseno/marcas_piezas.py`), y `fecha_programada` en `tareas_flujo`.
- **Backend y Codigo:** tabla `referentes_arquitectura`; endpoints `GET/POST/DELETE /api/codigo/referentes-arquitectura*`, `GET /api/codigo/referentes-arquitectura/comparar` (`Modulos/Codigo/referentes_arquitectura.py`), `POST /api/codigo/explorar`, `POST /api/codigo/leer-archivo` (con bloqueo de path traversal y archivos sensibles), `GET /api/backend/bd`, `GET /api/backend/entorno` (`Modulos/Codigo/explorador.py`), y `ruta_app` en `POST /api/auditoria/ejecutar`.

## Gestion de VRAM (RTX 3050 6GB)
La GPU local dispone de 6 GB de VRAM compartida entre generacion de texto (`qwen2.5:7b`), vision (`gemma3:4b`, usado en analisis de imagenes via `Modulos/Multimedia/generador_visual.py`) y transcripcion de audio (Faster-Whisper). `Backend/cola_gpu.py` implementa un bloqueo exclusivo (`threading.Lock`) y coordinacion de descarga de modelos (por ejemplo, enviando `keep_alive=0` a Ollama antes de cargar Faster-Whisper) para evitar errores de memoria insuficiente (`OOM`).

## Inventario detallado de pantallas y botones

### Marco global (`Ui/Src/App.tsx`)
- **Barra lateral (11 controles):** 6 botones de navegacion (`Inicio`, `Chat y Agentes`, `Referentes y Frontend`, `Estudio Creativo`, `Marketing y Publicacion`, `Codigo y Arquitectura`), 1 boton de estado local (`Prender Ollama` / `Apagar Ollama`, sin selector de proveedor duplicado) y 4 botones circulares de tema (`Grafito`, `Negro`, `Esmeralda`, `Purpura`).
- **Cabecera global (1 boton):** `Actualizar` (recarga salud, plantillas, referentes, tareas, proveedores y motores).

### 1. Inicio (`Ui/Src/Modulos/Inicio/Inicio.tsx`)
- **5 tarjetas-boton** (1 por espacio de trabajo) + bloque de diagnostico automatico (IA local, FFmpeg/Whisper y canales conectados).

### 2. Chat y Agentes (`Ui/Src/Modulos/Asistente/Asistente.tsx`)
- **Barra superior:**
  - 1 selector unificado `Modelo IA` (`Automatico (segun tarea)`, cada modelo Ollama instalado, `Gemini (Nube)`, `Claude (Nube)`).
  - 1 boton `Elegir carpeta` (abre dialogo nativo del SO) + 1 boton condicional `Limpiar carpeta` (`X`, vuelve a `Map_Studio`).
  - 3 interruptores combinables (`Herramientas / Diff`, `Planificar primero`, `Multi-agente /swarm`) + 1 interruptor condicional `Escribir archivos` (visible cuando `Multi-agente /swarm` y carpeta externa estan activos).
  - 2 botones de utilidad: `Ajustes` (despliega instruccion de sistema + panel de motores MCP con Activar/Desactivar) y `Nuevo chat`.
- **Barra de historial:** hasta 8 chips de conversacion recientes, 1 boton `Eliminar` por conversacion (con reporte visible de error si falla `DELETE`) y 1 boton `Vaciar historial` (`DELETE /api/chat/conversaciones`).
- **Pie del chat:** 5 chips de acciones rapidas (`/auto_mejora`, `/auto`, `/auditar`, `/swarm`, `/proveedores`), 1 boton `Adjuntar archivo`, 1 boton `Refinar y planear` (prompt refinado + preguntas + plan seco sin ejecutar) y 1 boton `Enviar`.
- **Sobre mensajes y confirmaciones:** 1 boton `Verificar en nube` por respuesta del asistente, y en solicitudes de escritura con diff: 2 botones (`Aplicar cambio` y `Rechazar`).

### 3. Referentes y Frontend (`referentes_ui` — 5 pestanas internas)
- `Referentes web`: formulario (enlace/carpeta, nombre, etiquetas) + filtro `Todos / Guardados` + tarjetas con captura/paleta, enlace y 3 botones por tarjeta (`Guardar`, `Analizar`, `Usar como referencia`).
- `Templates extraidas`: formulario de extraccion + tarjetas con visor de 7 pestanas (`HTML`, `CSS`, `JS`, `ASSETS`, `TOKENS`, `COMPONENTES`, `LICENCIA`) + exportador con 4 botones de framework (`HTML / CSS plano`, `React`, `Vue 3`, `Svelte`) y boton `Copiar archivo`.
- `Design Tokens y WCAG`, `Componentes UI` y `Landings`: edicion de tokens, verificador WCAG, exportacion CSS/Tailwind y vista previa responsive.

### 4. Estudio Creativo (`estudio_creativo` — 4 pestanas internas)
- `Crear publicacion` (Lienzo M13/Zero, brand kits, carrusel, exportacion PNG/WebP), `Estudio Visual IA` (3 formularios: generar foto en nube/ComfyUI, generar video en nube Gemini Veo, analizar imagen con Gemma 3 local + boton `Actualizar estado`), `Clips verticales` (recorte 9:16 + subtitulos Whisper) y `Mis disenos` (cargar plantilla en Lienzo).

### 5. Marketing y Publicacion (`marketing` — 3 pestanas internas)
- `Planificar (Kanban)` (crear, mover, eliminar tarjetas, repurposing, calendario), `Publicar en redes` (simular o publicar en 6 canales con confirmacion) y `Tendencias y Redes` (buscador RSS/Atom con 3 filtros + registro de canales sociales por URL).

### 6. Codigo y Arquitectura (`codigo_arq` — 4 pestanas internas)
- `Proyectos y Codigo` (generador de apps, auto-analisis, explorador en solo lectura), `Arquitecturas` (comparador por tipo y escenario + tarjetas + alta/baja), `Auto-Auditoria` (ejecuta checks reales) y `Entorno y Base de Datos` (tablas SQLite + diagnostico).

### Regla estricta `cohesion_y_poda` (`Modulos/Auditoria/auditor.py`)
Ejecutada en toda auto-auditoria y en `/auto_mejora`:
1. `ELEMENTOS_NAV` en `App.tsx` <= `7` espacios principales.
2. Cero selectores duplicados de proveedor IA (`selector-ia-lateral` prohibido en `App.tsx`).
3. Cero componentes `.tsx` huerfanos sin importar en `Ui/Src/Modulos/`.
4. Cero errores silenciados al borrar conversaciones en `Asistente.tsx`.
5. Presencia obligatoria de `Vision general` e `Inventario detallado de pantallas y botones` en `Documentacion/1_PROGRAMA.md`.
