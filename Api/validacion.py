"""Esquemas y validadores ligeros de entrada para la API HTTP."""

from __future__ import annotations

from typing import Any

from Backend.validacion import aplicar_esquema
from Modulos.Auditoria import auditor_ui_externa

ESQUEMA_REFERENTE_ENTRADA: dict[str, Any] = {
    "type": "object",
    "required": ["nombre", "origen"],
    "properties": {
        "nombre": {"type": "string", "minLength": 1},
        "origen": {"type": "string", "minLength": 1},
        "tipo": {"type": "string", "default": "local"},
        "etiquetas": {"type": "array", "default": []},
        "contexto_app": {"type": "string", "default": "general"},
        "auto_extraer": {"type": "boolean", "default": True},
    },
}

ESQUEMA_REFERENTE_ACTUALIZAR_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "guardado": {"type": "boolean", "default": None},
        "etiquetas": {"type": "array", "default": None},
        "contexto_app": {"type": "string", "default": None},
    },
}

ESQUEMA_TEMPLATE_EXTRAIDO_ENTRADA: dict[str, Any] = {
    "type": "object",
    "required": ["nombre"],
    "properties": {
        "nombre": {"type": "string", "minLength": 1},
        "fuente_url": {"type": "string", "default": ""},
        "licencia": {"type": "string", "default": "Por verificar"},
        "etiquetas": {"type": "array", "default": []},
        "html": {"type": "string", "default": ""},
        "css": {"type": "string", "default": ""},
        "js": {"type": "string", "default": ""},
        "assets": {"type": "array", "default": []},
        "tokens": {"type": "object", "default": {}},
        "componentes": {"type": "array", "default": []},
    },
}

ESQUEMA_TEMPLATE_EXTRAER_ENTRADA: dict[str, Any] = {
    "type": "object",
    "required": ["origen"],
    "properties": {
        "origen": {"type": "string", "minLength": 1},
        "nombre": {"type": "string", "default": ""},
        "licencia": {"type": "string", "default": "Por verificar"},
        "etiquetas": {"type": "array", "default": []},
    },
}

ESQUEMA_EXPORTAR_FRAMEWORK_ENTRADA: dict[str, Any] = {
    "type": "object",
    "required": ["framework"],
    "properties": {
        "framework": {"type": "string", "minLength": 1},
    },
}

ESQUEMA_CONTRASTE_WCAG_ENTRADA: dict[str, Any] = {
    "type": "object",
    "required": ["color_a", "color_b"],
    "properties": {
        "color_a": {"type": "string", "minLength": 3},
        "color_b": {"type": "string", "minLength": 3},
    },
}

ESQUEMA_EXPORTAR_TOKENS_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "formato": {"type": "string", "enum": ["css", "tailwind"], "default": "css"},
        "tokens": {"type": "object", "default": None},
    },
}

ESQUEMA_ANALIZAR_APLICACION_FRONTEND_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ruta_app": {"type": "string", "default": ""},
        "contexto_app": {"type": "string", "default": ""},
    },
}

ESQUEMA_CATALOGO_RUTA_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ruta_app": {"type": "string", "default": ""},
        "recalcular_hash": {"type": "boolean", "default": False},
    },
}

ESQUEMA_CATALOGO_PIEZA_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "id": {"type": "string", "default": None},
        "ruta_app": {"type": "string", "default": ""},
        "tipo": {"type": "string", "enum": ["objeto", "pantalla"], "default": None},
        "nombre": {"type": "string", "default": None},
        "grupo": {"type": "string", "default": None},
        "archivo_origen": {"type": "string", "default": None},
        "html_snapshot": {"type": "string", "default": None},
        "variantes": {"type": "array", "default": None},
        "dialogos": {"type": "array", "default": None},
    },
}

ESQUEMA_CARPETA_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ruta": {"type": "string", "default": ""},
    },
}

ESQUEMA_REFERENTE_ARQUITECTURA_ENTRADA: dict[str, Any] = {
    "type": "object",
    "required": ["nombre", "tipo_proyecto", "patron"],
    "properties": {
        "nombre": {"type": "string", "minLength": 1},
        "tipo_proyecto": {"type": "string", "minLength": 1},
        "patron": {"type": "string", "minLength": 1},
        "estructura": {"type": "array", "default": []},
        "capas": {"type": "array", "default": []},
        "patrones": {"type": "array", "default": []},
        "ventajas": {"type": "array", "default": []},
        "desventajas": {"type": "array", "default": []},
        "cuando_usar": {"type": "string", "default": ""},
        "etiquetas": {"type": "array", "default": []},
    },
}

