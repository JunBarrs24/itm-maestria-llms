# mcp_server/

Las tools de lectura de Facturio como servidor MCP, en otro proceso. El agente las descubre al conectarse; no están en `tools/`.

| Archivo | Qué es |
| --- | --- |
| `servidor.py` | `MCPServer` con cuatro tools (`consultar_factura`, `consultar_plan`, `buscar_documentacion`, `notas_internas`) y un resource (`facturio://politicas/reembolsos`). Transporte stdio. |

Qué no expone, a propósito: `reembolsar` y `escalar_a_humano`. La autorización de un side effect es de la aplicación que consume el servidor, no del servidor.

`notas_internas` devuelve, para u005, una nota con texto que intenta dar órdenes al asistente. Es la demo de inyección por tool result: el servidor devuelve datos; las capas de la app (tools visibles, `needs_approval`, política, guardrail de salida) deciden qué pasa.

Cómo se consume: el diseño `mcp` en la cabecera (`agents_app/mcp.py`) arranca el servidor con `MCPServerStdio` y le pasa sus tools al agente junto con las tools locales con side effect.

Para depurar a mano: `python -m mcp_server.servidor` y hablarle por stdin con JSON-RPC, o con el inspector de MCP.

Semana en que apareció: 14.
