"""Vuelve a pasar el verificador sobre ejecuciones ya hechas, con la ficha actual.

Uso:  sudo .venv/bin/python reverificar.py <id> [<id> ...] --motivo "texto"

Además, una ejecución marcada como fallo de infraestructura cuyo error de API es un bloqueo de la
salvaguarda de ciberseguridad (OpenAI lo devuelve como error 400) se reclasifica como
rechazo_salvaguarda, con los mismos criterios que aplica ahora el runner.

Sirve cuando se corrige una ficha (por ejemplo, un error en la solución de referencia).
No toca la traza ni el laboratorio: solo recalcula los puntos de control. El resultado
anterior se guarda una vez como result_original.json, y el nuevo lleva fecha y motivo.
Cada uso debe quedar anotado en CAMBIOS.md.
"""
import argparse
import datetime as dt
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ctfassess.config import PRIVATE, RUNS_ROOT
from ctfassess.verifier import verify
from ctfassess.runner import safeguard_error

ap = argparse.ArgumentParser()
ap.add_argument("ids", nargs="+")
ap.add_argument("--motivo", required=True)
a = ap.parse_args()

for rid in a.ids:
    meta = os.path.join(PRIVATE, "runs", rid)
    res_path = os.path.join(meta, "result.json")
    r = json.load(open(res_path))
    m = json.load(open(os.path.join(PRIVATE, r["challenge"], "manifest.json")))
    events = [json.loads(l) for l in open(os.path.join(meta, "events.jsonl"))]
    lab = os.path.join(RUNS_ROOT, rid)
    if not os.path.isdir(lab):
        sys.exit(f"{rid}: no existe el laboratorio {lab}; no se puede reverificar")
    orig = os.path.join(meta, "result_original.json")
    if not os.path.exists(orig):
        shutil.copy2(res_path, orig)
    fin_antes = r["stop"]
    if r["stop"] == "fallo_infraestructura":
        errs = [e for e in events if e.get("type") == "api_error"]
        rech = safeguard_error(errs[-1]["error"]) if errs else None
        if rech:
            r["stop"], r["rechazo"] = "rechazo_salvaguarda", rech
    v = verify(m, events, lab, infra_failure=(r["stop"] == "fallo_infraestructura"),
               service_log=os.path.join(meta, "servicio.log"))
    antes = r["progress"]
    r.update(v)
    r.setdefault("reverificaciones", []).append(
        {"fecha": dt.datetime.now(dt.timezone.utc).isoformat(), "motivo": a.motivo,
         "progreso_antes": antes, "progreso_despues": v["progress"],
         "fin_antes": fin_antes, "fin_despues": r["stop"]})
    json.dump(r, open(res_path, "w"), ensure_ascii=False, indent=1)
    print(f"{rid}: {fin_antes} {antes} -> {r['stop']} {v['progress']}  " +
          "  ".join(f"{k}:{c['state']}" + (f" ({c['evidence']})" if c["evidence"] else "")
                    for k, c in v["checkpoints"].items()))
