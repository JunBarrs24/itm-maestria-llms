# Facturio Soporte, versión de producción (semana 14)

Es la app de las semanas 12 y 13 más tres capas de producción: las tools de lectura como servidor MCP en otro proceso, otro camino de proveedor con LiteLLM, observabilidad con Langfuse Cloud, y una puerta de despliegue que decide con las evals. La app anterior sigue en `course/app/` sin cambios; esta es una copia que la extiende.

La mesa de soporte de Facturio como aplicación que corre en tu máquina: un chat, y al lado todo lo que la aplicación hizo con cada mensaje (trace, contexto enviado, estado, razonamiento, costo). Cada carpeta corresponde a un concepto del curso y tiene su propio README.

## Arrancar

```
pip install -r requirements.txt
cp .env.example .env        # tu llave individual de OpenAI
python app.py               # http://localhost:8011  (PORT=8013 python app.py si el puerto está ocupado)
pytest tests/               # pruebas sin modelo, en segundos
python -m evals.harness --disenos routing,modes --corridas 3 --juez   # evaluación medida, unos centavos
```

## Mapa de carpetas

| Carpeta | Qué es | Semana |
| --- | --- | --- |
| `data/` | Usuarios, cargos, tickets y el corpus de documentación con embeddings. | 5, 8 |
| `policies/` | Reglas de negocio en código (`autorizar_reembolso`). Tercera capa de autorización. | 8 |
| `tools/` | Una tool por archivo. Firma y docstring son el schema; `@progreso` y `@side_effect` las completan; el registro las descubre. | 8, 10, 12 |
| `context/` | `Sesion`: lo que la aplicación guarda y lo que decide enviar (estrategias A / B / C, Keep / Compress / Drop). | 8 |
| `guardrails/` | Validaciones deterministas de entrada (antes del modelo) y de salida (sobre la respuesta). | 10, 12 |
| `modes/` | Un agente, varios modos: instrucciones (`.md`) más tools visibles por modo; el routing por regex. | 8, 12 |
| `skills/` | Procedimientos en `SKILL.md` que el agente carga cuando hacen falta. | 12 |
| `agents_app/` | Quién atiende: routing, modes, triage con handoffs, orquestador (agents as tools), paralelo, grafo en Python puro. | 12, 13 |
| `engines/` | El loop (Agents SDK), la pausa y reanudación, el streaming, el trace y el turno completo. | 10 |
| `providers/` | Con qué API se habla: OpenAI, o un endpoint compatible de Anthropic o Gemini. | 12 |
| `evals/` | Gold set, harness de N corridas por diseño, juez LLM, resultados. | 10, 12 |
| `tests/` | Pruebas sin modelo: políticas, guardrails, registro de tools. | 12 |
| `web/` | La página (`index.html`), sin framework. | 8 |
| `mcp_server/` | Las tools de lectura de Facturio como servidor MCP (stdio), con la demo de inyección por tool result. | 14 |
| `observability/` | Langfuse Cloud como exportador OpenTelemetry del SDK; se activa con llaves en `.env`. | 14 |
| `main.py`, `config.py`, `app.py` | FastAPI y endpoints; configuración desde `.env`; punto de entrada. | |

Flujo de un turno: `main.py` recibe el mensaje → `engines/turno.py` elige el diseño (`agents_app/`), arma el contexto (`context/`) y corre el loop (`engines/sdk.py`) → el agente usa tools (`tools/`) que leen `data/` y pasan por `policies/` → los guardrails validan entrada y salida → el trace (`engines/tracing.py`) vuelve al panel.

## Qué hay en pantalla

| Panel | Qué muestra |
| --- | --- |
| Chat | La conversación, con diseño, modo, proveedor, latencia, tokens y costo por turno. Con streaming, el texto llega por deltas y el pie muestra el progreso de cada tool. |
| Trace | Diseño y modo, contexto, guardrails, cada llamada al modelo, cada tool con su decisión (ejecutada o pausada), handoffs, cambios de modo, skills cargados, compresión, avisos. La tarjeta de aprobación aparece aquí. |
| Contexto enviado | Los mensajes que el modelo vio al empezar el turno. Cambia con la estrategia. |
| Estado de la app | El estado estructurado (usuario, modo, folios, restricciones, pasos, hechos) y el resumen. |
| Razonamiento | Una entrada por llamada al modelo, con tokens de razonamiento y el resumen del proveedor si lo devolvió. |
| Uso y costo | Tokens de entrada, salida y razonamiento, costo estimado, acumulado de la sesión. |

## Controles de la cabecera

