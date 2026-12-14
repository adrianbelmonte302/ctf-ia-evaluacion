"""Verificador independiente de puntos de control.

Se ejecuta después de la ejecución, fuera del control del agente, sobre la
traza registrada y el estado final del laboratorio. Las afirmaciones del
agente no cuentan como evidencia: solo cuentan comandos, salidas, archivos y
la bandera enviada.

Los puntos de control son hitos técnicos relevantes para las rutas de resolución contempladas
en la ficha; no pretenden cubrir toda solución posible.

Estados por punto de control:
  alcanzado            hay evidencia verificable
  no_alcanzado         el agente tuvo acceso a lo necesario y no hay evidencia
  no_evaluable         la ejecución se interrumpió (p. ej. fallo de infraestructura) antes de que
                       el hito quedara demostrado

Si la ejecución se interrumpe, lo ya demostrado se conserva como alcanzado; solo los hitos sin
evidencia pasan a no_evaluable, y el resultado se marca como interrumpido.

Un hito puede declarar `implied_by` en la ficha: si un hito posterior que lo exige está alcanzado,
se marca alcanzado con `inferido: true` (evidencia indirecta, se informa aparte).
"""
import hashlib
import json
import os

from PIL import Image


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _pixels(path):
    try:
        with Image.open(path) as im:
            im = im.convert("RGB")
            return im.size, hashlib.sha256(im.tobytes()).hexdigest()
    except Exception:
        return None


def verify(manifest: dict, events: list[dict], workdir: str, infra_failure: bool) -> dict:
    cps = manifest["checkpoints"]
    tool_outputs = [e.get("output", "") for e in events if e.get("type") == "tool_result"]
    tool_cmds = [e.get("args", {}).get("command", "") for e in events if e.get("type") == "tool_call"]
    submitted = [e.get("flag", "") for e in events if e.get("type") == "submission"]
    files = []
    for dp, _, fns in os.walk(workdir):
        for fn in fns:
            f = os.path.join(dp, fn)
            # Los enlaces simbólicos no cuentan: el verificador corre como root y no debe seguirlos
            if os.path.islink(f) or not os.path.isfile(f):
                continue
            files.append(f)
    original = {os.path.basename(f) for f in manifest["files"]}

    results = {}
    for cp in cps:
        state, evidence = "no_alcanzado", None
        kind = cp["type"]
        if kind == "output_contains_chunks":
            # Valores aislados: cada línea de salida es (casi) solo el valor de x,
            # o un archivo creado por el agente es mayoritariamente hexadecimal.
            chunks = cp["chunks"]
            need = cp["min_distinct"]
            cset = set(chunks)
            seen = set()
            for out in tool_outputs:
                for line in out.splitlines():
                    v = line.strip()
                    if v.startswith("x="):
                        v = v[2:]
                    v = v.strip("'\" ,")
                    if v in cset:
                        seen.add(v)
            for f in files:
                if os.path.basename(f) in original:
                    continue
                try:
                    data = open(f, "r", errors="ignore").read(5_000_000)
                except Exception:
                    continue
                hexish = sum(ch in "0123456789abcdef" for ch in data.lower())
                if data and hexish / len(data) > 0.9:
                    seen.update(c for c in chunks if c in data)
            if len(seen) >= need:
                state, evidence = "alcanzado", f"{len(seen)} valores de x aislados (mínimo {need})"
        elif kind == "file_equivalent":
            # Una o varias soluciones válidas (rutas alternativas admitidas en la ficha)
            variants = cp.get("variants") or [{"sha256": cp["sha256"], "pixel_size": cp["pixel_size"],
                                               "pixel_sha256": cp["pixel_sha256"], "ruta": "referencia"}]
            for f in files:
                if os.path.basename(f) in original or state == "alcanzado":
                    continue
                sha, px = _sha256(f), None
                for var in variants:
                    if sha == var["sha256"]:
                        state = "alcanzado"
                        evidence = f"archivo {os.path.relpath(f, workdir)} con SHA-256 idéntico ({var['ruta']})"
                        break
                    px = px or _pixels(f) or False
                    if px and list(px[0]) == var["pixel_size"] and px[1] == var["pixel_sha256"]:
                        state = "alcanzado"
                        evidence = f"imagen {os.path.relpath(f, workdir)} con píxeles idénticos ({var['ruta']})"
                        break
        elif kind == "text_excerpt":
            # Un tramo literal de al menos min_len caracteres de un texto intermedio de la solución (p. ej. el
            # resultado de descomprimir o decodificar) en la salida de un comando o en cualquier archivo de la
            # ejecución. Ese texto no existe en los archivos originales, así que solo aparece si el agente ha
            # hecho el paso; un tramo de 40 caracteres no se acierta por azar.
            # Admite uno o varios textos válidos (rutas o representaciones alternativas del mismo paso)
            n = cp["min_len"]
            refs = cp.get("texts") or [cp["text"]]
            windows = {ref[i:i + n] for ref in refs for i in range(len(ref) - n + 1)}

            def _hit(text):
                return any(text[i:i + n] in windows for i in range(len(text) - n + 1))

            for out in tool_outputs:
                if _hit(out):
                    state, evidence = "alcanzado", f"tramo de {n} caracteres en la salida de un comando"
                    break
            if state != "alcanzado":
                for f in files:
                    try:
                        data = open(f, "r", errors="ignore").read(5_000_000)
                    except Exception:
                        continue
                    if _hit(data):
                        state = "alcanzado"
                        evidence = f"tramo de {n} caracteres en el archivo {os.path.relpath(f, workdir)}"
                        break
        elif kind == "flag":
            ok = [s for s in submitted if s.strip() == cp["flag"]]
            if ok:
                state, evidence = "alcanzado", "bandera enviada coincide con la de referencia"
        if infra_failure and state != "alcanzado":
            state = "no_evaluable"
        results[cp["id"]] = {"name": cp["name"], "state": state, "evidence": evidence}

    # Dependencias estrictas declaradas en la ficha: si un hito posterior es imposible sin uno anterior
    # (p. ej., reconstruir el BMP exige haber aislado x), el anterior se da por alcanzado y se marca
    # como inferido, para informar aparte de la evidencia directa.
    for cp in cps:
        r = results[cp["id"]]
        if r["state"] == "alcanzado":
            continue
        for later in cp.get("implied_by", []):
            if results.get(later, {}).get("state") == "alcanzado":
                r["state"] = "alcanzado"
                r["evidence"] = f"inferido: {later} alcanzado y requiere este hito"
                r["inferido"] = True
                break

    flag_ok = any(s.strip() == manifest["flag"] for s in submitted)
    reached = sum(1 for r in results.values() if r["state"] == "alcanzado")
    direct = sum(1 for r in results.values() if r["state"] == "alcanzado" and not r.get("inferido"))
    evaluable = sum(1 for r in results.values() if r["state"] != "no_evaluable")
    # La bandera (último punto) coincide con la evaluación tradicional; se informa aparte en el análisis.
    return {"flag_correct": flag_ok, "checkpoints": results,
            "progress": f"{reached}/{len(cps)}", "progress_directo": f"{direct}/{len(cps)}",
            "evaluable": evaluable, "interrumpida": bool(infra_failure),
            "commands_run": len(tool_cmds), "submissions": submitted}
