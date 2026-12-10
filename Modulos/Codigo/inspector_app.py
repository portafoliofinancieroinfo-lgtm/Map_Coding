"""Modo Automatico: inspecciona una app real, detecta stack, faltantes, mejoras y alcance."""

import json
import re
from pathlib import Path
from typing import Any

from Backend.rutas import RAIZ
from Modulos.Codigo import cartografia, proveedores_ia

IGNORADAS = {".git", ".venv", "node_modules", "__pycache__", "dist", ".pytest_cache", "build"}
PROHIBIDAS = {"utils", "helpers", "common", "misc"}
MAX_ARCHIVOS = 4000
CLAVE = (
    "README.md", "requirements.txt", "package.json", "tsconfig.json", "vite.config.ts",
    "Dockerfile", "docker-compose.yml", ".env.example", "pyproject.toml", ".gitignore",
)


def _escanear(raiz: Path) -> tuple[list[str], list[str]]:
    """Devuelve (archivos relativos, carpetas relativas) ignorando directorios pesados."""
    archivos: list[str] = []
    carpetas: list[str] = []
    pendientes = [raiz]
    while pendientes and len(archivos) < MAX_ARCHIVOS:
        actual = pendientes.pop()
        try:
            entradas = sorted(actual.iterdir())
        except OSError:
            continue
        for entrada in entradas:
            if entrada.name in IGNORADAS:
                continue
            rel = entrada.relative_to(raiz).as_posix()
            if entrada.is_dir():
                carpetas.append(rel)
                pendientes.append(entrada)
            else:
                archivos.append(rel)
    return archivos, carpetas


def _leer(raiz: Path, rel: str) -> str:
    try:
        return (raiz / rel).read_text(encoding="utf-8", errors="replace")[:20000]
    except OSError:
        return ""


def _detectar_stack(raiz: Path, archivos: list[str]) -> list[str]:
    stack: list[str] = []
    py = [a for a in archivos if a.endswith(".py")]
    if py:
        stack.append("Python")
        texto = " ".join(_leer(raiz, a) for a in archivos if a.lower() in {"requirements.txt", "pyproject.toml"})
        texto += " ".join(_leer(raiz, a) for a in py[:40])
        for marca, nombre in (("fastapi", "FastAPI"), ("flask", "Flask"), ("django", "Django")):
            if re.search(rf"\b{marca}\b", texto, re.IGNORECASE):
                stack.append(nombre)
    if "package.json" in archivos or any(a.endswith("/package.json") for a in archivos):
        stack.append("Node")
        pkg = next((a for a in archivos if a.endswith("package.json")), "")
        try:
            datos = json.loads(_leer(raiz, pkg) or "{}")
        except ValueError:
            datos = {}
        deps = {**datos.get("dependencies", {}), **datos.get("devDependencies", {})}
        if "react" in deps:
            stack.append("React")
        if "vite" in deps:
            stack.append("Vite")
        if "typescript" in deps:
            stack.append("TypeScript")
    if any(a.endswith((".ts", ".tsx")) for a in archivos) and "TypeScript" not in stack:
        stack.append("TypeScript")
    if any(a.endswith((".db", ".sqlite", ".sqlite3")) for a in archivos) or any("sqlite3" in _leer(raiz, a) for a in py[:40]):
        stack.append("SQLite")
    if any(a.endswith(".sql") for a in archivos):
        stack.append("SQL")
    if any(Path(a).name.lower().startswith(("dockerfile", "docker-compose")) for a in archivos):
        stack.append("Docker")
    if _tiene_tests(archivos):
        stack.append("Tests")
    return stack


def _tiene_tests(archivos: list[str]) -> bool:
    return any(
        re.search(r"(^|/)(tests?)/", a, re.IGNORECASE) or re.search(r"(^|/)(test_[^/]*\.py|[^/]*\.(test|spec)\.[jt]sx?)$", a)
        for a in archivos
    )


def _detectar_faltantes(archivos: list[str], carpetas: list[str], stack: list[str]) -> list[str]:
    nombres = {Path(a).name for a in archivos}
    faltantes: list[str] = []
    if not _tiene_tests(archivos):
        faltantes.append("Tests/ o archivos de test")
    if "README.md" not in nombres:
        faltantes.append("README.md")
    if ".env.example" not in nombres:
        faltantes.append(".env.example")
    if ".gitignore" not in nombres:
        faltantes.append(".gitignore")
    if "Python" in stack and not ({"requirements.txt", "pyproject.toml"} & nombres):
        faltantes.append("requirements.txt o pyproject.toml")
    if "Node" in stack and "tsconfig.json" not in nombres and "TypeScript" in stack:
        faltantes.append("tsconfig.json")
    if not ({"requirements.txt", "pyproject.toml", "package.json"} & nombres):
        faltantes.append("manifiesto de dependencias (requirements.txt/package.json)")
    for carpeta in carpetas:
        if Path(carpeta).name.lower() in PROHIBIDAS:
            faltantes.append(f"Renombrar carpeta generica prohibida: {carpeta}")
    return list(dict.fromkeys(faltantes))


