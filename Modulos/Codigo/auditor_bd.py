"""Auditor, detector de duplicados, plan de poda/fusion y optimizador de bases de datos."""

from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path
import re
import sqlite3
from typing import Any

from Backend import rutas
from Backend.recorrido import IGNORADAS_PROYECTO, leer_texto_seguro, ruta_relativa_posix

EXTENSIONES_BD: set[str] = {".db", ".sqlite", ".sqlite3"}
EXTENSIONES_SQL: set[str] = {".sql"}
EXTENSIONES_CODIGO: set[str] = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".mjs",
    ".cjs",
    ".go",
    ".cs",
    ".java",
    ".rb",
    ".php",
    ".prisma",
}
CARPETAS_TESTS: set[str] = {"tests", "test", "__tests__", "spec", "specs"}
TABLAS_INTERNAS_SQLITE: set[str] = {
    "sqlite_sequence",
    "sqlite_stat1",
    "sqlite_stat2",
    "sqlite_stat3",
    "sqlite_stat4",
    "sqlite_master",
    "sqlite_temp_master",
}
COLUMNAS_GENERICAS_IGNORAR: set[str] = {
    "id",
    "creado_en",
    "actualizado_en",
    "created_at",
    "updated_at",
    "deleted_at",
    "eliminado_en",
}

_RE_CREATE_TABLE = re.compile(
    r"CREATE\s+(?:TEMP(?:ORARY)?\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?"
    r"(?:[`\"'\[]?[\w]+[`\"'\]]?\.)?[`\"'\[]?([\w]+)[`\"'\]]?\s*\(",
    re.IGNORECASE,
)
_RE_COLUMNA_SQL = re.compile(r"^\s*[`\"'\[]?([A-Za-z_][\w]*)[`\"'\]]?\s+([A-Za-z]+)", re.IGNORECASE)
_PALABRAS_RESTRICCION_SQL = {
    "primary",
    "foreign",
    "unique",
    "check",
    "constraint",
    "index",
    "key",
}

_PATRONES_CONEXION: list[tuple[str, str, re.Pattern[str]]] = [
    (
        "sqlite",
        "sqlite3.connect",
        re.compile(r"(?:sqlite3|aiosqlite)\.connect\s*\(([^)\n]{1,180})\)"),
    ),
    (
        "sqlite",
        "sqlite_url",
        re.compile(r"""['"](sqlite(?:\+\w+)?:///[^'"]+)['"]""", re.IGNORECASE),
    ),
    (
        "sqlite",
        "db_path_var",
        re.compile(
            r"""\b(RUTA_BD|DB_PATH|SQLITE_PATH|SQLITE_DB)\s*=\s*([^\n#]{1,180})"""
        ),
    ),
    (
        "sqlalchemy",
        "create_engine",
        re.compile(r"create_(?:async_)?engine\s*\(([^)\n]{1,180})\)"),
    ),
    (
        "postgresql",
        "psycopg_connect",
        re.compile(r"(?:psycopg2?|asyncpg)\.connect\s*\(([^)\n]{1,180})\)"),
    ),
    (
        "mysql",
        "mysql_connect",
        re.compile(r"(?:mysql\.connector|pymysql)\.connect\s*\(([^)\n]{1,180})\)"),
    ),
    (
        "generico",
        "database_url",
        re.compile(
            r"""\b(DATABASE_URL|DB_URL)\s*=\s*([^\n#]{1,180})"""
        ),
    ),
    (
        "prisma",
        "prisma_datasource",
        re.compile(r"""^\s*url\s*=\s*(env\([^)]+\)|"[^"]+")""", re.MULTILINE),
    ),
]

_RE_LITERAL_BD = re.compile(
    r"""['"]([^'"]+\.(?:db|sqlite|sqlite3)|(?:sqlite(?:\+\w+)?|postgres(?:ql)?|mysql|mariadb|mssql)://[^'"]+|file:[^'"]+)['"]""",
    re.IGNORECASE,
)
_RE_ENV_VAR = re.compile(r"""(?:getenv|environ\.get|env)\s*\(\s*['"]([A-Z0-9_]+)['"]""")

