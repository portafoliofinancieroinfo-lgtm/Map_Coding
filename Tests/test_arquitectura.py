"""Pruebas de fronteras arquitectonicas y convenciones de Map_Coding."""

import ast
from pathlib import Path
import re

RAIZ = Path(__file__).resolve().parent.parent
CARPETAS_PROHIBIDAS = {"utils", "helpers", "common", "misc"}


def _extraer_imports(ruta_py: Path, paquete: str = "") -> list[str]:
    """Nombres absolutos importados; `from Modulos import X` cuenta como Modulos.X y los relativos se resuelven."""
    arbol = ast.parse(ruta_py.read_text(encoding="utf-8"), filename=str(ruta_py))
    imports: list[str] = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            imports.extend(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom):
            base = nodo.module or ""
            if nodo.level:  # relativo: resolver contra el paquete del archivo
                partes = paquete.split(".")[: len(paquete.split(".")) - nodo.level + 1]
                base = ".".join(partes + ([nodo.module] if nodo.module else []))
            imports.append(base)
            imports.extend(f"{base}.{alias.name}" for alias in nodo.names)
    return imports


def test_sin_carpetas_genericas() -> None:
    """Verifica que no existan carpetas genericas prohibidas en el repositorio."""
    for carpeta in RAIZ.rglob("*"):
        if not carpeta.is_dir():
            continue
        if any(parte in {".venv", ".git", "node_modules", "__pycache__"} for parte in carpeta.parts):
            continue
        assert carpeta.name.lower() not in CARPETAS_PROHIBIDAS, (
            f"Carpeta generica prohibida detectada: {carpeta}"
        )


def test_backend_no_importa_modulos_ni_api() -> None:
    """Backend/ nunca debe importar Modulos/, Api/ ni Ui/."""
    carpeta_backend = RAIZ / "Backend"
    for archivo in carpeta_backend.rglob("*.py"):
        for mod in _extraer_imports(archivo):
            raiz_mod = mod.split(".")[0]
            assert raiz_mod not in {"Modulos", "Api", "Ui"}, (
                f"{archivo.name} viola la frontera importando {mod}"
            )


def test_modulos_no_se_importan_entre_si() -> None:
    """Los paquetes dentro de Modulos/ nunca deben importarse entre si ni importar Api/."""
    carpeta_modulos = RAIZ / "Modulos"
    for archivo in carpeta_modulos.rglob("*.py"):
        relativa = archivo.relative_to(carpeta_modulos)
        modulo_actual = relativa.parts[0] if len(relativa.parts) > 1 else ""
        paquete = ".".join(("Modulos", *relativa.parent.parts))
        for mod in _extraer_imports(archivo, paquete):
            partes = mod.split(".")
            assert partes[0] not in {"Api", "Ui"}, (
                f"{archivo} no puede importar {mod}"
            )
            if partes[0] == "Modulos" and len(partes) > 1:
                assert partes[1] == modulo_actual, (
                    f"{archivo} importa al modulo hermano {partes[1]} ({mod})"
                )


def test_ui_base_no_importa_modulos() -> None:
    """Ui/Src/Base/ nunca debe importar nada desde Ui/Src/Modulos/."""
    carpeta_base = RAIZ / "Ui" / "Src" / "Base"
    patron_import = re.compile(
        r"""(?:import\s+[^;]*?\s+from\s+|import\s*\(\s*|export\s+[^;]*?\s+from\s+)['"]([^'"]+)['"]"""
    )
    archivos = list(carpeta_base.rglob("*.ts")) + list(carpeta_base.rglob("*.tsx"))
    assert archivos, "No se encontraron archivos TS/TSX en Ui/Src/Base"
    for archivo in archivos:
        contenido = archivo.read_text(encoding="utf-8")
        for ruta_imp in patron_import.findall(contenido):
            assert "../Modulos" not in ruta_imp and "/Modulos/" not in ruta_imp, (
                f"{archivo} viola la frontera unidireccional importando {ruta_imp}"
            )


def test_auditoria_ui_estatica_sin_regresiones() -> None:
    """Verifica que los checks estaticos de UI externa pasen sin regresiones."""
    from Modulos.Auditoria import auditor_ui_externa

    checks = auditor_ui_externa.auditar_ui_proyecto(RAIZ)
    por_nombre = {c["nombre"]: c for c in checks}
    esperados = ("ui_css_muerto", "ui_duplicados_jsx", "ui_paridad_estilos", "ui_usos_componentes")
    assert set(esperados) <= set(por_nombre)
    for nombre in esperados:
        assert por_nombre[nombre]["ok"] is True, f"{nombre} fallo: {por_nombre[nombre].get('detalle')}"