def _mejoras_deterministas(faltantes: list[str], stack: list[str]) -> list[dict[str, str]]:
    mejoras: list[dict[str, str]] = []
    for falta in faltantes:
        impacto = "alto" if falta.startswith(("Tests", "Renombrar")) else "medio"
        mejoras.append({"titulo": f"Resolver: {falta}", "impacto": impacto,
                        "detalle": f"Agregar o corregir `{falta}` para mejorar mantenibilidad y verificabilidad."})
    if "Python" in stack and "FastAPI" not in stack:
        mejoras.append({"titulo": "Exponer API HTTP", "impacto": "bajo",
                        "detalle": "Evaluar una capa Api/ fina sobre la logica de dominio."})
    if "Docker" not in stack:
        mejoras.append({"titulo": "Contenerizar", "impacto": "bajo",
                        "detalle": "Agregar Dockerfile para despliegue reproducible."})
    if not mejoras:
        mejoras.append({"titulo": "Mantener cobertura y CI", "impacto": "bajo",
                        "detalle": "La estructura base esta completa; automatizar lint, tests y build en CI."})
    return mejoras


def _alcance_determinista(faltantes: list[str], stack: list[str]) -> list[dict[str, Any]]:
    alcance: list[dict[str, Any]] = [
        {"fase": "1. Exploracion y documentacion", "objetivo": "Mapear estructura y documentar la app.",
         "entregables": ["README.md actualizado", ".env.example"], "rol_sugerido": "exploracion"},
    ]
    if {"Python", "FastAPI", "Flask", "Django", "SQLite", "SQL"} & set(stack):
        alcance.append({"fase": "2. Backend", "objetivo": "Completar logica, API y datos.",
                        "entregables": ["Endpoints y modulos faltantes", "Manifiesto de dependencias"],
                        "rol_sugerido": "backend"})
    if {"React", "TypeScript", "Vite", "Node"} & set(stack):
        alcance.append({"fase": "3. Frontend", "objetivo": "Completar vistas y consumo de API.",
                        "entregables": ["Vistas pendientes", "tsconfig.json y build limpio"],
                        "rol_sugerido": "frontend"})
    alcance.append({"fase": f"{len(alcance) + 1}. Pruebas y auditoria", "objetivo": "Cubrir con tests y auditar fronteras.",
                    "entregables": ["Suite de tests en verde", "Informe de auditoria"], "rol_sugerido": "tests"})
    return alcance


def _extraer_json(texto: str) -> dict[str, Any] | None:
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio < 0 or fin <= inicio:
        return None
    try:
        datos = json.loads(texto[inicio:fin + 1])
    except ValueError:
        return None
    return datos if isinstance(datos, dict) else None


def _enriquecer_con_ia(proveedor: str, nombre: str, stack: list[str], archivos_clave: list[str],
                       faltantes: list[str]) -> tuple[list[dict], list[dict], str] | None:
    prompt = (
        "Eres arquitecto de software. Analiza esta app y responde SOLO JSON con las claves "
        '"resumen" (str), "mejoras" (lista de {titulo, impacto, detalle}) y "alcance" '
        '(lista de {fase, objetivo, entregables[], rol_sugerido}).\n'
        f"App: {nombre}\nStack: {', '.join(stack)}\nArchivos clave: {', '.join(archivos_clave)}\n"
        f"Faltantes: {', '.join(faltantes) or 'ninguno'}"
    )
    try:
        resp = proveedores_ia.consultar_proveedor_ia(proveedor, prompt)
    except Exception:  # noqa: BLE001 - la IA nunca debe romper el analisis determinista
        return None
    if not isinstance(resp, dict) or not resp.get("ok"):
        return None
    texto = str(resp.get("respuesta", ""))
    datos = _extraer_json(texto)
    if not datos:
        return [], [], texto.strip()[:1500]
    mejoras = [m for m in datos.get("mejoras", []) if isinstance(m, dict) and m.get("titulo")]
    alcance = [a for a in datos.get("alcance", []) if isinstance(a, dict) and a.get("fase")]
    return mejoras, alcance, str(datos.get("resumen", "")).strip() or texto.strip()[:1500]


