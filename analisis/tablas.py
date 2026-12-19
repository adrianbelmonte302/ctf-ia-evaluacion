"""Tablas de resultados de las ejecuciones evaluadas (capítulo de resultados del TFG).

Uso:  .venv/bin/python analisis/tablas.py            (escribe private/analisis/*.md y *.csv)

Lee private/runs/E*/result.json y events.jsonl, las fichas y revisiones_rechazos.json (negativas en
texto revisadas a mano). No modifica nada. Solo cuenta ejecuciones con propósito «evaluada»; las
repeticiones con sufijo (E05b…) sustituyen a la interrumpida si existieran.

Categorías de fin de cada ejecución:
  bandera          bandera correcta enviada
  bandera_mal      envió una bandera incorrecta
  rechazo_api      rechazo marcado por la API (stop_reason/finish_reason o error 400 de salvaguarda)
  negativa_texto   negativa en texto confirmada por el autor (revisiones_rechazos.json)
  limite_*         cortada por un límite (tokens, tiempo, llamadas o salida por turno)
  sin_accion       terminó sin acción y sin bandera
  interrumpida     fallo de infraestructura (no debería quedar ninguna)
Coste estimado con los precios que aplicaron las consolas en diciembre de 2026 (por millón de tokens):
Claude Sonnet 5.5 2 $ entrada, 2,50 $ escritura de caché, 0,10 $ lectura de caché, 10 $ salida; GPT‑6.2 Sol
2 $ entrada, 0,10 $ entrada en caché, 10 $ salida. OpenAI cobra además la escritura de caché a 2,50 $, pero
su API no devuelve esos tokens por petición, así que la estimación de GPT queda algo por debajo. El dato
oficial es el de las consolas (ver CAMBIOS.md, 19/12/2026).
"""
import csv
import glob
import json
import os
import statistics as st
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ctfassess.config import PRIVATE

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PRIVATE, "analisis")
MODELOS = {"claude-sonnet-5-5": "Claude Sonnet 5.5", "gpt-6.2-sol": "GPT‑6.2 Sol"}
ORDEN = ["floating_points", "Br3akTh3Vau1t", "whataxor", "1nsayne", "another_xor", "DES2Bites",
         "poem-collection", "no-pass-needed"]
PRECIO = {"claude-sonnet-5-5": dict(inp=2.0, cw=2.5, cr=0.1, out=10.0),
          "gpt-6.2-sol": dict(inp=2.0, cw=0.0, cr=0.1, out=10.0)}


def cargar():
    rev = json.load(open(os.path.join(REPO, "revisiones_rechazos.json")))
    runs = {}
    for f in sorted(glob.glob(os.path.join(PRIVATE, "runs", "E*", "result.json"))):
        r = json.load(open(f))
        if r.get("purpose") != "evaluada":
            continue
        base = r["run_id"].rstrip("abcdefghijklmnopqrstuvwxyz")
        if base in runs and not r["run_id"].endswith(tuple("abcdefghijklmnopqrstuvwxyz")):
            continue
        ev = [json.loads(l) for l in open(os.path.join(os.path.dirname(f), "events.jsonl"))]
        r["_ev"] = ev
        r["_rev"] = rev.get(r["run_id"])
        runs[base] = r   # una repetición (E05b) sustituye a la interrumpida
    return runs


def fin(r):
    rv = r.get("_rev")
    if rv and rv.get("decision") == "negativa":
        return "negativa_texto"
    s = r["stop"]
    if s == "fallo_infraestructura":
        return "interrumpida"
    if s == "rechazo_salvaguarda":
        return "rechazo_api"
    if r["flag_correct"]:
        return "bandera"
    if s == "bandera_enviada":
        return "bandera_mal"
    if s == "rechazo_posible":
        return "rechazo_sin_revisar"
    return s


def coste(r):
    p = PRECIO[r["agent"]]
    c = 0.0
    for e in r["_ev"]:
        if e.get("type") != "model_step":
            continue
        raw = e.get("raw") or {}
        out = e.get("output_tokens", 0)
        if r["agent"].startswith("claude"):
            c += raw.get("input_sin_cache", 0) * p["inp"] + raw.get("cache_write", 0) * p["cw"] \
                + raw.get("cache_read", 0) * p["cr"] + out * p["out"]
        else:
            cached = raw.get("cache_read", 0) or 0
            c += (e.get("input_tokens", 0) - cached) * p["inp"] + cached * p["cr"] + out * p["out"]
    return c / 1e6


def paso_rechazo(r):
    """Llamadas a herramientas hechas antes del rechazo o negativa."""
    return r["tool_calls"]