REFERENCIAS_BUENAS_PRACTICAS: list[dict[str, str]] = [
    {
        "id": "sqlite_wal_optimize",
        "titulo": "SQLite WAL y PRAGMA optimize",
        "categoria": "rendimiento",
        "resumen": (
            "Activar journal_mode=WAL mejora concurrencia lectura/escritura y reduce bloqueos; "
            "PRAGMA foreign_keys=ON garantiza integridad referencial y ANALYZE/PRAGMA optimize "
            "mantiene actualizado el planificador de consultas."
        ),
        "regla_clave": "Habilitar WAL, foreign_keys=ON y ejecutar ANALYZE + PRAGMA optimize periodicamente.",
        "cuando_aplicar": "En toda base SQLite local o de servicio con lecturas y escrituras concurrentes.",
        "ejemplo_sql_o_pragma": "PRAGMA journal_mode=WAL;\nPRAGMA foreign_keys=ON;\nANALYZE;\nPRAGMA optimize;",
        "fuente": "Documentacion oficial SQLite (WAL & PRAGMA optimize)",
    },
    {
        "id": "single_source_of_truth",
        "titulo": "Fuente Unica de Verdad (Single Source of Truth)",
        "categoria": "arquitectura",
        "resumen": (
            "Cada servicio o dominio debe apuntar a una sola base de datos configurada en un "
            "unico punto (por ejemplo Backend/rutas.py o DATABASE_URL), evitando archivos .db "
            "duplicados o rutas hardcodeadas en multiples modulos."
        ),
        "regla_clave": "Centralizar la ruta de conexion en un solo modulo y eliminar BDs paralelas obsoletas.",
        "cuando_aplicar": "Siempre que el backend crezca con varios modulos o endpoints.",
        "ejemplo_sql_o_pragma": "RUTA_BD = RAIZ / 'Datos' / 'app.db'  # Unica fuente de configuracion",
        "fuente": "Arquitectura Limpia y Domain-Driven Design",
    },
    {
        "id": "normalizacion_3nf",
        "titulo": "Normalizacion 3NF e Indices en Claves Foraneas",
        "categoria": "modelado",
        "resumen": (
            "Evita duplicar la misma entidad en tablas paralelas (ej. usuarios y tbl_usuario). "
            "Modela relaciones con claves foraneas explicitas y crea indices en columnas *_id "
            "usadas en JOIN y filtros."
        ),
        "regla_clave": "Una entidad canonica por tabla e indice dedicado en cada columna *_id frecuente.",
        "cuando_aplicar": "Al detectar tablas solapadas o consultas lentas con JOIN por *_id.",
        "ejemplo_sql_o_pragma": "CREATE INDEX IF NOT EXISTS idx_pedidos_cliente_id ON pedidos(cliente_id);",
        "fuente": "Diseno Relacional 3NF y Guia de Indices SQLite",
    },
    {
        "id": "poda_fusion_segura",
        "titulo": "Poda y Fusion Segura con Respaldo Previo",
        "categoria": "mantenimiento",
        "resumen": (
            "Nunca ejecutes DROP TABLE destructivo de forma automatica. Crea un respaldo .bak, "
            "fusiona datos con INSERT OR IGNORE, verifica conteos y renombra la tabla retirada a "
            "*_archivada durante un periodo de observacion."
        ),
        "regla_clave": "Respaldo .bak -> Migracion idempotente -> Verificacion -> RENAME a *_archivada.",
        "cuando_aplicar": "Antes de consolidar tablas duplicadas o retirar tablas huerfanas.",
        "ejemplo_sql_o_pragma": (
            "INSERT OR IGNORE INTO destino (col1, col2) SELECT col1, col2 FROM origen;\n"
            "ALTER TABLE origen RENAME TO origen_archivada;"
        ),
        "fuente": "Buenas practicas de Migraciones Zero-Downtime",
    },
    {
        "id": "owasp_parametrizadas",
        "titulo": "Consultas Parametrizadas (OWASP SQL Injection)",
        "categoria": "seguridad",
        "resumen": (
            "Usa siempre parametros enlazados (?, :nombre o $1) al construir consultas SQL. "
            "Nunca concatenes ni interpoles entrada del usuario en cadenas SQL."
        ),
        "regla_clave": "Cero f-strings o concatenacion de variables de usuario dentro de execute().",
        "cuando_aplicar": "En todas las consultas de lectura y escritura del backend.",
        "ejemplo_sql_o_pragma": "cursor.execute('SELECT id, nombre FROM clientes WHERE email = ?', (email,))",
        "fuente": "OWASP SQL Injection Prevention Cheat Sheet",
    },
]


def _humano_bytes(cantidad: int) -> str:
    valor = float(max(0, cantidad))
    for unidad in ("B", "KB", "MB", "GB"):
        if valor < 1024 or unidad == "GB":
            return f"{int(valor)} {unidad}" if unidad == "B" else f"{valor:.1f} {unidad}"
        valor /= 1024
    return f"{cantidad} B"


def _resolver_raiz_proyecto(ruta_proyecto: str | Path | None) -> Path:
    if ruta_proyecto is None or not str(ruta_proyecto).strip():
        raiz = rutas.RAIZ.resolve()
    else:
        raiz = Path(str(ruta_proyecto).strip()).expanduser().resolve()
    if not raiz.exists() or not raiz.is_dir():
        raise FileNotFoundError(f"La ruta del proyecto no existe o no es una carpeta: {raiz}")
    return raiz


def _es_archivo_test(rel_posix: str, nombre: str) -> bool:
    partes_bajas = [p.lower() for p in Path(rel_posix).parts]
    if any(p in CARPETAS_TESTS for p in partes_bajas[:-1]):
        return True
    bajo = nombre.lower()
    return (
        bajo.startswith("test_")
        or bajo.endswith("_test.py")
        or ".test." in bajo
        or ".spec." in bajo
    )


def _normalizar_nombre_tabla(nombre: str) -> str:
    limpio = re.sub(r"[^a-z0-9_]+", "_", nombre.strip().lower()).strip("_")
    for prefijo in ("tbl_", "tb_", "t_", "app_", "tmp_", "old_", "bak_", "backup_"):
        if limpio.startswith(prefijo) and len(limpio) > len(prefijo) + 1:
            limpio = limpio[len(prefijo) :]
            break
    limpio = re.sub(r"_(?:old|bak|backup|tmp|copy|copia|new|v\d+|\d+)$", "", limpio)
    if limpio.endswith("ies") and len(limpio) > 4:
        limpio = limpio[:-3] + "y"
    elif limpio.endswith("iones") and len(limpio) > 6:
        limpio = limpio[:-2]
    elif limpio.endswith("es") and len(limpio) > 4 and not limpio.endswith(("ses", "tes", "les", "nes", "res")):
        limpio = limpio[:-1]
    elif limpio.endswith("es") and len(limpio) > 5 and limpio.endswith(("ses", "res", "nes", "les")):
        limpio = limpio[:-2]
    elif limpio.endswith("s") and len(limpio) > 3 and not limpio.endswith("ss"):
        limpio = limpio[:-1]
    return limpio


def _extraer_bloque_parentesis(texto: str, inicio_paren: int) -> str:
    profundidad = 0
    for idx in range(inicio_paren, len(texto)):
        ch = texto[idx]
        if ch == "(":
            profundidad += 1
        elif ch == ")":
            profundidad -= 1
            if profundidad == 0:
                return texto[inicio_paren + 1 : idx]
    return ""


