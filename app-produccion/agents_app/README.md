# agents_app/

Quién atiende el turno. En esta app solo dos diseños, los que la sesión de producción compara; los demás (modes, handoffs, orquestador, paralelo, grafo) están en `course/app/`.

| Diseño | Archivo | Dónde viven las tools de lectura | Qué cambia en el trace |
| --- | --- | --- | --- |
| `routing` | `soporte.py` | en este proceso (`tools/`) | nada: es la línea base |
| `mcp` | `mcp.py` | en el servidor MCP (`mcp_server/`, otra terminal), por JSON-RPC sobre HTTP | las tools se descubren con `tools/list`; cada llamada es `tools/call`; los side effects siguen locales |

Semana en que apareció: 12 (routing), 14 (mcp).
