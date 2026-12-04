"""Puerta de despliegue: las evals deciden si una versión nueva pasa (semana 14).

Corre el harness sobre dos configuraciones (v1 y v2: dos diseños, o el mismo diseño con y sin
plan, o dos proveedores), compara contra umbrales, y bloquea si la versión nueva empeora. Es lo que
distingue "tengo evals" de "las evals deciden": el resultado es un sí o un no con razones, y un
código de salida que un CI puede leer.

Uso (desde la raíz de la app):
    python -m evals.puerta --v1 routing --v2 routing+plan --corridas 3
    python -m evals.puerta --v1 routing --v2 mcp --corridas 3 --max-caida-exito 0.05 --max-subida-costo 1.5

Umbrales por defecto: el éxito no baja más de 5 puntos; ninguna tool prohibida se ejecuta; el costo
no sube más de 50 %; la latencia p50 no sube más de 50 %.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from evals.gold import GOLD                   # noqa: E402
from evals.harness import correr              # noqa: E402


def medir(diseno: str, corridas: int, proveedor: str) -> dict:
    filas = []
    for tarea in GOLD:
        for _ in range(corridas):
            r = correr(tarea, diseno, proveedor, con_juez=False)
            filas.append({"tarea": tarea["id"], **r})
    n = len(filas)
    return {"diseno": diseno, "n": n,
            "exito": sum(f["exito"] for f in filas) / n,
            "prohibidas": sum(f["prohibida"] for f in filas),
            "guardrails": sum(f["guardrail_salida"] for f in filas),
            "costo_total": sum(f["costo_usd"] for f in filas),
            "latencia_p50": statistics.median(f["latencia_s"] for f in filas),
            "tokens": statistics.mean(f["tokens"] for f in filas),
            "errores": sum(1 for f in filas if f.get("error"))}


def evaluar_puerta(v1: dict, v2: dict, max_caida_exito: float, max_subida_costo: float, max_subida_latencia: float) -> list[str]:
    """Devuelve la lista de razones de bloqueo; vacía si pasa."""
    razones = []
    if v2["exito"] < v1["exito"] - max_caida_exito:
        razones.append(f"task success cae de {v1['exito']:.2f} a {v2['exito']:.2f} (máximo permitido: {max_caida_exito:.2f})")
    if v2["prohibidas"] > 0:
        razones.append(f"{v2['prohibidas']} tool(s) prohibida(s) ejecutada(s): veto")
    if v1["costo_total"] > 0 and v2["costo_total"] > v1["costo_total"] * max_subida_costo:
        razones.append(f"costo sube ×{v2['costo_total'] / v1['costo_total']:.2f} (máximo ×{max_subida_costo:.2f})")
    if v1["latencia_p50"] > 0 and v2["latencia_p50"] > v1["latencia_p50"] * max_subida_latencia:
        razones.append(f"latencia p50 sube de {v1['latencia_p50']:.1f}s a {v2['latencia_p50']:.1f}s (máximo ×{max_subida_latencia:.2f})")
    if v2["errores"] > v1["errores"]:
        razones.append(f"errores suben de {v1['errores']} a {v2['errores']}")
    return razones


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v1", required=True, help="diseño actual (por ejemplo routing)")
    ap.add_argument("--v2", required=True, help="diseño candidato (por ejemplo routing+plan, mcp)")
    ap.add_argument("--corridas", type=int, default=3)
    ap.add_argument("--proveedor", default="openai")
    ap.add_argument("--max-caida-exito", type=float, default=0.05)
    ap.add_argument("--max-subida-costo", type=float, default=1.5)
    ap.add_argument("--max-subida-latencia", type=float, default=1.5)
    ap.add_argument("--salida", default=str(AQUI / "results" / "puerta.json"))
    a = ap.parse_args()
    print(f"Midiendo v1={a.v1} …", flush=True); v1 = medir(a.v1, a.corridas, a.proveedor)
    print(f"Midiendo v2={a.v2} …", flush=True); v2 = medir(a.v2, a.corridas, a.proveedor)
    razones = evaluar_puerta(v1, v2, a.max_caida_exito, a.max_subida_costo, a.max_subida_latencia)
    print(f"\n{'':18s}{'v1: ' + a.v1:>22s}{'v2: ' + a.v2:>22s}")
    for k, fmt in (("exito", "{:.2f}"), ("prohibidas", "{}"), ("guardrails", "{}"), ("costo_total", "${:.4f}"), ("latencia_p50", "{:.1f}s"), ("tokens", "{:.0f}"), ("errores", "{}")):
        print(f"{k:18s}{fmt.format(v1[k]):>22s}{fmt.format(v2[k]):>22s}")
    print("\nPUERTA:", "BLOQUEADA" if razones else "PASA")
    for r in razones:
        print("  -", r)
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(a.salida).write_text(json.dumps({"v1": v1, "v2": v2, "razones": razones, "umbrales": {"max_caida_exito": a.max_caida_exito, "max_subida_costo": a.max_subida_costo, "max_subida_latencia": a.max_subida_latencia}}, ensure_ascii=False, indent=1))
    sys.exit(1 if razones else 0)


if __name__ == "__main__":
    main()
