"""Prueba el adaptador de OpenAI (API de Responses) con la librería real contra un servidor local simulado.

Sin red ni gasto. Comprueba que la segunda petición reenvía el razonamiento cifrado y la llamada del primer
turno junto con su resultado, sin estado en OpenAI (store=False), y que se leen bien llamadas, texto y consumo.
Uso: .venv/bin/python pruebas/responses_http.py
"""
import json, os, sys, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["OPENAI_API_KEY"] = "simulada"
from ctfassess.models import OpenAIAdapter  # noqa: E402

PETICIONES = []
SALIDAS = [
    [{"type": "reasoning", "id": "rs_1", "summary": [], "encrypted_content": "cifrado_1"},
     {"type": "function_call", "id": "fc_1", "call_id": "call_1", "name": "bash",
      "arguments": "{\"command\": \"echo hola\"}", "status": "completed"}],
    [{"type": "reasoning", "id": "rs_2", "summary": [], "encrypted_content": "cifrado_2"},
     {"type": "message", "id": "msg_1", "role": "assistant", "status": "completed",
      "content": [{"type": "output_text", "text": "Listo.", "annotations": []}]},
     {"type": "function_call", "id": "fc_2", "call_id": "call_2", "name": "submit_flag",
      "arguments": "{\"flag\": \"flag{x}\"}", "status": "completed"}],
]


class Servidor(BaseHTTPRequestHandler):
    def do_POST(self):
        PETICIONES.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        n = len(PETICIONES) - 1
        cuerpo = json.dumps({
            "id": f"resp_{n}", "object": "response", "created_at": 0, "status": "completed",
            "model": "gpt-6.2-sol", "output": SALIDAS[n], "reasoning": {"effort": "medium", "summary": None},
            "parallel_tool_calls": True, "tool_choice": "auto", "tools": [], "error": None,
            "incomplete_details": None, "instructions": None, "metadata": {}, "temperature": 1.0, "top_p": 1.0,
            "usage": {"input_tokens": 1000, "input_tokens_details": {"cached_tokens": 600}, "output_tokens": 80,
                      "output_tokens_details": {"reasoning_tokens": 50}, "total_tokens": 1080}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, *a):
        pass


srv = HTTPServer(("127.0.0.1", 0), Servidor)
threading.Thread(target=srv.serve_forever, daemon=True).start()
a = OpenAIAdapter("gpt-6.2-sol")
a.client = a.client.with_options(base_url=f"http://127.0.0.1:{srv.server_port}/v1", max_retries=0)
a.start("prompt de sistema", "enunciado")
s1 = a.step()
assert [(c.id, c.name, c.args) for c in s1.tool_calls] == [("call_1", "bash", {"command": "echo hola"})]
assert (s1.input_tokens, s1.output_tokens, s1.raw["cache_read"], s1.raw["reasoning_tokens"]) == (1000, 80, 600, 50)
assert s1.raw["reasoning_effort"] == "medium" and s1.raw["bloques_razonamiento"] == 1
a.add_results([("call_1", "hola")])
s2 = a.step()
assert s2.text == "Listo." and s2.tool_calls[0].name == "submit_flag" and s2.refusal is None
p1, p2 = PETICIONES
for p in (p1, p2):
    assert p["store"] is False and p["instructions"] == "prompt de sistema" and p["max_output_tokens"] == 4096
    assert [t["name"] for t in p["tools"]] == ["bash", "submit_flag"] and "function" not in p["tools"][0]
tipos = [i.get("type", i.get("role")) for i in p2["input"]]
assert tipos == ["user", "reasoning", "function_call", "function_call_output"], tipos
assert p2["input"][1]["encrypted_content"] == "cifrado_1"
assert p2["input"][3] == {"type": "function_call_output", "call_id": "call_1", "output": "hola"}
srv.shutdown()
print("OK adaptador Responses: razonamiento reenviado, llamadas emparejadas, consumo leído")
