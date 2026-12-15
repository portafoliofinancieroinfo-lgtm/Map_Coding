# Modulos/Mundo

Memoria estructurada y saneada por proyecto (`proyecto_ruta`) para persistir referentes externos, documentos Markdown, hallazgos técnicos, decisiones de diseño/arquitectura, propuestas HTML y huellas de conservación funcional entre ediciones.

## Fronteras y dependencias

- **Flujo permitido:** `Modulos/Mundo -> Backend/`.
- **Dependencias internas y base:** importa exclusivamente librería estándar, `Backend.base_datos` y submódulos internos de `Modulos.Mundo` (centralizando la higiene de entradas en `saneado.py`).
- **Aislamiento y defensa en profundidad:** cero imports hacia `Api/`, `Ui/` u otros paquetes de `Modulos/*`. Todo texto, URL o HTML externo pasa por limpieza de caracteres invisibles, detección de secretos, saneado de etiquetas/scripts y marcado de nivel de confianza antes de guardarse en las tablas `mundo_*`.

## Inventario de archivos

- `__init__.py`: Fachada pública del paquete que reexporta las funciones CRUD de cada entidad, `resumen_mundo` y las utilidades de `saneado`.
- `saneado.py`: Validación y aislamiento de entradas (`limpiar_texto_invisible`, `normalizar_proyecto_ruta`, `normalizar_etiquetas`, `normalizar_url_externa`, `sanear_html_o_markdown`, `contiene_secreto`, `envolver_contenido_externo`).
- `referentes.py`: Alta o actualización idempotente por `(proyecto_ruta, url)`, listado y borrado en la tabla `mundo_referentes` (`guardar_referente`, `listar_referentes`, `eliminar_referente`).
- `documentos.py`: Gestión de documentos Markdown saneados vinculados opcionalmente a un referente en `mundo_documentos` (`guardar_documento`, `listar_documentos`, `eliminar_documento`).
- `hallazgos.py`: Registro, consulta filtrada y eliminación de hallazgos técnicos en `mundo_hallazgos` (`guardar_hallazgo`, `listar_hallazgos`, `eliminar_hallazgo`).
- `decisiones.py`: Registro, consulta y borrado de decisiones de arquitectura o producto en `mundo_decisiones` (`registrar_decision`, `listar_decisiones`, `eliminar_decision`).
- `propuestas.py`: Persistencia de maquetas y propuestas de pantalla en HTML saneado en `mundo_propuestas` (`guardar_propuesta`, `listar_propuestas`, `eliminar_propuesta`).
- `conservacion.py`: Extracción de huellas funcionales de código (`extraer_huella_archivo`: enlaces, campos, handlers, encabezados y rutas API), guardado de instantáneas previas/posteriores en `mundo_instantaneas` (`guardar_instantanea`) y verificación de no regresión (`verificar_conservacion`).
- `resumen.py`: Construcción del tablero agregado de conteos y últimos registros de un proyecto (`resumen_mundo`).

## Puntos de entrada relevantes

- **Rutas HTTP (en `Api/servidor.py`):**
  - `GET /api/mundo/{resumen,referentes,documentos,hallazgos,decisiones,propuestas}`
  - `DELETE /api/mundo/{referentes,documentos,hallazgos,decisiones,propuestas}/{item_id:int}`
- **CLI (`mapcoding mundo ...`):** `resumen`, `listar`, `guardar-referente`, `guardar-documento`, `registrar-decision`, `guardar-hallazgo`, `guardar-propuesta`, `conservar-instantanea` y `conservar-verificar`; propuestas de pantalla con `mapcoding mapa pantalla-proponer`.
