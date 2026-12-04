"""Observabilidad con Langfuse Cloud: el mismo trace que ya pinta la app, persistido y comparable (semana 14).

Cómo entra: el Agents SDK no habla con Langfuse directo. OpenInference instrumenta el SDK y emite
spans OpenTelemetry (agent, llm, tool, guardrail); el cliente de Langfuse es el exportador OTel.
Tres líneas, y cada corrida aparece en el dashboard con sesión, usuario, tags, tokens y costo.

Se activa solo si hay llaves en .env (LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_BASE_URL).
Sin llaves, la app funciona igual y esta capa no hace nada: la observabilidad externa es un añadido,
nunca una dependencia del turno.

Lo que Langfuse da que el panel Trace no: historial entre sesiones, agregados (costo por día, p95 de
latencia), comparar dos versiones por tag, y ver la PII que viajó en el contexto.
"""
from __future__ import annotations

import contextlib
import os

ACTIVO = bool(os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY"))
_cliente = None


def activar() -> bool:
    """Instrumenta el SDK una vez. Devuelve si quedó activo."""
    global _cliente
    if not ACTIVO or _cliente is not None:
        return ACTIVO
    os.environ.setdefault("LANGFUSE_HOST", os.environ.get("LANGFUSE_BASE_URL", "https://cloud.langfuse.com"))
    from langfuse import get_client
    from openinference.instrumentation.openai_agents import OpenAIAgentsInstrumentor
    _cliente = get_client()
    OpenAIAgentsInstrumentor().instrument()
    # El instrumentador reemplaza la lista de procesadores del SDK: se vuelve a registrar el de la app,
    # si no el panel Trace se queda vacío cuando Langfuse está activo.
    from agents.tracing import add_trace_processor
    from engines.tracing import PROCESADOR
    add_trace_processor(PROCESADOR)
    return True


@contextlib.contextmanager
def turno(sesion_id: str, usuario_id: str | None, diseno: str, version: str = "v1", extra: dict | None = None):
    """Envuelve una corrida: un trace de Langfuse con sesión, usuario y tags. Debe abrirse en el mismo
    hilo donde corre Runner.run (engines/sdk.py lo hace dentro de la corrutina)."""
    if not activar():
        yield None
        return
    from langfuse import propagate_attributes
    # SDK 4.x: start_as_current_observation abre el span raíz; propagate_attributes pone sesión, usuario, tags y versión
    # en todos los spans hijos (los que emite OpenInference por cada llamada, tool y guardrail).
    with _cliente.start_as_current_observation(name=f"turno:{diseno}", as_type="agent") as span:
        with propagate_attributes(session_id=sesion_id, user_id=usuario_id or "anonimo", tags=[diseno, version], version=version,
                                  metadata={"diseno": diseno, "version": version, **{k: str(v) for k, v in (extra or {}).items()}}):
            yield {"trace_id": span.trace_id, "url": _cliente.get_trace_url(trace_id=span.trace_id)}


def vaciar() -> None:
    if _cliente is not None:
        _cliente.flush()
