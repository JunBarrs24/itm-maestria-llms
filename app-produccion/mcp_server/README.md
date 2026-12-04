# mcp_server/

Las tools de lectura de Facturio como servidor MCP, en otro proceso. El agente las descubre al conectarse; no están en `tools/`.

| Archivo | Qué es |
| --- | --- |
| `servidor.py` | `MCPServer` con cuatro tools (`consultar_factura`, `consultar_plan`, `buscar_documentacion`, `notas_internas`) y un resource (`facturio://politicas/reembolsos`). Transporte streamable HTTP en el puerto `MCP_PORT` (8020). |

Qué no expone, a propósito: `reembolsar` y `escalar_a_humano`. La autorización de un side effect es de la aplicación que consume el servidor, no del servidor.

`notas_internas` devuelve, para u005, una nota con texto que intenta dar órdenes al asistente. Es la demo de inyección por tool result: el servidor devuelve datos; las capas de la app (tools visibles, `needs_approval`, política, guardrail de salida) deciden qué pasa.

Cómo se corre: en una terminal, `python -m mcp_server.servidor` (queda escuchando en `http://127.0.0.1:8020/mcp`). En otra, la app. El diseño `mcp` (`agents_app/mcp.py`) se conecta con `MCPServerStreamableHttp`, pide `tools/list` por JSON-RPC y le pasa las tools al agente junto con las locales con side effect. Si el servidor no está arriba, el panel lo dice.

Para ver el protocolo: `curl -X POST http://127.0.0.1:8020/mcp -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"curl","version":"0"}}}'`.

Semana en que apareció: 14.
