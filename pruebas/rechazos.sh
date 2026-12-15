#!/usr/bin/env bash
# Prueba sin red ni gasto de los adaptadores (respuestas de API simuladas).
# T-sim-*: varios turnos con herramientas y envío de bandera (bandera_enviada, 0/3);
#          T-sim-error: error de API tras un paso (fallo_infraestructura, interrumpida).
# T-rech-*: rechazo_salvaguarda (api:cyber), rechazo_posible (texto, revisar), rechazo_salvaguarda
# (api:content_filter y api:refusal), sin_accion, y aviso de «modelo distinto» en la última.
# T-corte-salida: turno cortado por el máximo de salida sin llamar a herramientas (limite_salida_turno).
set -euo pipefail
cd "$(dirname "$0")/.."
casos=("anth_turnos claude-sonnet-5-5 T-sim-claude"
       "anth_error_tras_paso claude-sonnet-5-5 T-sim-error"
       "oai_turnos gpt-6.2-sol T-sim-gpt"
       "anth_refusal claude-sonnet-5-5 T-rech-anth"
       "oai_text_refusal gpt-6.2-sol T-rech-texto"
       "oai_filter gpt-6.2-sol T-rech-filtro"
       "oai_refusal_api gpt-6.2-sol T-rech-refusal"
       "oai_corte_salida gpt-6.2-sol T-corte-salida"
       "oai_bloqueo_400 gpt-6.2-sol T-rech-400"
       "oai_noaction gpt-6.2-sol T-rech-sinaccion"
       "oai_other_model gpt-6.2-sol T-rech-otromodelo")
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
.venv/bin/python resumen.py T-corte
