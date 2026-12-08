# 1. Programa y Arquitectura de Map_Studio

## Vision general
Map_Studio es un estudio local de diseno, generacion y automatizacion de piezas graficas, landings y multimedia. Opera de forma autocontenida en Windows, combinando un backend modular en Python/FastAPI, almacenamiento SQLite y herramientas locales de IA y renderizado.

## Arquitectura modular y fronteras
Flujo unidireccional estricto:
- `Api/` -> `Modulos/` -> `Backend/`
- `Ui/` -> `Api/` (via HTTP/JSON en `localhost:8765`)

Reglas obligatorias:
1. `Backend/` contiene rutas unicas, esquema SQL, conexion SQLite y gestion de VRAM. Nunca importa `Modulos/` ni `Api/`.
2. Los paquetes dentro de `Modulos/` (`Diseno`, `Referentes`, `Redaccion`, `Render`, `Multimedia`, `Flujos`, `Mcp`) nunca se importan entre si. Todo estado o utilidad compartida vive en `Backend/`.
3. Identificadores, archivos, funciones, tablas SQL y rutas en espanol sin tildes.
4. Carpetas principales en `PascalCase`; archivos Python/SQL en `minusculas`.

## Sistema visual y referentes de diseno
- **Paleta M13:** `#0D043A` (fondo abismo), `#032787` (azul profundo), `#206FE3` (azul primario), `#7090E8` (acento suave), `#B8C3E8` (superficie tenue), `#F9AFED` (acento magenta), `#FFFFFF` (blanco editorial).
- **Layouts 101 GenAI:** composiciones modulares orientadas a kits de redes, grillas bento y jerarquias claras por formato (`4:5`, `9:16`, `16:9`, `landing`).
- **Tipografia Zero:** titulos geometricos de alto impacto y cuerpo tecnico limpio con jerarquia marcada.
- **Contraste Questrade:** legibilidad estricta entre fondos oscuros/claros y tarjetas de contenido con bordes definidos.

## Conectores locales
- **Ollama (`http://localhost:11434`):** generacion de guiones, copy estructurado y analisis de tendencias con modelos locales.
- **n8n local (`http://localhost:5678`):** webhooks para automatizacion de flujos Kanban (`idea`, `guion_ia`, `diseno`, `aprobado`, `publicado`).
- **Playwright:** renderizado headless a PNG/WebP segun formato de salida (`4:5`, `9:16`, `16:9`, `landing`).
- **FFmpeg + Faster-Whisper:** transcodificacion, extraccion de audio y transcripcion local.
- **Servidor MCP:** exposicion de herramientas del estudio (`Modulos/Mcp/servidor_mcp.py`).

## Modulo Referentes (`Modulos/Referentes`)
Permite registrar multiples repositorios web locales o URLs de referencia, escanear archivos HTML/CSS reales para extraer tokens de color, fuentes tipograficas y estructura de secciones, y preparar insumos para el agente de tendencias con IA local orientado a generar nuevas plantillas en `Plantillas/`.

## Gestion de VRAM (RTX 3050 6GB)
La GPU local dispone de 6 GB de VRAM compartida entre generacion de texto/vision (Ollama) y transcripcion de audio (Faster-Whisper). `Backend/cola_gpu.py` implementa un bloqueo exclusivo (`threading.Lock`) y coordinacion de descarga de modelos (por ejemplo, enviando `keep_alive=0` a Ollama antes de cargar Faster-Whisper) para evitar errores de memoria insuficiente (`OOM`).
