PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS marcas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    paleta_json TEXT NOT NULL DEFAULT '{}',
    tipografia_json TEXT NOT NULL DEFAULT '{}',
    creado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS plantillas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    formato TEXT NOT NULL,
    ruta_archivo TEXT NOT NULL,
    slots_json TEXT NOT NULL DEFAULT '[]',
    creado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS piezas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    marca_id INTEGER,
    plantilla_id INTEGER,
    titulo TEXT NOT NULL,
    formato TEXT NOT NULL,
    contenido_json TEXT NOT NULL DEFAULT '{}',
    ruta_salida TEXT DEFAULT '',
    creado_en TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (marca_id) REFERENCES marcas(id) ON DELETE SET NULL,
    FOREIGN KEY (plantilla_id) REFERENCES plantillas(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS referentes_web (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    origen TEXT NOT NULL,
    tipo TEXT NOT NULL DEFAULT 'local',
    estado TEXT NOT NULL DEFAULT 'pendiente',
    resumen_json TEXT NOT NULL DEFAULT '{}',
    etiquetas_json TEXT NOT NULL DEFAULT '[]',
    captura_archivo TEXT NOT NULL DEFAULT '',
    guardado INTEGER NOT NULL DEFAULT 0,
    contexto_app TEXT NOT NULL DEFAULT 'general',
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS tendencias_extraidas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    referente_id INTEGER NOT NULL,
    categoria TEXT NOT NULL,
    tokens_json TEXT NOT NULL DEFAULT '{}',
    notas TEXT DEFAULT '',
    creado_en TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (referente_id) REFERENCES referentes_web(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS tareas_flujo (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    descripcion TEXT DEFAULT '',
    estado TEXT NOT NULL DEFAULT 'idea'
        CHECK (estado IN ('idea', 'guion_ia', 'diseno', 'aprobado', 'publicado')),
    prioridad INTEGER NOT NULL DEFAULT 2,
    pieza_id INTEGER,
    webhook_n8n TEXT DEFAULT '',
    fecha_programada TEXT DEFAULT '',
    creado_en TEXT NOT NULL DEFAULT (datetime('now')),
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (pieza_id) REFERENCES piezas(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS conversaciones_chat (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    proveedor TEXT NOT NULL DEFAULT 'ollama',
    ruta_app TEXT DEFAULT '',
    sistema_prompt TEXT DEFAULT '',
    creado_en TEXT NOT NULL DEFAULT (datetime('now')),
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS mensajes_chat (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversacion_id INTEGER NOT NULL,
    autor TEXT NOT NULL CHECK (autor IN ('usuario', 'asistente')),
    texto TEXT NOT NULL,
    accion TEXT DEFAULT '',
    datos_json TEXT DEFAULT '{}',
    adjunto_nombre TEXT DEFAULT '',
    creado_en TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (conversacion_id) REFERENCES conversaciones_chat(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS auditoria_herramientas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    herramienta TEXT NOT NULL,
    argumentos_json TEXT NOT NULL DEFAULT '{}',
    escritura INTEGER NOT NULL DEFAULT 0,
    aprobada INTEGER NOT NULL DEFAULT 1,
    ok INTEGER NOT NULL DEFAULT 1,
    detalle TEXT DEFAULT '',
    duracion_ms INTEGER NOT NULL DEFAULT 0,
    creado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS templates_extraidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    fuente_url TEXT NOT NULL DEFAULT '',
    licencia TEXT NOT NULL DEFAULT 'Por verificar',
    etiquetas_json TEXT NOT NULL DEFAULT '[]',
    html TEXT NOT NULL DEFAULT '',
    css TEXT NOT NULL DEFAULT '',
    js TEXT NOT NULL DEFAULT '',
    assets_json TEXT NOT NULL DEFAULT '[]',
    tokens_json TEXT NOT NULL DEFAULT '{}',
    componentes_json TEXT NOT NULL DEFAULT '[]',
    captura_archivo TEXT NOT NULL DEFAULT '',
    creado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS referencias_redes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    url TEXT NOT NULL,
    plataforma TEXT NOT NULL DEFAULT 'otra',
    etiquetas_json TEXT NOT NULL DEFAULT '[]',
    notas TEXT NOT NULL DEFAULT '',
    creado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS referentes_arquitectura (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    tipo_proyecto TEXT NOT NULL,
    patron TEXT NOT NULL,
    estructura_json TEXT NOT NULL DEFAULT '[]',
    capas_json TEXT NOT NULL DEFAULT '[]',
    patrones_json TEXT NOT NULL DEFAULT '[]',
    ventajas_json TEXT NOT NULL DEFAULT '[]',
    desventajas_json TEXT NOT NULL DEFAULT '[]',
    cuando_usar TEXT NOT NULL DEFAULT '',
    etiquetas_json TEXT NOT NULL DEFAULT '[]',
    es_base INTEGER NOT NULL DEFAULT 0,
    creado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS mapas_proyectos (
    ruta_app TEXT PRIMARY KEY,
    hash_proyecto TEXT NOT NULL,
    mapa_json TEXT NOT NULL,
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS catalogo_piezas_proyecto (
    id TEXT PRIMARY KEY,
    ruta_app TEXT NOT NULL,
    tipo TEXT NOT NULL CHECK (tipo IN ('objeto', 'pantalla')),
    nombre TEXT NOT NULL,
    grupo TEXT NOT NULL DEFAULT '',
    archivo_origen TEXT NOT NULL,
    hash_origen TEXT NOT NULL DEFAULT '',
    html_snapshot TEXT NOT NULL DEFAULT '',
    variantes_json TEXT NOT NULL DEFAULT '[]',
    dialogos_json TEXT NOT NULL DEFAULT '[]',
    estado TEXT NOT NULL DEFAULT 'sincronizado'
        CHECK (estado IN ('sincronizado', 'modificado_en_codigo', 'origen_inexistente', 'pendiente')),
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_catalogo_piezas_ruta_app
    ON catalogo_piezas_proyecto (ruta_app);
