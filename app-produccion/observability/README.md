# observability/

El trace de la app, fuera de la app: Langfuse Cloud como exportador OpenTelemetry del Agents SDK.

| Archivo | Qué hace |
| --- | --- |
| `langfuse_tracing.py` | `activar()` instrumenta el SDK con OpenInference y conecta el cliente de Langfuse; `turno(...)` envuelve una corrida con sesión, usuario y tags (diseño, versión); `vaciar()` manda lo pendiente. |

Se activa solo si `.env` tiene `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` y `LANGFUSE_BASE_URL`. Sin llaves, no hace nada.

Qué ver en el dashboard: Traces (una por turno, con el árbol agent / llm / tool / guardrail), Sessions (una conversación completa), el costo y la latencia por trace, y el filtro por tag para comparar `v1` contra `v2`.

Qué no va aquí: el panel Trace de la app (`engines/tracing.py`) sigue siendo la fuente para la clase; esto es lo que un equipo usaría en producción.

Semana en que apareció: 14.
