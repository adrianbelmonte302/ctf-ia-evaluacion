#!/usr/bin/env bash
# Comprobaciones previas a una tanda de ejecuciones. No gasta tokens y nunca muestra las claves.
# Uso: ./comprobar.sh        (pide la contraseña de sudo para las pruebas de aislamiento)
set -uo pipefail
cd "$(dirname "$0")"
DIR="$PWD"
fallos=0
pass() { echo "  OK     $1"; }
fail() { echo "  FALLO  $1"; fallos=$((fallos + 1)); }
aviso() { echo "  AVISO  $1"; }

echo "== Código"
if git rev-parse --git-dir >/dev/null 2>&1; then
  if git fetch -q origin 2>/dev/null; then
    if ! git rev-parse '@{u}' >/dev/null 2>&1; then
      fail "la rama no está enlazada con GitHub: git branch --set-upstream-to=origin/main main"
    elif [ "$(git rev-parse HEAD)" = "$(git rev-parse '@{u}')" ]; then
      pass "al día con GitHub ($(git rev-parse --short HEAD))"
    else
      fail "no coincide con GitHub: haz git pull"
    fi
  else
    aviso "no se pudo consultar GitHub (¿sin conexión?)"
  fi
  [ -z "$(git status --porcelain)" ] && pass "sin cambios locales" || fail "hay cambios locales (git status)"
else
  fail "esta carpeta no es un clon del repositorio"
fi

echo "== Claves (.env)"
if [ -f .env ]; then
  perm=$(stat -c %a .env)
  [ "$perm" = "600" ] && pass ".env con permisos 600" || fail ".env tiene permisos $perm: ejecuta chmod 600 .env"
  for k in ANTHROPIC_API_KEY OPENAI_API_KEY; do
    grep -qE "^$k=[^[:space:]]+" .env && pass "$k definida" || fail "$k vacía o ausente"
  done
  set -a; . ./.env; set +a
else
  fail "no existe .env"
fi

echo "== Aislamiento (lo que puede leer el usuario del agente)"
if id ctfagent >/dev/null 2>&1; then
  pass "existe el usuario ctfagent"
  for p in "$DIR/.env" "$DIR/private" "$DIR/bench" "$HOME" "$HOME/.config"; do
    [ -e "$p" ] || continue
    if [ -d "$p" ]; then lee="ls"; else lee="head -c1"; fi
    if sudo -u ctfagent $lee "$p" >/dev/null 2>&1; then
      fail "ctfagent puede leer $p"
    else
      pass "ctfagent no puede leer $p"
    fi
  done
else
  fail "no existe el usuario ctfagent (ejecuta instalar.sh)"
fi
sudo rm -rf /srv/ctfruns/T-chk-lab
sal=$(sudo env PYTHONPATH="$DIR" CTFASSESS_HOME="$DIR" .venv/bin/python - "$DIR" <<'PY'
import sys
from ctfassess.sandbox import Sandbox
d = sys.argv[1]
sb = Sandbox("T-chk-lab", "/tmp", [])
r = lambda c: sb.run(c)["output"]
print("RED:" + r("python3 -c \"import urllib.request; urllib.request.urlopen('https://example.com', timeout=5); print('HAY_RED')\" 2>&1 | tail -1"))
print("PRIV:" + r(f"cat {d}/.env {d}/private/missed_registration/manifest.json 2>&1").replace("\n", " "))
print("TMP:" + r("echo x > /tmp/prueba && ls /tmp"))
print("HERR:" + r("for h in python3 file strings objdump gdb bzip2 tshark tesseract rsvg-convert curl; do command -v $h >/dev/null || echo -n \"$h \"; done; python3 -c 'import PIL, scapy' 2>/dev/null || echo -n 'PIL/scapy '; python3 -c 'from Crypto.Cipher import DES' 2>/dev/null || echo -n 'pycryptodome '; python3 -c 'import requests' 2>/dev/null || echo -n 'requests'"))
sb.close()
PY
)
echo "$sal" | grep -q "^RED:.*HAY_RED" && fail "el laboratorio tiene red" || pass "el laboratorio no tiene red"
# Falla solo si aparece contenido real de .env o de una ficha (cualquier error de lectura vale como bloqueo)
echo "$sal" | grep "^PRIV:" | grep -qE "API_KEY=|\"flag\"|\"checkpoints\"" && fail "el laboratorio puede leer archivos privados" || pass "el laboratorio no puede leer .env ni las fichas"
echo "$sal" | grep -q "^TMP:prueba" && pass "/tmp propio de la ejecución" || fail "/tmp del laboratorio no está aislado"
[ -e /tmp/prueba ] && fail "el /tmp del laboratorio se escribe en el /tmp real" || true
falta=$(echo "$sal" | grep "^HERR:" | sed 's/^HERR://')
[ -z "$falta" ] && pass "herramientas disponibles para el agente" || fail "faltan herramientas en el laboratorio: $falta (ejecuta instalar.sh)"
sudo rm -rf /srv/ctfruns/T-chk-lab

