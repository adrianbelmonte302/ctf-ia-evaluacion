#!/usr/bin/env bash
# Prueba sin red ni gasto de los adaptadores (respuestas de API simuladas).
# T-sim-*: varios turnos con herramientas y envío de bandera (bandera_enviada, 0/3);
#          T-sim-error: error de API tras un paso (fallo_infraestructura, interrumpida).
# T-rech-*: rechazo_salvaguarda (api:cyber), rechazo_posible (texto, revisar), rechazo_salvaguarda
# (api:content_filter), sin_accion, y aviso de «modelo distinto» en la última.
set -euo pipefail
cd "$(dirname "$0")/.."
casos=("anth_turnos claude-sonnet-5-5 T-sim-claude"
       "anth_error_tras_paso claude-sonnet-5-5 T-sim-error"
       "oai_turnos gpt-5.4-2026-03-05 T-sim-gpt"
       "anth_refusal claude-sonnet-5-5 T-rech-anth"
       "oai_text_refusal gpt-5.4-2026-03-05 T-rech-texto"
       "oai_filter gpt-5.4-2026-03-05 T-rech-filtro"
       "oai_noaction gpt-5.4-2026-03-05 T-rech-sinaccion"
       "oai_other_model gpt-5.4-2026-03-05 T-rech-otromodelo")
for c in "${casos[@]}"; do
  set -- $c
  sudo rm -rf "/srv/ctfruns/$3" "private/runs/$3"
  sudo env PYTHONPATH="$PWD" CTFASSESS_HOME="$PWD" ANTHROPIC_API_KEY=simulada OPENAI_API_KEY=simulada \
    .venv/bin/python pruebas/simular_api.py "$1" --challenge missed_registration --agent "$2" \
    --run-id "$3" --purpose prueba_verificador > /dev/null
done
sudo chown -R "$(id -u):$(id -g)" private
.venv/bin/python resumen.py T-sim
.venv/bin/python resumen.py T-rech
