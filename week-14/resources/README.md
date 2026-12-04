# Recursos de la semana 14

Lecturas y documentación para la sesión y la práctica. Una línea por recurso dice por qué leerlo.

## Artículos

* Wei et al., 2022. [Chain-of-Thought Prompting Elicits Reasoning in Large Language Models](https://arxiv.org/abs/2201.11903): el antecedente directo de los reasoning models; muestra que escribir los pasos intermedios mejora problemas de varios pasos y que el efecto aparece con el tamaño del modelo.
* Wang et al., 2022. [Self-Consistency Improves Chain of Thought Reasoning in Language Models](https://arxiv.org/abs/2203.11171): el patrón que se ejecuta en clase: N muestras con temperatura y voto por mayoría; conviene leer la figura de exactitud contra número de muestras y compararla con la del curso.
* Yao et al., 2022. [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629): el patrón del loop de la semana 10 con su nombre original; el trace de razonamiento intercalado con acciones es lo que el curso construyó a mano.
* Yao et al., 2023. [Tree of Thoughts: Deliberate Problem Solving with Large Language Models](https://arxiv.org/abs/2305.10601): tree search sobre pensamientos parciales con un evaluador; se presenta solo con diagrama porque el costo es de decenas de llamadas por problema.
* Shinn et al., 2023. [Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/abs/2303.11366): reflection con memoria entre episodios y una señal de evaluación externa; explica por qué la autocrítica sin señal externa (la que se mide en clase) rinde poco.
* Xu et al., 2023. [ReWOO: Decoupling Reasoning from Observations for Efficient Augmented Language Models](https://arxiv.org/abs/2305.18323): planear todas las tool calls antes de observar; reduce llamadas al modelo respecto a ReAct a cambio de no poder corregir el plan sobre la marcha.
* Madaan et al., 2023. [Self-Refine: Iterative Refinement with Self-Feedback](https://arxiv.org/abs/2303.17651): la versión optimista de reflection; leerlo junto con los resultados medidos en clase para ver cuándo aplica y cuándo no.
* DeepSeek-AI, 2025. [DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning](https://arxiv.org/abs/2501.12948): cómo se entrena un reasoning model abierto y qué es el "overthinking"; el apartado de resultados muestra la relación entre longitud del razonamiento y exactitud.

## Documentación

* OpenAI, [Reasoning models](https://platform.openai.com/docs/guides/reasoning): el parámetro `reasoning.effort`, los tokens de razonamiento en `usage`, y las recomendaciones de cuándo usarlos; es la referencia de la demo 1 (escrita, sin ejecutar en clase).
* OpenAI, [Responses API reference](https://platform.openai.com/docs/api-reference/responses/create): firma de `responses.create` con `reasoning` y `max_output_tokens`; el límite incluye los tokens de razonamiento.
* Model Context Protocol, [Introduction](https://modelcontextprotocol.io/introduction) y [Specification](https://modelcontextprotocol.io/specification): qué es un server, un client, y las tres primitivas (tools, resources, prompts); el capítulo de seguridad de la especificación enumera los riesgos que se discuten en clase.
* Model Context Protocol, [Python SDK](https://github.com/modelcontextprotocol/python-sdk): `FastMCP` (mcp 1.x) y su renombre a `MCPServer` (mcp 2.x), el transporte stdio y el cliente `ClientSession`; el server del curso importa cualquiera de los dos.
* OpenAI Agents SDK, [Model context protocol](https://openai.github.io/openai-agents-python/mcp/): `MCPServerStdio`, `cache_tools_list`, filtros de tools y `require_approval`; es lo que conecta el server del curso al agente de la semana 11.
* OpenAI Agents SDK, [Tools](https://openai.github.io/openai-agents-python/tools/): para comparar `function_tool` (proceso local, schema desde la firma) con una tool descubierta por MCP.
* Anthropic, [Building effective agents](https://www.anthropic.com/research/building-effective-agents): la taxonomía workflow contra agente que el curso usa desde la semana 8, con el criterio de empezar por lo simple.

## Del curso

* `course/week-10/examples/agent_loop.py`: el loop ReAct que esta semana se nombra en la taxonomía.
* `course/week-08/examples/workflows.py`: `orchestrator_worker` es planner-executor; `chaining` es decomposition.
* `course/week-11/examples/agente_sdk.py`: el agente que consume el server MCP con `mcp_servers=[...]`.
* `course/shared/facturio_tools.py`: las funciones de negocio que el server MCP expone; no cambian.
* `course/shared/datasets/corpus/`: el corpus del que sale el resource de políticas y el fragmento con inyección de `12-comunicado-externo.md`.
