"""Plan mode estructurado: el plan son tools con argumentos, no texto libre (semana 13).

Diferencia con crear_plan: cada paso declara qué tool va a llamar y para qué, y la tool rechaza
nombres que el agente no tiene. Con eso el avance se marca con exactitud (tool planeada contra tool
llamada) y el trace puede decir "planeó 3, llamó 2, se desvió en la tercera". Lo que se pierde: los
pasos que no son tools (responder, decidir) no caben, y el modelo a veces fuerza una tool donde no
hacía falta. Es un contrato; el plan libre es una intención.
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from tools.registry import RunContextWrapper, function_tool, progreso

NO_SON_PASOS = {"crear_plan", "crear_plan_estructurado"}


class PasoDelPlan(BaseModel):
    tool: str = Field(description="Nombre exacto de la herramienta que vas a llamar en este paso, de las que tienes disponibles.")
    para_que: str = Field(description="Qué esperas obtener con esa llamada, en una frase.")
    argumentos: str = Field(default="", description="Los argumentos que piensas usar, en una frase (por ejemplo 'folio PAY-00012345').")


@progreso("Armando el plan…")
@function_tool
def crear_plan_estructurado(ctx: RunContextWrapper[dict], pasos: list[PasoDelPlan]) -> dict:
    """Escribe el plan como una lista de llamadas a herramientas, antes de ejecutar ninguna.

    Llámala una sola vez, al inicio, cuando la solicitud necesite más de una herramienta. Cada paso
    es una herramienta que tienes disponible, con para qué la usarás. No incluyas pasos que no sean
    herramientas (responder al cliente no es un paso). Después ejecuta las llamadas en ese orden.

    Args:
        pasos: Lista corta de pasos, cada uno con la herramienta, para qué y los argumentos previstos.
    """
    disponibles = set(ctx.context.get("tools_disponibles", []))
    invalidos = [p.tool for p in pasos if disponibles and p.tool not in disponibles]
    if invalidos:
        return {"error": f"estas herramientas no existen o no las tienes en este modo: {invalidos}", "disponibles": sorted(disponibles - NO_SON_PASOS)}
    ctx.context["plan"] = [{"paso": f"{p.tool}: {p.para_que}", "tool": p.tool, "argumentos": p.argumentos, "hecho": False} for p in pasos[:8]]
    ctx.context["plan_estructurado"] = True
    return {"plan": [{"tool": p.tool, "para_que": p.para_que} for p in pasos[:8]], "nota": "ejecuta las llamadas en orden; marcaré cada una cuando la hagas"}


def avance_estructurado(ctx: RunContextWrapper[dict]) -> dict:
    """Plan contra tools llamadas, con exactitud: cuáles se hicieron, cuáles faltan, cuáles se llamaron sin estar en el plan."""
    plan = ctx.context.get("plan") or []
    llamadas = [t for t in ctx.context.get("tools_llamadas", []) if t not in NO_SON_PASOS]
    for p in plan:
        p["hecho"] = False
    pendientes = [p["tool"] for p in plan]
    for t in llamadas:
        if t in pendientes:
            pendientes.remove(t)
            paso = next((p for p in plan if p["tool"] == t and not p["hecho"]), None)
            if paso:
                paso["hecho"] = True
    planeadas = [p["tool"] for p in plan]
    fuera_del_plan = [t for t in llamadas if t not in planeadas]
    return {"planeadas": planeadas, "llamadas": llamadas, "faltaron": pendientes, "fuera_del_plan": fuera_del_plan,
            "siguio_el_orden": [t for t in llamadas if t in planeadas] == [p for p in planeadas if p in llamadas]}
