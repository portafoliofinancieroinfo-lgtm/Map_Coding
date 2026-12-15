---
name: map-coding-bootstrap
description: Crea y mantiene README.md por directorio (modelo Peanuts & Hay de EGM) adaptados a las fronteras y convenciones de Map_Coding.
---

# Map_Coding Bootstrap Skill (EGM Peanuts & Hay)

Usa esta skill para generar o actualizar los `README.md` por directorio en `Map_Coding` o en un proyecto auditado por `Map_Coding`, asegurando contratos claros para humanos y agentes de IA.

## Concepto (Peanuts & Hay)
- **Peanuts (hojas):** `README.md` de submódulos y paquetes concretos (`Modulos/Auditoria/`, `Modulos/Mundo/`, `Ui/Src/Base/`, etc.) con inventario exacto de archivos, símbolos y contratos.
- **Hay (índices padre):** `README.md` de nivel superior (`Api/`, `Backend/`, `Modulos/`, `Ui/`, `Tests/`, `Documentacion/`, `skills/`) que resumen fronteras y enlazan a sus submódulos.

## Flujo de trabajo
1. **Consultar mapa y fronteras:** ejecuta `mapcoding --json codigo mapa --ruta-app <ruta>` o inspecciona `AGENTS.md` para confirmar capas y reglas vigentes.
2. **Inventariar archivos reales:** lista únicamente archivos y símbolos existentes en el directorio (sin inventar endpoints, tablas ni comandos).
3. **Redactar cada `README.md` con 4 bloques:**
   - Propósito del directorio (1-2 líneas).
   - Fronteras y dependencias (ej. `Api/ -> Modulos/ -> Backend/`, cero imports cruzados entre `Modulos/*`, `Ui/Src/Base/` desacoplado de `Ui/Src/Modulos/`).
   - Inventario de archivos/subcarpetas verificados con su responsabilidad exacta.
   - Comandos de verificación o puntos de entrada reales.
4. **Proteger contratos vivos:** nunca elimines `## Vision general` ni `## Inventario detallado de pantallas y botones` en `Documentacion/1_PROGRAMA.md`, ni documentes secretos o contenido de `Datos/` / `.env`.
5. **Verificar con código:** ejecuta el detector de cobertura/deriva y la suite de arquitectura:
   ```powershell
   mapcoding auditoria deriva
   python -m pytest -q Tests/test_arquitectura.py Tests/test_medidor_estructura.py Tests/test_deriva_egm.py
   ```