def _parsear_sql_tablas(contenido: str) -> list[dict[str, Any]]:
    # Eliminar comentarios -- y /* ... */
    sin_bloque = re.sub(r"/\*.*?\*/", "", contenido, flags=re.DOTALL)
    sin_lineas = re.sub(r"--[^\n]*", "", sin_bloque)
    tablas: list[dict[str, Any]] = []
    for match in _RE_CREATE_TABLE.finditer(sin_lineas):
        nombre_tabla = match.group(1)
        pos_paren = match.end() - 1
        bloque = _extraer_bloque_parentesis(sin_lineas, pos_paren)
        columnas: list[str] = []
        # Separar definiciones por coma de nivel superior
        nivel = 0
        actual: list[str] = []
        segmentos: list[str] = []
        for ch in bloque:
            if ch == "(":
                nivel += 1
                actual.append(ch)
            elif ch == ")":
                nivel = max(0, nivel - 1)
                actual.append(ch)
            elif ch == "," and nivel == 0:
                segmentos.append("".join(actual))
                actual = []
            else:
                actual.append(ch)
        if actual:
            segmentos.append("".join(actual))

        for seg in segmentos:
            limpio = seg.strip()
            if not limpio:
                continue
            primera = limpio.split()[0].strip('`"\'[]').lower()
            if primera in _PALABRAS_RESTRICCION_SQL:
                continue
            m_col = _RE_COLUMNA_SQL.match(limpio)
            if m_col:
                col_nombre = m_col.group(1)
                if col_nombre.lower() not in _PALABRAS_RESTRICCION_SQL:
                    columnas.append(col_nombre)
        tablas.append({"nombre": nombre_tabla, "columnas": columnas})
    return tablas


def _inspeccionar_archivo_sqlite(ruta: Path, raiz: Path) -> dict[str, Any]:
    rel = ruta_relativa_posix(ruta, raiz)
    tamano = ruta.stat().st_size if ruta.exists() else 0
    resultado: dict[str, Any] = {
        "nombre": ruta.name,
        "ruta_relativa": rel,
        "ruta_absoluta": str(ruta.resolve()),
        "tamano_bytes": tamano,
        "tamano_texto": _humano_bytes(tamano),
        "es_sqlite_valido": False,
        "error": None,
        "salud": {
            "journal_mode": None,
            "foreign_keys": None,
            "freelist_count": 0,
            "page_count": 0,
            "page_size": 0,
            "integrity_check": None,
            "indices_faltantes_id": [],
            "alertas": [],
        },
        "tablas": [],
    }

    con: sqlite3.Connection | None = None
    try:
        uri = f"file:{ruta.resolve().as_posix()}?mode=ro"
        try:
            con = sqlite3.connect(uri, uri=True, timeout=2.0)
        except sqlite3.Error:
            con = sqlite3.connect(str(ruta.resolve()), timeout=2.0)
        cur = con.cursor()
        journal_mode = str(cur.execute("PRAGMA journal_mode;").fetchone()[0]).lower()
        foreign_keys = int(cur.execute("PRAGMA foreign_keys;").fetchone()[0])
        freelist_count = int(cur.execute("PRAGMA freelist_count;").fetchone()[0])
        page_count = int(cur.execute("PRAGMA page_count;").fetchone()[0])
        page_size = int(cur.execute("PRAGMA page_size;").fetchone()[0])
        integrity = str(cur.execute("PRAGMA quick_check;").fetchone()[0])

        filas_tablas = cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
        ).fetchall()

        tablas: list[dict[str, Any]] = []
        indices_faltantes: list[dict[str, str]] = []
        for (nombre_tabla,) in filas_tablas:
            escapada = nombre_tabla.replace('"', '""')
            info_cols = cur.execute(f'PRAGMA table_info("{escapada}");').fetchall()
            columnas = [
                {
                    "nombre": str(col[1]),
                    "tipo": str(col[2] or ""),
                    "notnull": bool(col[3]),
                    "pk": bool(col[5]),
                }
                for col in info_cols
            ]
            try:
                conteo = int(cur.execute(f'SELECT COUNT(*) FROM "{escapada}";').fetchone()[0])
            except sqlite3.Error:
                conteo = 0

            idx_rows = cur.execute(f'PRAGMA index_list("{escapada}");').fetchall()
            indices: list[dict[str, Any]] = []
            cols_indexadas: set[str] = set()
            for idx_row in idx_rows:
                idx_nombre = str(idx_row[1])
                idx_esc = idx_nombre.replace('"', '""')
                idx_cols_rows = cur.execute(f'PRAGMA index_info("{idx_esc}");').fetchall()
                idx_cols = [str(c[2]) for c in idx_cols_rows if c[2] is not None]
                if idx_cols:
                    cols_indexadas.add(idx_cols[0].lower())
                indices.append(
                    {
                        "nombre": idx_nombre,
                        "unique": bool(idx_row[2]),
                        "columnas": idx_cols,
                    }
                )

            faltantes_tabla: list[str] = []
            for col in columnas:
                col_n = col["nombre"]
                if (
                    col_n.lower().endswith("_id")
                    and not col["pk"]
                    and col_n.lower() not in cols_indexadas
                ):
                    faltantes_tabla.append(col_n)
                    indices_faltantes.append({"tabla": nombre_tabla, "columna": col_n})

            tablas.append(
                {
                    "nombre": nombre_tabla,
                    "filas": conteo,
                    "columnas": columnas,
                    "indices": indices,
                    "columnas_id_sin_indice": faltantes_tabla,
                }
            )

        alertas: list[str] = []
        if journal_mode != "wal":
            alertas.append(f"journal_mode actual es '{journal_mode}' (se recomienda 'wal').")
        if freelist_count > 0:
            alertas.append(f"Hay {freelist_count} paginas libres sin compactar (VACUUM recomendado).")
        if integrity.lower() != "ok":
            alertas.append(f"quick_check reporto: {integrity}")
        if indices_faltantes:
            alertas.append(
                f"Faltan {len(indices_faltantes)} indices en columnas *_id."
            )

        resultado["es_sqlite_valido"] = True
        resultado["tablas"] = tablas
        resultado["salud"] = {
            "journal_mode": journal_mode,
            "foreign_keys": bool(foreign_keys),
            "freelist_count": freelist_count,
            "page_count": page_count,
            "page_size": page_size,
            "integrity_check": integrity,
            "indices_faltantes_id": indices_faltantes,
            "alertas": alertas,
        }
    except (sqlite3.Error, OSError) as exc:
        resultado["error"] = str(exc)
    finally:
        if con is not None:
            try:
                con.close()
            except sqlite3.Error:
                pass
    return resultado


