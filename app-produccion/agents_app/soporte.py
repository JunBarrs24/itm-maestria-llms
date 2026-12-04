"""El agente de soporte con routing: el código elige el modo con un regex antes de llamar al modelo.

Es la línea base de la app de producción: un agente, las tools en este proceso, los skills a demanda.
Los demás diseños de las semanas 12 y 13 (modes, handoffs, orquestador, paralelo, grafo) viven en
course/app/; aquí solo está lo que la sesión de producción compara: routing contra mcp.
"""
from __future__ import annotations

from agents import Agent, RunContextWrapper

import config
from guardrails.input import DE_ENTRADA
from guardrails.output import DE_SALIDA
from modes.modes import MODOS, instrucciones, tools_del_modo
from providers import models
from skills import loader
from tools.registry import registrar

NOMBRE = "Soporte Facturio"


def agente_routing(modo: str, proveedor: str, effort: str, summary: str) -> Agent:
    """Diseño routing: modo fijo, elegido por el código; todas las tools en este proceso."""
    tools = registrar()
    visibles = [tools[n] for n in tools_del_modo(modo)] + [tools["cargar_skill"]]
    texto = instrucciones(modo) + loader.indice_para_instrucciones()
    return Agent(name=NOMBRE, instructions=texto,
                 tools=visibles, model=models.modelo(proveedor),
                 model_settings=models.ajustes(proveedor, effort, summary, con_hosted=any(t.hosted for t in visibles)),
                 input_guardrails=DE_ENTRADA, output_guardrails=DE_SALIDA)
