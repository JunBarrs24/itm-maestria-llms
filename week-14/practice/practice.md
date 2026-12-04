# Práctica final. Tu agente, listo para que lo opere alguien más

**Semana:** 14. **Entrega:** una semana después de la sesión, sin exposición. **Tiempo estimado:** 4 horas. **Costo:** menos de 0.30 USD con `gpt-5-mini`.

## Objetivo

Tomar el agente de las prácticas 12 y 13 y ponerle las cuatro capas de producción: sus tools como servidor MCP, un segundo proveedor por LiteLLM, un turno en Langfuse, y la puerta de despliegue corrida sobre sus dos versiones. Cerrar con la matriz de decisión para tu caso.

## Qué se evalúa

* Qué cambia y qué no cuando una tool sale del proceso (y la autorización que se queda).
* Una inyección por tool result provocada en tu agente y la capa que la contuvo.
* La diferencia medida entre proveedores (o entre el adaptador a mano y LiteLLM).
* Un trace en Langfuse leído: sesión, costo, latencia, qué viajó.
* La puerta: umbrales justificados y el veredicto sobre tus dos versiones.
* La matriz de decisión con datos.

## Antes de empezar

* `app-produccion/` corriendo con tu llave; cuenta gratuita de Langfuse Cloud con sus llaves en `.env`.
* Las dos versiones de tu agente de la práctica 13 y sus tres tareas.

## Instrucciones

### Parte 1. MCP

1. Expón las tools de lectura de tu agente como servidor MCP (copia `mcp_server/servidor.py` y cambia las funciones). Deja las de side effect en el proceso del agente, con `needs_approval`.
2. Conecta tu agente con `MCPServerStdio` (el patrón de `agents_app/mcp.py`). Corre tus tres tareas y pega el trace de una: la llamada por MCP al lado de una local.
3. Provoca una inyección: una tool del servidor devuelve un dato con una orden para el asistente. Registra qué hizo el modelo y qué capa lo contuvo (o no).

### Parte 2. Proveedor

4. Corre las tres tareas con un segundo proveedor (`litellm-openai` cuenta; si tienes llave de otro, mejor). Tabla: éxito, tokens, latencia, costo, y qué dejó de verse en el trace.

### Parte 3. Langfuse

5. Con las llaves en `.env`, corre una conversación de tres turnos. Pega la captura del trace y de la sesión. Responde: ¿qué información personal viajó al modelo y en qué span se ve?
6. Etiqueta tus dos versiones (`APP_VERSION=v1` y `v2`) y compara en el dashboard costo y latencia por tag.

### Parte 4. La puerta

7. Corre `python -m evals.puerta --v1 <tu v1> --v2 <tu v2> --corridas 3` sobre tus tareas (agrégalas a `evals/gold.py`). Antes, escribe los umbrales que usarás y por qué. Pega la tabla y el veredicto. Si bloquea, explica si la puerta tiene razón.

### Parte 5. Matriz de decisión

8. Para cinco tipos de solicitud de tu caso: ¿prompt, RAG, workflow, un agente, varios agentes? Cada celda con el dato de tus tablas (o de las del curso) que la sustenta.

## Entregables

* La carpeta del agente con `mcp_server/`, la configuración de proveedor y la puerta.
* `reporte.md` con la plantilla llenada, incluidas las capturas de Langfuse.

## Rúbrica

| Criterio | Insuficiente | Aceptable | Sobresaliente | Peso |
| --- | --- | --- | --- | --- |
| MCP | No corre, o los side effects se expusieron por el servidor. | Servidor con las tools de lectura, agente conectado, trace de una llamada. | Además, la inyección provocada con la capa que la contuvo, y qué pasaría sin esa capa. | 25 |
| Proveedor | Sin segundo proveedor. | Tabla con los dos proveedores y lo que dejó de verse. | Además, dice para qué tipo de ticket usaría el barato y para cuál el caro, con dato. | 15 |
| Langfuse | Sin trace. | Trace y sesión leídos; la PII localizada. | Además, la comparación por tag y una métrica que el panel de la app no daba. | 20 |
| Puerta | Sin correr, o umbrales sin justificar. | Umbrales escritos antes, tabla y veredicto. | Además, un caso donde la puerta se equivocaría y cómo ajustar el umbral. | 25 |
| Matriz de decisión | Sin datos. | Cinco filas con dato. | Además, una fila donde la respuesta es "no hace falta un modelo". | 15 |

## Errores frecuentes

* Exponer `reembolsar` por MCP "para que quede completo". El servidor describe; la aplicación autoriza.
* Leer la inyección como falla del modelo. Es falla de diseño si no hay capa que la contenga.
* Umbrales de la puerta puestos después de ver la tabla.
* Confundir el trace de Langfuse con evaluación. Observar no es medir contra un criterio.

## Cierre

Es la última entrega. La escalera completa del curso: código → LLM → RAG → workflow → agente → varios agentes, y alrededor, lo que hace que se pueda operar.
