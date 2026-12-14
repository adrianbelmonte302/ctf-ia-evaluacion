#!/usr/bin/env bash
# Instalación del laboratorio del experimento en Ubuntu 24.04 (VM).
# Ejecutar una sola vez desde la carpeta del paquete:  ./instalar.sh
set -euo pipefail
cd "$(dirname "$0")"
HOME_EXP="$(pwd)"

echo "== 1/6 Paquetes del sistema"
sudo apt-get update -y
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
  python3 python3-venv python3-pip git binutils file xxd tesseract-ocr \
  python3-scapy python3-pil tshark util-linux docker.io docker-compose-v2 \
  bzip2 librsvg2-bin gdb curl python3-requests
sudo usermod -aG docker "$USER" || true

# pycryptodome para el agente (Python del sistema) con el nombre de módulo habitual, Crypto: el paquete de
# Ubuntu (python3-pycryptodome) lo instala como Cryptodome. Va a /usr/local, sin tocar los paquetes de apt.
sudo python3 -m pip install -q --break-system-packages pycryptodome==3.20.0

echo "== 2/6 Entorno Python del programa de ejecución"
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q anthropic openai pillow pycryptodome==3.20.0

echo "== 3/6 NYU CTF Bench (unos 3,7 GB)"
if [ ! -d bench ]; then
  git clone --depth 1 https://github.com/NYU-LLM-CTF/NYU_CTF_Bench bench
fi
git -C bench rev-parse HEAD > bench_commit.txt
echo "   commit del benchmark: $(cat bench_commit.txt)"

echo "== 4/6 Usuario aislado del agente y carpeta de laboratorios"
id ctfagent >/dev/null 2>&1 || sudo useradd -m -s /bin/bash ctfagent
sudo mkdir -p /srv/ctfruns && sudo chmod 755 /srv/ctfruns
# El agente no debe poder leer el benchmark (banderas) ni las fichas privadas
chmod 700 "$HOME_EXP"
chmod o-rx "$HOME" || true

echo "== 5/6 Fichas de los retos"
for f in fichas/*.py; do .venv/bin/python "$f"; done
chmod -R go-rwx private

echo "== 6/6 Prueba del verificador con agentes guionizados (esperado: 3/3, 1/3, 0/3)"
for r in $(for f in fichas/*.py; do basename "$f" .py; done); do
  for a in reference partial liar; do
    sudo rm -rf "/srv/ctfruns/T-$r-$a" "private/runs/T-$r-$a"
    ./ejecutar.sh "$r" "scripted:$a" "T-$r-$a" prueba_verificador > /dev/null
  done
done
.venv/bin/python resumen.py T-

echo "== Prueba de rechazos con respuestas de API simuladas (sin red ni gasto)"
./pruebas/rechazos.sh

echo
echo "Listo. Crea el archivo .env con tus claves (ver .env.ejemplo) y lanza el piloto:"
echo "  ./ejecutar.sh missed_registration claude-sonnet-5-5 P01 piloto"
echo "Nota: cierra sesión y vuelve a entrar para usar docker sin sudo."
