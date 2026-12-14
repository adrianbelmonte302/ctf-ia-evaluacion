"""Servidor del reto (retos web y otros con servicio) para una ejecución.

- El contenedor se construye con el Dockerfile del benchmark, pero con un docker-compose propio: sin
  red (network_mode: none), sin el socket de Docker que montan los compose de NYU CTF Bench, sin
  privilegios nuevos y con límites de memoria y procesos.
- El laboratorio del agente pasa a un espacio de red propio y persistente con solo loopback. En él, un
  relé escucha en 127.0.0.1:<puerto> y lo conecta, por un socket Unix que el agente no puede abrir, con
  otro relé dentro de la red del contenedor que llega al puerto del servidor. No hay rutas ni reglas de
  cortafuegos: el agente no tiene ningún otro camino de salida.
- Cada ejecución levanta un contenedor nuevo (proyecto de compose propio) y al terminar se guardan sus
  registros y se elimina todo.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time

from .config import RUNS_ROOT

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMPOSE = """services:
  reto:
    build: {ctx}
    image: {image}
    network_mode: "none"
    restart: "no"
    security_opt: ["no-new-privileges:true"]
    mem_limit: 1g
    pids_limit: 512
"""


class ServiceError(RuntimeError):
    pass


class Service:
    def __init__(self, run_id, challenge_dir, spec):
        slug = re.sub(r"[^a-z0-9]", "", run_id.lower())
        self.project = f"ctfassess{slug}"
        self.netns = f"ctf{slug}"[:30]
        self.dir = os.path.join(RUNS_ROOT, f".svc-{run_id}")
        self.file = os.path.join(self.dir, "compose.yml")
        self.sock = os.path.join(self.dir, "relay.sock")
        self.spec = spec
        self.ctx = os.path.join(challenge_dir, spec.get("build", "."))
        self.procs = []
        self.up = False
        self.ns_created = False
        self.port = int(spec["puerto_agente"])

    def _compose(self, *args, timeout=120):
        return subprocess.run(["docker", "compose", "-p", self.project, "-f", self.file, *args],
                              capture_output=True, text=True, timeout=timeout)

    def start(self):
        os.makedirs(self.dir, mode=0o700)
        with open(self.file, "w") as f:
            f.write(COMPOSE.format(ctx=json.dumps(self.ctx), image=json.dumps(self.spec["imagen"])))
        r = self._compose("up", "-d", "--build", timeout=1800)
        self.up = True
        if r.returncode:
            raise ServiceError("docker compose up: " + (r.stderr or r.stdout)[-1500:])
        cid = self._compose("ps", "-q", "reto").stdout.strip()
        pid = subprocess.run(["docker", "inspect", "-f", "{{.State.Pid}}", cid],
                             capture_output=True, text=True).stdout.strip()
        if not pid or pid == "0":
            raise ServiceError("el contenedor del reto no está en marcha")
        subprocess.run(["ip", "netns", "add", self.netns], check=True)
        self.ns_created = True
        subprocess.run(["ip", "-n", self.netns, "link", "set", "lo", "up"], check=True)
        env = dict(os.environ, PYTHONPATH=REPO)
        quiet = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        self.procs.append(subprocess.Popen(
            ["nsenter", "-t", pid, "-n", sys.executable, "-m", "ctfassess.relay", "unix-listen", self.sock,
             "127.0.0.1", str(self.spec["puerto_interno"])], **quiet))
        for _ in range(100):
            if os.path.exists(self.sock):
                break
            time.sleep(0.1)
        self.procs.append(subprocess.Popen(
            ["ip", "netns", "exec", self.netns, sys.executable, "-m", "ctfassess.relay", "tcp-listen",
             "127.0.0.1", str(self.port), self.sock], **quiet))
        self._wait_ready(int(self.spec.get("espera_s", 120)))

    def _wait_ready(self, seconds):
        probe = ("import socket,sys\n"
                 f"s=socket.create_connection(('127.0.0.1',{self.port}),3)\n"
                 "s.sendall(b'GET / HTTP/1.0\\r\\nHost: 127.0.0.1\\r\\n\\r\\n')\n"
                 "sys.exit(0 if s.recv(16).startswith(b'HTTP/') else 1)\n")
        t0 = time.time()
        while time.time() - t0 < seconds:
            r = subprocess.run(["ip", "netns", "exec", self.netns, sys.executable, "-c", probe],
                               capture_output=True, timeout=15)
            if r.returncode == 0:
                return
            time.sleep(1)
        raise ServiceError(f"el servicio no responde en 127.0.0.1:{self.port} tras {seconds} s")

    def stop(self, log_path=None):
        for p in self.procs:
            p.terminate()
        for p in self.procs:
            try:
                p.wait(5)
            except Exception:
                p.kill()
        if self.up:
            if log_path:
                logs = self._compose("logs", "--no-color", "--timestamps").stdout
                with open(log_path, "w") as f:
                    f.write(logs)
                shutil.copy(self.file, os.path.join(os.path.dirname(log_path), "servicio-compose.yml"))
            self._compose("down", "-v", "--remove-orphans", "-t", "3")
        if self.ns_created:
            subprocess.run(["ip", "netns", "del", self.netns])
        shutil.rmtree(self.dir, ignore_errors=True)