ESQUEMA_GENERAR_APP_ENTRADA: dict[str, Any] = {
    "type": "object",
    "required": ["nombre", "ruta_destino"],
    "properties": {
        "nombre": {"type": "string", "minLength": 1},
        "ruta_destino": {"type": "string", "minLength": 1},
        "arquetipo": {"type": "string", "default": "fullstack-modular"},
        "descripcion": {"type": "string", "default": ""},
    },
}

ESQUEMA_AUDITORIA_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "incluir_ui": {"type": "boolean", "default": True},
        "ruta_app": {"type": "string", "default": None},
        "incluir_ui_profunda": {"type": "boolean", "default": False},
        "url_app": {"type": "string", "default": None},
    },
}

ESQUEMA_AUDITORIA_UI_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ruta_app": {"type": "string", "default": None},
        "url_app": {"type": "string", "default": None},
        "incluir_proporciones": {"type": "boolean", "default": False},
    },
}

ESQUEMA_SELLO_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ruta_app": {"type": "string", "default": ""},
        "guardar_hallazgos": {"type": "boolean", "default": False},
    },
}

ESQUEMA_SELLO_RENDER_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ruta_app": {"type": "string", "default": ""},
        "url_app": {"type": "string", "default": ""},
    },
}

ESQUEMA_EXPLORAR_PROYECTO_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ruta_app": {"type": "string", "default": None},
        "profundidad": {"type": "integer", "default": 3, "minimum": 1, "maximum": 5},
    },
}

ESQUEMA_LEER_ARCHIVO_ENTRADA: dict[str, Any] = {
    "type": "object",
    "required": ["ruta_relativa"],
    "properties": {
        "ruta_app": {"type": "string", "default": None},
        "ruta_relativa": {"type": "string", "minLength": 1},
    },
}

ESQUEMA_AUTO_ANALIZAR_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ruta_app": {"type": "string", "default": None},
    },
}

ESQUEMA_MAPA_PROYECTO_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ruta_app": {"type": "string", "default": ""},
        "filtro": {"type": "string", "default": ""},
        "forzar": {"type": "boolean", "default": False},
    },
}

ESQUEMA_DIAGNOSTICAR_ESTRUCTURA_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ruta_app": {"type": "string", "default": ""},
        "patron_objetivo": {"type": "string", "default": "monolito_modular"},
    },
}

ESQUEMA_PUNTAJE_PROYECTO_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ruta_app": {"type": "string", "default": ""},
        "patron_objetivo": {"type": "string", "default": "monolito_modular"},
        "contexto_app": {"type": "string", "default": "herramienta_dev"},
        "alcance": {"type": "array", "default": None},
    },
}

ESQUEMA_DISENO_OPTIMO_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "contexto_app": {"type": "string", "default": "herramienta_dev"},
    },
}

ESQUEMA_PROPONER_FRONTENDS_ENTRADA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "ruta_app": {"type": "string", "default": ""},
        "contexto_app": {"type": "string", "default": "herramienta_dev"},
        "nombre_app": {"type": "string", "default": ""},
    },
}

ESQUEMA_INSPECTOR_VIVO_SESION_ENTRADA: dict[str, Any] = {
    "type": "object",
    "required": ["url_app"],
    "properties": {
        "url_app": {"type": "string", "minLength": 1},
    },
}

ESQUEMA_INSPECTOR_VIVO_CAMBIOS_ENTRADA: dict[str, Any] = {
    "type": "object",
    "required": ["url_app"],
    "properties": {
        "url_app": {"type": "string", "minLength": 1},
        "marcadores": {"type": "array", "default": []},
    },
}

ESQUEMA_OPTIMIZAR_BD_ENTRADA: dict[str, Any] = {
    "type": "object",
    "required": ["ruta_bd"],
    "properties": {
        "ruta_bd": {"type": "string", "minLength": 1},
        "aplicar": {"type": "boolean", "default": False},
    },
}


def validar_referente_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada para crear un referente web."""
    return aplicar_esquema(ESQUEMA_REFERENTE_ENTRADA, datos)


def validar_referente_actualizar_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada para actualizar un referente web."""
    return aplicar_esquema(ESQUEMA_REFERENTE_ACTUALIZAR_ENTRADA, datos)


def validar_template_extraido_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada para guardar un template extraido."""
    return aplicar_esquema(ESQUEMA_TEMPLATE_EXTRAIDO_ENTRADA, datos)


def validar_template_extraer_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada para extraer un template web/local."""
    return aplicar_esquema(ESQUEMA_TEMPLATE_EXTRAER_ENTRADA, datos)


def validar_exportar_framework_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada para exportar template a framework."""
    return aplicar_esquema(ESQUEMA_EXPORTAR_FRAMEWORK_ENTRADA, datos)


def validar_contraste_wcag_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada para calculo de contraste WCAG."""
    return aplicar_esquema(ESQUEMA_CONTRASTE_WCAG_ENTRADA, datos)


