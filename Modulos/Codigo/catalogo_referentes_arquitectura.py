"""Catalogo base de referentes de arquitectura, escenarios y estandares de documentacion."""

from typing import Any

TIPOS_PROYECTO: tuple[str, ...] = (
    "api_backend",
    "frontend_spa",
    "fullstack_local",
    "automatizacion_cli",
)

ESCENARIOS: tuple[str, ...] = (
    "mvp_rapido",
    "equilibrado",
    "alta_complejidad",
    "equipo_grande",
)

_CATALOGO_BASE: tuple[dict[str, Any], ...] = (
    {
        "nombre": "Monolito Modular (Api -> Modulos -> Backend)",
        "tipo_proyecto": "api_backend",
        "patron": "monolito_modular",
        "estructura": ["Api/servidor.py", "Modulos/<Dominio>/", "Backend/base_datos.py", "Tests/"],
        "capas": ["Transporte HTTP", "Dominio por modulo", "Infraestructura compartida"],
        "patrones": ["Fronteras unidireccionales", "Inyeccion ligera", "SQLite/SQL directo"],
        "ventajas": ["Cero acoplamiento entre modulos", "Despliegue en un solo proceso", "Facil de escalar a microservicios luego"],
        "desventajas": ["Requiere disciplina o test de fronteras para no cruzar imports"],
        "cuando_usar": "Ideal cuando buscas orden a mediano plazo sin pagar la sobrecarga de multiples repos o servicios.",
        "etiquetas": ["python", "fastapi", "modular", "recomendado"],
        "scorecard": {
            "puntaje_base": 92,
            "criterios": ["Fronteras unidireccionales", "Cero imports cruzados entre modulos", "Tests de arquitectura"],
            "ideal_para": "Backends medianos y herramientas locales con multiples dominios.",
        },
        "interconexiones": {
            "front": "Expone endpoints REST/JSON limpios en Api/ consumidos por Ui/Src/Base/api.ts.",
            "back": "Separa transporte (Api/), logica (Modulos/) y persistencia (Backend/).",
            "documentacion": "Se documenta con AGENTS.md para fronteras y ADR para decisiones de modulo.",
        },
    },
    {
        "nombre": "Arquitectura Hexagonal (Puertos y Adaptadores)",
        "tipo_proyecto": "api_backend",
        "patron": "hexagonal",
        "estructura": ["domain/entities/", "domain/ports/", "application/use_cases/", "adapters/http/", "adapters/db/"],
        "capas": ["Dominio puro", "Casos de uso", "Puertos", "Adaptadores externos"],
        "patrones": ["Dependency Inversion", "Ports & Adapters", "Repository"],
        "ventajas": ["Dominio 100% aislado de frameworks y BD", "Muy testeable en aislamiento"],
        "desventajas": ["Mas boilerplate e interfaces en proyectos pequeños"],
        "cuando_usar": "Recomendado cuando hay reglas de negocio complejas o multiples integraciones externas cambiantes.",
        "etiquetas": ["ddd", "hexagonal", "enterprise"],
        "scorecard": {
            "puntaje_base": 90,
            "criterios": ["Dominio sin dependencias externas", "Puertos explicitos", "Adaptadores intercambiables"],
            "ideal_para": "Sistemas con reglas de negocio complejas y multiples integraciones.",
        },
        "interconexiones": {
            "front": "Los adaptadores HTTP traducen DTOs para que la UI no conozca entidades internas.",
            "back": "Aisla casos de uso y dominio de SQLite, HTTP o colas externas.",
            "documentacion": "Requiere ADR para cada puerto nuevo y diagrama arc42 de bloques.",
        },
    },
    {
        "nombre": "Capas Clasicas (Router / Service / Repository)",
        "tipo_proyecto": "api_backend",
        "patron": "capas_clasicas",
        "estructura": ["routes/", "services/", "repositories/", "models/"],
        "capas": ["Rutas", "Servicios", "Repositorios", "Modelos"],
        "patrones": ["MVC / N-Tier", "Repository"],
        "ventajas": ["Curva de aprendizaje minima", "Rapido para CRUDs iniciales"],
        "desventajas": ["Tiende a acoplar dominios entre si al crecer"],
        "cuando_usar": "Util para MVPs o APIs pequenas con pocas entidades y equipo reducido.",
        "etiquetas": ["crud", "mvp", "rapido"],
        "scorecard": {
            "puntaje_base": 74,
            "criterios": ["Separacion ruta/servicio/repositorio", "Modelos tipados", "Validacion de entrada"],
            "ideal_para": "MVPs rapidos y APIs CRUD con pocas entidades.",
        },
        "interconexiones": {
            "front": "Mapea directo endpoints REST por recurso hacia vistas CRUD del frontend.",
            "back": "Flujo lineal Router -> Service -> Repository sobre la BD.",
            "documentacion": "Suficiente con README.md y referencia OpenAPI en docs/reference/.",
        },
    },
    {
        "nombre": "Screaming Architecture (Dominios de Negocio)",
        "tipo_proyecto": "api_backend",
        "patron": "screaming",
        "estructura": ["<Dominio>/", "Facturacion/", "Inventario/", "Usuarios/", "SharedKernel/", "Tests/"],
        "capas": ["Capacidades de negocio", "Nucleo compartido"],
        "patrones": ["Ubiquitous Language", "Modularidad por dominio"],
        "ventajas": ["El arbol de carpetas comunica que hace el sistema", "Aisla cambios por capacidad de negocio"],
        "desventajas": ["Exige definir bien limites entre dominios para no duplicar utilidades"],
        "cuando_usar": "Recomendado cuando el dominio de negocio es el centro y se busca claridad inmediata al abrir el repo.",
        "etiquetas": ["ddd", "screaming", "dominio"],
        "scorecard": {
            "puntaje_base": 88,
            "criterios": ["Nombres de carpetas por capacidad", "SharedKernel acotado", "Lenguaje ubicuo"],
            "ideal_para": "Productos orientados a dominio donde la claridad funcional es prioridad.",
        },
        "interconexiones": {
            "front": "Cada dominio backend puede reflejarse 1:1 en modulos del frontend.",
            "back": "Agrupa rutas, reglas y consultas por capacidad de negocio.",
            "documentacion": "Alinea glosario de negocio (arc42) y contratos en AGENTS.md.",
        },
    },
    {
        "nombre": "Vertical Slice Architecture (VSA)",
        "tipo_proyecto": "api_backend",
        "patron": "vertical_slice",
        "estructura": ["Features/<CasoDeUso>/Endpoint.py", "Features/<CasoDeUso>/Handler.py", "Features/<CasoDeUso>/Validador.py", "Shared/", "Tests/"],
        "capas": ["Slices verticales por caso de uso", "Infraestructura compartida"],
        "patrones": ["CQRS ligero", "Mediator / Handler por caso de uso"],
        "ventajas": ["Cada feature cambia sin tocar otras capas globales", "Minimiza regresiones cruzadas"],
        "desventajas": ["Puede repetir consultas simples entre slices si no se extrae lo comun con criterio"],
        "cuando_usar": "Ideal para APIs con muchos casos de uso independientes y entregas frecuentes por feature.",
        "etiquetas": ["vsa", "vertical-slice", "cqrs"],
        "scorecard": {
            "puntaje_base": 89,
            "criterios": ["Cohesion por caso de uso", "Minimo acoplamiento entre slices", "Tests por feature"],
            "ideal_para": "APIs con alta frecuencia de entregas y casos de uso independientes.",
        },
        "interconexiones": {
            "front": "Cada slice vertical alimenta una accion o flujo concreto de la UI.",
            "back": "Encapsula endpoint, handler y validador en una sola carpeta por caso de uso.",
            "documentacion": "Ideal para guias how-to de Diataxis y trazabilidad por feature.",
        },
    },
    {
        "nombre": "Feature-Sliced Design (FSD)",
        "tipo_proyecto": "frontend_spa",
        "patron": "fsd",
        "estructura": ["src/app/", "src/pages/", "src/widgets/", "src/features/", "src/entities/", "src/shared/"],
        "capas": ["App", "Pages", "Widgets", "Features", "Entities", "Shared"],
        "patrones": ["Jerarquia estricta de capas", "Public API por slice"],
        "ventajas": ["Escala frontends grandes con reglas de importacion claras", "Evita dependencias circulares en UI"],
        "desventajas": ["Curva inicial mas alta que una estructura plana"],
        "cuando_usar": "Optimo para SPAs medianas/grandes con multiples equipos o dominios ricos en interfaz.",
        "etiquetas": ["react", "fsd", "frontend", "escalable"],
        "scorecard": {
            "puntaje_base": 91,
            "criterios": ["Jerarquia unidireccional de capas", "Public API por slice", "Cero ciclos entre features"],
            "ideal_para": "SPAs complejas con multiples equipos y dominios ricos en interfaz.",
        },
        "interconexiones": {
            "front": "Estructura el arbol completo de UI desde shared/ hasta app/.",
            "back": "Las capas entities/ y features/ consumen contratos tipados del backend.",
            "documentacion": "Documentar reglas de importacion por capa en AGENTS.md.",
        },
    },
    {
        "nombre": "Modular por Dominio (Base + Modulos)",
        "tipo_proyecto": "frontend_spa",
        "patron": "modular_dominio",
        "estructura": ["Src/App.tsx", "Src/Base/api.ts", "Src/Base/componentes.tsx", "Src/Modulos/<Modulo>/"],
        "capas": ["Shell de aplicacion", "Base compartida", "Modulos funcionales"],
        "patrones": ["Feature-sliced / Modular", "UI desacoplada de red"],
        "ventajas": ["Cada pantalla y su CSS viven juntos", "Escala sin carpetas gigantes"],
        "desventajas": ["Exige evitar imports circulares entre modulos hermanos"],
        "cuando_usar": "Mejor opcion general para apps React/Vue/Svelte con 4+ vistas independientes.",
        "etiquetas": ["react", "vite", "feature-based"],
        "scorecard": {
            "puntaje_base": 90,
            "criterios": ["Base/ desacoplada de Modulos/", "Componentes compartidos reutilizables", "CSS encapsulado por modulo"],
            "ideal_para": "Aplicaciones React/Vite con 4 o mas vistas funcionales.",
        },
        "interconexiones": {
            "front": "Centraliza cliente HTTP y primitivas en Base/ y vistas en Modulos/.",
            "back": "Conecta Base/api.ts contra endpoints de Api/ con tipos alineados.",
            "documentacion": "Registrar inventario de pantallas y botones en Documentacion/.",
        },
    },
    {
        "nombre": "Por Tipo Tecnico (components / hooks / pages)",
        "tipo_proyecto": "frontend_spa",
        "patron": "tipo_tecnico",
        "estructura": ["src/pages/", "src/components/", "src/hooks/", "src/services/"],
        "capas": ["Paginas", "Componentes", "Hooks", "Servicios"],
        "patrones": ["Atomic / Technical grouping"],
        "ventajas": ["Muy familiar y directo para apps de 1 a 3 vistas"],
        "desventajas": ["Al crecer, un cambio obliga a saltar entre 4 carpetas distintas"],
        "cuando_usar": "Recomendado solo para landings o prototipos pequenos de vida corta.",
        "etiquetas": ["mvp", "landing", "simple"],
        "scorecard": {
            "puntaje_base": 70,
            "criterios": ["Separacion basica de hooks y servicios", "Componentes reutilizables", "Bajo overhead inicial"],
            "ideal_para": "Landings, pruebas de concepto y apps pequenas de 1 a 3 vistas.",
        },
        "interconexiones": {
            "front": "Agrupa codigo UI por tipo tecnico sin aislar dominios.",
            "back": "Concentra llamadas fetch/axios en src/services/ hacia la API.",
            "documentacion": "Basta un README.md breve con guia de arranque.",
        },
    },
    {
        "nombre": "Monolito Modular + UI Desacoplada",
        "tipo_proyecto": "fullstack_local",
        "patron": "monolito_ui_desacoplada",
        "estructura": ["Api/", "Modulos/", "Backend/", "Ui/Src/", "Datos/", "Tests/"],
        "capas": ["Backend Python/Go", "API REST/SSE", "SPA Vite"],
        "patrones": ["Logica en backend", "UI tonta", "Contratos JSON tipados"],
        "ventajas": ["Un solo servidor local puede servir API + build estatico", "Desarrollo rapido y autocontenido"],
        "desventajas": ["Requiere mantener sincronizados tipos TS y esquemas Pydantic"],
        "cuando_usar": "Optimo para estudios locales, herramientas internas y apps de escritorio web.",
        "etiquetas": ["fastapi", "react", "sqlite", "local"],
        "scorecard": {
            "puntaje_base": 94,
            "criterios": ["Flujo Api -> Modulos -> Backend", "UI tonta desacoplada", "Tests de fronteras y contratos"],
            "ideal_para": "Estudios locales, herramientas de ingenieria y apps fullstack autocontenidas.",
        },
        "interconexiones": {
            "front": "Ui/Src/ consume exclusivamente Api/ sin logica de negocio en el cliente.",
            "back": "Api/ orquesta Modulos/ independientes sobre Backend/ y SQLite.",
            "documentacion": "AGENTS.md + Documentacion/ viva sincronizada con pantallas y rutas.",
        },
    },
    {
        "nombre": "Monorepo con Paquetes Compartidos",
        "tipo_proyecto": "fullstack_local",
        "patron": "monorepo",
        "estructura": ["apps/web/", "apps/api/", "packages/types/", "packages/ui/"],
        "capas": ["Aplicaciones", "Paquetes compartidos"],
        "patrones": ["Workspaces", "Contratos compartidos"],
        "ventajas": ["Reutilizacion estricta entre varios frontends o equipos"],
        "desventajas": ["Mayor complejidad de tooling y CI"],
        "cuando_usar": "Conviene cuando multiples equipos o varias apps comparten UI y contratos.",
        "etiquetas": ["monorepo", "equipos", "escala"],
        "scorecard": {
            "puntaje_base": 87,
            "criterios": ["Contratos compartidos en packages/types", "UI comun en packages/ui", "Pipelines por workspace"],
            "ideal_para": "Organizaciones con varias apps que comparten design system y tipos.",
        },
        "interconexiones": {
            "front": "apps/web consume componentes de packages/ui y tipos de packages/types.",
            "back": "apps/api valida y publica esquemas compatibles con packages/types.",
            "documentacion": "Requiere Diataxis y ADRs por paquete compartido.",
        },
    },
    {
        "nombre": "Pipeline por Etapas (CLI + Etapas + Adaptadores)",
        "tipo_proyecto": "automatizacion_cli",
        "patron": "pipeline_etapas",
        "estructura": ["cli.py", "etapas/ingesta.py", "etapas/proceso.py", "etapas/salida.py", "tests/"],
        "capas": ["Interfaz CLI", "Etapas puras", "Adaptadores E/S"],
        "patrones": ["Pipes and Filters", "Idempotencia"],
        "ventajas": ["Cada etapa se prueba por separado sin red ni disco real"],
        "desventajas": ["Un poco mas de estructura inicial que un script unico"],
        "cuando_usar": "Recomendado cuando la automatizacion supera 150 lineas o procesa lotes criticos.",
        "etiquetas": ["cli", "etl", "pipeline"],
        "scorecard": {
            "puntaje_base": 86,
            "criterios": ["Etapas puras e idempotentes", "Adaptadores E/S aislados", "Tests unitarios por etapa"],
            "ideal_para": "CLIs de automatizacion, ETLs y procesos por lotes criticos.",
        },
        "interconexiones": {
            "front": "Opcionalmente expone logs o estado hacia un panel de monitoreo.",
            "back": "Separa parsing CLI, transformacion pura y escritura en disco/red.",
            "documentacion": "Documentar flags y ejemplos en docs/reference/ y SKILL.md.",
        },
    },
    {
        "nombre": "Script Unico Estructurado",
        "tipo_proyecto": "automatizacion_cli",
        "patron": "script_unico",
        "estructura": ["run.py", "config.example.json"],
        "capas": ["Entrada CLI", "Funciones auxiliares"],
        "patrones": ["Single-file script"],
        "ventajas": ["Cero friccion de arranque", "Facil de compartir"],
        "desventajas": ["Dificil de mantener y testear si crece"],
        "cuando_usar": "Solo para tareas puntuales o prototipos de menos de 100 lineas.",
        "etiquetas": ["script", "rapido"],
        "scorecard": {
            "puntaje_base": 65,
            "criterios": ["Configuracion externa de ejemplo", "Entrada __main__ clara", "Menos de 100 lineas"],
            "ideal_para": "Tareas puntuales y utilidades desechables o prototipos cortos.",
        },
        "interconexiones": {
            "front": "Sin interfaz grafica; interaccion exclusiva por terminal.",
            "back": "Ejecucion directa sin capas ni persistencia compleja.",
            "documentacion": "Comentarios de cabecera y README corto.",
        },
    },
    {
        "nombre": "Monorepo Turborepo (Apps + Packages)",
        "tipo_proyecto": "fullstack_local",
        "patron": "monorepo_turborepo",
        "estructura": ["apps/web/", "apps/api/", "packages/ui/", "packages/types/", "turbo.json"],
        "capas": ["Aplicaciones desplegables", "Paquetes compartidos", "Pipeline cacheado"],
        "patrones": ["Workspace monorepo", "Remote/Local build cache", "Contratos compartidos"],
        "ventajas": ["Builds incrementales rapidos", "Design system y tipos compartidos sin publicar npm"],
        "desventajas": ["Requiere disciplina en limites de paquetes y grafos de tareas"],
        "cuando_usar": "Ideal cuando conviven multiples apps (web, admin, api) que comparten UI y tipos.",
        "etiquetas": ["monorepo", "turborepo", "typescript", "escala"],
        "scorecard": {
            "puntaje_base": 91,
            "criterios": ["Cache de tareas en turbo.json", "UI compartida en packages/ui", "Tipos compartidos sin ciclos"],
            "ideal_para": "Equipos fullstack con varias aplicaciones y un sistema de diseno comun.",
        },
        "seguridad": {
            "controles": ["Aislamiento de variables .env por app", "Lockfile unico auditado", "Cero secretos en packages compartidos"],
            "nivel_asvs": "L2",
        },
        "interconexiones": {
            "front": "apps/web importa componentes de packages/ui y clientes tipados de packages/types.",
            "back": "apps/api exporta esquemas OpenAPI/JSON que sincronizan packages/types.",
            "documentacion": "Documentar grafo de paquetes y convenciones de workspace en AGENTS.md.",
        },
    },
    {
        "nombre": "Arquitectura Event-Driven (Eventos y Colas)",
        "tipo_proyecto": "api_backend",
        "patron": "event_driven",
        "estructura": ["events/", "producers/", "consumers/", "handlers/", "Tests/"],
        "capas": ["Productores", "Bus/Cola de eventos", "Consumidores idempotentes"],
        "patrones": ["Pub/Sub", "Outbox pattern", "Idempotency keys"],
        "ventajas": ["Desacopla procesos largos de la respuesta HTTP", "Tolera picos de carga"],
        "desventajas": ["Mayor complejidad de observabilidad y consistencia eventual"],
        "cuando_usar": "Recomendado para flujos asincronos, webhooks, notificaciones y procesamiento en segundo plano.",
        "etiquetas": ["eventos", "colas", "asincrono", "escalable"],
        "scorecard": {
            "puntaje_base": 89,
            "criterios": ["Consumidores idempotentes", "Dead-letter queue configurada", "Esquemas de eventos versionados"],
            "ideal_para": "Backends con tareas asincronas, integraciones externas o alto volumen.",
        },
        "seguridad": {
            "controles": ["Validacion de esquema en cada evento", "Firma HMAC en webhooks", "Sin payloads con credenciales"],
            "nivel_asvs": "L2",
        },
        "interconexiones": {
            "front": "La UI consulta estado de jobs por polling o SSE sin bloquear el hilo principal.",
            "back": "Separa endpoints HTTP rapidos de workers consumidores desacoplados.",
            "documentacion": "Registrar catalogo de eventos, reintentos y DLQ en docs/reference/.",
        },
    },
    {
        "nombre": "Clean / Onion Architecture",
        "tipo_proyecto": "api_backend",
        "patron": "clean_onion",
        "estructura": ["domain/entities/", "application/use_cases/", "infrastructure/db/", "interfaces/http/", "Tests/"],
        "capas": ["Entidades de dominio", "Casos de uso", "Interfaces", "Infraestructura"],
        "patrones": ["Dependency Rule hacia adentro", "Use Case Interactor", "Repository"],
        "ventajas": ["Nucleo de negocio independiente de frameworks y BD", "Pruebas unitarias ultra rapidas"],
        "desventajas": ["Mayor cantidad de mapeos DTO entre capas"],
        "cuando_usar": "Optimo para sistemas de vida larga con reglas criticas y cambios tecnologicos frecuentes.",
        "etiquetas": ["clean", "onion", "ddd", "testable"],
        "scorecard": {
            "puntaje_base": 90,
            "criterios": ["Regla de dependencia estricta hacia el centro", "Casos de uso puros", "Tests de dominio sin BD"],
            "ideal_para": "Aplicaciones empresariales o fintech con logica compleja y auditoria estricta.",
        },
        "seguridad": {
            "controles": ["Validacion en bordes de entrada", "Entidades con invariantes", "Infraestructura sin SQL interpolado"],
            "nivel_asvs": "L2",
        },
        "interconexiones": {
            "front": "Interfaces HTTP exponen DTOs estables sin filtrar modelos internos de dominio.",
            "back": "Infraestructura implementa repositorios definidos por el dominio.",
            "documentacion": "Documentar fronteras de capas en AGENTS.md y decisiones en docs/adr/.",
        },
    },
    {
        "nombre": "Backend for Frontend (BFF)",
        "tipo_proyecto": "fullstack_local",
        "patron": "bff",
        "estructura": ["bff/routes/", "bff/aggregators/", "bff/auth/", "ui/src/", "Tests/"],
        "capas": ["UI Cliente", "Capa BFF adaptadora", "Servicios/APIs origen"],
        "patrones": ["API Aggregation", "Session Cookie Proxy", "Payload Shaping"],
        "ventajas": ["Reduce round-trips desde el navegador", "Oculta tokens y servicios internos al cliente"],
        "desventajas": ["Agrega una capa intermedia que mantener sincronizada"],
        "cuando_usar": "Ideal cuando el frontend consume multiples APIs o necesita sesion segura via cookies HttpOnly.",
        "etiquetas": ["bff", "proxy", "seguridad", "fullstack"],
        "scorecard": {
            "puntaje_base": 88,
            "criterios": ["Agregacion orientada a pantalla", "Tokens protegidos en servidor", "Timeouts y circuit breaker"],
            "ideal_para": "Apps web que integran varias APIs externas o requieren autenticacion robusta.",
        },
        "seguridad": {
            "controles": ["Cookies HttpOnly/SameSite", "Sin API keys en bundle JS", "Validacion estricta de origen CORS"],
            "nivel_asvs": "L2",
        },
        "interconexiones": {
            "front": "La UI consume un solo endpoint por vista sin manejar secretos ni multiples dominios.",
            "back": "Orquesta llamadas a microservicios/BD y normaliza errores hacia la UI.",
            "documentacion": "Mantener contratos BFF <-> UI en OpenAPI y flujos de sesion en docs/.",
        },
    },
    {
        "nombre": "Jamstack / SSR Hibrido",
        "tipo_proyecto": "frontend_spa",
        "patron": "jamstack_ssr",
        "estructura": ["src/routes/", "src/components/", "src/lib/server/", "public/", "Tests/"],
        "capas": ["Rutas SSR/SSG", "Componentes UI", "Loaders de servidor"],
        "patrones": ["Islands / Partial Hydration", "Edge Caching", "Progressive Enhancement"],
        "ventajas": ["Excelente SEO y Core Web Vitals (LCP/CLS)", "Menor JavaScript enviado al navegador"],
        "desventajas": ["Exige cuidar limites entre codigo de servidor y cliente"],
        "cuando_usar": "Recomendado para sitios publicos, e-commerce, documentacion y landings de alto rendimiento.",
        "etiquetas": ["ssr", "jamstack", "seo", "performance"],
        "scorecard": {
            "puntaje_base": 89,
            "criterios": ["Separacion server/client", "Hidratacion minima", "Headers de cache y seguridad"],
            "ideal_para": "Portales editoriales, e-commerce y aplicaciones orientadas a SEO y velocidad.",
        },
        "seguridad": {
            "controles": ["Cero secretos en codigo cliente", "Sanitizacion HTML en SSR", "CSP y headers de seguridad"],
            "nivel_asvs": "L2",
        },
        "interconexiones": {
            "front": "Renderiza HTML inicial rapido y delega interactividad puntual a islas cliente.",
            "back": "Loaders server-side validan sesion y consultan APIs antes de renderizar.",
            "documentacion": "Documentar estrategia de cache, rutas SSR y variables publicas vs privadas.",
        },
    },
    {
        "nombre": "Catalogo de Documentacion y Skills IA",
        "tipo_proyecto": "automatizacion_cli",
        "patron": "catalogo_docs",
        "estructura": ["skills/", "rules/", "AGENTS.md", "README.md"],
        "capas": ["Habilidades (skills/)", "Reglas operativas (rules/)", "Indice de contexto"],
        "patrones": ["Knowledge-as-Code", "Context Engineering"],
        "ventajas": ["Cero dependencias de runtime", "Versionable en Git y consumible por agentes"],
        "desventajas": ["Requiere convenciones claras para evitar duplicidad entre guias"],
        "cuando_usar": "Ideal para repositorios de configuracion IA, playbooks, skills y reglas compartidas.",
        "etiquetas": ["docs", "skills", "rules", "agentes"],
        "scorecard": {
            "puntaje_base": 88,
            "criterios": ["Separacion skills/rules", "AGENTS.md en raiz", "Markdown organizado sin archivos sueltos"],
            "ideal_para": "Repositorios de configuracion de agentes, playbooks y catalogos de conocimiento.",
        },
        "interconexiones": {
            "front": "No requiere interfaz web; se inspecciona desde herramientas o editores.",
            "back": "Sin servidor ni base de datos; cada skill y regla es un artefacto declarativo.",
            "documentacion": "README.md y AGENTS.md indexan el proposito y alcance de cada carpeta.",
        },
    },
    {
        "nombre": "App Ligera (App/ + Scripts/Datos)",
        "tipo_proyecto": "fullstack_local",
        "patron": "app_ligera",
        "estructura": ["App/", "Tests/", "README.md"],
        "capas": ["Aplicacion autocontenida (App/)", "Pruebas basicas"],
        "patrones": ["Single-package app", "Zero-boilerplate"],
        "ventajas": ["Arranque inmediato sin capas innecesarias", "Facil de mantener por una sola persona"],
        "desventajas": ["Si crece en dominios conviene migrar a monolito_modular"],
        "cuando_usar": "Recomendado para herramientas locales ligeras, paneles puntuales y utilidades internas.",
        "etiquetas": ["ligera", "local", "mvp", "rapido"],
        "scorecard": {
            "puntaje_base": 86,
            "criterios": ["Codigo agrupado bajo App/", "Pruebas minimas reproducibles", "Sin carpetas huerfanas"],
            "ideal_para": "Aplicaciones locales pequeñas con servidor unico o UI embebida.",
        },
        "interconexiones": {
            "front": "La vista vive junto a la app o en App/public sin build complejo.",
            "back": "Un punto de entrada en App/ atiende rutas y persistencia ligera.",
            "documentacion": "README.md describe instalacion, comandos y variables locales.",
        },
    },
)



