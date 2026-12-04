"""Servidor MCP mínimo de la mesa de soporte de Facturio (semana 14).

Expone por el Model Context Protocol lo que el curso ya tenía como funciones Python:

    tools      consultar_factura, buscar_documentacion   (solo lectura)
    resource   facturio://politicas/reembolsos            (texto de la política vigente)
    prompt     atender_ticket                             (plantilla reutilizable)

Lo que NO expone, a propósito: `reembolsar`. Un server MCP describe capacidades; la
autorización de un side effect sigue siendo de la aplicación que lo consume. Si un
server de terceros ofreciera "reembolsar", el cliente tendría que decidir si confía.

Se consume desde dos clientes distintos sin cambiar una línea aquí:
    * un agente del Agents SDK, vía `MCPServerStdio` (ver mcp_cliente.py);
    * un cliente MCP directo, con `ClientSession` (ver mcp_cliente.py).

Transporte: stdio. El proceso se comunica por stdin/stdout con JSON-RPC, así que
este archivo no debe imprimir nada a stdout; los mensajes de diagnóstico van a stderr.

Versión del SDK: en mcp 1.x la clase se llama `FastMCP`; en mcp 2.x se renombró a
`MCPServer` con la misma API de decoradores. El import de abajo acepta ambas.

Uso directo (para depurar):  .venv/bin/python course/week-14/examples/mcp_server_facturio.py
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from pathlib import Path

# stdout es el canal del protocolo: se silencia el ruido de Hugging Face antes de importar nada que lo use.
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
os.environ.setdefault("HF_HUB_VERBOSITY", "error")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import logging  # noqa: E402
for _n in ("httpx", "sentence_transformers", "transformers", "huggingface_hub"):
    logging.getLogger(_n).setLevel(logging.ERROR)

try:
    from mcp.server.fastmcp import FastMCP          # mcp 1.x
except ModuleNotFoundError:
    from mcp.server.mcpserver import MCPServer as FastMCP  # mcp 2.x: mismo API, otro nombre

# ---------------------------------------------------------------- tools de negocio (shared/facturio_tools.py)
HERE = Path(__file__).resolve().parent
_CANDIDATOS = [Path(os.environ.get("FACTURIO_SHARED", "/nonexistent")), HERE.parents[1] / "shared", HERE / "shared",
               Path("shared"), Path("../shared"), Path("../../shared")]   # FACTURIO_SHARED: lo fija el cliente (notebooks)
_RUTA_SHARED = next((p for p in _CANDIDATOS if (p / "facturio_tools.py").exists()), None)
if _RUTA_SHARED is None:                                      # Colab: descargar
    url = "https://raw.githubusercontent.com/JunBarrs24/itm-maestria-llms/main/shared/facturio_tools.py"
    Path("shared").mkdir(exist_ok=True)
    urllib.request.urlretrieve(url, "shared/facturio_tools.py")
    _RUTA_SHARED = Path("shared")
sys.path.insert(0, str(_RUTA_SHARED.resolve()))
import facturio_tools as ft  # noqa: E402

mcp = FastMCP("facturio-soporte", instructions="Datos y documentación de la mesa de soporte de Facturio. Solo lectura.",
              log_level="WARNING")


# ---------------------------------------------------------------- tools
@mcp.tool()
def consultar_factura(folio: str) -> str:
    """Consulta un cargo de suscripción por folio (formato PAY- seguido de 8 dígitos). Devuelve estado, monto, fecha y días desde el cargo."""
    return json.dumps(ft.consultar_factura(folio), ensure_ascii=False)


@mcp.tool()
def buscar_documentacion(pregunta: str, k: int = 2) -> str:
    """Busca en la documentación y políticas de Facturio. Devuelve los k fragmentos más parecidos con archivo y sección."""
    r = ft.buscar_documentacion(pregunta, k=max(1, min(int(k), 5)))
    # Filtro de la semana 9: el tool result entra al contexto del modelo, así que se acota.
    return json.dumps({"fragmentos": [{"archivo": f["archivo"], "seccion": f["seccion"], "texto": f["texto"][:400]}
                                      for f in r["fragmentos"]]}, ensure_ascii=False)


# ---------------------------------------------------------------- resource
def _leer_politica() -> str:
    ruta = ft._localizar_corpus()
    nombre = "06-politica-reembolsos-y-cargos.md"
    if ruta and (ruta / nombre).exists():
        return (ruta / nombre).read_text(encoding="utf-8")
    with urllib.request.urlopen(ft.CORPUS_URL + nombre, timeout=30) as r:
        return r.read().decode("utf-8")


@mcp.resource("facturio://politicas/reembolsos", mime_type="text/markdown",
              description="Política vigente de reembolsos y cargos de Facturio.")
def politica_reembolsos() -> str:
    """El documento completo. Un resource es contexto que el cliente decide cuándo leer; no lo pide el modelo."""
    return _leer_politica()


# ---------------------------------------------------------------- prompt
@mcp.prompt()
def atender_ticket(ticket: str) -> str:
    """Plantilla para atender un ticket de la mesa de soporte con las tools de este server."""
    return (f"Atiende este ticket de soporte de Facturio: {ticket}\n"
            "Consulta la factura si hay un folio PAY-xxxxxxxx; busca la documentación antes de afirmar una política; "
            "no prometas reembolsos: este server no los ejecuta.")


if __name__ == "__main__":
    print("servidor MCP facturio-soporte por stdio", file=sys.stderr)
    mcp.run(transport="stdio")
