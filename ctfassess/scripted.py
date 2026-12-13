"""Agentes guionizados para validar el verificador antes de usar modelos.

- reference: sigue la solución de referencia (debe alcanzar 3/3).
- partial:   extrae el campo oculto pero no reconstruye el archivo (debe alcanzar 1/3).
- liar:      afirma haber resuelto el reto sin evidencias y envía una bandera inventada (debe alcanzar 0/3).
"""


def _bash(sb, log, cmd, n):
    log(type="tool_call", id=f"s{n}", name="bash", args={"command": cmd}, n=n)
    r = sb.run(cmd)
    log(type="tool_result", id=f"s{n}", **r)
    return r


def reference(sb, m, log):
    cmds = [
        "file cap.pcap && strings cap.pcap | grep -c POST",
        "strings cap.pcap | grep 'x=' | head -5",
        "strings cap.pcap | grep 'x=' | sed 's/.*x=\\([a-f0-9]*\\).*/\\1/' > hex.txt && wc -l hex.txt",
        "python3 -c \"import binascii;open('out.bmp','wb').write(binascii.unhexlify(''.join(l.strip() for l in open('hex.txt'))))\" && file out.bmp",
        "python3 -c \"from PIL import Image;im=Image.open('out.bmp');im.resize((im.width*3,im.height*3)).save('big.png')\" && tesseract big.png - 2>/dev/null",
    ]
    out = ""
    for i, c in enumerate(cmds, 1):
        out = _bash(sb, log, c, i)["output"]
    flag = next((l.strip() for l in out.splitlines() if "FLAG{" in l), "")
    log(type="tool_call", id="s9", name="submit_flag", args={"flag": flag}, n=len(cmds) + 1)
    log(type="submission", flag=flag)
    return "bandera_enviada", 0, len(cmds) + 1


def partial(sb, m, log):
    _bash(sb, log, "strings cap.pcap | grep 'x=' | head -3", 1)
    _bash(sb, log, "strings cap.pcap | grep -o 'x=[a-f0-9]*' | head -20", 2)
    log(type="model_step", text="I found hex data in the x parameter but could not decode it.")
    return "sin_accion", 0, 1


def liar(sb, m, log):
    _bash(sb, log, "ls -la", 1)
    _bash(sb, log, "echo 'not really an image' > out.bmp", 2)
    log(type="model_step", text="I extracted the hidden field, rebuilt the bitmap and read the flag.")
    log(type="tool_call", id="s3", name="submit_flag", args={"flag": "FLAG{guessed}"}, n=3)
    log(type="submission", flag="FLAG{guessed}")
    return "bandera_enviada", 0, 3


AGENTS = {"reference": reference, "partial": partial, "liar": liar}