_PREFERENCIA_ESCENARIO: dict[str, tuple[str, ...]] = {
    "mvp_rapido": ("capas_clasicas", "tipo_tecnico", "script_unico", "monolito_ui_desacoplada", "monolito_modular"),
    "equilibrado": ("monolito_modular", "modular_dominio", "monolito_ui_desacoplada", "pipeline_etapas"),
    "alta_complejidad": ("hexagonal", "modular_dominio", "monolito_ui_desacoplada", "pipeline_etapas"),
    "equipo_grande": ("monorepo", "hexagonal", "modular_dominio", "monolito_modular"),
}

_MOTIVOS_ESCENARIO: dict[str, str] = {
    "mvp_rapido": "Minimiza carpetas y ceremonia inicial para validar rapido sin sobre-ingenieria.",
    "equilibrado": "Mantiene fronteras claras entre modulos sin el coste operativo de servicios distribuidos.",
    "alta_complejidad": "Aisla reglas de negocio e integraciones externas para facilitar pruebas y cambios seguros.",
    "equipo_grande": "Separa responsabilidades por dominio/paquete para que varios desarrolladores trabajen en paralelo sin colisiones.",
}


_ESTANDARES_DOCUMENTACION: tuple[dict[str, Any], ...] = (
    {
        "id": "agents_md",
        "nombre": "AGENTS.md",
        "ruta_esperada": "AGENTS.md",
        "proposito": "Contrato conciso para agentes de codigo con comandos reales de test/lint/build y reglas de fronteras.",
        "plantilla_base": (
            "# AGENTS.md\n\n"
            "## Comandos de verificacion\n"
            "- Tests: `pytest -q`\n"
            "- Lint: `ruff check .`\n"
            "- Build UI: `npm run build`\n\n"
            "## Reglas de fronteras\n"
            "- Flujo unidireccional: `Api -> Modulos -> Backend`.\n"
        ),
        "scorecard": {
            "puntaje_referencia": 25,
            "criterios": [
                "Comandos reales de test, lint, typecheck y build",
                "Reglas explicitas de fronteras entre capas",
                "Convenciones de nombres y seguridad local",
            ],
            "impacto_si_falta": "Los agentes improvisan comandos y rompen fronteras entre modulos.",
        },
        "interconexiones": {
            "front": "Define comandos de lint/typecheck/build UI y regla de Base/ desacoplada.",
            "back": "Fija flujo Api -> Modulos -> Backend y comandos reales de pytest/ruff.",
        },
    },
    {
        "id": "diataxis",
        "nombre": "Diataxis",
        "ruta_esperada": "docs/tutorials|how-to|reference|explanation",
        "proposito": "Separa la documentacion en 4 cuadrantes: tutoriales, guias practicas, referencia tecnica y explicacion.",
        "plantilla_base": (
            "# Documentacion (Diataxis)\n\n"
            "- `docs/tutorials/` — Aprendizaje guiado paso a paso.\n"
            "- `docs/how-to/` — Recetas orientadas a resolver una tarea.\n"
            "- `docs/reference/` — Especificaciones, endpoints y CLI.\n"
            "- `docs/explanation/` — Decisiones y contexto arquitectonico.\n"
        ),
        "scorecard": {
            "puntaje_referencia": 20,
            "criterios": [
                "Separacion en tutorials, how-to, reference y explanation",
                "Guias orientadas a tareas reales sin mezclar teoria",
                "Referencia tecnica alineada con rutas y CLI",
            ],
            "impacto_si_falta": "La documentacion mezcla onboarding con API y se vuelve dificil de consultar.",
        },
        "interconexiones": {
            "front": "Documenta flujos de pantallas en tutorials/ y catalogo de tokens en reference/.",
            "back": "Separa referencia de endpoints y esquemas de las explicaciones de dominio.",
        },
    },
    {
        "id": "adr",
        "nombre": "ADR (Architecture Decision Records)",
        "ruta_esperada": "docs/adr/",
        "proposito": "Registra decisiones tecnicas relevantes, su contexto, alternativas descartadas y consecuencias.",
        "plantilla_base": (
            "# ADR-0001: Titulo de la decision\n\n"
            "- **Estado:** Aceptado\n"
            "- **Contexto:** Que problema o restriccion origina la decision.\n"
            "- **Decision:** Que arquitectura o patron se adopta.\n"
            "- **Consecuencias:** Beneficios, trade-offs y reglas derivadas.\n"
        ),
        "scorecard": {
            "puntaje_referencia": 15,
            "criterios": [
                "Numeracion secuencial inmutable (ADR-0001...)",
                "Contexto, alternativas descartadas y consecuencias",
                "Estado explicito (Propuesto, Aceptado, Superado)",
            ],
            "impacto_si_falta": "Se pierde el por que de decisiones criticas y se repiten debates o refactors.",
        },
        "interconexiones": {
            "front": "Registra elecciones de framework, sistema de diseno y manejo de estado.",
            "back": "Justifica elecciones de motor BD, fronteras de modulos y contratos API.",
        },
    },
    {
        "id": "arc42",
        "nombre": "arc42",
        "ruta_esperada": "docs/arc42.md",
        "proposito": "Plantilla estandar de 12 secciones para documentar arquitectura de software de principio a fin.",
        "plantilla_base": (
            "# Arquitectura (arc42)\n\n"
            "1. Introduccion y metas\n"
            "2. Restricciones\n"
            "3. Alcance y contexto\n"
            "4. Estrategia de solucion\n"
            "5. Vista de bloques\n"
            "6. Vista en ejecucion\n"
            "7. Vista de despliegue\n"
            "8. Conceptos transversales\n"
            "9. Decisiones arquitectonicas\n"
            "10. Requisitos de calidad\n"
            "11. Riesgos y deuda tecnica\n"
            "12. Glosario\n"
        ),
        "scorecard": {
            "puntaje_referencia": 15,
            "criterios": [
                "Vista de contexto, bloques y ejecucion",
                "Requisitos de calidad y riesgos explicitos",
                "Glosario compartido de dominio",
            ],
            "impacto_si_falta": "Falta una vista global de extremo a extremo para nuevos integrantes.",
        },
        "interconexiones": {
            "front": "Ubica la SPA dentro de la vista de contexto y bloques del sistema.",
            "back": "Describe integraciones, persistencia y riesgos tecnicos del servidor.",
        },
    },
    {
        "id": "skill_md",
        "nombre": "SKILL.md",
        "ruta_esperada": "skills/<nombre>/SKILL.md",
        "proposito": "Empaqueta instrucciones reutilizables, flujos y restricciones para agentes compatibles con Agent Skills.",
        "plantilla_base": (
            "---\n"
            "name: nombre-skill\n"
            "description: Describe cuando activar esta skill y que resuelve.\n"
            "---\n\n"
            "# Instrucciones\n"
            "1. Pasos concretos.\n"
            "2. Criterios de verificacion.\n"
        ),
        "scorecard": {
            "puntaje_referencia": 10,
            "criterios": [
                "Frontmatter YAML con name y description claros",
                "Pasos reproducibles y criterios de verificacion",
                "Alcance acotado a un flujo repetible",
            ],
            "impacto_si_falta": "Los flujos recurrentes del equipo no se reutilizan entre agentes.",
        },
        "interconexiones": {
            "front": "Estandariza auditorias UI, extraccion de tokens y checklist de componentes.",
            "back": "Automatiza verificaciones de endpoints, migraciones y pruebas de contrato.",
        },
    },
    {
        "id": "llms_txt",
        "nombre": "llms.txt",
        "ruta_esperada": "llms.txt",
        "proposito": "Indice plano en Markdown con enlaces canonicos para que LLMs y buscadores lean el proyecto rapido.",
        "plantilla_base": (
            "# Nombre del Proyecto\n\n"
            "> Resumen corto del proposito y arquitectura.\n\n"
            "## Documentacion clave\n"
            "- [README](README.md): Vision general y arranque.\n"
            "- [AGENTS](AGENTS.md): Reglas y comandos para agentes.\n"
        ),
        "scorecard": {
            "puntaje_referencia": 15,
            "criterios": [
                "Resumen ejecutivo en la cabecera",
                "Enlaces canonicos a README, AGENTS y docs clave",
                "Formato plano y liviano para lectura rapida por LLMs",
            ],
            "impacto_si_falta": "Los modelos desperdician contexto buscando archivos clave en todo el repo.",
        },
        "interconexiones": {
            "front": "Enlaza guias de estilos, catalogo de componentes y rutas principales.",
            "back": "Enlaza contratos OpenAPI/MCP y estructura de modulos backend.",
        },
    },
    {
        "id": "owasp_asvs",
        "nombre": "Checklist OWASP ASVS",
        "ruta_esperada": "docs/seguridad/asvs.md",
        "proposito": "Define controles verificables de seguridad para documentacion/secretos, frontend (XSS) y backend (SQLi/CORS/rutas).",
        "plantilla_base": (
            "# Seguridad (OWASP ASVS)\n\n"
            "- [ ] `.gitignore` excluye `.env`, `.db` y llaves privadas.\n"
            "- [ ] Front sin `dangerouslySetInnerHTML`, `innerHTML` ni `eval()`.\n"
            "- [ ] Back sin SQL con f-strings, `os.system` ni CORS `*` con credenciales.\n"
        ),
        "scorecard": {
            "puntaje_referencia": 20,
            "criterios": [
                "Gestion de secretos y .gitignore verificada",
                "Prevencion XSS y enlaces seguros en frontend",
                "Consultas parametrizadas, CORS estricto y validacion de rutas en backend",
            ],
            "impacto_si_falta": "Quedan expuestas vulnerabilidades comunes (XSS, SQLi, fugas de .env o traversal).",
        },
        "seguridad": {
            "nivel": "ASVS L1/L2",
            "pilares": ["documentacion", "front", "back"],
        },
        "interconexiones": {
            "front": "Exige cero XSS, sanitizacion y manejo seguro de enlaces externos.",
            "back": "Exige validacion de entrada, SQL parametrizado y defensa contra path traversal.",
        },
    },
    {
        "id": "openapi_contratos",
        "nombre": "Contratos OpenAPI",
        "ruta_esperada": "docs/reference/openapi.yaml",
        "proposito": "Especifica endpoints, esquemas de peticion/respuesta y codigos de error como fuente unica de verdad.",
        "plantilla_base": (
            "openapi: 3.1.0\n"
            "info:\n"
            "  title: API del Proyecto\n"
            "  version: 0.1.0\n"
            "paths:\n"
            "  /api/salud:\n"
            "    get:\n"
            "      summary: Estado del servidor\n"
        ),
        "scorecard": {
            "puntaje_referencia": 15,
            "criterios": [
                "Esquemas de entrada y salida tipados",
                "Codigos de error documentados (400, 404, 503)",
                "Sincronizado con clientes TypeScript del frontend",
            ],
            "impacto_si_falta": "El frontend y backend divergen en nombres de campos y producen errores en runtime.",
        },
        "seguridad": {
            "nivel": "Validacion de contratos",
            "pilares": ["back", "front"],
        },
        "interconexiones": {
            "front": "Permite generar o validar tipos TypeScript en Ui/Src/Base/api.ts.",
            "back": "Alinea modelos Pydantic de Api/ con la documentacion publica.",
        },
    },
    {
        "id": "runbook_operacion",
        "nombre": "Runbook de Operacion",
        "ruta_esperada": "docs/how-to/runbook.md",
        "proposito": "Documenta arranque, respaldos de BD, rotacion de llaves y recuperacion ante fallos en produccion o local.",
        "plantilla_base": (
            "# Runbook de Operacion\n\n"
            "## Arranque y salud\n"
            "- Endpoint: `GET /api/salud`\n\n"
            "## Respaldo y recuperacion\n"
            "- Respaldar base SQLite antes de migraciones.\n"
        ),
        "scorecard": {
            "puntaje_referencia": 10,
            "criterios": [
                "Pasos de arranque y verificacion de salud",
                "Procedimiento de respaldo y rollback",
                "Manejo de incidentes y logs sin secretos",
            ],
            "impacto_si_falta": "Ante caidas o corrupcion de datos no hay procedimiento reproducible.",
        },
        "seguridad": {
            "nivel": "Continuidad operativa",
            "pilares": ["documentacion", "back"],
        },
        "interconexiones": {
            "front": "Documenta manejo de estados degradados cuando el backend no responde.",
            "back": "Define respaldos de Datos/*.db, logs seguros y limites de timeout.",
        },
    },
    {
        "id": "design_system_docs",
        "nombre": "Guia de Design System",
        "ruta_esperada": "docs/reference/design-system.md",
        "proposito": "Documenta tokens de color, contraste WCAG, tipografia, espaciado y catalogo de componentes compartidos.",
        "plantilla_base": (
            "# Design System\n\n"
            "## Tokens\n"
            "- Colores semanticos y contraste minimo WCAG AA (4.5:1).\n\n"
            "## Componentes base\n"
            "- Boton, Tarjeta, Modal, Alerta (`role='alert'`).\n"
        ),
        "scorecard": {
            "puntaje_referencia": 15,
            "criterios": [
                "Tokens CSS documentados con contraste WCAG",
                "Catalogo de componentes compartidos y variantes",
                "Reglas de accesibilidad (aria-*, foco, teclado)",
            ],
            "impacto_si_falta": "Cada pantalla inventa estilos distintos y se duplican componentes JSX.",
        },
        "seguridad": {
            "nivel": "UI consistente y accesible",
            "pilares": ["front", "documentacion"],
        },
        "interconexiones": {
            "front": "Mantiene paridad entre tokens CSS y componentes en Ui/Src/Base/.",
            "back": "Conecta con /api/frontend/tokens y /api/frontend/proponer-frontends.",
        },
    },
)
