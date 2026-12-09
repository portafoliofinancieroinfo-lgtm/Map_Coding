"""Servidor MCP por stdio con todas las herramientas del estudio.

Uso: python -m Api.mcp_stdio (con el venv del proyecto).
Importar Api.servidor registra los ejecutores reales; Modulos/Mcp por si solo solo conoce 2 herramientas.
"""

from Api import servidor  # noqa: F401  (efecto: registra los ejecutores MCP)
from Backend import base_datos
from Modulos.Mcp import servidor_mcp

if __name__ == "__main__":
    base_datos.inicializar_bd()
    servidor_mcp.ejecutar_stdio_mcp()