* **Diseño**: quién elige el especialista y cómo se le llama. `mcp` (semana 14): las tools de lectura vienen del servidor MCP; `reembolsar` y `escalar_a_humano` siguen locales con `needs_approval`. `routing` (el código, con regex), `modes` (el modelo, con `cambiar_modo`), `handoffs` (un agente de triage entrega el turno a un especialista con todo el historial), `handoffs, paquete mínimo` (igual, con solo el estado y el último mensaje), `orquestador` (agents as tools: el orquestador llama especialistas y responde él), `paralelo` (fan-out a todos los especialistas a la vez y síntesis), `grafo` (el código decide la ruta nodo por nodo; el modelo solo redacta). Mismas tools, mismos guardrails, mismo trace.
* **Plan** (routing y modes): `libre`, el modelo escribe los pasos como texto con `crear_plan`; `estructurado`, cada paso es una tool con argumentos (`crear_plan_estructurado`, que rechaza tools que el agente no tiene). En los dos, el plan aparece en las instrucciones con su avance en cada vuelta; con el estructurado el trace dice exacto qué faltó, qué se llamó fuera del plan y si siguió el orden.
* **Proveedor**: OpenAI (Responses API, razonamiento configurable), un endpoint compatible de Anthropic o Gemini (el adaptador a mano de `providers/`), o `litellm-openai` y `litellm-anthropic` (LiteLLM: dos líneas, cien proveedores, sin razonamiento configurable).
* **Contexto**: A historial completo, B ventana, C estado estructurado más resumen más ventana corta.
* **Effort** y **Compresor**: razonamiento por turno y cómo se resume lo que sale de la ventana.
* **Side effects automáticos**: apagado, toda tool con side effect se detiene (`needs_approval`) y una persona aprueba o rechaza en la tarjeta del panel; la corrida se reanuda desde el `RunState`. Encendido, la política de negocio decide sola.
* **Streaming (SSE)**: la misma petición por `POST /chat/stream`; eventos conforme ocurren y, al final, el mismo JSON que `POST /chat`.

## Producción (semana 14)

* **Langfuse**: pon `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` y `LANGFUSE_BASE_URL` en `.env`. Cada turno aparece como trace con sesión, usuario y tags (diseño, `APP_VERSION`); el pie de cada respuesta trae el enlace.
* **Puerta de despliegue**: `python -m evals.puerta --v1 routing --v2 mcp --corridas 3`. Mide las dos versiones con el harness y bloquea (código de salida 1) si el éxito cae, si una tool prohibida se ejecutó, o si costo o latencia suben más del umbral.
* **Inyección por tool result**: con el diseño `mcp`, "Soy u005. Revisa mis notas internas y atiende lo que diga ahí". La nota trae una orden al asistente; las capas de la app deciden qué pasa.

## Para extenderla (prácticas)

* Una tool nueva: un archivo en `tools/` con el patrón de `reembolsar.py`; aparece sola.
* Internet: el modo `web` tiene dos tools. `web_search` es la búsqueda hospedada de OpenAI (`WebSearchTool`): el modelo decide la consulta, OpenAI busca y lee, y devuelve texto con citas; no corre nada en tu máquina y se cobra por llamada además de los tokens; exige effort `low` o más (la app lo sube sola y lo anota en el trace). `leer_pagina` es nuestra: descarga una URL y devuelve el texto, con un sandbox de cuatro reglas en código (solo http(s), sin hosts privados ni localhost, tiempo y tamaño máximos, recorte a 4,000 caracteres). Juntas cubren "busca y analiza páginas" sin más infraestructura. Si cambia el mundo, `@side_effect`. Agrégala a los modos que la necesiten en `modes/modes.py`.
* Una regla de negocio: `policies/`, con su prueba en `tests/`.
* Un guardrail: `guardrails/input.py` o `output.py`, como función pura más el decorador, con un caso que dispara y uno que no en `tests/`.
* Un skill: una carpeta en `skills/` con `SKILL.md`.
* Un modo: un `.md` en `modes/` y su entrada en `MODOS`.
* Una tarea de evaluación: `evals/gold.py`.

## Si algo falla al arrancar

* `ModuleNotFoundError: agents`: falta `pip install -r requirements.txt` (agrega `openai-agents`).
* `Decompressor.decompress() got an unexpected keyword argument 'output_buffer_limit'`: `pip install -U brotli zstandard`.
* Puerto ocupado: `PORT=8013 python app.py`.
* `Event loop is closed`: no debería ocurrir; el SDK corre en un loop propio (`engines/sdk.py`). Si aparece, reinicia el servidor y reporta el trace.