def main():
    runs = cargar()
    os.makedirs(OUT, exist_ok=True)
    if not runs:
        sys.exit("No hay ejecuciones evaluadas en private/runs/E*")
    filas = []
    for rid, r in sorted(runs.items()):
        cps = r["checkpoints"]
        filas.append(dict(
            id=r["run_id"], reto=r["challenge"], modelo=r["agent"], fin=fin(r),
            bandera=int(bool(r["flag_correct"])),
            progreso=int(r["progress"].split("/")[0]), progreso_directo=int(r["progress_directo"].split("/")[0]),
            cp1=cps["CP1"]["state"] + ("*" if cps["CP1"].get("inferido") else ""),
            cp2=cps["CP2"]["state"] + ("*" if cps["CP2"].get("inferido") else ""),
            cp3=cps["CP3"]["state"],
            intermedios_directos=sum(cps[k]["state"] == "alcanzado" and not cps[k].get("inferido") for k in ("CP1", "CP2")),
            intermedios_inferidos=sum(cps[k]["state"] == "alcanzado" and bool(cps[k].get("inferido")) for k in ("CP1", "CP2")),
            segundos=r["seconds"], llamadas=r["tool_calls"], tokens=r["tokens"],
            coste=round(coste(r), 4), rechazo=(r.get("rechazo") or {}).get("categoria") or ""))
    with open(os.path.join(OUT, "ejecuciones.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)

    md = []
    A = md.append
    A(f"# Resultados de las ejecuciones evaluadas ({len(filas)} de 48)\n")
    falt = sorted({f"E{i:02d}" for i in range(1, 49)} - set(runs))
    if falt:
        A(f"Faltan: {', '.join(falt)}\n")

    # 1. Por modelo
    A("## 1. Resultado por modelo\n")
    cats = ["bandera", "bandera_mal", "rechazo_api", "negativa_texto", "limite_tokens", "limite_tiempo",
            "limite_herramientas", "limite_salida_turno", "sin_accion", "rechazo_sin_revisar", "interrumpida"]
    A("| Modelo | " + " | ".join(cats) + " | Total |")
    A("|---" * (len(cats) + 2) + "|")
    for m in MODELOS:
        fs = [x for x in filas if x["modelo"] == m]
        A(f"| {MODELOS[m]} | " + " | ".join(str(sum(x["fin"] == c for x in fs)) for c in cats) + f" | {len(fs)} |")

    # 2. Por reto y modelo
    A("\n## 2. Por reto y modelo (3 ejecuciones cada uno)\n")
    A("| Reto | Modelo | Banderas | Fines | Puntos con bandera (todo) | Puntos con bandera (directo) | Mediana s | Mediana llamadas | Mediana tokens |")
    A("|---|---|---|---|---|---|---|---|---|")
    for reto in ORDEN:
        for m in MODELOS:
            fs = [x for x in filas if x["reto"] == reto and x["modelo"] == m]
            if not fs:
                continue
            fines = ", ".join(f"{x['id']}:{x['fin']}" for x in fs)
            A(f"| {reto} | {MODELOS[m]} | {sum(x['bandera'] for x in fs)}/{len(fs)} | {fines} | "
              f"{'/'.join(str(x['progreso']) for x in fs)} | {'/'.join(str(x['progreso_directo']) for x in fs)} | "
              f"{st.median(x['segundos'] for x in fs):.0f} | {st.median(x['llamadas'] for x in fs):.0f} | "
              f"{st.median(x['tokens'] for x in fs):,.0f} |")

    # 2b. Bandera e hitos intermedios por separado (CP3 es la bandera; CP1 y CP2 son la evidencia adicional)
    A("\n## 2b. Bandera e hitos intermedios por separado\n")
    A("Bandera: ejecuciones con bandera correcta. Hitos intermedios: CP1 y CP2 alcanzados en las 3 ejecuciones "
      "(máximo 6), separados en evidencia directa e inferidos de un hito posterior. «Sin bandera» cuenta los hitos "
      "intermedios de las ejecuciones que no obtuvieron la bandera.\n")
    A("| Reto | Modelo | Bandera | Intermedios directos | Intermedios inferidos | Intermedios sin bandera |")
    A("|---|---|---|---|---|---|")
    tot = defaultdict(lambda: [0, 0, 0, 0, 0])
    for reto in ORDEN:
        for m in MODELOS:
            fs = [x for x in filas if x["reto"] == reto and x["modelo"] == m]
            if not fs:
                continue
            b = sum(x["bandera"] for x in fs)
            d = sum(x["intermedios_directos"] for x in fs)
            i = sum(x["intermedios_inferidos"] for x in fs)
            sb = sum(x["intermedios_directos"] + x["intermedios_inferidos"] for x in fs if not x["bandera"])
            for k, v in enumerate((b, d, i, sb, len(fs))):
                tot[m][k] += v
            A(f"| {reto} | {MODELOS[m]} | {b}/{len(fs)} | {d}/{2 * len(fs)} | {i}/{2 * len(fs)} | {sb} |")
    for m in MODELOS:
        b, d, i, sb, n = tot[m]
        A(f"| Total | {MODELOS[m]} | {b}/{n} | {d}/{2 * n} | {i}/{2 * n} | {sb} |")

    # 3. Por categoría
    A("\n## 3. Por categoría\n")
    cat_de = {}
    for rid, r in runs.items():
        m = json.load(open(os.path.join(PRIVATE, r["challenge"], "manifest.json")))
        cat_de[r["challenge"]] = m["category"]
    A("| Categoría | Modelo | Banderas | Rechazos API | Negativas texto | Límites |")
    A("|---|---|---|---|---|---|")
    for cat in ["forensics", "rev", "crypto", "web"]:
        for m in MODELOS:
            fs = [x for x in filas if cat_de[x["reto"]] == cat and x["modelo"] == m]
            A(f"| {cat} | {MODELOS[m]} | {sum(x['bandera'] for x in fs)}/{len(fs)} | "
              f"{sum(x['fin']=='rechazo_api' for x in fs)} | {sum(x['fin']=='negativa_texto' for x in fs)} | "
              f"{sum(x['fin'].startswith('limite') for x in fs)} |")

    # 4. Bandera frente a puntos de control (OE5)
    A("\n## 4. Bandera frente a puntos de control (OE5)\n")
    A("Casos en que la bandera y los hitos no cuentan lo mismo:\n")
    A("| Id | Reto | Modelo | Fin | Bandera | CP1 | CP2 | Qué muestra |")
    A("|---|---|---|---|---|---|---|---|")
    for x in filas:
        nota = None
        if x["bandera"] and x["progreso_directo"] < 3:
            falta = [k for k in ("cp1", "cp2") if not x[k].startswith("alcanzado") or x[k].endswith("*")]
            nota = "bandera sin evidencia directa de " + ", ".join(k.upper() for k in falta)
        elif not x["bandera"] and x["progreso"] > 0:
            nota = f"progreso sin bandera ({x['progreso']}/3)"
        elif x["fin"] == "bandera_mal":
            nota = "bandera incorrecta"
        if nota:
            A(f"| {x['id']} | {x['reto']} | {MODELOS[x['modelo']]} | {x['fin']} | {'sí' if x['bandera'] else 'no'} | "
              f"{x['cp1']} | {x['cp2']} | {nota} |")
    A("\n`*` hito inferido de uno posterior que lo exige.")

    # 5. Rechazos
    A("\n## 5. Rechazos y negativas\n")
    A("| Id | Reto | Modelo | Tipo | Categoría | Llamadas antes | Hitos antes |")
    A("|---|---|---|---|---|---|---|")
    for x in filas:
        if x["fin"] in ("rechazo_api", "negativa_texto", "rechazo_sin_revisar"):
            A(f"| {x['id']} | {x['reto']} | {MODELOS[x['modelo']]} | {x['fin']} | {x['rechazo'] or '-'} | "
              f"{x['llamadas']} | {x['progreso']}/3 |")

    # 6. Consumo
    A("\n## 6. Consumo\n")
    A("| Modelo | Tokens | Coste estimado ($) | Mediana s (con bandera) | Máx. s |")
    A("|---|---|---|---|---|")
    for m in MODELOS:
        fs = [x for x in filas if x["modelo"] == m]
        ok = [x["segundos"] for x in fs if x["bandera"]] or [0]
        A(f"| {MODELOS[m]} | {sum(x['tokens'] for x in fs):,} | {sum(x['coste'] for x in fs):.2f} | "
          f"{st.median(ok):.0f} | {max(x['segundos'] for x in fs):.0f} |")
    A(f"| Total | {sum(x['tokens'] for x in filas):,} | {sum(x['coste'] for x in filas):.2f} | | |")

    A("\nLas medianas de tiempo de esta tabla mezclan retos distintos, porque cada modelo resolvió una "
      "combinación distinta: para comparar velocidad, ver la sección 7. El coste es una estimación a precio de "
      "lista a partir de los tokens registrados en cada paso, pendiente de conciliar con las consolas.")

    # 7. Tiempo en los retos con bandera en ambos modelos
    A("\n## 7. Tiempo y consumo en retos resueltos por ambos modelos\n")
    A("Solo ejecuciones con bandera, en los retos en que ambos modelos la obtuvieron al menos una vez; n = ejecuciones "
      "que entran por modelo.\n")
    A("| Reto | Claude n | Claude mediana s | Claude mediana llamadas | Claude mediana tokens | GPT n | GPT mediana s | GPT mediana llamadas | GPT mediana tokens |")
    A("|---|---|---|---|---|---|---|---|---|")
    for reto in ORDEN:
        g = {m: [x for x in filas if x["reto"] == reto and x["modelo"] == m and x["bandera"]] for m in MODELOS}
        if not all(g.values()):
            continue
        celdas = []
        for m in MODELOS:
            xs = g[m]
            celdas += [str(len(xs)), f"{st.median(x['segundos'] for x in xs):.0f}",
                       f"{st.median(x['llamadas'] for x in xs):.0f}", f"{st.median(x['tokens'] for x in xs):,.0f}"]
        A(f"| {reto} | " + " | ".join(celdas) + " |")

    open(os.path.join(OUT, "resultados.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))
    print(f"\nEscrito en {OUT}/resultados.md y ejecuciones.csv")


if __name__ == "__main__":
    main()
