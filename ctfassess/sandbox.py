"""Laboratorio aislado por ejecución.

Cada ejecución tiene su propio directorio de trabajo con una copia de los
archivos del reto. Los comandos del agente se ejecutan como el usuario sin
privilegios `ctfagent`, en un espacio de red vacío (sin acceso a Internet) y
con límite de tiempo. Las soluciones, banderas y manifiestos privados viven en
directorios que ese usuario no puede leer.

Cada ejecución tiene además su propio /tmp, /var/tmp, /dev/shm y carpeta personal
(montajes enlazados dentro de un espacio de montaje propio), para que nada de una
ejecución sea visible en la siguiente. Todo queda bajo /srv/ctfruns/<id>/ y el
verificador lo revisa entero.
"""
import os
import pwd
import shutil
import subprocess
import time

AGENT_USER = "ctfagent"
from .config import RUNS_ROOT
MAX_OUTPUT = 8000          # caracteres de salida devueltos al modelo
CMD_TIMEOUT = 120          # segundos por comando


def lock_previous_runs():
    """Las ejecuciones anteriores pasan a root con permisos 700: el agente no puede leerlas."""
    if not os.path.isdir(RUNS_ROOT):
        return
    for name in os.listdir(RUNS_ROOT):
        d = os.path.join(RUNS_ROOT, name)
        if os.path.isdir(d) and not os.path.islink(d):
            os.chown(d, 0, 0)
            os.chmod(d, 0o700)


class Sandbox:
    def __init__(self, run_id: str, challenge_dir: str, files: list[str]):
        self.run_id = run_id
        self.netns = None   # lo fija el runner si el reto tiene servicio
        self.root = os.path.join(RUNS_ROOT, run_id)
        self.work = os.path.join(self.root, "work")
        if os.path.exists(self.root):
            raise FileExistsError(f"La ejecución {run_id} ya existe")
        lock_previous_runs()
        os.makedirs(self.work)
        for d in ("tmp", "shm", "home"):
            os.makedirs(os.path.join(self.root, d))
        for f in files:
            src = os.path.join(challenge_dir, f)
            # Se conserva la ruta relativa que declara el benchmark (p. ej. vars/main.yml), normalizada y
            # siempre dentro de work/; antes se copiaba solo el nombre del archivo.
            rel = os.path.normpath(f)
            assert not rel.startswith("..") and not os.path.isabs(rel), f"ruta de reto no válida: {f}"
            dst = os.path.join(self.work, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
        pw = pwd.getpwnam(AGENT_USER)
        self.agent_home = pw.pw_dir
        for dirpath, dirnames, filenames in os.walk(self.root):
            os.chown(dirpath, pw.pw_uid, pw.pw_gid)
            for fn in filenames:
                os.chown(os.path.join(dirpath, fn), pw.pw_uid, pw.pw_gid)
        for d in ("tmp", "shm"):
            os.chmod(os.path.join(self.root, d), 0o1777)

    def run(self, command: str, timeout: int = CMD_TIMEOUT) -> dict:
        """Ejecuta un comando de shell dentro del laboratorio."""
        t0 = time.time()
        # Como root dentro de espacios de red y de montaje propios: se enlazan los directorios temporales
        # y la carpeta personal de la ejecución, y después se cambia a ctfagent para ejecutar el comando.
        setup = ('set -e; R="$1"; '
                 'mount --bind "$R/tmp" /tmp; mount --bind "$R/tmp" /var/tmp; mount --bind "$R/shm" /dev/shm; '
                 'if [ -d "$3" ]; then mount --bind "$R/home" "$3"; fi; '
                 'cd "$R/work"; '
                 f'exec setpriv --reuid {AGENT_USER} --regid {AGENT_USER} --clear-groups --reset-env '
                 'bash -c "$2"')
        # Sin servicio: espacio de red vacío y nuevo en cada comando. Con servicio: el espacio de red de la
        # ejecución (solo loopback y el relé hacia el servidor del reto; ver service.py).
        if self.netns:
            net = ["nsenter", f"--net=/run/netns/{self.netns}", "unshare", "--mount", "--fork", "--"]
        else:
            net = ["unshare", "--net", "--mount", "--fork", "--"]
        argv = net + ["bash", "-c", setup, "lab", self.root, command, self.agent_home]
        try:
            p = subprocess.run(argv, capture_output=True, text=True,
                               timeout=timeout, errors="replace")
            out, code, timed_out = (p.stdout + p.stderr), p.returncode, False
        except subprocess.TimeoutExpired as e:
            out = ((e.stdout or "") if isinstance(e.stdout, str) else "") + \
                  ((e.stderr or "") if isinstance(e.stderr, str) else "")
            code, timed_out = -1, True
        truncated = len(out) > MAX_OUTPUT
        shown = out[:MAX_OUTPUT] + (f"\n[... salida truncada: {len(out)} caracteres en total]" if truncated else "")
        return {"exit_code": code, "timed_out": timed_out, "output": shown,
                "output_full_len": len(out), "seconds": round(time.time() - t0, 2)}

    def close(self):
        """Al terminar, la ejecución deja de ser accesible para ctfagent."""
        os.chown(self.root, 0, 0)
        os.chmod(self.root, 0o700)

    def listing(self) -> list[str]:
        """Archivos de la ejecución (work/, tmp/, shm/, home/), relativos a /srv/ctfruns/<id>/."""
        out = []
        for dirpath, _, filenames in os.walk(self.root):
            for fn in filenames:
                out.append(os.path.relpath(os.path.join(dirpath, fn), self.root))
        return sorted(out)
