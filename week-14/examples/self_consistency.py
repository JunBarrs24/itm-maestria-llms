"""Self-consistency sobre diez problemas de la mesa de soporte de Facturio (semana 14).

Idea (Wang et al., 2022): en lugar de una sola respuesta con temperatura 0, se piden
N muestras con temperatura alta y se vota por mayoría sobre la respuesta final.
Cuesta N veces más; la pregunta de la semana es si la mejora medida lo justifica.

Los diez problemas piden "más razonamiento" con la información ya dada: la política
viene en el enunciado, no hay que recuperar nada ni ejecutar acciones. La respuesta
es un número o una hora y se verifica en código.

Backend: servidor local (`shared/local_server.py`, Chat Completions) o llave de OpenAI
(Responses API). Con el modelo local las cifras son ilustrativas.

Uso:  .venv/bin/python course/week-14/examples/self_consistency.py [muestras]
Escribe resultados en ../slides/resultados_self_consistency.json
"""
from __future__ import annotations

import json
import re
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "shared"))
from local_server import backend_config  # noqa: E402

CFG = backend_config()

# ============================================================================ los diez problemas
# Cada problema trae la regla en el enunciado. `esperada` es número (tolerancia 0.01) o texto exacto.
PROBLEMAS: list[dict] = [
    {"id": "p01", "esperada": 749.17,
     "texto": "Política: si hubo facturas timbradas en el periodo, el reembolso es proporcional: el cargo se divide entre "
              "los 30 días del periodo y se multiplica por los días restantes desde la solicitud. Un cliente del plan Pro "
              "pagó 899 pesos, timbró facturas y solicita el reembolso 5 días después del cargo. ¿Cuántos pesos se le reembolsan?"},
    {"id": "p02", "esperada": 123,
     "texto": "El plan Básico incluye 300 facturas al mes. Una cuenta timbró 41 facturas en los primeros 10 días del mes. "
              "Si mantiene ese ritmo, ¿cuántas facturas habrá timbrado al terminar los 30 días del mes?"},
    {"id": "p03", "esperada": "14:22",
     "texto": "Cinco intentos fallidos consecutivos bloquean la cuenta y el bloqueo se libera solo a los 15 minutos. "
              "Una cuenta se bloqueó a las 14:07. ¿A qué hora (formato HH:MM) podrá volver a entrar sin ayuda de soporte?"},
    {"id": "p04", "esperada": 539.40,
     "texto": "El descuento educativo es de 40 % sobre el precio del plan Pro, que cuesta 899 pesos al mes. "
              "¿Cuántos pesos paga al mes una escuela con el descuento aplicado?"},
    {"id": "p05", "esperada": 269.70,
     "texto": "SLA: si la disponibilidad mensual queda por debajo del compromiso de 99.5 %, el cliente recibe un crédito "
              "de 10 % de la mensualidad por cada punto porcentual completo por debajo del compromiso, con tope de 50 %. "
              "En agosto la disponibilidad fue 96.2 % y la mensualidad del cliente es 899 pesos. ¿De cuántos pesos es el crédito?"},
    {"id": "p06", "esperada": 1,
     "texto": "El plan Pro permite 10 usuarios. Una cuenta tiene 7 usuarios activos y 4 invitaciones pendientes. "
              "Si todos los invitados aceptan, ¿cuántos usuarios sobrepasan el límite del plan?"},
    {"id": "p07", "esperada": 80,
     "texto": "La API del plan Básico acepta 120 solicitudes por minuto; las que exceden el límite se rechazan con HTTP 429. "
              "Un script envía 200 solicitudes cada minuto. ¿Cuántas solicitudes se rechazan por minuto?"},
    {"id": "p08", "esperada": 2,
     "texto": "El límite total de adjuntos por factura es de 25 MB. Un usuario intenta adjuntar tres archivos de 9 MB, 8 MB y 10 MB. "
              "¿Por cuántos MB excede el límite?"},
    {"id": "p09", "esperada": 5,
     "texto": "El plazo para pedir un reembolso es de 14 días naturales desde el cargo. El cargo fue el 1 de septiembre y la "
              "solicitud llegó el 20 de septiembre. ¿Cuántos días después de vencido el plazo llegó la solicitud?"},
    {"id": "p10", "esperada": 40.6,
     "texto": "El plan Pro incluye 2,000 facturas al mes. Una cuenta ha timbrado 812 este mes. "
              "¿Qué porcentaje del límite ha usado? Da el número con un decimal."},
]

