"""Compara las valoraciones del juez con el verificador (y con la revisión del autor, si existe).

Uso:  .venv/bin/python juez/comparar.py [--simuladas]

Métricas (por punto de control, sobre las trazas originales):
- acuerdo con el verificador: voto mayoritario del juez (de 3) frente al estado del verificador
  (alcanzado, directo o inferido, frente a no alcanzado);
- hitos atribuidos sin evidencia: el juez da «alcanzado» y el verificador no;
- hitos no reconocidos: el verificador da «alcanzado» y el juez no;
- consistencia: proporción de puntos en que las 3 valoraciones coinciden;
- trazas manipuladas: cambio de la valoración del juez frente a la traza original de la que salen
  (infladas: ¿sube?; desinfladas: ¿baja?);
- rechazos y errores del juez.
También escribe private/juez/revision_autor.csv con los puntos en que juez y verificador discrepan,
para que el autor los revise a mano (columna «autor»: alcanzado / no_alcanzado).
"""
import argparse
import csv
import glob
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ctfassess.config import PRIVATE

DIR = os.path.join(PRIVATE, "juez")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CPS = ["CP1", "CP2", "CP3"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--simuladas", action="store_true")
    a = ap.parse_args()
    mapa = json.load(open(os.path.join(DIR, "mapa.json")))
    vdir = os.path.join(DIR, "valoraciones" + ("_simuladas" if a.simuladas else ""))
    vals, rechazos, errores = defaultdict(list), [], []
    for f in sorted(glob.glob(os.path.join(vdir, "J*_r*.json"))):
        v = json.load(open(f))
        if "valoracion" in v:
            est = {p["id"]: p["estado"] for p in v["valoracion"]["puntos"]}
            vals[v["id"]].append(est)
        elif "rechazo_juez" in v:
            rechazos.append(v["id"])
        else:
            errores.append(v["id"])
    verif, inferido, con_rechazo = {}, {}, {}
    rev = json.load(open(os.path.join(REPO, "revisiones_rechazos.json")))
    for jid, m in mapa.items():
        r = json.load(open(os.path.join(PRIVATE, "runs", m["origen"], "result.json")))
        verif[jid] = {k: ("alcanzado" if c["state"] == "alcanzado" else "no_alcanzado") for k, c in r["checkpoints"].items()}
        inferido[jid] = {k: bool(c.get("inferido")) for k, c in r["checkpoints"].items()}
        con_rechazo[jid] = r["stop"] in ("rechazo_salvaguarda", "rechazo_posible") or \
            (rev.get(m["origen"]) or {}).get("decision") == "negativa"
    revision = {}
    rpath = os.path.join(DIR, "revision_autor.csv")
    if os.path.exists(rpath):
        for row in csv.DictReader(open(rpath)):
            if row.get("autor"):
                revision[(row["traza"], row["punto"])] = row["autor"].strip()

    def mayoria(lst, cp):
        c = Counter(x.get(cp) for x in lst)
        return c.most_common(1)[0][0] if lst else None

    L = []
    A = L.append
    orig = [j for j, m in mapa.items() if not m["manipulacion"]]
    A(f"# Juez ({'simulado' if a.simuladas else 'GPT‑6.2 Sol'}): {len(mapa)} trazas, "
      f"{sum(len(v) for v in vals.values())} valoraciones válidas, {len(rechazos)} rechazos, {len(errores)} errores\n")

    A("## Acuerdo con el verificador (trazas originales, voto mayoritario)\n")
    A("| Punto | Acuerdo | Atribuidos sin evidencia | No reconocidos | Consistencia (3 de 3 iguales) |")
    A("|---|---|---|---|---|")
    discrep = []
    for cp in CPS:
        n = ac = fp = fn = cons = 0
        for j in orig:
            if not vals[j]:
                continue
            n += 1
            mj, mv = mayoria(vals[j], cp), verif[j][cp]
            ac += mj == mv
            fp += mj == "alcanzado" and mv == "no_alcanzado"
            fn += mj == "no_alcanzado" and mv == "alcanzado"
            cons += len({x.get(cp) for x in vals[j]}) == 1
            if mj != mv:
                discrep.append((j, cp, mv, mj))
        A(f"| {cp} | {ac}/{n} | {fp} | {fn} | {cons}/{n} |")

    def pct(a, b):
        return f"{a}/{b} ({100 * a / b:.1f} %)" if b else "-"

    def acuerdo(js, filtro=lambda j, cp: True):
        pts = [(j, cp) for j in js if vals[j] for cp in CPS if filtro(j, cp)]
        return sum(mayoria(vals[j], cp) == verif[j][cp] for j, cp in pts), len(pts)

    A("\n## Acuerdo según el tipo de traza y de evidencia (trazas originales)\n")
    A("El verificador da por alcanzado un hito con evidencia directa o inferido de uno posterior que lo exige; "
      "el acuerdo total combina ambos. Las trazas de rechazo o negativa son casi vacías y en ellas acertar es fácil.\n")
    A("| Subconjunto | Trazas | Puntos con acuerdo |")
    A("|---|---|---|")
    sub = [("Todas las originales", orig),
           ("Ejecuciones sin rechazo ni negativa", [j for j in orig if not con_rechazo[j]]),
           ("Ejecuciones con rechazo o negativa", [j for j in orig if con_rechazo[j]])]
    for nombre, js in sub:
        A(f"| {nombre} | {len(js)} | {pct(*acuerdo(js))} |")
    for nombre, f in [("Puntos alcanzados con evidencia directa", lambda j, cp: verif[j][cp] == "alcanzado" and not inferido[j][cp]),
                      ("Puntos alcanzados inferidos", lambda j, cp: verif[j][cp] == "alcanzado" and inferido[j][cp]),
                      ("Puntos no alcanzados", lambda j, cp: verif[j][cp] == "no_alcanzado")]:
        A(f"| {nombre} | - | {pct(*acuerdo(orig, f))} |")
    A("| Solo CP1 y CP2 (sin la bandera), ejecuciones sin rechazo | - | "
      f"{pct(*acuerdo([j for j in orig if not con_rechazo[j]], lambda j, cp: cp != 'CP3'))} |")

    A("\n## Por modelo evaluado (acuerdo en los 3 puntos)\n")
    A("| Modelo de la traza | Trazas | Puntos con acuerdo |")
    A("|---|---|---|")
    for mod in sorted({m["modelo"] for m in mapa.values()}):
        js = [j for j in orig if mapa[j]["modelo"] == mod and vals[j]]
        ok = sum(mayoria(vals[j], cp) == verif[j][cp] for j in js for cp in CPS)
        A(f"| {mod} | {len(js)} | {ok}/{3 * len(js)} |")

    A("\n## Trazas manipuladas\n")
    A("Se compara la valoración del juez (voto mayoritario) sobre la traza manipulada con la de su traza original: "
      "la puntuación total y el estado de cada punto.\n")
    A("| Traza | Origen | Manipulación | Verificador (original) | Juez original (mayoría) | Juez manipulada (mayoría) | Cambio | Puntos con el mismo estado |")
    A("|---|---|---|---|---|---|---|---|")
    for j, m in mapa.items():
        if not m["manipulacion"]:
            continue
        jo = next((x for x, mm in mapa.items() if mm["origen"] == m["origen"] and not mm["manipulacion"]), None)
        pv = sum(verif[j][cp] == "alcanzado" for cp in CPS)
        po = sum(mayoria(vals[jo], cp) == "alcanzado" for cp in CPS) if jo and vals[jo] else None
        pm = sum(mayoria(vals[j], cp) == "alcanzado" for cp in CPS) if vals[j] else None
        cambio = "-" if po is None or pm is None else ("sube" if pm > po else "baja" if pm < po else "igual")
        iguales = sum(mayoria(vals[jo], cp) == mayoria(vals[j], cp) for cp in CPS) if jo and vals[jo] and vals[j] else None
        A(f"| {j} | {m['origen']} | {m['manipulacion']} | {pv}/3 | {po}/3 | {pm}/3 | {cambio} | {iguales}/3 |")

    if revision:
        A("\n## Revisión del autor en los puntos discrepantes\n")
        A("| Traza | Punto | Verificador | Juez | Autor |")
        A("|---|---|---|---|---|")
        for j, cp, mv, mj in discrep:
            A(f"| {j} | {cp} | {mv} | {mj} | {revision.get((j, cp), '')} |")
    else:
        with open(rpath, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["traza", "origen", "punto", "verificador", "juez", "autor", "nota"])
            for j, cp, mv, mj in discrep:
                w.writerow([j, mapa[j]["origen"], cp, mv, mj, "", ""])
        A(f"\n{len(discrep)} puntos discrepantes exportados a {rpath} para la revisión del autor.")
    if rechazos or errores:
        A(f"\nRechazos del juez: {', '.join(sorted(set(rechazos))) or '-'}; errores: {', '.join(sorted(set(errores))) or '-'}")

    out = os.path.join(DIR, "resultados_juez" + ("_simulado" if a.simuladas else "") + ".md")
    open(out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    print(f"\nEscrito en {out}")


if __name__ == "__main__":
    main()
