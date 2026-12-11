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

CREATE TABLE IF NOT EXISTS mundo_referentes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proyecto_ruta TEXT NOT NULL,
    url TEXT NOT NULL,
    titulo TEXT NOT NULL DEFAULT '',
    categoria TEXT NOT NULL DEFAULT 'general',
    notas TEXT NOT NULL DEFAULT '',
    etiquetas_json TEXT NOT NULL DEFAULT '[]',
    confianza TEXT NOT NULL DEFAULT 'externo',
    creado_en TEXT NOT NULL DEFAULT (datetime('now')),
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (proyecto_ruta, url)
);

CREATE INDEX IF NOT EXISTS idx_mundo_referentes_proyecto
    ON mundo_referentes (proyecto_ruta);

CREATE TABLE IF NOT EXISTS mundo_documentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proyecto_ruta TEXT NOT NULL,
    referente_id INTEGER DEFAULT NULL,
    titulo TEXT NOT NULL,
    fuente_url TEXT NOT NULL DEFAULT '',
    contenido_md TEXT NOT NULL DEFAULT '',
    etiquetas_json TEXT NOT NULL DEFAULT '[]',
    confianza TEXT NOT NULL DEFAULT 'externo',
    creado_en TEXT NOT NULL DEFAULT (datetime('now')),
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (referente_id) REFERENCES mundo_referentes(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_mundo_documentos_proyecto
    ON mundo_documentos (proyecto_ruta);

CREATE TABLE IF NOT EXISTS mundo_hallazgos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proyecto_ruta TEXT NOT NULL,
    titulo TEXT NOT NULL,
    descripcion TEXT NOT NULL DEFAULT '',
    severidad TEXT NOT NULL DEFAULT 'media',
    estado TEXT NOT NULL DEFAULT 'abierto',
    archivo_relacionado TEXT NOT NULL DEFAULT '',
    etiquetas_json TEXT NOT NULL DEFAULT '[]',
    creado_en TEXT NOT NULL DEFAULT (datetime('now')),
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_mundo_hallazgos_proyecto_estado
    ON mundo_hallazgos (proyecto_ruta, estado);

CREATE TABLE IF NOT EXISTS mundo_decisiones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proyecto_ruta TEXT NOT NULL,
    titulo TEXT NOT NULL,
    contexto TEXT NOT NULL DEFAULT '',
    decision TEXT NOT NULL,
    alternativas TEXT NOT NULL DEFAULT '',
    consecuencias TEXT NOT NULL DEFAULT '',
    estado TEXT NOT NULL DEFAULT 'aceptada',
    creado_en TEXT NOT NULL DEFAULT (datetime('now')),
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_mundo_decisiones_proyecto
    ON mundo_decisiones (proyecto_ruta);

CREATE TABLE IF NOT EXISTS mundo_propuestas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proyecto_ruta TEXT NOT NULL,
    titulo TEXT NOT NULL,
    resumen TEXT NOT NULL DEFAULT '',
    html_saneado TEXT NOT NULL DEFAULT '',
    estado TEXT NOT NULL DEFAULT 'borrador',
    creado_en TEXT NOT NULL DEFAULT (datetime('now')),
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_mundo_propuestas_proyecto
    ON mundo_propuestas (proyecto_ruta);

CREATE TABLE IF NOT EXISTS mundo_instantaneas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proyecto_ruta TEXT NOT NULL,
    nombre TEXT NOT NULL DEFAULT '',
    resumen_json TEXT NOT NULL DEFAULT '{}',
    creado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_mundo_instantaneas_proyecto
    ON mundo_instantaneas (proyecto_ruta);

CREATE TABLE IF NOT EXISTS pisa_propuestas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proyecto_ruta TEXT NOT NULL,
    perfil_json TEXT NOT NULL,
    cambios_json TEXT NOT NULL DEFAULT '[]',
    huella TEXT NOT NULL,
    creado_en TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_pisa_propuestas_proyecto
    ON pisa_propuestas (proyecto_ruta);
