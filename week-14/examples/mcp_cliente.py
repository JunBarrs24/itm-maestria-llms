"""El mismo server MCP consumido desde dos clientes (semana 14).

    1. Cliente MCP directo (`ClientSession` sobre stdio): lista tools, resources y prompts,
       llama una tool y lee el resource. Sin modelo de por medio: es el protocolo a secas.
    2. Agente del Agents SDK con `MCPServerStdio`: el runtime descubre las tools del server
       y las ofrece al modelo como si fueran `function_tool`.

Lo que cambia entre function calling y MCP: en la semana 8 la tool vivía en el mismo
proceso y su schema se escribía a mano en el request; aquí la tool vive en otro proceso,
publica su schema por el protocolo y cualquier cliente que hable MCP la puede usar.

Uso:  .venv/bin/python course/week-14/examples/mcp_cliente.py
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "shared"))
from local_server import backend_config  # noqa: E402

CFG = backend_config()
SERVER = HERE / "mcp_server_facturio.py"
PARAMS = {"command": sys.executable, "args": [str(SERVER)]}


# ---------------------------------------------------------------- 1. cliente MCP directo
async def cliente_directo(folio: str = "PAY-00012345") -> dict:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async with stdio_client(StdioServerParameters(**PARAMS)) as (lectura, escritura):
        async with ClientSession(lectura, escritura) as sesion:
            await sesion.initialize()
            tools = (await sesion.list_tools()).tools
            recursos = (await sesion.list_resources()).resources
            prompts = (await sesion.list_prompts()).prompts
            t0 = time.perf_counter()
            factura = await sesion.call_tool("consultar_factura", {"folio": folio})
            dt = time.perf_counter() - t0
            politica = await sesion.read_resource("facturio://politicas/reembolsos")
            plantilla = await sesion.get_prompt("atender_ticket", {"ticket": "me cobraron dos veces"})
            return {"tools": [(t.name, t.description[:60]) for t in tools],
                    "schema_consultar_factura": getattr(tools[0], "input_schema", None) or getattr(tools[0], "inputSchema", None),  # mcp 2.x / 1.x
                    "resources": [str(r.uri) for r in recursos],
                    "prompts": [p.name for p in prompts],
                    "call_tool": factura.content[0].text, "latencia_tool_s": round(dt, 3),
                    "resource_chars": len(politica.contents[0].text),
                    "prompt": plantilla.messages[0].content.text[:90]}


# ---------------------------------------------------------------- 2. agente del SDK
def modelo():
    if CFG["local"]:
        from openai import AsyncOpenAI
        from agents import OpenAIChatCompletionsModel
        return OpenAIChatCompletionsModel(model=CFG["model"], openai_client=AsyncOpenAI(base_url=CFG["base_url"], api_key="local"))
    return CFG["model"]


async def agente_con_mcp(tareas: list[str]) -> list[dict]:
    from agents import Agent, ModelSettings, Runner, set_tracing_disabled
    from agents.mcp import MCPServerStdio

    set_tracing_disabled(True)
    salidas = []
    async with MCPServerStdio(params=PARAMS, name="facturio-soporte", cache_tools_list=True,
                              client_session_timeout_seconds=120) as server:
        tools = await server.list_tools()
        agente = Agent(name="Soporte Facturio (MCP)",
                       instructions="Eres el asistente de soporte de Facturio. Usa las tools del server para consultar facturas "
                                    "y documentación antes de responder. Responde en español, breve.",
                       mcp_servers=[server], model=modelo(), model_settings=ModelSettings(max_tokens=200, temperature=0))
        for tarea in tareas:
            t0 = time.perf_counter()
            r = await Runner.run(agente, tarea, max_turns=4)
            usadas = [i.raw_item.name for i in r.new_items if type(i).__name__ == "ToolCallItem"]
            salidas.append({"tarea": tarea, "tools_descubiertas": [t.name for t in tools], "tools_usadas": usadas,
                            "respuesta": str(r.final_output)[:160], "latencia_s": round(time.perf_counter() - t0, 1)})
    return salidas


if __name__ == "__main__":
    print("== 1. Cliente MCP directo (sin modelo)")
    d = asyncio.run(cliente_directo())
    for k, v in d.items():
        print(f"  {k}: {json.dumps(v, ensure_ascii=False)[:200]}")

    print("\n== 2. Agente del SDK con MCPServerStdio (backend:", CFG["model"] + ")")
    for s in asyncio.run(agente_con_mcp(["¿Cuál es el estado de la factura PAY-00012345?",
                                         "¿Cuántos días tengo para pedir un reembolso? Busca en la documentación."])):
        print(f"  {s['tarea'][:55]:55s} tools={s['tools_usadas']} {s['latencia_s']} s\n     -> {s['respuesta'][:120]}")