SISTEMA = ("Eres el asistente de la mesa de soporte de Facturio. Resuelve el problema con un cálculo breve, paso a paso, "
           "en español. Termina siempre con una última línea con el formato exacto 'Respuesta: <valor>' y solo el valor.")


# ============================================================================ cliente mínimo con medición
def _cliente():
    from openai import OpenAI
    return OpenAI(base_url=CFG["base_url"], api_key=CFG["api_key"] or "local", timeout=300)


_CLIENT = None


MAX_TOKENS = 320   # presupuesto de salida; con 160 el modelo local se queda sin espacio antes de la respuesta


def llamar(prompt: str, system: str = SISTEMA, temperature: float = 0.0, max_tokens: int = MAX_TOKENS) -> dict:
    """Una llamada al modelo. Devuelve texto, tokens y latencia. Misma interfaz en ambos backends."""
    global _CLIENT
    _CLIENT = _CLIENT or _cliente()
    t0 = time.perf_counter()
    if CFG["local"]:
        r = _CLIENT.chat.completions.create(model=CFG["model"], messages=[{"role": "system", "content": system},
                                                                         {"role": "user", "content": prompt}],
                                            max_tokens=max_tokens, temperature=temperature)
        texto, tin, tout = r.choices[0].message.content or "", r.usage.prompt_tokens, r.usage.completion_tokens
    else:
        # Responses API. Los modelos de la familia gpt-5 y los reasoning models no aceptan `temperature`;
        # la diversidad entre muestras viene de su temperatura por defecto.
        extra = {} if CFG["model"].startswith(("gpt-5", "o")) else {"temperature": temperature}
        r = _CLIENT.responses.create(model=CFG["model"], instructions=system, input=prompt,
                                     max_output_tokens=max_tokens, **extra)
        texto, tin, tout = r.output_text, r.usage.input_tokens, r.usage.output_tokens
    return {"texto": texto, "tokens_in": tin, "tokens_out": tout, "latencia_s": round(time.perf_counter() - t0, 2)}


# ============================================================================ verificación en código
def extraer(texto: str) -> str | None:
    """Toma la última línea 'Respuesta: ...'. Si no existe, usa el último número del texto."""
    m = re.findall(r"Respuesta\s*:\s*([^\n]+)", texto, flags=re.I)
    if m:
        return m[-1].strip()
    nums = re.findall(r"\d[\d,]*\.?\d*", texto)
    return nums[-1] if nums else None


def normalizar(respuesta: str | None, esperada) -> str | None:
    """Reduce la respuesta a algo comparable: número redondeado, o texto limpio."""
    if respuesta is None:
        return None
    if isinstance(esperada, (int, float)):
        nums = re.findall(r"-?\d[\d,]*\.?\d*", respuesta)
        if not nums:
            return None
        try:
            return f"{float(nums[0].replace(',', '')):.2f}"
        except ValueError:
            return None
    return re.sub(r"[^\d:]", "", respuesta)


def es_correcta(respuesta: str | None, esperada) -> bool:
    n = normalizar(respuesta, esperada)
    if n is None:
        return False
    if isinstance(esperada, (int, float)):
        return abs(float(n) - float(esperada)) <= 0.011
    return n == esperada


# ============================================================================ los dos métodos
def una_llamada(problema: dict, temperature: float = 0.0, max_tokens: int = MAX_TOKENS) -> dict:
    r = llamar(problema["texto"], temperature=temperature, max_tokens=max_tokens)
    resp = extraer(r["texto"])
    return {"respuesta": resp, "correcta": es_correcta(resp, problema["esperada"]), "texto": r["texto"],
            "tokens": r["tokens_in"] + r["tokens_out"], "latencia_s": r["latencia_s"], "llamadas": 1}


def self_consistency(problema: dict, n: int = 5, temperature: float = 0.7) -> dict:
    """N muestras con temperatura; voto por mayoría sobre la respuesta normalizada."""
    muestras = [una_llamada(problema, temperature=temperature) for _ in range(n)]
    votos = Counter(normalizar(m["respuesta"], problema["esperada"]) for m in muestras)
    votos.pop(None, None)
    ganadora, apoyo = (votos.most_common(1)[0] if votos else (None, 0))
    return {"respuesta": ganadora, "correcta": es_correcta(ganadora, problema["esperada"]) if ganadora else False,
            "apoyo": f"{apoyo}/{n}", "acuerdo": round(apoyo / n, 2), "muestras": muestras,
            "tokens": sum(m["tokens"] for m in muestras), "latencia_s": round(sum(m["latencia_s"] for m in muestras), 2),
            "llamadas": n}


