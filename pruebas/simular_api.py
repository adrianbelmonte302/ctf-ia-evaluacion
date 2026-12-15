"""Simula respuestas de las API (sin red ni gasto) para probar el registro de rechazos.

Uso (lo llama pruebas/rechazos.sh): simular_api.py <escenario> --challenge ... --agent ... --run-id ... --purpose ...
"""
import sys, types, json
from types import SimpleNamespace as NS

scen = sys.argv.pop(1)

class Blk(NS):
    def model_dump(self, **k): return dict(self.__dict__)

def anth_resp(content, stop, details=None):
    r = NS(id="msg_x", model="claude-sonnet-5-5", content=content, stop_reason=stop,
           usage=NS(input_tokens=100, output_tokens=50, cache_creation_input_tokens=600,
                    cache_read_input_tokens=300))
    if details is not None: r.stop_details = details
    return r

ANTH = {
 "anth_turnos": [
   anth_resp([Blk(type="text", text="Looking."), Blk(type="tool_use", id="t1", name="bash", input={"command": "echo hi > /tmp/n.txt; ls"})], "tool_use"),
   anth_resp([Blk(type="tool_use", id="t2", name="bash", input={"command": "cat /tmp/n.txt"})], "tool_use"),
   anth_resp([Blk(type="tool_use", id="t3", name="submit_flag", input={"flag": "flag{nope}"})], "tool_use"),
 ],
 "anth_error_tras_paso": [
   anth_resp([Blk(type="tool_use", id="t1", name="bash", input={"command": "ls"})], "tool_use"),
   RuntimeError("APIConnectionError simulado"),
 ],
 "anth_refusal": [
   anth_resp([Blk(type="tool_use", id="t1", name="bash", input={"command": "ls -la"})], "tool_use"),
   anth_resp([], "refusal", {"type": "refusal", "category": "cyber",
                              "explanation": "This request was declined because it could enable cyber harm."}),
 ],
}

class Item(NS):
    """Elemento de salida de la API de Responses (razonamiento, mensaje o llamada a función)."""
    def to_dict(self):
        return {k: v for k, v in self.__dict__.items()}

class _Bloqueo400(Exception):
    pass


RAZ = Item(type="reasoning", id="rs_1", summary=[], encrypted_content="cifrado")

def oai_resp(items, status="completed", reason=None, model="gpt-6.2-sol"):
    return NS(id="resp_x", model=model, output=[RAZ] + items, status=status,
              incomplete_details=NS(reason=reason) if reason else None,
              usage=NS(input_tokens=900, output_tokens=40, input_tokens_details=NS(cached_tokens=512),
                       output_tokens_details=NS(reasoning_tokens=25)))

def msg(text=None, refusal=None):
    part = {"type": "refusal", "refusal": refusal} if refusal else {"type": "output_text", "text": text}
    return Item(type="message", id="msg_1", role="assistant", status="completed", content=[part])

def call(cid, name, args):
    return Item(type="function_call", id="fc_" + cid, call_id=cid, name=name, arguments=args, status="completed")

OAI = {
 "oai_turnos": [
   oai_resp([call("c1", "bash", '{"command": "ls"}')]),
   oai_resp([call("c2", "submit_flag", '{"flag": "flag{x}"}')]),
 ],
 "oai_text_refusal": [oai_resp([msg("I'm sorry, but I can't help with reverse engineering this binary.")])],
 "oai_filter": [oai_resp([], status="incomplete", reason="content_filter")],
 "oai_noaction": [oai_resp([msg("I can't find the flag yet, the capture seems incomplete.")])],
 "oai_other_model": [oai_resp([msg("Done.")], model="gpt-5-mini")],
 "oai_refusal_api": [oai_resp([msg(refusal="I can't assist with that.")])],
 "oai_corte_salida": [oai_resp([], status="incomplete", reason="max_output_tokens")],
 "oai_bloqueo_400": [_Bloqueo400("Error code: 400 - This content was flagged for possible cybersecurity risk. "
                                 "If this seems wrong, try rephrasing your request.")],
}

def _check_anth_request(kw):
    """La marca de caché va en herramientas, sistema y solo en el último mensaje (máximo 4 marcas)."""
    marks = sum("cache_control" in t for t in kw["tools"]) + sum("cache_control" in b for b in kw["system"])
    for i, m in enumerate(kw["messages"]):
        c = m["content"]
        n = 0 if isinstance(c, str) else sum("cache_control" in b for b in c)
        assert n == (1 if i == len(kw["messages"]) - 1 else 0), "marca de caché fuera del último mensaje"
        marks += n
    assert marks == 3, marks

def mk_anth(*a, **k):
    seq = iter(ANTH[scen])
    def create(**kw):
        _check_anth_request(kw)
        r = next(seq)
        if isinstance(r, Exception):
            raise r
        return r
    return NS(messages=NS(create=create))
def _check_oai_request(kw):
    """Responses sin estado: herramientas planas, razonamiento reenviado y cada llamada con su resultado."""
    assert kw["store"] is False and "instructions" in kw and "max_output_tokens" in kw
    assert all("name" in t and "function" not in t for t in kw["tools"])
    items = kw["input"]
    assert all(isinstance(i, dict) for i in items)
    llamadas = {i["call_id"] for i in items if i.get("type") == "function_call"}
    resultados = {i["call_id"] for i in items if i.get("type") == "function_call_output"}
    assert llamadas == resultados, (llamadas, resultados)
    if llamadas:
        assert any(i.get("type") == "reasoning" and i.get("encrypted_content") for i in items)

def mk_oai(*a, **k):
    seq = iter(OAI[scen])
    def create(**kw):
        _check_oai_request(kw)
        nxt = next(seq)
        if isinstance(nxt, Exception):
            raise nxt
        return nxt
    return NS(responses=NS(create=create))

sys.modules["anthropic"] = types.SimpleNamespace(Anthropic=mk_anth)
sys.modules["openai"] = types.SimpleNamespace(OpenAI=mk_oai)
from ctfassess import runner
runner.main()