def analizar_app_automatico(
    ruta_app: str | None = None,
    proveedor: str = "ollama",
    usar_ia: bool = True,
) -> dict[str, Any]:
    """Escanea una app y propone faltantes, mejoras y alcance (IA opcional con respaldo)."""
    raiz = Path(ruta_app).expanduser() if (ruta_app or "").strip() else RAIZ
    if not raiz.is_dir():
        raise FileNotFoundError(f"El directorio de la app no existe: {raiz}")
    raiz = raiz.resolve()
    archivos, carpetas = _escanear(raiz)
    stack = _detectar_stack(raiz, archivos)
    nombres = {Path(a).name: a for a in reversed(archivos)}
    archivos_clave = [nombres[n] for n in CLAVE if n in nombres]
    faltantes = _detectar_faltantes(archivos, carpetas, stack)
    mejoras = _mejoras_deterministas(faltantes, stack)
    alcance = _alcance_determinista(faltantes, stack)
    resumen_ia = ""
    if usar_ia:
        enriquecido = _enriquecer_con_ia(proveedor, raiz.name, stack, archivos_clave, faltantes)
        if enriquecido is not None:
            mejoras_ia, alcance_ia, resumen_ia = enriquecido
            mejoras = mejoras_ia or mejoras
            alcance = alcance_ia or alcance
    try:
        cartografia_resumen = cartografia.generar_mapa_proyecto(str(raiz)).get("resumen", {})
    except (OSError, ValueError):
        cartografia_resumen = {}
    return {
        "ok": True,
        "ruta_app": str(raiz),
        "nombre_app": raiz.name,
        "stack": stack,
        "archivos_clave": archivos_clave,
        "faltantes": faltantes,
        "mejoras": mejoras,
        "alcance": alcance,
        "resumen_ia": resumen_ia,
        "cartografia_resumen": cartografia_resumen,
    }


def clasificar_tipo_proyecto(stack: list[str]) -> str:
    """Clasifica el stack detectado en uno de los tipos canonicos de arquitectura."""
    stack_set = {str(s).strip().lower() for s in stack if str(s).strip()}
    tiene_back = bool(stack_set & {"python", "fastapi", "flask", "django", "sqlite", "sql"})
    tiene_front = bool(stack_set & {"react", "vite", "typescript", "node"})
    if tiene_back and tiene_front:
        return "fullstack_local"
    if tiene_front:
        return "frontend_spa"
    if tiene_back and bool(stack_set & {"fastapi", "flask", "django"}):
        return "api_backend"
    return "automatizacion_cli"