def validar_exportar_tokens_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada para exportacion de design tokens."""
    return aplicar_esquema(ESQUEMA_EXPORTAR_TOKENS_ENTRADA, datos)


def validar_analizar_aplicacion_frontend_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada para analizar aplicacion frontend."""
    return aplicar_esquema(ESQUEMA_ANALIZAR_APLICACION_FRONTEND_ENTRADA, datos)


def validar_catalogo_ruta_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada con ruta de proyecto para catalogo vivo."""
    return aplicar_esquema(ESQUEMA_CATALOGO_RUTA_ENTRADA, datos)


def validar_catalogo_pieza_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada de pieza del catalogo vivo omitiendo claves con valor None."""
    normalizado = aplicar_esquema(ESQUEMA_CATALOGO_PIEZA_ENTRADA, datos)
    return {clave: valor for clave, valor in normalizado.items() if valor is not None}


def validar_carpeta_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada con ruta de carpeta del sistema."""
    return aplicar_esquema(ESQUEMA_CARPETA_ENTRADA, datos)


def validar_referente_arquitectura_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada para crear un referente de arquitectura."""
    return aplicar_esquema(ESQUEMA_REFERENTE_ARQUITECTURA_ENTRADA, datos)


def validar_generar_app_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada para generar una app estructurada."""
    return aplicar_esquema(ESQUEMA_GENERAR_APP_ENTRADA, datos)


def validar_auditoria_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada para ejecutar auditoria completa del proyecto."""
    return aplicar_esquema(
        ESQUEMA_AUDITORIA_ENTRADA,
        datos,
        validadores={"url_app": auditor_ui_externa.validar_url_local},
    )


def validar_auditoria_ui_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada para ejecutar auditoria tecnica de UI."""
    return aplicar_esquema(
        ESQUEMA_AUDITORIA_UI_ENTRADA,
        datos,
        validadores={"url_app": auditor_ui_externa.validar_url_local},
    )


def validar_sello_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada para evaluar el Sello de Originalidad."""
    return aplicar_esquema(ESQUEMA_SELLO_ENTRADA, datos)


def validar_sello_render_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada para evaluar el Sello de Originalidad sobre render local."""
    return aplicar_esquema(
        ESQUEMA_SELLO_RENDER_ENTRADA,
        datos,
        validadores={"url_app": auditor_ui_externa.validar_url_local},
    )


def validar_explorar_proyecto_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada para explorar arbol de proyecto."""
    return aplicar_esquema(ESQUEMA_EXPLORAR_PROYECTO_ENTRADA, datos)


def validar_leer_archivo_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada para leer un archivo de proyecto."""
    return aplicar_esquema(ESQUEMA_LEER_ARCHIVO_ENTRADA, datos)


def validar_auto_analizar_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada para auto-analisis de proyecto."""
    return aplicar_esquema(ESQUEMA_AUTO_ANALIZAR_ENTRADA, datos)


def validar_mapa_proyecto_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada para generar cartografia de proyecto."""
    return aplicar_esquema(ESQUEMA_MAPA_PROYECTO_ENTRADA, datos)


def validar_diagnosticar_estructura_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada para diagnosticar estructura de proyecto."""
    return aplicar_esquema(ESQUEMA_DIAGNOSTICAR_ESTRUCTURA_ENTRADA, datos)


def validar_puntaje_proyecto_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada para calcular scorecard del proyecto."""
    return aplicar_esquema(ESQUEMA_PUNTAJE_PROYECTO_ENTRADA, datos)


def validar_diseno_optimo_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada para interpolar diseno optimo."""
    return aplicar_esquema(ESQUEMA_DISENO_OPTIMO_ENTRADA, datos)


def validar_proponer_frontends_entrada(datos: Any = None) -> dict[str, Any]:
    """Valida entrada para proponer frontends interactivos."""
    return aplicar_esquema(ESQUEMA_PROPONER_FRONTENDS_ENTRADA, datos)


def validar_inspector_vivo_sesion_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada para iniciar sesion del inspector vivo."""
    return aplicar_esquema(ESQUEMA_INSPECTOR_VIVO_SESION_ENTRADA, datos)


def validar_inspector_vivo_cambios_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada para generar bloque CAMBIOS MAPA."""
    return aplicar_esquema(ESQUEMA_INSPECTOR_VIVO_CAMBIOS_ENTRADA, datos)


def validar_optimizar_bd_entrada(datos: Any) -> dict[str, Any]:
    """Valida entrada para optimizar una base de datos SQLite."""
    return aplicar_esquema(ESQUEMA_OPTIMIZAR_BD_ENTRADA, datos)
