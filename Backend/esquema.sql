PRAGMA foreign_keys = ON;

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

CREATE TABLE IF NOT EXISTS sesiones_ia (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente TEXT NOT NULL DEFAULT 'desconocido',
    version_cliente TEXT NOT NULL DEFAULT '',
    protocolo TEXT NOT NULL DEFAULT '',
    proceso_id INTEGER NOT NULL DEFAULT 0,
    iniciada_en TEXT NOT NULL DEFAULT (datetime('now')),
    ultimo_latido TEXT NOT NULL DEFAULT (datetime('now'))
);
