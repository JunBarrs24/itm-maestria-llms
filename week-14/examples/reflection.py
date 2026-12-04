"""Reflection medida sobre los mismos diez problemas, con dos críticos (semana 14).

Patrón: generar -> criticar -> corregir. El crítico decide si hay segunda versión.

    crítico "modelo"   el mismo modelo con otro rol revisa la solución (self-refinement puro)
    crítico "codigo"   un verificador determinista recalcula cada operación "a op b = c" que el
                       modelo escribió y objeta solo si alguna no cuadra (verifier-guided)

Se mide si la segunda versión mejora sobre la primera y, con igual cuidado, cuántas
respuestas correctas se echan a perder: un crítico débil "corrige" lo que estaba bien.

Reflexion (Shinn et al., 2023) es este patrón con memoria entre episodios y una señal de
evaluación externa; aquí se presenta solo con diagrama.

Uso:  .venv/bin/python course/week-14/examples/reflection.py
Escribe resultados en ../slides/resultados_reflection.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from self_consistency import CFG, MAX_TOKENS, PROBLEMAS, SISTEMA, es_correcta, extraer, llamar  # noqa: E402

CRITICO = ("Eres un revisor de la mesa de soporte de Facturio. Recibes un problema y una solución propuesta. "
           "Revisa el cálculo y la aplicación de la regla del enunciado. Responde en dos líneas: la primera "
           "'Veredicto: correcta' o 'Veredicto: incorrecta'; la segunda, el error concreto si lo hay, o 'sin cambios'.")


# ---------------------------------------------------------------- crítico en código
_OP = re.compile(r"(-?\d[\d,]*\.?\d*)\s*([*/+\-×x÷])\s*(-?\d[\d,]*\.?\d*)\s*=\s*(-?\d[\d,]*\.?\d*)")


def verificar_aritmetica(texto: str) -> list[str]:
    """Recalcula cada 'a op b = c' del texto. Devuelve las que no cuadran (tolerancia 0.01)."""
    fallas = []
    for a, op, b, c in _OP.findall(texto):
        try:
            x, y, z = (float(v.replace(",", "")) for v in (a, b, c))
        except ValueError:
            continue
        r = {"+": x + y, "-": x - y, "*": x * y, "×": x * y, "x": x * y, "/": x / y if y else None, "÷": x / y if y else None}[op]
        if r is not None and abs(r - z) > 0.011 * max(1.0, abs(r)):
            fallas.append(f"{a} {op} {b} = {c} es incorrecto; el resultado es {r:.2f}")
    return fallas


def criticar(problema: dict, solucion: str, critico: str) -> tuple[str, str, dict]:
    """Devuelve (veredicto, crítica, uso). El crítico nunca ve la respuesta esperada."""
    if critico == "codigo":
        fallas = verificar_aritmetica(solucion)
        if not fallas:
            return "correcta", "sin cambios (todas las operaciones escritas cuadran)", {"tokens": 0, "latencia_s": 0.0, "llamadas": 0}
        return "incorrecta", "Veredicto: incorrecta\n" + "; ".join(fallas[:3]), {"tokens": 0, "latencia_s": 0.0, "llamadas": 0}
    c = llamar(f"Problema: {problema['texto']}\n\nSolución propuesta:\n{solucion}", system=CRITICO, max_tokens=90)
    veredicto = "incorrecta" if "incorrecta" in c["texto"].lower() else "correcta"
    return veredicto, c["texto"].strip(), {"tokens": c["tokens_in"] + c["tokens_out"], "latencia_s": c["latencia_s"], "llamadas": 1}


def reflexionar(problema: dict, critico: str = "modelo", max_tokens: int = MAX_TOKENS) -> dict:
    g = llamar(problema["texto"], max_tokens=max_tokens)                                   # 1. generar
    r1 = extraer(g["texto"])
    veredicto, critica, uso = criticar(problema, g["texto"], critico)                        # 2. criticar
    tokens, latencia, llamadas = g["tokens_in"] + g["tokens_out"] + uso["tokens"], g["latencia_s"] + uso["latencia_s"], 1 + uso["llamadas"]
    if veredicto == "incorrecta":                                                            # 3. corregir solo si objetó
        f = llamar(f"Problema: {problema['texto']}\n\nTu solución anterior:\n{g['texto']}\n\nRevisión:\n{critica}\n\n"
                   f"Vuelve a resolver el problema tomando en cuenta la revisión.", system=SISTEMA, max_tokens=max_tokens)
        r2 = extraer(f["texto"])
        tokens, latencia, llamadas = tokens + f["tokens_in"] + f["tokens_out"], latencia + f["latencia_s"], llamadas + 1
    else:
        r2 = r1
    ok1, ok2 = es_correcta(r1, problema["esperada"]), es_correcta(r2, problema["esperada"])
    return {"id": problema["id"], "esperada": problema["esperada"], "critico": critico, "v1": r1, "v1_ok": ok1, "veredicto": veredicto,
            "critica": critica[:160], "v2": r2, "v2_ok": ok2, "llamadas": llamadas, "tokens": tokens,
            "latencia_s": round(latencia, 2), "transicion": f"{'ok' if ok1 else 'X'} -> {'ok' if ok2 else 'X'}"}


def resumir(filas: list[dict]) -> dict:
    n = len(filas)
    return {"problemas": n, "v1_exactitud": round(sum(f["v1_ok"] for f in filas) / n, 2),
            "v2_exactitud": round(sum(f["v2_ok"] for f in filas) / n, 2),
            "arregladas": sum(1 for f in filas if not f["v1_ok"] and f["v2_ok"]),
            "estropeadas": sum(1 for f in filas if f["v1_ok"] and not f["v2_ok"]),
            "objeciones": sum(1 for f in filas if f["veredicto"] == "incorrecta"),
            "objeciones_a_correctas": sum(1 for f in filas if f["veredicto"] == "incorrecta" and f["v1_ok"]),
            "tokens_media": round(sum(f["tokens"] for f in filas) / n),
            "latencia_media_s": round(sum(f["latencia_s"] for f in filas) / n, 2),
            "llamadas_media": round(sum(f["llamadas"] for f in filas) / n, 1)}


def experimento(problemas: list[dict] = PROBLEMAS, criticos: tuple[str, ...] = ("modelo", "codigo"), verbose: bool = True) -> dict:
    salida = {"backend": CFG["model"], "variantes": {}}
    for critico in criticos:
        filas = [reflexionar(p, critico=critico) for p in problemas]
        if verbose:
            print(f"-- crítico: {critico}")
            for f in filas:
                print(f"{f['id']}  v1={str(f['v1'])[:10]:10s} {f['transicion']:9s} veredicto={f['veredicto']:10s} llamadas={f['llamadas']} tokens={f['tokens']}")
        salida["variantes"][critico] = {"resumen": resumir(filas), "filas": filas}
    return salida


if __name__ == "__main__":
    print("backend:", CFG["model"])
    r = experimento()
    for k, v in r["variantes"].items():
        print(k, json.dumps(v["resumen"], ensure_ascii=False))
    destino = HERE.parent / "slides" / "resultados_reflection.json"
    destino.write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    print("escrito", destino)
