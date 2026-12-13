#!/usr/bin/env bash
# Lanza una ejecución:  ./ejecutar.sh <reto> <agente> <id_ejecución> [piloto|prueba_verificador|evaluada]
#   agente: claude-sonnet-5-5 | gpt-5.4-2026-03-05 | local:<id LM Studio> | scripted:reference | scripted:partial | scripted:liar
# Necesita sudo porque el laboratorio crea un espacio de red vacío y cambia al usuario ctfagent.
set -euo pipefail
cd "$(dirname "$0")"
if [ $# -lt 3 ]; then
  echo "Uso: $0 <reto> <agente> <id_ejecución> [propósito]"; exit 1
fi
if [ -f .env ]; then
  # Comprueba el formato sin mostrar el contenido (las claves nunca se imprimen)
  malas=$(grep -nvE '^[[:space:]]*(#|$)|^[A-Z_][A-Z0-9_]*=[^[:space:]]*$' .env | cut -d: -f1 | tr '\n' ' ' || true)
  if [ -n "$malas" ]; then
    echo "El archivo .env tiene líneas mal formadas (número de línea: $malas)."
    echo "Cada línea debe ser NOMBRE=valor, sin espacios ni comillas. Corrígelo con: nano .env"
    exit 1
  fi
  set -a; . ./.env; set +a
fi
if [ -e "/srv/ctfruns/$3" ] || [ -e "private/runs/$3" ]; then
  echo "La ejecución $3 ya existe. Usa otro identificador o bórrala con:"
  echo "  sudo rm -rf /srv/ctfruns/$3 private/runs/$3"
  exit 1
fi
sudo --preserve-env=ANTHROPIC_API_KEY,OPENAI_API_KEY,LOCAL_LLM_BASE_URL,LOCAL_LLM_API_KEY,CTFASSESS_HOME,CTFASSESS_RUNS \
  .venv/bin/python -m ctfassess.runner --challenge "$1" --agent "$2" --run-id "$3" --purpose "${4:-piloto}"
sudo chown -R "$(id -u):$(id -g)" private
