# ADR-0001: Familia Maps y fronteras unidireccionales

- **Estado:** Reemplazado parcialmente por ADR-0002 (Map_Chat retirado de Map_Coding).
- **Fecha:** 2026-12-10
- **Contexto:** `Map_Studio` evoluciono desde un estudio monolitico hacia una suite especializada de herramientas locales. Mezclar chat agentico, marketing multimedia y analisis de codigo/UI en un solo proceso acoplaba dependencias, rutas UI y ciclos de entrega.

## Decision
1. **Division de la familia Maps en 3 aplicaciones especializadas:**
   - **Map_Coding** (`http://127.0.0.1:8765`, este repositorio): pilar de **Documentacion, Front y Back** (referentes web, design tokens WCAG, catalogo vivo, cartografia Front-API-Back-SQL, diagnostico de estructura y scorecard de calidad).
   - **Map_Chat** (`http://127.0.0.1:4317`): pilar de orquestacion conversacional y agentes.
   - **Map_Marketing** (`http://127.0.0.1:8766`): pilar de contenido, multimedia y publicacion.
   - La navegacion cruzada se realiza mediante enlaces externos en la barra lateral y bloques de contexto copiados al portapapeles (`CAMBIOS MAPA`, `Cartografia`, `Catalogo vivo`).

2. **Fronteras estrictas dentro de Map_Coding (`Api -> Modulos -> Backend`):**
   - `Backend/` concentra rutas canonicas, esquema SQLite (`Backend/esquema.sql`), conexion (`Backend/base_datos.py`) y utilidades puras (`Backend/colores.py`, `Backend/formatos.py`). Nunca importa capas superiores.
   - `Modulos/` agrupa dominios independientes (`Auditoria`, `Codigo`, `Mcp`, `Referentes`). Los modulos hermanos **nunca se importan entre si**.
   - `Api/servidor.py` actua como capa de transporte HTTP/JSON y unico punto autorizado para orquestar multiples modulos (por ejemplo, `/api/codigo/puntaje-proyecto`).
   - `Ui/Src/Base/` contiene componentes y cliente HTTP compartidos y nunca importa `Ui/Src/Modulos/`.

## Consecuencias
- **Positivas:** cero dependencias circulares entre dominios; tests de fronteras automatizados (`Tests/test_arquitectura.py`); cada modulo puede probarse y evolucionar de forma aislada.
- **Trade-offs:** cualquier flujo que combine dos o mas modulos (como el Scorecard unificado) debe orquestarse explicitamente en `Api/servidor.py`.
