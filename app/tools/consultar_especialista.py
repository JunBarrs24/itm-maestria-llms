"""Un agente como tool, escrito a mano: lo mismo que `Agent.as_tool`, pero con el contrato decidido por el código.

`as_tool` genera una tool con un solo argumento de texto (`input`), le pasa al sub-agente lo que el
orquestador escribió, y devuelve `final_output` como texto. Esta versión cambia las tres cosas:

  * el schema pide datos separados (tema, pregunta, folio, usuario) en vez de un texto libre;
  * lo que recibe el especialista lo arma el código: el estado de la sesión (usuario, folios ya
    vistos) más la pregunta, nunca el historial completo ni lo que el orquestador "cree";
  * lo que devuelve no es solo texto: trae las tools que el especialista usó, sus vueltas y sus
    tokens, para que el orquestador (y el trace) sepan qué costó y si hubo side effects.

Está COMENTADA a propósito: con el registro automático de tools/, descomentar la función la agrega al
catálogo y a cualquier modo que la incluya en modes/modes.py. Es el ejemplo para la slide de agents as
tools: un agente es una tool más, y el contrato (qué entra, qué sale) es una decisión tuya.
"""
from __future__ import annotations

# from typing import Literal, Optional
#
# from agents import Runner
#
# from agents_app.triage import especialista
# from tools.registry import RunContextWrapper, function_tool, progreso
#
#
# @progreso("Consultando al especialista…")
# @function_tool
# async def consultar_especialista(ctx: RunContextWrapper[dict], tema: Literal["facturacion", "acceso", "tecnico", "web"],
#                                  pregunta: str, folio: Optional[str] = None, usuario: Optional[str] = None) -> dict:
#     """Pide a un especialista que atienda una parte del caso y devuelve su respuesta con lo que hizo.
#
#     Úsala cuando el caso tenga un tema que no es el tuyo, o varios temas: una llamada por tema. Da la
#     pregunta tal como la haría el cliente; el folio y el usuario, si los conoces.
#
#     Args:
#         tema: El especialista: facturacion (cargos, reembolsos, planes), acceso (contraseñas, 2FA), tecnico (errores), web (internet).
#         pregunta: Lo que hay que resolver, en una o dos frases, sin el historial.
#         folio: Folio PAY- del cargo, si el caso tiene uno.
#         usuario: Identificador del usuario (u001 a u005), si lo conoces.
#     """
#     # 1) lo que viaja lo arma el código, no el modelo: el estado de la sesión más la pregunta
#     estado_sesion = {"usuario_id": usuario or ctx.context.get("usuario_id"), "folio": folio}
#     entrada = [{"role": "user", "content": f"Estado de la aplicación (fuente de verdad): {estado_sesion}\n\nPregunta del cliente: {pregunta}"}]
#     # 2) mismo contexto de aplicación: el especialista ve el usuario de la sesión y respeta needs_approval
#     r = await Runner.run(especialista(tema, "openai", "minimal", "auto"), entrada, context=ctx.context, max_turns=4)
#     # 3) lo que vuelve no es solo texto: qué hizo y qué costó
#     usadas = [i.raw_item.name for i in r.new_items if type(i).__name__ == "ToolCallItem" and hasattr(i.raw_item, "name")]
#     u = r.context_wrapper.usage
#     return {"respuesta": str(r.final_output), "tools_usadas": usadas, "side_effects": [t for t in usadas if t in ("reembolsar", "escalar_a_humano")],
#             "tokens": u.input_tokens + u.output_tokens, "vueltas": u.requests}
#
#
# Para probarla: descomentar, agregar "consultar_especialista" a un modo en modes/modes.py (por ejemplo
# a "general"), y mandar un caso de dos temas con el diseño routing. En el trace se ve la tool con su
# dict de salida al lado del agente anidado. Comparar con el diseño orquestador: misma sub-corrida,
# otro contrato.
