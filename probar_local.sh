#!/usr/bin/env bash
# Comprueba que la VM llega al servidor de LM Studio y lista los modelos cargados.
cd "$(dirname "$0")"
if [ -f .env ]; then set -a; . ./.env; set +a; fi
URL="${LOCAL_LLM_BASE_URL:-http://10.0.2.2:1234/v1}"
echo "Probando $URL/models ..."
curl -s --max-time 10 "$URL/models" | python3 -m json.tool || echo "Sin respuesta: revisa que LM Studio sirva en la red local y el cortafuegos de Windows."
