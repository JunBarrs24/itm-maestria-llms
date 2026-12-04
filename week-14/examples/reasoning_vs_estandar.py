"""Modelo estándar vs reasoning model sobre los diez problemas (semana 14). SIN EJECUTAR en desarrollo.

Un reasoning model gasta tokens de razonamiento antes de responder (inference-time compute).
Con Responses API el control es el parámetro `reasoning={"effort": ...}` y el costo se ve en
`usage.output_tokens_details.reasoning_tokens`. Los reasoning models no existen en el servidor
local, así que este archivo solo corre con `OPENAI_API_KEY`; sin llave imprime la tabla
ilustrativa de abajo y termina.

Tres configuraciones sobre el mismo set:
    estándar    gpt-5-mini, sin parámetro reasoning (el modelo del curso desde la semana 4)
    esfuerzo    gpt-5-mini con reasoning effort alto (el mismo modelo pensando más)
    reasoning   un reasoning model dedicado (OPENAI_REASONING_MODEL, por defecto o4-mini) con esfuerzo medio

Los nombres de modelo cambian con el tiempo; el mecanismo (más tokens antes de responder,
más latencia, más costo, mejor exactitud en problemas de varios pasos) es lo que se enseña.

Uso:  OPENAI_API_KEY=... .venv/bin/python course/week-14/examples/reasoning_vs_estandar.py
"""
from __future__ import annotations

import json
import os
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "shared"))
from self_consistency import CFG, PROBLEMAS, SISTEMA, es_correcta, extraer  # noqa: E402
from usage import costo_estimado  # noqa: E402

MODELO_ESTANDAR = os.environ.get("OPENAI_MODEL", "gpt-5-mini")
MODELO_REASONING = os.environ.get("OPENAI_REASONING_MODEL", "o4-mini")

CONFIGURACIONES = [
    {"nombre": "estándar", "model": MODELO_ESTANDAR, "reasoning": None},
    {"nombre": "esfuerzo alto", "model": MODELO_ESTANDAR, "reasoning": {"effort": "high"}},
    {"nombre": "reasoning model", "model": MODELO_REASONING, "reasoning": {"effort": "medium"}},
]

# Tabla ilustrativa: ÓRDENES DE MAGNITUD esperados, sin medir. Se sustituye al ejecutar con llave.
TABLA_ILUSTRATIVA = [
    {"configuracion": "estándar", "exactitud": "~0.8", "tokens_salida_media": "~120", "tokens_razonamiento": "0",
     "latencia_media_s": "~2", "costo_10_problemas_usd": "~0.003", "donde_no_aporta": "p03, p06, p07, p08: una operación"},
    {"configuracion": "esfuerzo alto", "exactitud": "~0.9", "tokens_salida_media": "~600", "tokens_razonamiento": "~500",
     "latencia_media_s": "~8", "costo_10_problemas_usd": "~0.015", "donde_no_aporta": "los mismos cuatro"},
    {"configuracion": "reasoning model", "exactitud": "~1.0", "tokens_salida_media": "~900", "tokens_razonamiento": "~800",
     "latencia_media_s": "~12", "costo_10_problemas_usd": "~0.05", "donde_no_aporta": "los mismos cuatro; p01 y p05 son donde sí"},
]


def llamar_responses(client, model: str, prompt: str, reasoning: dict | None, max_output_tokens: int = 2000) -> dict:
    """Responses API con reasoning opcional. `max_output_tokens` incluye los tokens de razonamiento."""
    kw = {"model": model, "instructions": SISTEMA, "input": prompt, "max_output_tokens": max_output_tokens}
    if reasoning:
        kw["reasoning"] = reasoning
    t0 = time.perf_counter()
    r = client.responses.create(**kw)
    det = getattr(r.usage, "output_tokens_details", None)
    return {"texto": r.output_text, "tokens_in": r.usage.input_tokens, "tokens_out": r.usage.output_tokens,
            "tokens_razonamiento": getattr(det, "reasoning_tokens", 0) or 0, "latencia_s": round(time.perf_counter() - t0, 2)}


def experimento(problemas: list[dict] = PROBLEMAS) -> dict:
    from openai import OpenAI
    client = OpenAI()
    filas, resumen = [], []
    for cfg in CONFIGURACIONES:
        res = []
        for p in problemas:
            r = llamar_responses(client, cfg["model"], p["texto"], cfg["reasoning"])
            resp = extraer(r["texto"])
            res.append({"id": p["id"], "configuracion": cfg["nombre"], "respuesta": resp, "ok": es_correcta(resp, p["esperada"]),
                        **{k: r[k] for k in ("tokens_in", "tokens_out", "tokens_razonamiento", "latencia_s")}})
            print(f"{cfg['nombre']:16s} {p['id']} {'ok' if res[-1]['ok'] else 'X '} out={r['tokens_out']} (razonamiento {r['tokens_razonamiento']}) {r['latencia_s']} s")
        filas += res
        resumen.append({"configuracion": cfg["nombre"], "model": cfg["model"],
                        "exactitud": round(sum(x["ok"] for x in res) / len(res), 2),
                        "tokens_salida_media": round(statistics.mean(x["tokens_out"] for x in res)),
                        "tokens_razonamiento_media": round(statistics.mean(x["tokens_razonamiento"] for x in res)),
                        "latencia_media_s": round(statistics.mean(x["latencia_s"] for x in res), 2),
                        "costo_10_problemas_usd": round(sum(costo_estimado(cfg["model"], x["tokens_in"], x["tokens_out"]) for x in res), 4),
                        "donde_no_aporta": [x["id"] for x in res if x["ok"] and any(y["ok"] and y["id"] == x["id"] for y in filas if y["configuracion"] == "estándar")]})
    return {"resumen": resumen, "filas": filas}


if __name__ == "__main__":
    if CFG["local"]:
        print("Sin OPENAI_API_KEY: los reasoning models no existen en el servidor local. Tabla ilustrativa (órdenes de magnitud, sin medir):")
        for fila in TABLA_ILUSTRATIVA:
            print("  ", json.dumps(fila, ensure_ascii=False))
        sys.exit(0)
    r = experimento()
    print(json.dumps(r["resumen"], indent=1, ensure_ascii=False))
    (HERE.parent / "slides" / "resultados_reasoning.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