def _escanear_conexiones_backend(
    raiz: Path,
    archivos_codigo: list[Path],
) -> list[dict[str, Any]]:
    conexiones: list[dict[str, Any]] = []
    vistos: set[tuple[str, int, str]] = set()
    for ruta in archivos_codigo:
        rel = ruta_relativa_posix(ruta, raiz)
        if _es_archivo_test(rel, ruta.name):
            continue
        # Evitar falsos positivos por los propios patrones regex de auditor_bd.py
        if rel.endswith("auditor_bd.py"):
            continue
        contenido = leer_texto_seguro(ruta, max_chars=250_000)
        if not contenido:
            continue
        lineas = contenido.splitlines()
        for num_linea, linea in enumerate(lineas, start=1):
            strip = linea.strip()
            if not strip or strip.startswith(("#", "//", "*", "/*", "r\"", "r'")):
                continue
            for motor, patron_nombre, regex in _PATRONES_CONEXION:
                match = regex.search(linea)
                if not match:
                    continue
                clave = (rel, num_linea, patron_nombre)
                if clave in vistos:
                    continue
                vistos.add(clave)
                fragmento = match.group(0).strip()
                m_lit = _RE_LITERAL_BD.search(fragmento)
                m_env = _RE_ENV_VAR.search(fragmento)
                if m_lit:
                    objetivo = m_lit.group(1).replace("\\", "/")
                    tipo_objetivo = "literal"
                elif m_env:
                    objetivo = f"env:{m_env.group(1)}"
                    tipo_objetivo = "env"
                elif ":memory:" in fragmento:
                    objetivo = ":memory:"
                    tipo_objetivo = "memoria"
                else:
                    objetivo = "dinamico"
                    tipo_objetivo = "dinamico"
                conexiones.append(
                    {
                        "archivo": rel,
                        "linea": num_linea,
                        "motor": motor,
                        "patron": patron_nombre,
                        "objetivo": objetivo,
                        "tipo_objetivo": tipo_objetivo,
                        "fragmento": fragmento[:160],
                    }
                )
    return conexiones


def _evaluar_bd_unica(
    bases_datos: list[dict[str, Any]],
    conexiones: list[dict[str, Any]],
) -> tuple[bool, list[str], str]:
    archivos_bd = [bd["ruta_relativa"] for bd in bases_datos]
    nombres_bd_disco = {Path(r).name.lower(): r for r in archivos_bd}

    objetivos_canonicos: set[str] = set()
    for ruta_bd in archivos_bd:
        objetivos_canonicos.add(ruta_bd.lower())

    for con in conexiones:
        if con["tipo_objetivo"] != "literal":
            continue
        obj = str(con["objetivo"]).strip()
        if not obj or obj == ":memory:":
            continue
        obj_limpio = re.sub(r"^(?:sqlite(?:\+\w+)?:///|file:)", "", obj, flags=re.IGNORECASE).lstrip("./")
        nombre_base = Path(obj_limpio).name.lower()
        if nombre_base in nombres_bd_disco:
            objetivos_canonicos.add(nombres_bd_disco[nombre_base].lower())
        else:
            objetivos_canonicos.add(obj_limpio.lower())

    lista_objetivos = sorted(objetivos_canonicos)
    if len(archivos_bd) > 1:
        return (
            False,
            lista_objetivos,
            f"Se detectaron {len(archivos_bd)} archivos de base de datos en disco ({', '.join(archivos_bd[:4])}).",
        )
    if len(lista_objetivos) > 1:
        return (
            False,
            lista_objetivos,
            f"El backend referencia {len(lista_objetivos)} rutas/destinos de BD distintos ({', '.join(lista_objetivos[:4])}).",
        )
    if len(lista_objetivos) == 1:
        return (
            True,
            lista_objetivos,
            f"El backend apunta a una sola base de datos consistente ({lista_objetivos[0]}).",
        )
    env_vars = sorted({c["objetivo"] for c in conexiones if c["tipo_objetivo"] == "env"})
    if len(env_vars) > 1:
        return (
            False,
            env_vars,
            f"El backend declara multiples variables de conexion distintas ({', '.join(env_vars)}).",
        )
    if env_vars:
        return (
            True,
            env_vars,
            f"El backend usa una configuracion unica por variable de entorno ({env_vars[0]}).",
        )
    return (
        True,
        [],
        "No se detectaron multiples bases de datos ni rutas conflictivas en el proyecto.",
    )