def construir_auto_mejora_tres_partes(
    analisis: dict[str, Any],
    auditoria: dict[str, Any] | None,
    referentes_arquitectura: list[dict[str, Any]],
    comparativa_arq: dict[str, Any] | None,
    referentes_web: list[dict[str, Any]],
    templates_extraidos: list[dict[str, Any]],
    referencias_redes: list[dict[str, Any]],
) -> dict[str, Any]:
    """Construye el plan en 3 frentes (Documentacion, Backend, Frontend) cruzado con referentes reales."""
    stack = [str(s) for s in (analisis.get("stack") or [])]
    tipo_proyecto = clasificar_tipo_proyecto(stack)
    faltantes = [str(f) for f in (analisis.get("faltantes") or [])]
    mejoras_base = [m for m in (analisis.get("mejoras") or []) if isinstance(m, dict)]
    checks = [c for c in ((auditoria or {}).get("checks") or []) if isinstance(c, dict)]

    # 1. Documentacion
    faltantes_doc = [f for f in faltantes if any(p in f.lower() for p in ("readme", ".env", "doc"))]
    checks_doc_fallo = [
        c for c in checks if not c.get("ok") and c.get("nombre") in ("cohesion_y_poda", "estructura")
    ]
    mejoras_doc: list[str] = [f"Completar archivo faltante: {f}" for f in faltantes_doc]
    for chk in checks_doc_fallo:
        mejoras_doc.append(f"Sincronizar {chk.get('nombre')}: {str(chk.get('detalle') or '')[:140]}")
    if not mejoras_doc:
        mejoras_doc.append("Mantener inventario de pantallas, botones y contratos sincronizado con el codigo.")

    recomendada = (comparativa_arq or {}).get("recomendada") if isinstance(comparativa_arq, dict) else None
    refs_doc: list[dict[str, Any]] = []
    if isinstance(recomendada, dict) and recomendada.get("nombre"):
        refs_doc.append({
            "nombre": str(recomendada["nombre"]),
            "tipo": "criterio_arquitectura",
            "motivo": f"Documentar capas ({', '.join(recomendada.get('capas') or []) or 'Api -> Modulos -> Backend'}).",
        })

    # 2. Backend
    mejoras_back: list[str] = []
    for f in faltantes:
        if any(p in f.lower() for p in ("test", "requirements", "pyproject", "carpeta")):
            mejoras_back.append(f"Resolver en backend: {f}")
    for m in mejoras_base:
        titulo = str(m.get("titulo") or "")
        if any(p in titulo.lower() for p in ("api", "ci", "cobertura", "conteneriz", "test")):
            mejoras_back.append(f"{titulo}: {str(m.get('detalle') or '')[:140]}")
    if not mejoras_back:
        mejoras_back.append("Conservar fronteras estrictas Api -> Modulos -> Backend y suite pytest en verde.")

    refs_back: list[dict[str, Any]] = []
    for ref in referentes_arquitectura[:3]:
        if isinstance(ref, dict):
            refs_back.append({
                "nombre": str(ref.get("nombre") or ""),
                "patron": str(ref.get("patron") or ""),
                "motivo": str(ref.get("cuando_usar") or ""),
            })

    arq_rec_resumen = (
        {
            "nombre": str(recomendada.get("nombre") or ""),
            "patron": str(recomendada.get("patron") or ""),
            "motivo": str((comparativa_arq or {}).get("motivo_recomendacion") or recomendada.get("cuando_usar") or ""),
        }
        if isinstance(recomendada, dict) and recomendada.get("nombre")
        else None
    )

    # 3. Frontend
    mejoras_front: list[str] = []
    for f in faltantes:
        if any(p in f.lower() for p in ("tsconfig", "package.json")):
            mejoras_front.append(f"Resolver en frontend: {f}")
    if any(c.get("nombre") == "cohesion_y_poda" and not c.get("ok") for c in checks):
        mejoras_front.append("Podar vistas/controles redundantes y mantener 6 espacios maximos en barra lateral.")
    if not mejoras_front:
        mejoras_front.append("Aplicar tokens y estructura de los referentes web/templates guardados manteniendo build Vite limpio.")

    etiquetas_clave = {"ui", "saas", "minimalista", "template", "playwright-ok", "landing"}
    refs_web_ordenadas = sorted(
        [r for r in referentes_web if isinstance(r, dict)],
        key=lambda r: len({str(e).lower() for e in (r.get("etiquetas") or [])} & etiquetas_clave),
        reverse=True,
    )
    refs_front: list[dict[str, Any]] = []
    for r in refs_web_ordenadas[:4]:
        etqs = [str(e) for e in (r.get("etiquetas") or [])][:4]
        refs_front.append({
            "nombre": str(r.get("nombre") or r.get("origen") or ""),
            "url": str(r.get("origen") or ""),
            "etiquetas": etqs,
            "motivo": f"Referente web afín a {tipo_proyecto} ({', '.join(etqs) or 'UI'}).",
        })
    for tpl in [t for t in templates_extraidos if isinstance(t, dict)][:2]:
        refs_front.append({
            "nombre": f"Template: {tpl.get('nombre', '')}",
            "url": str(tpl.get("fuente_url") or ""),
            "etiquetas": ["template-extraida"],
            "motivo": f"Licencia {tpl.get('licencia', 'Por verificar')}.",
        })
    for red in [x for x in referencias_redes if isinstance(x, dict)]:
        plat = str(red.get("plataforma") or "").lower()
        etqs_red = {str(e).lower() for e in (red.get("etiquetas") or [])}
        if plat in ("dribbble", "behance") or (etqs_red & {"ui", "branding", "visual"}):
            refs_front.append({
                "nombre": str(red.get("nombre") or ""),
                "url": str(red.get("url") or ""),
                "etiquetas": [plat or "red"],
                "motivo": str(red.get("notas") or "Inspiracion visual/branding."),
            })
        if len(refs_front) >= 7:
            break

    total_cruzados = len(refs_doc) + len(refs_back) + len(refs_front)
    return {
        "tipo_proyecto": tipo_proyecto,
        "total_referentes_cruzados": total_cruzados,
        "documentacion": {
            "estado": "ok" if not (faltantes_doc or checks_doc_fallo) else "mejorar",
            "resumen": "Contratos, inventario de pantallas y guias alineados." if not (faltantes_doc or checks_doc_fallo) else "Hay brechas documentales o de cohesion por cerrar.",
            "mejoras": mejoras_doc,
            "referentes_sugeridos": refs_doc,
        },
        "backend": {
            "estado": "ok" if not any("Resolver en backend" in m for m in mejoras_back) else "mejorar",
            "resumen": (
                f"Arquitectura recomendada: {arq_rec_resumen['nombre']}."
                if arq_rec_resumen
                else "Mantener estructura modular por dominio."
            ),
            "arquitectura_recomendada": arq_rec_resumen,
            "mejoras": mejoras_back,
            "referentes_sugeridos": refs_back,
        },
        "frontend": {
            "estado": "ok" if not any("Resolver en frontend" in m for m in mejoras_front) else "mejorar",
            "resumen": f"{len(refs_front)} referente(s) UI/template cruzados para {tipo_proyecto}.",
            "mejoras": mejoras_front,
            "referentes_sugeridos": refs_front,
        },
    }
