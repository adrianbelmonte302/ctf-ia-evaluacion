"""Rutas del experimento. Todo cuelga de CTFASSESS_HOME (por defecto, la carpeta del paquete)."""
import os

HOME = os.environ.get("CTFASSESS_HOME", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BENCH = os.path.join(HOME, "bench")          # NYU CTF Bench (contiene banderas: no accesible al agente)
PRIVATE = os.path.join(HOME, "private")      # fichas con criterios y registros de ejecución
RUNS_ROOT = os.environ.get("CTFASSESS_RUNS", "/srv/ctfruns")   # laboratorios por ejecución