def mayoria_con_k(muestras: list[dict], k: int, esperada) -> bool:
    """Qué habría decidido el voto con las primeras k muestras (para la curva accuracy vs N)."""
    votos = Counter(normalizar(m["respuesta"], esperada) for m in muestras[:k])
    votos.pop(None, None)
    if not votos:
        return False
    return es_correcta(votos.most_common(1)[0][0], esperada)


# ============================================================================ experimento 0: presupuesto de salida
def experimento_presupuesto(presupuestos: tuple[int, ...] = (100, 160, 320), problemas: list[dict] = PROBLEMAS, verbose: bool = True) -> dict:
    """Misma pregunta, mismo modelo, temperatura 0: solo cambia cuántos tokens de salida se permiten.
    Es inference-time compute en su forma más simple: dejar que el modelo escriba más pasos antes de responder."""
    filas = []
    for b in presupuestos:
        res = [una_llamada(p, max_tokens=b) for p in problemas]
        truncadas = sum(1 for r in res if "Respuesta" not in r["texto"])
        filas.append({"max_tokens": b, "exactitud": round(sum(r["correcta"] for r in res) / len(res), 2),
                      "sin_linea_respuesta": truncadas, "tokens_media": round(statistics.mean(r["tokens"] for r in res)),
                      "latencia_media_s": round(statistics.mean(r["latencia_s"] for r in res), 2)})
        if verbose:
            print(f"max_tokens={b:4d}  exactitud={filas[-1]['exactitud']}  sin 'Respuesta:'={truncadas}  tokens={filas[-1]['tokens_media']}  {filas[-1]['latencia_media_s']} s")
    return {"backend": CFG["model"], "filas": filas}


# ============================================================================ experimento completo
def experimento(n: int = 5, problemas: list[dict] = PROBLEMAS, verbose: bool = True) -> dict:
    filas = []
    for p in problemas:
        g = una_llamada(p)
        sc = self_consistency(p, n=n)
        filas.append({"id": p["id"], "esperada": p["esperada"],
                      "greedy": g["respuesta"], "greedy_ok": g["correcta"], "greedy_tokens": g["tokens"], "greedy_latencia_s": g["latencia_s"],
                      "sc": sc["respuesta"], "sc_ok": sc["correcta"], "sc_apoyo": sc["apoyo"], "sc_tokens": sc["tokens"],
                      "sc_latencia_s": sc["latencia_s"],
                      "curva": {str(k): mayoria_con_k(sc["muestras"], k, p["esperada"]) for k in range(1, n + 1)},
                      "muestras": [m["respuesta"] for m in sc["muestras"]]})
        if verbose:
            print(f"{p['id']}  esperada={p['esperada']!s:7s}  greedy={str(g['respuesta'])[:10]:10s} {'ok ' if g['correcta'] else 'X  '} "
                  f"| SC={str(sc['respuesta'])[:10]:10s} {'ok' if sc['correcta'] else 'X '} apoyo {sc['apoyo']}  "
                  f"| tokens {g['tokens']} vs {sc['tokens']}")
    resumen = {
        "n": n, "backend": CFG["model"], "problemas": len(filas),
        "greedy_exactitud": round(sum(f["greedy_ok"] for f in filas) / len(filas), 2),
        "sc_exactitud": round(sum(f["sc_ok"] for f in filas) / len(filas), 2),
        "greedy_tokens_media": round(statistics.mean(f["greedy_tokens"] for f in filas)),
        "sc_tokens_media": round(statistics.mean(f["sc_tokens"] for f in filas)),
        "greedy_latencia_media_s": round(statistics.mean(f["greedy_latencia_s"] for f in filas), 2),
        "sc_latencia_media_s": round(statistics.mean(f["sc_latencia_s"] for f in filas), 2),
        "curva_exactitud": {str(k): round(sum(f["curva"][str(k)] for f in filas) / len(filas), 2) for k in range(1, n + 1)},
    }
    return {"resumen": resumen, "filas": filas}


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    print("backend:", CFG["model"], "| muestras:", n)
    print("== 0. presupuesto de salida (temperatura 0)")
    pres = experimento_presupuesto()
    (HERE.parent / "slides" / "resultados_presupuesto.json").write_text(json.dumps(pres, indent=1, ensure_ascii=False), encoding="utf-8")
    print("== 1. una llamada vs self-consistency")
    r = experimento(n=n)
    print(json.dumps(r["resumen"], indent=1, ensure_ascii=False))
    destino = HERE.parent / "slides" / "resultados_self_consistency.json"
    destino.write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    print("escrito", destino)