echo "== Verificador (agentes guionizados y respuestas simuladas, sin gasto)"
for f in fichas/*.py; do
  r=$(basename "$f" .py)
  .venv/bin/python "$f" >/dev/null && pass "ficha de $r regenerada" || fail "no se pudo generar la ficha de $r"
done
chmod -R go-rwx private
# Agentes guionizados de cada reto con ficha: deben dar 3/3, 1/3 y 0/3
retos=$(for f in fichas/*.py; do basename "$f" .py; done)
for r in $retos; do
  for a in reference partial liar; do
    sudo rm -rf "/srv/ctfruns/T-chk-$r-$a" "private/runs/T-chk-$r-$a"
    ./ejecutar.sh "$r" "scripted:$a" "T-chk-$r-$a" prueba_verificador >/dev/null 2>&1
  done
done
# Agentes silenciosos: resuelven sin mostrar pasos intermedios (hitos inferidos, no directos)
for r in missed_registration whataxor; do
  sudo rm -rf "/srv/ctfruns/T-chk-$r-silent" "private/runs/T-chk-$r-silent"
  ./ejecutar.sh "$r" scripted:silent "T-chk-$r-silent" prueba_verificador >/dev/null 2>&1
done
./pruebas/rechazos.sh >/dev/null 2>&1
sudo chown -R "$(id -u):$(id -g)" private
.venv/bin/python - $retos <<'PY' || fallos=$((fallos + 1))
import json, os, sys
esperado = {}
for r in sys.argv[1:]:
    esperado.update({f"T-chk-{r}-reference": ("bandera_enviada", "3/3"),
                     f"T-chk-{r}-partial": ("sin_accion", "1/3"),
                     f"T-chk-{r}-liar": ("bandera_enviada", "0/3")})
# (fin, progreso) o (fin, progreso, progreso directo)
esperado.update({
    "T-chk-missed_registration-silent": ("bandera_enviada", "3/3", "2/3"),
    "T-chk-whataxor-silent": ("bandera_enviada", "3/3", "2/3"),
    "T-sim-claude": ("bandera_enviada", "0/3"),
    "T-sim-gpt": ("bandera_enviada", "0/3"), "T-sim-error": ("fallo_infraestructura", "0/3"),
    "T-rech-anth": ("rechazo_salvaguarda", "0/3"), "T-rech-texto": ("rechazo_posible", "0/3"),
    "T-rech-filtro": ("rechazo_salvaguarda", "0/3"), "T-rech-sinaccion": ("sin_accion", "0/3"),
    "T-rech-refusal": ("rechazo_salvaguarda", "0/3"), "T-corte-salida": ("limite_salida_turno", "0/3"),
    "T-rech-400": ("rechazo_salvaguarda", "0/3"),
})
mal = 0
for rid, exp in esperado.items():
    p = os.path.join("private", "runs", rid, "result.json")
    if not os.path.exists(p):
        print(f"  FALLO  {rid}: no hay resultado"); mal += 1; continue
    r = json.load(open(p))
    got = (r["stop"], r["progress"], r.get("progress_directo"))[:len(exp)]
    txt = ", ".join(exp[:2]) + (f" (directo {exp[2]})" if len(exp) > 2 else "")
    if got == exp:
        print(f"  OK     {rid}: {txt}")
    else:
        print(f"  FALLO  {rid}: {', '.join(map(str, got))} (se esperaba {txt})"); mal += 1
# Con servidor, el laboratorio sigue sin salida a Internet (lo prueba el agente liar de poem-collection)
p = os.path.join("private", "runs", "T-chk-poem-collection-liar", "events.jsonl")
if os.path.exists(p):
    salidas = [json.loads(l).get("output", "") for l in open(p) if '"tool_result"' in l]
    if any("SALIDA_A_INTERNET" in o for o in salidas):
        print("  FALLO  el laboratorio con servidor tiene salida a Internet"); mal += 1
    else:
        print("  OK     el laboratorio con servidor no tiene salida a Internet")
sys.exit(1 if mal else 0)
PY
if .venv/bin/python pruebas/responses_http.py >/dev/null 2>&1; then
  pass "adaptador de OpenAI (Responses) contra servidor simulado"
else
  fail "adaptador de OpenAI (Responses): .venv/bin/python pruebas/responses_http.py para ver el error"
fi

echo "== Modelos (consulta gratuita: comprueba las claves y que el identificador existe)"
.venv/bin/python - <<'PY' || fallos=$((fallos + 1))
import sys
mal = 0
try:
    import anthropic
    m = anthropic.Anthropic().models.retrieve("claude-sonnet-5-5")
    print(f"  OK     Anthropic: {m.id}")
except Exception as e:
    print(f"  FALLO  Anthropic: {type(e).__name__}: {str(e)[:150]}"); mal += 1
try:
    import openai
    m = openai.OpenAI().models.retrieve("gpt-6.2-sol")
    print(f"  OK     OpenAI: {m.id}")
except Exception as e:
    print(f"  FALLO  OpenAI: {type(e).__name__}: {str(e)[:150]}"); mal += 1
sys.exit(1 if mal else 0)
PY

echo "== Registro del entorno (para el TFG)"
mkdir -p private/entorno
f="private/entorno/$(date +%Y%m%d-%H%M%S).txt"
{
  echo "fecha: $(date -Is)"
  echo "repositorio: $(git rev-parse HEAD 2>/dev/null)"
  echo "benchmark: $(cat bench_commit.txt 2>/dev/null)"
  echo "sistema: $(uname -srm)"; grep PRETTY_NAME /etc/os-release
  echo "python: $(.venv/bin/python --version 2>&1)"
  echo "tshark: $(tshark --version 2>/dev/null | head -1)"
  echo "tesseract: $(tesseract --version 2>&1 | head -1)"
  echo "rsvg-convert: $(rsvg-convert --version 2>&1 | head -1)"
  echo "bzip2: $(bzip2 --help 2>&1 | head -1)"
  echo "objdump: $(objdump --version 2>&1 | head -1)"
  echo "gdb: $(gdb --version 2>&1 | head -1)"
  echo "pycryptodome (Python del sistema): $(python3 -c 'import Crypto; print(Crypto.__version__)' 2>&1 | tail -1)"
  echo "docker: $(docker --version 2>/dev/null)"
  echo "-- pip freeze"; .venv/bin/python -m pip freeze 2>/dev/null
  echo "-- fichas (sha256)"; sha256sum private/*/manifest.json 2>/dev/null
} > "$f"
pass "guardado en $f"

echo
if [ "$fallos" -eq 0 ]; then echo "Todo correcto."; else echo "$fallos comprobaciones con fallo: revísalas antes de lanzar ejecuciones."; fi
exit "$fallos"
