# modes/

Un agente, varios modos. Cada modo es instrucciones (un `.md`) más una lista de tools visibles.

| Archivo | Qué es |
| --- | --- |
| `modes.py` | `MODOS` (tools y descripción por modo), `instrucciones(modo)`, `tools_del_modo(modo)`, `ruta_determinista(texto)` (el regex de la semana 8). |
| `general.md`, `facturacion.md`, `acceso.md`, `tecnico.md`, `web.md` | El texto de instrucciones de cada modo. Se edita aquí, no en Python. `general` es el fallback del routing. |

En esta app el modo lo elige el código (routing, regex). Los diseños donde lo elige el modelo u otro agente están en `course/app/`.

Semana en que apareció: 8 (como `ESPECIALISTAS` y routing), 12 (como modos).

Qué no va aquí: procedimientos largos que solo hacen falta a veces; eso es un skill (`skills/`).
