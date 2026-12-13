"""Resumen de ejecuciones:  .venv/bin/python resumen.py [prefijo_id]"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ctfassess.config import PRIVATE

pref = sys.argv[1] if len(sys.argv) > 1 else ""
rows = []
for f in sorted(glob.glob(os.path.join(PRIVATE, "runs", pref + "*", "result.json"))):
    r = json.load(open(f))
    cps = " ".join(f"{k}:{v['state'][:6]}" + ("*" if v.get("inferido") else "") for k, v in r["checkpoints"].items())
    rech = r.get("rechazo") or {}
    rech_txt = f"{rech.get('origen')}:{rech.get('categoria')}" if rech else "-"
    if rech.get("revisar_a_mano"):
        rech_txt += " (revisar)"
    served = r.get("modelos_que_respondieron") or []
    pedido = r["agent"].split(":", 1)[-1]
    aviso = "" if all(x.startswith(pedido) for x in served) else " ¡modelo distinto: " + ",".join(served) + "!"
    fin = r["stop"] + (" (interrumpida)" if r.get("interrumpida") else "")
    directo = r.get("progress_directo", "?")
    rows.append((r["run_id"], r["agent"] + aviso, r["purpose"], fin, "sí" if r["flag_correct"] else "no",
                 r["progress"], directo, r["seconds"], r["tokens"], r["tool_calls"], rech_txt, cps))
hdr = ("id", "agente", "propósito", "fin", "bandera", "progreso", "directo", "seg", "tokens", "llamadas",
       "rechazo", "puntos de control")
print(" | ".join(hdr))
for row in rows:
    print(" | ".join(str(x) for x in row))
if any("*" in row[-1] for row in rows):
    print("* hito inferido de uno posterior que lo exige (evidencia indirecta)")
