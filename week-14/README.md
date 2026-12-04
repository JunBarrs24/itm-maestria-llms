# Semana 14. Producción: MCP, proveedores, observabilidad y la puerta

**Bloque:** Sistemas agentic y producción. **Unidades del temario:** 4.2, 4.3, 5.1 a 5.6. **Densidad:** alta. Última sesión con contenido; sobre `course/app-produccion/`.

> **Ajuste (5 de diciembre de 2026).** Las semanas 14 y 15 se dictan como una sola sesión. Entra lo que se puede mostrar en la app y medir: MCP, LiteLLM, Langfuse Cloud, la puerta de despliegue, la inyección por tool result y la matriz de decisión. Reasoning patterns, resiliencia (backoff, fallback, circuit breaker) y el threat model completo quedan como lectura en `practice/anterior/` y en `week-15/`. La app de producción es una copia de la de las semanas 12 y 13 con las capas nuevas; la anterior sigue en `course/app/`.

## Pregunta central

> ¿Qué falta entre un agente que funciona en mi máquina y uno que un equipo puede operar?

Cuatro cosas, y cada una se ve en la app: las tools fuera del proceso (MCP), el proveedor como decisión y no como dependencia (LiteLLM frente al adaptador a mano), el trace persistido y comparable (Langfuse), y las evals que deciden si una versión pasa (la puerta).

## Objetivos

Al terminar la sesión el estudiante podrá:

* explicar qué cambia cuando una tool vive en otro proceso (descubrimiento, transporte, confianza) y qué no cambia (la autorización sigue en la aplicación);
* levantar un servidor MCP con `MCPServer` en su propio proceso, consumirlo desde un agente con `MCPServerStreamableHttp` y leer sus llamadas en el trace y en la terminal del servidor;
* demostrar una inyección por tool result y decir qué capa la contuvo;
* comparar el adaptador de proveedor a mano con LiteLLM: qué se gana (cien proveedores) y qué se pierde (razonamiento configurable, visibilidad del formato);
* instrumentar el SDK con OpenInference y Langfuse, y leer en el dashboard sesión, costo, latencia y la comparación por versión;
* escribir una puerta de despliegue sobre el harness, con umbrales justificados, y correrla sobre dos versiones;
* llenar la matriz de decisión: para cada tipo de ticket, prompt, RAG, workflow, agente o varios agentes, con el dato que lo sustenta.

## Conocimientos previos

* Semanas 12 y 13: la app con sus diseños, el harness con juez, los agentes propios.
* Semana 8: tools, dispatcher, autorización en tres capas, inyección indirecta como riesgo.
* `pip install -r requirements.txt` en `app-produccion/` (agrega `mcp`, `litellm`, `langfuse`, `openinference-instrumentation-openai-agents`).

## Conceptos fundamentales

| Concepto | Mecanismo | Dónde está |
| --- | --- | --- |
| MCP: servidor | `MCPServer` con `@tool`, `@resource`; JSON-RPC sobre HTTP en otra terminal (`:8020/mcp`) | `mcp_server/servidor.py` |
| MCP: cliente | `MCPServerStreamableHttp(url)`, `Agent(mcp_servers=[…])`; `initialize` y `tools/list` al conectar | `agents_app/mcp.py`, `engines/sdk.py` |
| Diferencia con function calling | la tool no está en el proceso: se descubre, se llama por el protocolo, y es de un tercero | la comparación `routing` contra `mcp` en el trace |
| Inyección por tool result | un dato que trae órdenes; lo contienen las capas, no el prompt | `notas_internas` de u005 |
| Proveedor: a mano contra LiteLLM | `OpenAIChatCompletionsModel` sobre endpoint compatible (10 líneas) contra `LitellmModel("anthropic/…")` (2 líneas) | `providers/models.py` |
| Observabilidad | OpenInference instrumenta el SDK; Langfuse exporta por OTel; sesión, usuario, tags, costo | `observability/langfuse_tracing.py` |
| Puerta de despliegue | harness sobre v1 y v2; umbrales de éxito, prohibidas, costo, latencia; código de salida | `evals/puerta.py` |
| Matriz de decisión | tipo de ticket × qué construir, con el dato que lo sustenta | cierre y práctica |

## Agenda de tres horas

| Bloque | Minutos | Contenido |
| --- | --- | --- |
| Exposiciones práctica 13 | 20 | El agente en dos versiones; tres minutos por persona. |
| MCP | 40 | El servidor en un proceso, el agente en otro; `tools/list` y una llamada en el trace; qué no se expone y por qué; la inyección por tool result en vivo. Slides 4 a 11. |
| LiteLLM | 10 | El mismo turno por LiteLLM; diez líneas contra dos; lo que se pierde. Slides 12 a 13. |
| Receso | 15 | |
| Langfuse | 30 | El mismo turno en el dashboard: trace, sesión, costo; v1 contra v2 por tag; la PII que viajó. Slides 14 a 18. |
| Puerta de despliegue | 20 | `puerta.py` sobre routing contra mcp: la tabla y el veredicto; qué umbral y por qué. Slides 19 a 22. |
| Cierre | 30 | Lo que no cupo (una slide por tema, lectura). La matriz de decisión. La escalera completa del curso. Slides 23 a 27. |

## Resultados de aprendizaje

El estudiante sale con la app de producción corriendo, el trace de una llamada por MCP, el de la inyección contenida, un turno en Langfuse, el veredicto de la puerta sobre dos versiones, y la matriz de decisión llena para Facturio.

## Demo

`course/app-produccion/` con dos terminales: `python -m mcp_server.servidor` y `python app.py`. Diseños `routing` y `mcp`, proveedores `litellm-*`, llaves de Langfuse en `.env`. Los demás diseños de las semanas 12 y 13 siguen en `course/app/`. `python -m evals.puerta --v1 routing --v2 mcp --corridas 3` para la puerta.

## Conexión con la semana anterior

La semana 13 cerró el diseño del agente (quién decide, qué contexto viaja). Hoy el agente no cambia: cambia lo que lo rodea para que un equipo lo opere.

## Artefacto

No hay práctica: es la última sesión y no hay trabajo adicional. Quien quiera seguir por su cuenta tiene la app de producción y, en `practice/anterior/`, una guía opcional para llevar su agente a producción (MCP, otro proveedor, Langfuse, la puerta). No se entrega ni se califica.

## Archivos de esta semana

* `README.md`
* `examples/`
* `exercises/01-matriz-de-decision.md`
* `notebooks/02-student-experiment.ipynb` · [Abrir en Colab](https://colab.research.google.com/github/JunBarrs24/itm-maestria-llms/blob/main/week-14/notebooks/02-student-experiment.ipynb)
* `resources/`
* `slides/week-14-slides.pptx`