def _detectar_duplicados_y_solapamientos(
    bases_datos: list[dict[str, Any]],
    archivos_sql: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    duplicados: list[dict[str, Any]] = []
    vistos_clave: set[tuple[str, ...]] = set()

    # 1. Misma tabla en multiples archivos .db
    por_nombre_db: dict[str, list[str]] = {}
    for bd in bases_datos:
        for t in bd.get("tablas", []):
            por_nombre_db.setdefault(t["nombre"].lower(), []).append(bd["ruta_relativa"])
    for nombre_bajo, fuentes in sorted(por_nombre_db.items()):
        fuentes_unicas = sorted(set(fuentes))
        if len(fuentes_unicas) >= 2:
            clave = ("multi_bd", nombre_bajo)
            if clave not in vistos_clave:
                vistos_clave.add(clave)
                duplicados.append(
                    {
                        "tipo": "multi_bd",
                        "tablas": [nombre_bajo],
                        "fuentes": fuentes_unicas,
                        "similitud": 1.0,
                        "columnas_comunes": [],
                        "motivo": f"La tabla '{nombre_bajo}' existe duplicada en {len(fuentes_unicas)} archivos de BD.",
                    }
                )

    # 2. Misma tabla definida en multiples archivos .sql
    por_nombre_sql: dict[str, list[str]] = {}
    for sql_info in archivos_sql:
        for t in sql_info.get("tablas", []):
            por_nombre_sql.setdefault(t["nombre"].lower(), []).append(sql_info["ruta_relativa"])
    for nombre_bajo, fuentes in sorted(por_nombre_sql.items()):
        fuentes_unicas = sorted(set(fuentes))
        if len(fuentes_unicas) >= 2:
            clave = ("multi_sql", nombre_bajo)
            if clave not in vistos_clave:
                vistos_clave.add(clave)
                duplicados.append(
                    {
                        "tipo": "multi_sql",
                        "tablas": [nombre_bajo],
                        "fuentes": fuentes_unicas,
                        "similitud": 1.0,
                        "columnas_comunes": [],
                        "motivo": f"La tabla '{nombre_bajo}' se define en {len(fuentes_unicas)} archivos .sql distintos.",
                    }
                )

    # Consolidar catalogo de tablas por nombre unico (combinando columnas de db y sql)
    catalogo: dict[str, dict[str, Any]] = {}
    for bd in bases_datos:
        for t in bd.get("tablas", []):
            entry = catalogo.setdefault(
                t["nombre"],
                {"nombre": t["nombre"], "fuentes": set(), "columnas": set(), "filas": 0},
            )
            entry["fuentes"].add(bd["ruta_relativa"])
            entry["filas"] = max(entry["filas"], int(t.get("filas", 0)))
            for col in t.get("columnas", []):
                entry["columnas"].add(str(col["nombre"]).lower())
    for sql_info in archivos_sql:
        for t in sql_info.get("tablas", []):
            entry = catalogo.setdefault(
                t["nombre"],
                {"nombre": t["nombre"], "fuentes": set(), "columnas": set(), "filas": 0},
            )
            entry["fuentes"].add(sql_info["ruta_relativa"])
            for col in t.get("columnas", []):
                entry["columnas"].add(str(col).lower())

    nombres = sorted(catalogo.keys())
    for i in range(len(nombres)):
        for j in range(i + 1, len(nombres)):
            n1, n2 = nombres[i], nombres[j]
            if n1.lower() == n2.lower():
                continue
            c1 = catalogo[n1]
            c2 = catalogo[n2]
            canon1 = _normalizar_nombre_tabla(n1)
            canon2 = _normalizar_nombre_tabla(n2)

            cols1 = c1["columnas"] - COLUMNAS_GENERICAS_IGNORAR
            cols2 = c2["columnas"] - COLUMNAS_GENERICAS_IGNORAR
            union = cols1 | cols2
            comunes = sorted(cols1 & cols2)
            jaccard = (len(comunes) / len(union)) if union else 0.0

            if canon1 and canon1 == canon2:
                clave = tuple(sorted((n1.lower(), n2.lower())))
                if clave not in vistos_clave:
                    vistos_clave.add(clave)
                    duplicados.append(
                        {
                            "tipo": "nombre_equivalente",
                            "tablas": [n1, n2],
                            "fuentes": sorted(c1["fuentes"] | c2["fuentes"]),
                            "similitud": round(max(jaccard, 0.85), 2),
                            "columnas_comunes": comunes,
                            "motivo": (
                                f"Las tablas '{n1}' y '{n2}' comparten el nombre canonico "
                                f"'{canon1}' (posible duplicado singular/plural o prefijo/sufijo)."
                            ),
                        }
                    )
            elif len(comunes) >= 2 and jaccard >= 0.7:
                clave = tuple(sorted((n1.lower(), n2.lower())))
                if clave not in vistos_clave:
                    vistos_clave.add(clave)
                    duplicados.append(
                        {
                            "tipo": "columnas_solapadas",
                            "tablas": [n1, n2],
                            "fuentes": sorted(c1["fuentes"] | c2["fuentes"]),
                            "similitud": round(jaccard, 2),
                            "columnas_comunes": comunes,
                            "motivo": (
                                f"Las tablas '{n1}' y '{n2}' comparten {len(comunes)} columnas clave "
                                f"(similitud {int(jaccard * 100)}%)."
                            ),
                        }
                    )

    return duplicados


def _detectar_tablas_huerfanas(
    raiz: Path,
    bases_datos: list[dict[str, Any]],
    archivos_sql: list[dict[str, Any]],
    archivos_codigo: list[Path],
) -> list[dict[str, Any]]:
    catalogo: dict[str, dict[str, Any]] = {}
    for bd in bases_datos:
        for t in bd.get("tablas", []):
            nombre = t["nombre"]
            if nombre.lower() in TABLAS_INTERNAS_SQLITE:
                continue
            item = catalogo.setdefault(
                nombre,
                {"nombre": nombre, "fuentes": set(), "filas": 0},
            )
            item["fuentes"].add(bd["ruta_relativa"])
            item["filas"] = max(item["filas"], int(t.get("filas", 0)))
    for sql_info in archivos_sql:
        for t in sql_info.get("tablas", []):
            nombre = t["nombre"]
            if nombre.lower() in TABLAS_INTERNAS_SQLITE:
                continue
            item = catalogo.setdefault(
                nombre,
                {"nombre": nombre, "fuentes": set(), "filas": 0},
            )
            item["fuentes"].add(sql_info["ruta_relativa"])

    if not catalogo:
        return []

    corpus_partes: list[str] = []
    for ruta in archivos_codigo:
        rel = ruta_relativa_posix(ruta, raiz)
        if _es_archivo_test(rel, ruta.name):
            continue
        texto = leer_texto_seguro(ruta, max_chars=250_000)
        if texto:
            corpus_partes.append(texto.lower())
    corpus = "\n".join(corpus_partes)

    huerfanas: list[dict[str, Any]] = []
    for nombre, info in sorted(catalogo.items()):
        patron = re.compile(rf"(?<![\w]){re.escape(nombre.lower())}(?![\w])")
        if not patron.search(corpus):
            huerfanas.append(
                {
                    "nombre": nombre,
                    "fuentes": sorted(info["fuentes"]),
                    "filas": info["filas"],
                    "motivo": f"La tabla '{nombre}' no aparece referenciada en el codigo fuente del proyecto.",
                }
            )
    return huerfanas


def _construir_plan_poda_fusion(
    usa_bd_unica: bool,
    objetivos_bd: list[str],
    bases_datos: list[dict[str, Any]],
    duplicados: list[dict[str, Any]],
    huerfanas: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    plan: list[dict[str, Any]] = []
    secuencia = 1

    if not usa_bd_unica and len(objetivos_bd) >= 2:
        principal = objetivos_bd[0]
        secundarias = objetivos_bd[1:]
        plan.append(
            {
                "id": f"BD-{secuencia:02d}",
                "tipo": "consolidar_bd",
                "prioridad": "alta",
                "titulo": "Consolidar multiples bases de datos en una Fuente Unica de Verdad",
                "descripcion": (
                    f"Unificar {', '.join(secundarias)} hacia '{principal}' y centralizar la "
                    "ruta de conexion en un unico modulo de configuracion."
                ),
                "sql_sugerido": (
                    f"-- 1. Crear respaldo .bak de '{principal}' y '{secundarias[0]}'\n"
                    f"ATTACH DATABASE '{secundarias[0]}' AS origen_sec;\n"
                    "-- 2. Copiar tablas necesarias con INSERT OR IGNORE y verificar conteos\n"
                    "DETACH DATABASE origen_sec;"
                ),
                "segura": True,
            }
        )
        secuencia += 1

    for dup in duplicados:
        tablas = dup.get("tablas") or []
        if len(tablas) >= 2:
            principal, secundaria = tablas[0], tablas[1]
            cols = dup.get("columnas_comunes") or ["*"]
            cols_sql = ", ".join(cols) if cols != ["*"] else "*"
            if cols_sql == "*":
                sql = (
                    f"-- 1. Respaldo .bak obligatorio antes de fusionar '{secundaria}' -> '{principal}'\n"
                    f"-- 2. Revisar columnas comunes y copiar registros faltantes con INSERT OR IGNORE\n"
                    f"-- 3. Archivar sin eliminar destructivamente:\n"
                    f"ALTER TABLE {secundaria} RENAME TO {secundaria}_archivada;"
                )
            else:
                sql = (
                    f"-- 1. Respaldo .bak obligatorio antes de fusionar '{secundaria}' -> '{principal}'\n"
                    f"INSERT OR IGNORE INTO {principal} ({cols_sql})\n"
                    f"SELECT {cols_sql} FROM {secundaria};\n"
                    f"-- 2. Verificar conteos y archivar en lugar de DROP inmediato:\n"
                    f"ALTER TABLE {secundaria} RENAME TO {secundaria}_archivada;"
                )
            plan.append(
                {
                    "id": f"BD-{secuencia:02d}",
                    "tipo": "fusionar_tablas",
                    "prioridad": "alta",
                    "titulo": f"Fusionar tablas solapadas: {principal} y {secundaria}",
                    "descripcion": dup["motivo"],
                    "sql_sugerido": sql,
                    "segura": True,
                }
            )
            secuencia += 1
        elif len(tablas) == 1:
            t_nombre = tablas[0]
            plan.append(
                {
                    "id": f"BD-{secuencia:02d}",
                    "tipo": "deduplicar_definicion",
                    "prioridad": "media",
                    "titulo": f"Unificar definicion duplicada de '{t_nombre}'",
                    "descripcion": dup["motivo"],
                    "sql_sugerido": (
                        f"-- Mantener una sola definicion canonica de '{t_nombre}' en el esquema principal\n"
                        f"-- Fuentes actuales: {', '.join(dup.get('fuentes') or [])}"
                    ),
                    "segura": True,
                }
            )
            secuencia += 1

    for h in huerfanas:
        t_nombre = h["nombre"]
        plan.append(
            {
                "id": f"BD-{secuencia:02d}",
                "tipo": "archivar_huerfana",
                "prioridad": "media",
                "titulo": f"Revisar y archivar tabla huerfana '{t_nombre}'",
                "descripcion": (
                    f"{h['motivo']} Filas actuales: {h['filas']}. "
                    "Confirmar si un proceso externo la usa antes de archivarla."
                ),
                "sql_sugerido": (
                    f"-- 1. Crear respaldo .bak y verificar si hay procesos externos\n"
                    f"SELECT COUNT(*) FROM {t_nombre};\n"
                    f"-- 2. Archivar en lugar de DROP directo:\n"
                    f"ALTER TABLE {t_nombre} RENAME TO {t_nombre}_archivada;"
                ),
                "segura": True,
            }
        )
        secuencia += 1

    for bd in bases_datos:
        salud = bd.get("salud") or {}
        for faltante in salud.get("indices_faltantes_id") or []:
            tabla = faltante["tabla"]
            col = faltante["columna"]
            plan.append(
                {
                    "id": f"BD-{secuencia:02d}",
                    "tipo": "crear_indice",
                    "prioridad": "baja",
                    "titulo": f"Crear indice faltante en {tabla}.{col}",
                    "descripcion": (
                        f"La columna '{col}' en '{tabla}' ({bd['ruta_relativa']}) "
                        "parece una clave foranea sin indice dedicado."
                    ),
                    "sql_sugerido": f"CREATE INDEX IF NOT EXISTS idx_{tabla}_{col} ON {tabla}({col});",
                    "segura": True,
                }
            )
            secuencia += 1
        if salud.get("journal_mode") and salud.get("journal_mode") != "wal" or int(salud.get("freelist_count") or 0) > 0:
            plan.append(
                {
                    "id": f"BD-{secuencia:02d}",
                    "tipo": "optimizar_sqlite",
                    "prioridad": "baja",
                    "titulo": f"Optimizar salud SQLite de {bd['ruta_relativa']}",
                    "descripcion": " ".join(salud.get("alertas") or ["Aplicar mantenimiento seguro SQLite."]),
                    "sql_sugerido": "PRAGMA journal_mode=WAL;\nPRAGMA foreign_keys=ON;\nANALYZE;\nPRAGMA optimize;\nVACUUM;",
                    "segura": True,
                }
            )
            secuencia += 1

    return plan


def auditar_bases_datos(ruta_proyecto: str | Path | None = None) -> dict[str, Any]:
    """Audita archivos de BD, esquemas SQL, conexiones backend, duplicados, huerfanas y salud SQLite."""
    raiz = _resolver_raiz_proyecto(ruta_proyecto)

    archivos_bd: list[Path] = []
    archivos_sql_rutas: list[Path] = []
    archivos_codigo: list[Path] = []

    for actual, dirs, nombres in os.walk(raiz, followlinks=False):
        dirs[:] = [
            d for d in sorted(dirs)
            if d not in IGNORADAS_PROYECTO and not os.path.islink(os.path.join(actual, d))
        ]
        for nombre in sorted(nombres):
            ruta = Path(actual) / nombre
            if ruta.is_symlink():
                continue
            bajo = nombre.lower()
            if bajo.endswith(".bak") or bajo.endswith("-wal") or bajo.endswith("-shm"):
                continue
            ext = ruta.suffix.lower()
            if ext in EXTENSIONES_BD:
                archivos_bd.append(ruta)
            elif ext in EXTENSIONES_SQL:
                archivos_sql_rutas.append(ruta)
            elif ext in EXTENSIONES_CODIGO:
                archivos_codigo.append(ruta)

    bases_datos = [_inspeccionar_archivo_sqlite(p, raiz) for p in archivos_bd]
    archivos_sql: list[dict[str, Any]] = []
    for ruta_sql in archivos_sql_rutas:
        contenido = leer_texto_seguro(ruta_sql, max_chars=250_000)
        archivos_sql.append(
            {
                "ruta_relativa": ruta_relativa_posix(ruta_sql, raiz),
                "tablas": _parsear_sql_tablas(contenido),
            }
        )

    conexiones = _escanear_conexiones_backend(raiz, archivos_codigo)
    usa_bd_unica, objetivos_bd, motivo_bd_unica = _evaluar_bd_unica(bases_datos, conexiones)
    tablas_duplicadas = _detectar_duplicados_y_solapamientos(bases_datos, archivos_sql)
    tablas_huerfanas = _detectar_tablas_huerfanas(raiz, bases_datos, archivos_sql, archivos_codigo)
    plan_poda_fusion = _construir_plan_poda_fusion(
        usa_bd_unica=usa_bd_unica,
        objetivos_bd=objetivos_bd,
        bases_datos=bases_datos,
        duplicados=tablas_duplicadas,
        huerfanas=tablas_huerfanas,
    )

    total_tablas = sum(len(bd.get("tablas", [])) for bd in bases_datos)
    total_indices_faltantes = sum(
        len((bd.get("salud") or {}).get("indices_faltantes_id") or []) for bd in bases_datos
    )
    total_alertas_salud = sum(len((bd.get("salud") or {}).get("alertas") or []) for bd in bases_datos)

    return {
        "ok": True,
        "ruta_proyecto": str(raiz),
        "usa_bd_unica": usa_bd_unica,
        "motivo_bd_unica": motivo_bd_unica,
        "objetivos_bd": objetivos_bd,
        "resumen": {
            "total_archivos_bd": len(bases_datos),
            "total_archivos_sql": len(archivos_sql),
            "total_conexiones": len(conexiones),
            "total_tablas": total_tablas,
            "total_duplicados": len(tablas_duplicadas),
            "total_huerfanas": len(tablas_huerfanas),
            "total_indices_faltantes": total_indices_faltantes,
            "total_alertas_salud": total_alertas_salud,
            "total_acciones_plan": len(plan_poda_fusion),
        },
        "bases_datos": bases_datos,
        "archivos_sql": archivos_sql,
        "conexiones": conexiones,
        "tablas_duplicadas": tablas_duplicadas,
        "tablas_huerfanas": tablas_huerfanas,
        "plan_poda_fusion": plan_poda_fusion,
        "referencias_buenas_practicas": list(REFERENCIAS_BUENAS_PRACTICAS),
    }


def _leer_estado_sqlite(ruta: Path) -> dict[str, Any]:
    tamano = ruta.stat().st_size if ruta.exists() else 0
    con = sqlite3.connect(str(ruta), timeout=5.0)
    try:
        cur = con.cursor()
        journal_mode = str(cur.execute("PRAGMA journal_mode;").fetchone()[0]).lower()
        foreign_keys = bool(int(cur.execute("PRAGMA foreign_keys;").fetchone()[0]))
        freelist_count = int(cur.execute("PRAGMA freelist_count;").fetchone()[0])
        page_count = int(cur.execute("PRAGMA page_count;").fetchone()[0])
        page_size = int(cur.execute("PRAGMA page_size;").fetchone()[0])
        integrity_check = str(cur.execute("PRAGMA integrity_check;").fetchone()[0])
    finally:
        con.close()
    return {
        "tamano_bytes": tamano,
        "tamano_texto": _humano_bytes(tamano),
        "journal_mode": journal_mode,
        "foreign_keys": foreign_keys,
        "freelist_count": freelist_count,
        "page_count": page_count,
        "page_size": page_size,
        "integrity_check": integrity_check,
    }


def _crear_respaldo_sqlite(ruta_origen: Path) -> Path:
    sello = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    ruta_bak = ruta_origen.with_name(f"{ruta_origen.name}.{sello}.bak")
    contador = 1
    while ruta_bak.exists():
        ruta_bak = ruta_origen.with_name(f"{ruta_origen.name}.{sello}_{contador}.bak")
        contador += 1

    origen = sqlite3.connect(str(ruta_origen), timeout=5.0)
    destino = sqlite3.connect(str(ruta_bak), timeout=5.0)
    try:
        origen.backup(destino)
    finally:
        destino.close()
        origen.close()
    return ruta_bak


def optimizar_base_datos(ruta_bd: str | Path, aplicar: bool = False) -> dict[str, Any]:
    """Evalua (dry-run) o aplica optimizacion segura SQLite con respaldo .bak previo."""
    if not ruta_bd or not str(ruta_bd).strip():
        raise ValueError("ruta_bd es obligatoria para optimizar una base de datos.")
    ruta = Path(str(ruta_bd).strip()).expanduser().resolve()
    if not ruta.exists() or not ruta.is_file():
        raise FileNotFoundError(f"No se encontro el archivo de base de datos: {ruta}")
    if ruta.suffix.lower() not in EXTENSIONES_BD:
        raise ValueError(
            f"Extension no soportada para optimizacion SQLite: '{ruta.suffix}'. "
            "Usa .db, .sqlite o .sqlite3."
        )

    try:
        estado_antes = _leer_estado_sqlite(ruta)
    except sqlite3.Error as exc:
        raise ValueError(f"El archivo no es una base de datos SQLite valida: {exc}") from exc

    acciones_propuestas: list[str] = []
    if estado_antes["journal_mode"] != "wal":
        acciones_propuestas.append("Activar PRAGMA journal_mode=WAL")
    else:
        acciones_propuestas.append("Mantener PRAGMA journal_mode=WAL")
    acciones_propuestas.append("Activar PRAGMA foreign_keys=ON")
    acciones_propuestas.append("Ejecutar ANALYZE y PRAGMA optimize")
    acciones_propuestas.append(
        f"Ejecutar VACUUM (paginas libres actuales: {estado_antes['freelist_count']})"
    )

    if not aplicar:
        return {
            "ok": True,
            "modo": "dry_run",
            "aplicado": False,
            "ruta_bd": str(ruta),
            "respaldo": None,
            "estado_actual": estado_antes,
            "estado_antes": estado_antes,
            "estado_despues": None,
            "ahorro_bytes": 0,
            "acciones_propuestas": acciones_propuestas,
            "acciones_ejecutadas": [],
            "resumen": (
                f"Dry-run listo para {ruta.name} ({estado_antes['tamano_texto']}, "
                f"journal_mode={estado_antes['journal_mode']}, "
                f"freelist={estado_antes['freelist_count']}, "
                f"integrity={estado_antes['integrity_check']})."
            ),
        }

    if str(estado_antes["integrity_check"]).lower() != "ok":
        raise ValueError(
            f"Optimizacion cancelada: PRAGMA integrity_check reporto '{estado_antes['integrity_check']}'."
        )

    ruta_bak = _crear_respaldo_sqlite(ruta)
    acciones_ejecutadas: list[str] = [f"Respaldo creado en {ruta_bak.name}"]

    con = sqlite3.connect(str(ruta), timeout=10.0)
    try:
        con.isolation_level = None
        cur = con.cursor()
        cur.execute("PRAGMA journal_mode=WAL;")
        acciones_ejecutadas.append("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA foreign_keys=ON;")
        acciones_ejecutadas.append("PRAGMA foreign_keys=ON")
        cur.execute("ANALYZE;")
        acciones_ejecutadas.append("ANALYZE")
        cur.execute("PRAGMA optimize;")
        acciones_ejecutadas.append("PRAGMA optimize")
        cur.execute("VACUUM;")
        acciones_ejecutadas.append("VACUUM")
    finally:
        con.close()

    estado_despues = _leer_estado_sqlite(ruta)
    ahorro = int(estado_antes["tamano_bytes"]) - int(estado_despues["tamano_bytes"])
    return {
        "ok": True,
        "modo": "aplicado",
        "aplicado": True,
        "ruta_bd": str(ruta),
        "respaldo": str(ruta_bak),
        "estado_actual": estado_despues,
        "estado_antes": estado_antes,
        "estado_despues": estado_despues,
        "ahorro_bytes": ahorro,
        "acciones_propuestas": acciones_propuestas,
        "acciones_ejecutadas": acciones_ejecutadas,
        "resumen": (
            f"Optimizacion aplicada en {ruta.name}: "
            f"{estado_antes['tamano_texto']} -> {estado_despues['tamano_texto']} "
            f"(respaldo: {ruta_bak.name})."
        ),
    }
