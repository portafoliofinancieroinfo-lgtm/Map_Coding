"""CLI unificada de Map_Coding (`python -m Api.cli`).

Uso:
    .venv\\Scripts\\python.exe -m Api.cli [--json] <grupo> <subcomando> ...
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable, Sequence

from Api import cli_front, rutas_auditoria, sprint
from Api.enrutador import ErrorHttp
from Backend import base_datos, proyecto_local, rutas
from Modulos import Mapa as modulo_mapa
from Modulos.Estilos import gestor as estilos_gestor
from Modulos.Auditoria import (
    deriva_egm,
    examen_pisa,
    perfil_pisa,
    propuestas_perfil,
)
from Modulos.Codigo import (
    experimentos,
    explorador,
    generador_cli_proyecto,
)
from Modulos.Mundo import (
    conservacion,
    decisiones,
    documentos,
    hallazgos,
    propuestas,
    referentes,
    resumen,
)


def _parsear_lista_coma(valor: str | None) -> list[str]:
    if not valor:
        return []
    return [parte.strip() for parte in valor.split(",") if parte.strip()]


def _resolver_ruta(ruta_texto: str | None) -> str:
    limpia = (ruta_texto or "").strip()
    if limpia:
        return str(Path(limpia).expanduser().resolve())
    cwd = Path.cwd().resolve()
    for directorio in (cwd, *cwd.parents):
        if (directorio / proyecto_local.CARPETA_MAP).is_dir():
            return str(directorio)
    return str(rutas.RAIZ.resolve())


def _resolver_proyecto(ruta_texto: str | None) -> str:
    limpia = (ruta_texto or "").strip()
    return limpia or str(rutas.RAIZ.resolve())


def _leer_texto_o_archivo(valor: str, ruta_archivo: str, nombre_campo: str) -> str:
    if ruta_archivo.strip():
        return Path(ruta_archivo).expanduser().read_text(encoding="utf-8")
    if valor:
        return valor
    raise ValueError(f"Debes indicar --{nombre_campo} o --{nombre_campo}-archivo.")


def _cargar_json_o_archivo(valor: str) -> Any:
    texto = valor.strip()
    if texto.startswith("@"):
        texto = Path(texto[1:]).expanduser().read_text(encoding="utf-8")
    try:
        return json.loads(texto)
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON invalido: {exc}") from exc


# ---------------------------------------------------------------------------
# Subgrupo: codigo
# ---------------------------------------------------------------------------


def _cmd_codigo_explorar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.explorar_proyecto_codigo(
        {"ruta_app": args.ruta_app, "profundidad": args.profundidad}
    )


def _cmd_codigo_leer(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.leer_archivo_codigo(
        {"ruta_app": args.ruta_app, "ruta_relativa": args.ruta_relativa}
    )


def _cmd_codigo_editar(args: argparse.Namespace) -> dict[str, Any]:
    return explorador.aplicar_edicion_archivo(
        ruta_app=args.ruta_app or None,
        ruta_relativa=args.ruta_relativa,
        buscar=args.buscar,
        reemplazar=args.reemplazar,
        contenido_nuevo=args.contenido_nuevo,
    )


def _cmd_codigo_mapa(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.generar_mapa_codigo(
        {"ruta_app": args.ruta_app, "filtro": args.filtro, "forzar": args.forzar}
    )


def _cmd_codigo_impacto(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.grafo_impacto_codigo_endpoint(
        ruta_app=args.ruta_app,
        archivo_objetivo=args.archivo,
    )


def _cmd_codigo_generar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.generar_app_codigo(
        {
            "nombre": args.nombre,
            "ruta_destino": args.ruta_destino,
            "arquetipo": args.arquetipo,
            "descripcion": args.descripcion,
        }
    )


def _cmd_codigo_auto_analizar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.auto_analizar_codigo({"ruta_app": args.ruta_app})


def _cmd_codigo_estructura(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.diagnosticar_estructura_endpoint({"ruta_app": args.ruta_app})


def _cmd_codigo_arq_listar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.listar_referentes_arquitectura_endpoint(args.tipo_proyecto)


def _cmd_codigo_arq_comparar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.comparar_referentes_arquitectura_endpoint(
        tipo_proyecto=args.tipo_proyecto,
        escenario=args.escenario,
    )


def _cmd_codigo_bd(_args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.inspeccionar_bd_backend()


def _cmd_codigo_bd_auditar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.auditar_bd_backend(ruta_app=args.ruta)


def _cmd_codigo_bd_optimizar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.optimizar_bd_backend(
        {"ruta_bd": args.ruta_bd, "aplicar": args.aplicar}
    )


def _cmd_codigo_entorno(_args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.estado_entorno_backend()


def _cmd_codigo_grafo_docs(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.grafo_documental_codigo_endpoint(ruta_app=args.ruta)


def _cmd_codigo_limpiar_api(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.limpiar_api_codigo_endpoint(ruta_app=args.ruta)


def _cmd_codigo_generar_cli(args: argparse.Namespace) -> dict[str, Any]:
    return generador_cli_proyecto.generar_cli_proyecto(
        ruta_proyecto=args.ruta or None,
        nombre_app=args.nombre,
        escribir=args.escribir,
    )


# ---------------------------------------------------------------------------
# Subgrupo: experimento
# ---------------------------------------------------------------------------


def _cmd_experimento_crear(args: argparse.Namespace) -> dict[str, Any]:
    return experimentos.crear_experimento(
        ruta_proyecto=args.ruta_app or None,
        nombre=args.nombre,
        descripcion=args.descripcion,
    )


def _cmd_experimento_listar(args: argparse.Namespace) -> dict[str, Any]:
    return experimentos.listar_experimentos(ruta_proyecto=args.ruta_app or None)


def _cmd_experimento_verificar(args: argparse.Namespace) -> dict[str, Any]:
    return experimentos.verificar_experimento(
        ruta_proyecto=args.ruta_app or None,
        slug=args.slug,
        comandos=args.comando or None,
    )


def _cmd_experimento_promover(args: argparse.Namespace) -> dict[str, Any]:
    return experimentos.promover_experimento(
        ruta_proyecto=args.ruta_app or None,
        slug=args.slug,
        forzar=args.forzar,
    )


def _cmd_experimento_revertir(args: argparse.Namespace) -> dict[str, Any]:
    return experimentos.revertir_experimento(
        ruta_proyecto=args.ruta_app or None,
        slug=args.slug,
    )


# ---------------------------------------------------------------------------
# Subgrupo: auditoria
# ---------------------------------------------------------------------------


def _cmd_auditoria_auto(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.ejecutar_auditoria(
        {
            "ruta_app": args.ruta_app,
            "incluir_ui": args.incluir_ui,
            "incluir_ui_profunda": args.incluir_ui_profunda,
            "url_app": args.url_app,
        }
    )


def _cmd_auditoria_ui(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.ejecutar_auditoria_ui(
        {
            "ruta_app": args.ruta_app,
            "url_app": args.url_app,
            "incluir_proporciones": args.incluir_proporciones,
        }
    )


def _cmd_auditoria_sello(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.ejecutar_auditoria_sello(
        {"ruta_app": args.ruta_app, "guardar_hallazgos": args.guardar_hallazgos}
    )


def _cmd_auditoria_sello_render(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.ejecutar_auditoria_sello_render(
        {"url_app": args.url_app, "ruta_app": args.ruta_app}
    )


def _cmd_auditoria_pisa_examen(args: argparse.Namespace) -> dict[str, Any]:
    alcance = _parsear_lista_coma(args.alcance) or None
    return examen_pisa.ejecutar_examen_pisa(_resolver_ruta(args.ruta_app), alcance=alcance)


def _cmd_auditoria_pisa_borrador(args: argparse.Namespace) -> dict[str, Any]:
    return {"ok": True, "perfil": perfil_pisa.generar_borrador(_resolver_ruta(args.ruta_app))}


def _cmd_auditoria_pisa_proponer(args: argparse.Namespace) -> dict[str, Any]:
    perfil_obj = _cargar_json_o_archivo(args.perfil_json)
    item = propuestas_perfil.proponer(_resolver_ruta(args.ruta_app), perfil_obj)
    return {"ok": True, "id": item["id"], "huella": item["huella"], "cambios": item["cambios"]}


def _cmd_auditoria_pisa_listar(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.listar_propuestas_pisa_endpoint(args.ruta_app)


def _cmd_auditoria_pisa_aplicar(args: argparse.Namespace) -> dict[str, Any]:
    resultado = propuestas_perfil.aplicar(args.id, args.decision, args.huella)
    try:
        decisiones.registrar_decision(
            resultado["proyecto_ruta"],
            titulo=f"Perfil PISA: propuesta {resultado['id']} {resultado['decision']}",
            decision=f"El usuario marco la propuesta como {resultado['decision']} y se aplico.",
            contexto="Decision tomada mediante CLI de propuestas PISA.",
        )
    except Exception:
        pass
    return {"ok": True, **resultado}


def _cmd_auditoria_deriva(args: argparse.Namespace) -> dict[str, Any]:
    raiz = Path(_resolver_ruta(args.raiz)) if args.raiz else None
    return deriva_egm.detectar_deriva_egm(raiz)


def _cmd_auditoria_puntaje(args: argparse.Namespace) -> dict[str, Any]:
    alcance = _parsear_lista_coma(args.alcance)
    datos: dict[str, Any] = {"ruta_app": args.ruta_app}
    if alcance:
        datos["alcance"] = alcance
    return rutas_auditoria.puntaje_proyecto_endpoint(datos)


def _cmd_auditoria_coherencia(args: argparse.Namespace) -> dict[str, Any]:
    return rutas_auditoria.ejecutar_coherencia_endpoint({"ruta_app": args.ruta_app})


# ---------------------------------------------------------------------------
# Subgrupo: mapa
# ---------------------------------------------------------------------------


def _cmd_mapa_motor(args: argparse.Namespace) -> dict[str, Any]:
    argumento = getattr(args, "argumento", None)
    codigo, texto = modulo_mapa.ejecutar(
        raiz=_resolver_ruta(args.raiz),
        comando=args.mapa_comando,
        argumento=argumento,
        solo_back=bool(getattr(args, "solo_back", False)),
        estricto=bool(getattr(args, "estricto", False)),
    )
    return {
        "ok": codigo == 0,
        "codigo": codigo,
        "comando": args.mapa_comando,
        "salida": texto,
    }


def _cmd_mapa_pantalla_proponer(args: argparse.Namespace) -> dict[str, Any]:
    html = _leer_texto_o_archivo(args.html, args.html_archivo, "html")
    partes_resumen: list[str] = []
    if args.origen_archivo.strip():
        partes_resumen.append(f"Origen: {args.origen_archivo.strip()}")
    if args.nota.strip():
        partes_resumen.append(args.nota.strip())
    item = propuestas.guardar_propuesta(
        proyecto_ruta=_resolver_proyecto(args.proyecto_ruta),
        titulo=args.nombre,
        html=html,
        resumen="\n".join(partes_resumen),
    )
    return {"ok": True, "agente": args.agente, "propuesta": item}


# ---------------------------------------------------------------------------
# Subgrupo: mundo
# ---------------------------------------------------------------------------


def _cmd_mundo_resumen(args: argparse.Namespace) -> dict[str, Any]:
    return {
        "ok": True,
        **resumen.resumen_mundo(_resolver_proyecto(args.proyecto_ruta), envolver_externos=True),
    }


def _cmd_mundo_listar(args: argparse.Namespace) -> dict[str, Any]:
    proyecto_ruta = _resolver_proyecto(args.proyecto_ruta)
    tipo_raw = args.tipo.strip().lower()
    mapa_tipos = {
        "referente": "referentes",
        "referentes": "referentes",
        "documento": "documentos",
        "documentos": "documentos",
        "hallazgo": "hallazgos",
        "hallazgos": "hallazgos",
        "decision": "decisiones",
        "decisiones": "decisiones",
        "propuesta": "propuestas",
        "propuestas": "propuestas",
    }
    tipo = mapa_tipos.get(tipo_raw)
    if tipo == "referentes":
        items = referentes.listar_referentes(
            proyecto_ruta, filtro=args.filtro, limite=args.limite, envolver=True
        )
    elif tipo == "documentos":
        items = documentos.listar_documentos(
            proyecto_ruta, filtro=args.filtro, limite=args.limite, envolver=True
        )
    elif tipo == "hallazgos":
        items = hallazgos.listar_hallazgos(proyecto_ruta, estado=args.filtro, limite=args.limite)
    elif tipo == "decisiones":
        items = decisiones.listar_decisiones(proyecto_ruta, filtro=args.filtro, limite=args.limite)
    elif tipo == "propuestas":
        items = propuestas.listar_propuestas(proyecto_ruta, limite=args.limite)
    else:
        raise ValueError(f"Tipo de listado no soportado: {args.tipo}")
    return {"ok": True, "tipo": tipo, "items": items}


def _cmd_mundo_guardar_referente(args: argparse.Namespace) -> dict[str, Any]:
    partes_notas: list[str] = []
    if args.motivo:
        partes_notas.append(f"Motivo: {args.motivo}")
    if args.resumen:
        partes_notas.append(args.resumen)
    item = referentes.guardar_referente(
        proyecto_ruta=_resolver_proyecto(args.proyecto_ruta),
        url=args.url,
        titulo=args.nombre,
        categoria=args.contexto_app,
        notas="\n".join(partes_notas),
        etiquetas=_parsear_lista_coma(args.etiquetas) or None,
    )
    return {"ok": True, "agente": args.agente, "referente": item}


def _cmd_mundo_guardar_documento(args: argparse.Namespace) -> dict[str, Any]:
    markdown = _leer_texto_o_archivo(args.markdown, args.markdown_archivo, "markdown")
    etiquetas = [args.tipo] if args.tipo else None
    item = documentos.guardar_documento(
        proyecto_ruta=_resolver_proyecto(args.proyecto_ruta),
        titulo=args.titulo,
        contenido_md=markdown,
        fuente_url=args.fuente_url,
        referente_id=args.referente_id,
        etiquetas=etiquetas,
    )
    return {"ok": True, "agente": args.agente, "documento": item}


def _cmd_mundo_registrar_decision(args: argparse.Namespace) -> dict[str, Any]:
    item = decisiones.registrar_decision(
        proyecto_ruta=_resolver_proyecto(args.proyecto_ruta),
        titulo=args.titulo,
        decision=args.decision,
        contexto=args.motivo,
    )
    return {"ok": True, "agente": args.agente, "decision": item}


def _cmd_mundo_guardar_hallazgo(args: argparse.Namespace) -> dict[str, Any]:
    item = hallazgos.guardar_hallazgo(
        proyecto_ruta=_resolver_proyecto(args.proyecto_ruta),
        titulo=args.titulo,
        descripcion=args.descripcion,
        severidad=args.severidad,
        estado=args.estado,
        archivo_relacionado=args.archivo,
        etiquetas=_parsear_lista_coma(args.etiquetas) or None,
    )
    return {"ok": True, "hallazgo": item}


def _cmd_mundo_guardar_propuesta(args: argparse.Namespace) -> dict[str, Any]:
    html = _leer_texto_o_archivo(args.html, args.html_archivo, "html")
    item = propuestas.guardar_propuesta(
        proyecto_ruta=_resolver_proyecto(args.proyecto_ruta),
        titulo=args.titulo,
        html=html,
        resumen=args.resumen,
    )
    return {"ok": True, "propuesta": item}


def _cmd_mundo_conservar_instantanea(args: argparse.Namespace) -> dict[str, Any]:
    return conservacion.guardar_instantanea(
        proyecto_ruta=_resolver_proyecto(args.proyecto_ruta),
        archivos=args.archivos,
        etapa=args.etapa,
        grupo=args.grupo,
    )


def _cmd_mundo_conservar_verificar(args: argparse.Namespace) -> dict[str, Any]:
    return conservacion.verificar_conservacion(
        proyecto_ruta=_resolver_proyecto(args.proyecto_ruta),
        grupo=args.grupo,
        retirados=args.retirados,
    )


# ---------------------------------------------------------------------------
# Construccion del parser
# ---------------------------------------------------------------------------


def _registrar_subgrupo_codigo(sub: argparse._SubParsersAction, padre_json: argparse.ArgumentParser) -> None:
    p_cod = sub.add_parser("codigo", parents=[padre_json], help="Exploracion, lectura, edicion y analisis de codigo.")
    sub_cod = p_cod.add_subparsers(dest="accion", required=True)

    p_exp = sub_cod.add_parser("explorar", parents=[padre_json], help="Lista arbol de archivos del proyecto.")
    p_exp.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_exp.add_argument("--profundidad", type=int, default=3, help="Profundidad maxima.")
    p_exp.set_defaults(func=_cmd_codigo_explorar)

    p_leer = sub_cod.add_parser("leer", parents=[padre_json], help="Lee un archivo del proyecto.")
    p_leer.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_leer.add_argument("--ruta-relativa", required=True, help="Ruta relativa del archivo.")
    p_leer.set_defaults(func=_cmd_codigo_leer)

    p_edit = sub_cod.add_parser("editar", parents=[padre_json], help="Edita o reemplaza un archivo del proyecto.")
    p_edit.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_edit.add_argument("--ruta-relativa", required=True, help="Ruta relativa del archivo.")
    p_edit.add_argument("--buscar", default=None, help="Texto exacto a buscar.")
    p_edit.add_argument("--reemplazar", default=None, help="Texto de reemplazo.")
    p_edit.add_argument("--contenido-nuevo", default=None, help="Contenido completo nuevo.")
    p_edit.set_defaults(func=_cmd_codigo_editar)

    p_mapa = sub_cod.add_parser("mapa", parents=[padre_json], help="Cartografia Front <-> API <-> Back <-> SQL.")
    p_mapa.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_mapa.add_argument("--filtro", default="", help="Filtro opcional.")
    p_mapa.add_argument("--forzar", action="store_true", default=False, help="Recalcula ignorando cache.")
    p_mapa.set_defaults(func=_cmd_codigo_mapa)

    p_imp = sub_cod.add_parser("impacto", parents=[padre_json], help="Grafo de dependencias e impacto por archivo.")
    p_imp.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_imp.add_argument("--archivo", default="", help="Archivo objetivo relativo para calcular impacto.")
    p_imp.set_defaults(func=_cmd_codigo_impacto)

    p_gen = sub_cod.add_parser("generar", parents=[padre_json], help="Genera una app estructurada.")
    p_gen.add_argument("--nombre", required=True, help="Nombre de la app.")
    p_gen.add_argument("--ruta-destino", required=True, help="Carpeta destino.")
    p_gen.add_argument("--arquetipo", required=True, help="Arquetipo base.")
    p_gen.add_argument("--descripcion", default="", help="Descripcion opcional.")
    p_gen.set_defaults(func=_cmd_codigo_generar)

    p_auto = sub_cod.add_parser("auto-analizar", parents=[padre_json], help="Analisis automatico de una app.")
    p_auto.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_auto.set_defaults(func=_cmd_codigo_auto_analizar)

    p_est = sub_cod.add_parser("estructura", parents=[padre_json], help="Diagnostico de estructura del proyecto.")
    p_est.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_est.set_defaults(func=_cmd_codigo_estructura)

    p_arq = sub_cod.add_parser("arquitecturas", parents=[padre_json], help="Catalogo y comparacion de arquitecturas.")
    sub_arq = p_arq.add_subparsers(dest="subaccion", required=True)

    p_arq_l = sub_arq.add_parser("listar", parents=[padre_json], help="Lista referentes de arquitectura.")
    p_arq_l.add_argument("--tipo-proyecto", default=None, help="Tipo de proyecto.")
    p_arq_l.set_defaults(func=_cmd_codigo_arq_listar)

    p_arq_c = sub_arq.add_parser("comparar", parents=[padre_json], help="Compara arquitecturas segun escenario.")
    p_arq_c.add_argument("--tipo-proyecto", default="api_backend", help="Tipo de proyecto.")
    p_arq_c.add_argument("--escenario", default="equilibrado", help="Escenario de evaluacion.")
    p_arq_c.set_defaults(func=_cmd_codigo_arq_comparar)

    p_arq_d = sub_arq.add_parser("diagnosticar", parents=[padre_json], help="Diagnostica estructura del proyecto.")
    p_arq_d.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_arq_d.set_defaults(func=_cmd_codigo_estructura)

    p_bd = sub_cod.add_parser("bd", parents=[padre_json], help="Inspecciona tablas y conteos de SQLite.")
    p_bd.set_defaults(func=_cmd_codigo_bd)

    p_bda = sub_cod.add_parser(
        "bd-auditar",
        parents=[padre_json],
        help="Audita BDs, duplicados, tablas huerfanas, salud SQLite y plan de poda/fusion.",
    )
    p_bda.add_argument("--ruta", "--ruta-app", dest="ruta", default="", help="Ruta del proyecto.")
    p_bda.set_defaults(func=_cmd_codigo_bd_auditar)

    p_bdo = sub_cod.add_parser(
        "bd-optimizar",
        parents=[padre_json],
        help="Evalua (dry-run) o aplica optimizacion segura SQLite (respaldo .bak, WAL, ANALYZE, VACUUM).",
    )
    p_bdo.add_argument("--ruta-bd", required=True, help="Ruta del archivo .db/.sqlite/.sqlite3.")
    p_bdo.add_argument(
        "--aplicar",
        action="store_true",
        default=False,
        help="Aplica los cambios tras crear respaldo .bak (sin flag ejecuta dry-run).",
    )
    p_bdo.set_defaults(func=_cmd_codigo_bd_optimizar)

    p_ent = sub_cod.add_parser("entorno", parents=[padre_json], help="Diagnostico tecnico del entorno local.")
    p_ent.set_defaults(func=_cmd_codigo_entorno)

    p_gdoc = sub_cod.add_parser("grafo-docs", parents=[padre_json], help="Construye el grafo visual documental y de archivos/carpetas.")
    p_gdoc.add_argument("--ruta", "--ruta-app", dest="ruta", default="", help="Ruta del proyecto.")
    p_gdoc.set_defaults(func=_cmd_codigo_grafo_docs)

    p_lapi = sub_cod.add_parser(
        "limpiar-api",
        parents=[padre_json],
        help="Analiza APIs internas, SDKs sin uso, variables de entorno y APIs externas dispersas.",
    )
    p_lapi.add_argument("--ruta", "--ruta-app", dest="ruta", default="", help="Ruta del proyecto.")
    p_lapi.set_defaults(func=_cmd_codigo_limpiar_api)

    p_gcli = sub_cod.add_parser("generar-cli", parents=[padre_json], help="Genera una CLI stdlib propia y SKILL.md para un proyecto.")
    p_gcli.add_argument("--ruta", default="", help="Ruta del proyecto.")
    p_gcli.add_argument("--nombre", default="", help="Nombre de la app o slug.")
    p_gcli.add_argument("--escribir", action="store_true", default=False, help="Escribe cli_<slug>.py y skills/<slug>/SKILL.md en el proyecto.")
    p_gcli.set_defaults(func=_cmd_codigo_generar_cli)


def _registrar_subgrupo_auditoria(sub: argparse._SubParsersAction, padre_json: argparse.ArgumentParser) -> None:
    p_aud = sub.add_parser("auditoria", parents=[padre_json], help="Auditorias de codigo, UI, Sello, PISA y deriva.")
    sub_aud = p_aud.add_subparsers(dest="accion", required=True)

    p_aa = sub_aud.add_parser("auto-auditoria", parents=[padre_json], help="Ejecuta auto-auditoria del proyecto.")
    p_aa.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_aa.add_argument("--incluir-ui", action="store_true", default=False, help="Incluye chequeos UI.")
    p_aa.add_argument("--incluir-ui-profunda", action="store_true", default=False, help="Incluye UI profunda.")
    p_aa.add_argument("--url-app", default="", help="URL local para auditoria visual.")
    p_aa.set_defaults(func=_cmd_auditoria_auto)

    p_ui = sub_aud.add_parser("ui", parents=[padre_json], help="Auditoria tecnica de UI.")
    p_ui.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_ui.add_argument("--url-app", default="", help="URL local.")
    p_ui.add_argument("--incluir-proporciones", action="store_true", default=False, help="Evalua proporciones.")
    p_ui.set_defaults(func=_cmd_auditoria_ui)

    p_sello = sub_aud.add_parser("sello", parents=[padre_json], help="Evalua el Sello de Originalidad estatico.")
    p_sello.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_sello.add_argument("--guardar-hallazgos", action="store_true", default=False, help="Guarda hallazgos en Mundo.")
    p_sello.set_defaults(func=_cmd_auditoria_sello)

    p_sr = sub_aud.add_parser("sello-render", parents=[padre_json], help="Evalua el Sello sobre render Playwright.")
    p_sr.add_argument("--url-app", required=True, help="URL local a evaluar.")
    p_sr.add_argument("--ruta-app", default="", help="Ruta del proyecto para exoneraciones.")
    p_sr.set_defaults(func=_cmd_auditoria_sello_render)

    p_pisa = sub_aud.add_parser("pisa", parents=[padre_json], help="Examen PISA y perfil de evaluacion.")
    sub_pisa = p_pisa.add_subparsers(dest="subaccion", required=True)

    p_pisa_ex = sub_pisa.add_parser("examen", parents=[padre_json], help="Ejecuta el Examen PISA.")
    p_pisa_ex.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_pisa_ex.add_argument("--alcance", default="", help="Ejes separados por coma.")
    p_pisa_ex.set_defaults(func=_cmd_auditoria_pisa_examen)

    p_pisa_bor = sub_pisa.add_parser("borrador", parents=[padre_json], help="Genera borrador de perfil PISA.")
    p_pisa_bor.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_pisa_bor.set_defaults(func=_cmd_auditoria_pisa_borrador)

    p_pisa_prop = sub_pisa.add_parser("proponer", parents=[padre_json], help="Propone un perfil PISA.")
    p_pisa_prop.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_pisa_prop.add_argument("--perfil-json", required=True, help="JSON o @archivo.json del perfil.")
    p_pisa_prop.set_defaults(func=_cmd_auditoria_pisa_proponer)

    p_pisa_list = sub_pisa.add_parser("listar-propuestas", parents=[padre_json], help="Lista propuestas de perfil PISA.")
    p_pisa_list.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_pisa_list.set_defaults(func=_cmd_auditoria_pisa_listar)

    p_pisa_ap = sub_pisa.add_parser("aplicar", parents=[padre_json], help="Aplica una propuesta PISA.")
    p_pisa_ap.add_argument("--id", type=int, required=True, help="ID de la propuesta.")
    p_pisa_ap.add_argument("--decision", required=True, choices=["aprobada", "rechazada"], help="Decision.")
    p_pisa_ap.add_argument("--huella", required=True, help="Huella de verificacion.")
    p_pisa_ap.set_defaults(func=_cmd_auditoria_pisa_aplicar)

    p_der = sub_aud.add_parser("deriva", parents=[padre_json], help="Detecta deriva documental EGM.")
    p_der.add_argument("--raiz", default="", help="Raiz del repositorio.")
    p_der.set_defaults(func=_cmd_auditoria_deriva)

    p_pun = sub_aud.add_parser("puntaje", parents=[padre_json], help="Calcula puntaje integral del proyecto.")
    p_pun.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_pun.add_argument("--alcance", default="", help="Ejes separados por coma.")
    p_pun.set_defaults(func=_cmd_auditoria_puntaje)

    p_coh = sub_aud.add_parser("coherencia", parents=[padre_json], help="Examen de coherencia triple (Docs <-> Front <-> Back <-> CLI).")
    p_coh.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_coh.set_defaults(func=_cmd_auditoria_coherencia)


def _registrar_subgrupo_mapa(sub: argparse._SubParsersAction, padre_json: argparse.ArgumentParser) -> None:
    p_mapa = sub.add_parser("mapa", parents=[padre_json], help="Motor de mapa de arquitectura y pantallas.")
    sub_mapa = p_mapa.add_subparsers(dest="accion", required=True)

    for cmd in modulo_mapa.COMANDOS:
        p_c = sub_mapa.add_parser(cmd, parents=[padre_json], help=f"Ejecuta Modulos.Mapa '{cmd}'.")
        p_c.add_argument("--raiz", default="", help="Carpeta raiz del proyecto.")
        if cmd in ("indice", "usos", "proporciones"):
            p_c.add_argument("argumento", nargs="?", default=None, help="Filtro, componente o URL.")
        if cmd == "verificar":
            p_c.add_argument("--solo-back", action="store_true", default=False, help="Solo verifica backend.")
        if cmd in ("auditar", "proporciones"):
            p_c.add_argument("--estricto", action="store_true", default=False, help="Modo estricto.")
        p_c.set_defaults(func=_cmd_mapa_motor, mapa_comando=cmd)

    p_pp = sub_mapa.add_parser("pantalla-proponer", parents=[padre_json], help="Registra una propuesta visual de pantalla.")
    p_pp.add_argument("--proyecto-ruta", default="", help="Ruta del proyecto.")
    p_pp.add_argument("--nombre", required=True, help="Nombre de la propuesta.")
    p_pp.add_argument("--html", default="", help="HTML de la propuesta.")
    p_pp.add_argument("--html-archivo", default="", help="Archivo HTML de la propuesta.")
    p_pp.add_argument("--origen-archivo", default="", help="Archivo origen opcional.")
    p_pp.add_argument("--nota", default="", help="Nota opcional.")
    p_pp.add_argument("--agente", default="cli", help="Nombre del agente.")
    p_pp.set_defaults(func=_cmd_mapa_pantalla_proponer)


def _registrar_subgrupo_mundo(sub: argparse._SubParsersAction, padre_json: argparse.ArgumentParser) -> None:
    p_mun = sub.add_parser("mundo", parents=[padre_json], help="Memoria del proyecto: referentes, docs, decisiones, hallazgos.")
    sub_mun = p_mun.add_subparsers(dest="accion", required=True)

    p_res = sub_mun.add_parser("resumen", parents=[padre_json], help="Resumen agregado del mundo del proyecto.")
    p_res.add_argument("--proyecto-ruta", default="", help="Ruta del proyecto.")
    p_res.set_defaults(func=_cmd_mundo_resumen)

    p_lis = sub_mun.add_parser("listar", parents=[padre_json], help="Lista entidades del mundo del proyecto.")
    p_lis.add_argument("--proyecto-ruta", default="", help="Ruta del proyecto.")
    p_lis.add_argument("--tipo", required=True, help="Tipo: referentes, documentos, hallazgos, decisiones, propuestas.")
    p_lis.add_argument("--filtro", default="", help="Filtro opcional.")
    p_lis.add_argument("--limite", type=int, default=50, help="Limite de resultados.")
    p_lis.set_defaults(func=_cmd_mundo_listar)

    p_gref = sub_mun.add_parser("guardar-referente", parents=[padre_json], help="Guarda un referente en Mundo.")
    p_gref.add_argument("--proyecto-ruta", default="", help="Ruta del proyecto.")
    p_gref.add_argument("--url", required=True, help="URL o ruta del referente.")
    p_gref.add_argument("--nombre", required=True, help="Titulo del referente.")
    p_gref.add_argument("--contexto-app", default="general", help="Categoria o contexto.")
    p_gref.add_argument("--motivo", default="", help="Motivo de guardado.")
    p_gref.add_argument("--resumen", default="", help="Resumen.")
    p_gref.add_argument("--etiquetas", default="", help="Etiquetas separadas por coma.")
    p_gref.add_argument("--agente", default="cli", help="Agente origen.")
    p_gref.set_defaults(func=_cmd_mundo_guardar_referente)

    p_gdoc = sub_mun.add_parser("guardar-documento", parents=[padre_json], help="Guarda un documento markdown en Mundo.")
    p_gdoc.add_argument("--proyecto-ruta", default="", help="Ruta del proyecto.")
    p_gdoc.add_argument("--titulo", required=True, help="Titulo del documento.")
    p_gdoc.add_argument("--markdown", default="", help="Contenido markdown.")
    p_gdoc.add_argument("--markdown-archivo", default="", help="Ruta a archivo markdown.")
    p_gdoc.add_argument("--fuente-url", default="", help="URL fuente opcional.")
    p_gdoc.add_argument("--tipo", default="", help="Tipo o etiqueta.")
    p_gdoc.add_argument("--referente-id", type=int, default=None, help="ID de referente asociado.")
    p_gdoc.add_argument("--agente", default="cli", help="Agente origen.")
    p_gdoc.set_defaults(func=_cmd_mundo_guardar_documento)

    p_dec = sub_mun.add_parser("registrar-decision", parents=[padre_json], help="Registra una decision en Mundo.")
    p_dec.add_argument("--proyecto-ruta", default="", help="Ruta del proyecto.")
    p_dec.add_argument("--titulo", required=True, help="Titulo de la decision.")
    p_dec.add_argument("--decision", required=True, help="Decision tomada.")
    p_dec.add_argument("--motivo", default="", help="Contexto o motivo.")
    p_dec.add_argument("--agente", default="cli", help="Agente origen.")
    p_dec.set_defaults(func=_cmd_mundo_registrar_decision)

    p_hal = sub_mun.add_parser("guardar-hallazgo", parents=[padre_json], help="Registra un hallazgo tecnico en Mundo.")
    p_hal.add_argument("--proyecto-ruta", default="", help="Ruta del proyecto.")
    p_hal.add_argument("--titulo", required=True, help="Titulo del hallazgo.")
    p_hal.add_argument("--descripcion", default="", help="Descripcion tecnica.")
    p_hal.add_argument("--severidad", default="media", help="Severidad (critica, alta, media, baja).")
    p_hal.add_argument("--estado", default="abierto", help="Estado inicial.")
    p_hal.add_argument("--archivo", default="", help="Archivo relacionado.")
    p_hal.add_argument("--etiquetas", default="", help="Etiquetas separadas por coma.")
    p_hal.set_defaults(func=_cmd_mundo_guardar_hallazgo)

    p_prop = sub_mun.add_parser("guardar-propuesta", parents=[padre_json], help="Guarda una propuesta HTML en Mundo.")
    p_prop.add_argument("--proyecto-ruta", default="", help="Ruta del proyecto.")
    p_prop.add_argument("--titulo", required=True, help="Titulo de la propuesta.")
    p_prop.add_argument("--html", default="", help="HTML de la propuesta.")
    p_prop.add_argument("--html-archivo", default="", help="Archivo HTML.")
    p_prop.add_argument("--resumen", default="", help="Resumen opcional.")
    p_prop.set_defaults(func=_cmd_mundo_guardar_propuesta)

    p_ci = sub_mun.add_parser("conservar-instantanea", parents=[padre_json], help="Guarda instantanea de conservacion.")
    p_ci.add_argument("--proyecto-ruta", default="", help="Ruta del proyecto.")
    p_ci.add_argument("--archivos", nargs="+", required=True, help="Archivos a capturar.")
    p_ci.add_argument("--etapa", default="antes", help="Etapa (antes/despues).")
    p_ci.add_argument("--grupo", default="", help="Identificador de grupo.")
    p_ci.set_defaults(func=_cmd_mundo_conservar_instantanea)

    p_cv = sub_mun.add_parser("conservar-verificar", parents=[padre_json], help="Verifica conservacion de funciones/simbolos.")
    p_cv.add_argument("--proyecto-ruta", default="", help="Ruta del proyecto.")
    p_cv.add_argument("--grupo", required=True, help="Identificador de grupo.")
    p_cv.add_argument("--retirados", nargs="*", default=None, help="Simbolos retirados intencionalmente.")
    p_cv.set_defaults(func=_cmd_mundo_conservar_verificar)


def _registrar_subgrupo_experimento(sub: argparse._SubParsersAction, padre_json: argparse.ArgumentParser) -> None:
    p_exp = sub.add_parser("experimento", parents=[padre_json], help="Sandbox de experimentos, verificacion y rollback.")
    sub_exp = p_exp.add_subparsers(dest="accion", required=True)

    p_ec = sub_exp.add_parser("crear", parents=[padre_json], help="Crea un sandbox aislado (git worktree o snapshot).")
    p_ec.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_ec.add_argument("--nombre", required=True, help="Nombre o slug del experimento.")
    p_ec.add_argument("--descripcion", default="", help="Descripcion opcional.")
    p_ec.set_defaults(func=_cmd_experimento_crear)

    p_el = sub_exp.add_parser("listar", parents=[padre_json], help="Lista experimentos del proyecto.")
    p_el.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_el.set_defaults(func=_cmd_experimento_listar)

    p_ev = sub_exp.add_parser("verificar", parents=[padre_json], help="Ejecuta checks dentro del sandbox.")
    p_ev.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_ev.add_argument("--slug", required=True, help="Slug del experimento.")
    p_ev.add_argument("--comando", action="append", default=[], help="Comando de verificacion (repetible).")
    p_ev.set_defaults(func=_cmd_experimento_verificar)

    p_ep = sub_exp.add_parser("promover", parents=[padre_json], help="Aplica los cambios del experimento al proyecto.")
    p_ep.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_ep.add_argument("--slug", required=True, help="Slug del experimento.")
    p_ep.add_argument("--forzar", action="store_true", default=False, help="Promueve aun con checks fallidos.")
    p_ep.set_defaults(func=_cmd_experimento_promover)

    p_er = sub_exp.add_parser("revertir", parents=[padre_json], help="Limpia y revierte el sandbox del experimento.")
    p_er.add_argument("--ruta-app", default="", help="Ruta del proyecto.")
    p_er.add_argument("--slug", required=True, help="Slug del experimento.")
    p_er.set_defaults(func=_cmd_experimento_revertir)


# ---------------------------------------------------------------------------
# Subgrupo: sprint (puerta de "hecho")
# ---------------------------------------------------------------------------


def _cmd_sprint_hecho(args: argparse.Namespace) -> dict[str, Any]:
    resultado = sprint.evaluar_hecho(
        ruta_app=args.ruta_app,
        url_app=args.url_app,
        grupos_conservacion=args.grupo_conservacion,
        retirados=args.retirados,
        experimento=args.experimento,
        comandos_experimento=args.comando or None,
        pisa_minimo=args.pisa_minimo,
        omitir=_parsear_lista_coma(args.omitir),
    )
    resultado["texto_para_ia"] = sprint.texto_veredicto(resultado)
    return resultado


def _registrar_subgrupo_sprint(sub: argparse._SubParsersAction, padre_json: argparse.ArgumentParser) -> None:
    p_spr = sub.add_parser("sprint", parents=[padre_json], help="Etapas de sprint con IA: puerta de 'hecho'.")
    sub_spr = p_spr.add_subparsers(dest="accion", required=True)

    p_h = sub_spr.add_parser(
        "hecho",
        parents=[padre_json],
        help="Encadena auto-auditoria, PISA, coherencia, UI, conservacion y experimento; veredicto unico (salida 0/1).",
    )
    p_h.add_argument("--ruta-app", default="", help="Ruta del proyecto (por defecto Map_Coding).")
    p_h.add_argument("--url-app", default="", help="URL local de la app; activa la auditoria UI.")
    p_h.add_argument(
        "--grupo-conservacion",
        action="append",
        default=[],
        help="Grupo de conservar-instantanea a verificar (repetible).",
    )
    p_h.add_argument("--retirados", nargs="*", default=None, help="Simbolos retirados a proposito.")
    p_h.add_argument("--experimento", default="", help="Slug del experimento cuyo sandbox se verifica.")
    p_h.add_argument("--comando", action="append", default=[], help="Comando de verificacion del experimento (repetible).")
    p_h.add_argument(
        "--pisa-minimo",
        type=int,
        default=sprint.PISA_MINIMO_POR_DEFECTO,
        help=f"Puntaje PISA minimo (0-100, por defecto {sprint.PISA_MINIMO_POR_DEFECTO}).",
    )
    p_h.add_argument("--omitir", default="", help=f"Chequeos a omitir, separados por coma ({', '.join(sprint.CHEQUEOS)}).")
    p_h.set_defaults(func=_cmd_sprint_hecho)


# ---------------------------------------------------------------------------
# Subgrupos: init y estilos (.map/ por proyecto)
# ---------------------------------------------------------------------------


def _resolver_raiz_local(ruta_texto: str | None) -> Path:
    limpia = (ruta_texto or "").strip()
    if limpia:
        return Path(limpia).expanduser().resolve()
    return proyecto_local.encontrar_raiz_proyecto()


def _cmd_init(args: argparse.Namespace) -> dict[str, Any]:
    raiz = Path(args.ruta).expanduser().resolve() if (args.ruta or "").strip() else Path.cwd().resolve()
    return proyecto_local.inicializar_proyecto_map(raiz, nombre=args.nombre, url_local=args.url)


def _cmd_estilos_validar(args: argparse.Namespace) -> dict[str, Any]:
    datos = _cargar_json_o_archivo("@" + args.archivo if not args.archivo.startswith("@") else args.archivo)
    return estilos_gestor.validar_propuesta_estilo(datos, auto_corregir=args.auto_corregir)


def _cmd_estilos_guardar(args: argparse.Namespace) -> dict[str, Any]:
    datos = _cargar_json_o_archivo("@" + args.archivo if not args.archivo.startswith("@") else args.archivo)
    raiz = _resolver_raiz_local(args.ruta)
    return estilos_gestor.guardar_propuesta(raiz, datos, auto_corregir=args.auto_corregir)


def _cmd_estilos_listar(args: argparse.Namespace) -> dict[str, Any]:
    return estilos_gestor.listar_propuestas(_resolver_raiz_local(args.ruta))


def _cmd_estilos_exportar(args: argparse.Namespace) -> dict[str, Any]:
    return estilos_gestor.exportar_propuesta(_resolver_raiz_local(args.ruta), args.slug, formato=args.formato)


def _cmd_estilos_aplicar(args: argparse.Namespace) -> dict[str, Any]:
    return estilos_gestor.aplicar_propuesta(
        _resolver_raiz_local(args.ruta),
        args.slug,
        formato=args.formato,
        archivo_salida=args.salida,
    )


def _registrar_subgrupo_init(sub: argparse._SubParsersAction[argparse.ArgumentParser], padre_json: argparse.ArgumentParser) -> None:
    p_init = sub.add_parser("init", parents=[padre_json], help="Inicializa la carpeta local .map/ en el proyecto.")
    p_init.add_argument("--ruta", default="", help="Ruta del proyecto (por defecto directorio actual).")
    p_init.add_argument("--nombre", default="", help="Nombre opcional del proyecto.")
    p_init.add_argument("--url", default="", help="URL local de la app (ej. http://127.0.0.1:8080).")
    p_init.set_defaults(func=_cmd_init)


def _registrar_subgrupo_estilos(sub: argparse._SubParsersAction[argparse.ArgumentParser], padre_json: argparse.ArgumentParser) -> None:
    p_est = sub.add_parser("estilos", parents=[padre_json], help="Validar, guardar, exportar y aplicar estilos en .map/.")
    sub_est = p_est.add_subparsers(dest="accion", required=True)

    p_ev = sub_est.add_parser("validar", parents=[padre_json], help="Valida una propuesta JSON contra WCAG 2.1.")
    p_ev.add_argument("--archivo", required=True, help="Ruta al archivo JSON de la propuesta.")
    p_ev.add_argument("--auto-corregir", action="store_true", default=False, help="Ajusta texto/secundario si no pasa AA.")
    p_ev.set_defaults(func=_cmd_estilos_validar)

    p_eg = sub_est.add_parser("guardar", parents=[padre_json], help="Valida y guarda una propuesta en .map/propuestas/.")
    p_eg.add_argument("--archivo", required=True, help="Ruta al archivo JSON de la propuesta.")
    p_eg.add_argument("--ruta", default="", help="Ruta del proyecto (por defecto detecta .map/ o .git/).")
    p_eg.add_argument("--auto-corregir", action="store_true", default=False, help="Ajusta texto/secundario si no pasa AA.")
    p_eg.set_defaults(func=_cmd_estilos_guardar)

    p_el = sub_est.add_parser("listar", parents=[padre_json], help="Lista propuestas guardadas en .map/propuestas/.")
    p_el.add_argument("--ruta", default="", help="Ruta del proyecto.")
    p_el.set_defaults(func=_cmd_estilos_listar)

    p_ex = sub_est.add_parser("exportar", parents=[padre_json], help="Exporta una propuesta a CSS o Tailwind.")
    p_ex.add_argument("--slug", required=True, help="Slug de la propuesta.")
    p_ex.add_argument("--ruta", default="", help="Ruta del proyecto.")
    p_ex.add_argument("--formato", choices=("css", "tailwind"), default="css", help="Formato de salida.")
    p_ex.set_defaults(func=_cmd_estilos_exportar)

    p_ea = sub_est.add_parser("aplicar", parents=[padre_json], help="Activa una propuesta en .map/tokens.json y decisiones.md.")
    p_ea.add_argument("--slug", required=True, help="Slug de la propuesta.")
    p_ea.add_argument("--ruta", default="", help="Ruta del proyecto.")
    p_ea.add_argument("--formato", choices=("css", "tailwind"), default="css", help="Formato de exportacion.")
    p_ea.add_argument("--salida", default="", help="Ruta relativa opcional dentro del proyecto para escribir el CSS/Tailwind.")
    p_ea.set_defaults(func=_cmd_estilos_aplicar)


def _crear_parser() -> argparse.ArgumentParser:
    padre_json = argparse.ArgumentParser(add_help=False)
    padre_json.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Imprime la salida estructurada en formato JSON.",
    )

    parser = argparse.ArgumentParser(
        prog="mapcoding",
        parents=[padre_json],
        description="CLI unificada de Map_Coding: init, estilos, front, codigo, auditoria, mapa, mundo, experimento y sprint.",
    )
    parser.set_defaults(json=False)
    sub = parser.add_subparsers(dest="grupo", required=True)

    # Subgrupo front (delegacion a Api.cli_front)
    sub.add_parser(
        "front",
        parents=[padre_json],
        add_help=False,
        help="Delega a Api.cli_front (referentes, templates, tokens, catalogo, proponer, analizar).",
    )
    _registrar_subgrupo_init(sub, padre_json)
    _registrar_subgrupo_estilos(sub, padre_json)
    _registrar_subgrupo_codigo(sub, padre_json)
    _registrar_subgrupo_auditoria(sub, padre_json)
    _registrar_subgrupo_mapa(sub, padre_json)
    _registrar_subgrupo_mundo(sub, padre_json)
    _registrar_subgrupo_experimento(sub, padre_json)
    _registrar_subgrupo_sprint(sub, padre_json)
    return parser


def _imprimir_humano(resultado: dict[str, Any]) -> None:
    if isinstance(resultado.get("salida"), str) and "comando" in resultado:
        print(resultado["salida"], end="" if resultado["salida"].endswith("\n") else "\n")
        return
    if isinstance(resultado.get("texto_para_ia"), str) and resultado["texto_para_ia"].strip():
        print(resultado["texto_para_ia"])
        return
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


def main(argv: Sequence[str] | None = None) -> int:
    """Punto de entrada de la CLI unificada de Map_Coding."""
    lista_argv = list(sys.argv[1:] if argv is None else argv)
    usar_json = "--json" in lista_argv
    args_sin_json = [a for a in lista_argv if a != "--json"]

    # Delegacion limpia a Api.cli_front cuando el grupo es `front`
    if args_sin_json and args_sin_json[0] == "front":
        resto_front = args_sin_json[1:]
        if usar_json:
            resto_front = ["--json", *resto_front]
        return cli_front.main(resto_front)

    parser = _crear_parser()
    args = parser.parse_args(args_sin_json)

    try:
        if args.grupo not in {"init", "estilos", "mapa"}:
            base_datos.inicializar_bd()
        handler: Callable[[argparse.Namespace], dict[str, Any]] = args.func
        resultado = handler(args)
    except (ValueError, LookupError, RuntimeError, OSError, ImportError, ErrorHttp) as exc:
        if usar_json:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 1

    if usar_json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        _imprimir_humano(resultado)

    if resultado.get("ok") is False:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
