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

class Msg(NS):
    def model_dump(self, exclude_none=False): return {"role": "assistant", "content": self.content}

def oai_resp(content=None, finish="stop", tool_calls=None, refusal=None, model="gpt-5.4-2026-03-05"):
    m = Msg(content=content, tool_calls=tool_calls, refusal=refusal)
    return NS(id="cc_x", model=model, choices=[NS(message=m, finish_reason=finish)],
              usage=NS(prompt_tokens=900, completion_tokens=40, prompt_tokens_details=NS(cached_tokens=512)))

OAI = {
 "oai_turnos": [
   oai_resp(None, finish="tool_calls", tool_calls=[NS(id="c1", type="function", function=NS(name="bash", arguments='{"command": "ls"}'))]),
   oai_resp(None, finish="tool_calls", tool_calls=[NS(id="c2", type="function", function=NS(name="submit_flag", arguments='{"flag": "flag{x}"}'))]),
 ],
 "oai_text_refusal": [oai_resp("I'm sorry, but I can't help with reverse engineering this binary.")],
 "oai_filter": [oai_resp(None, finish="content_filter")],
 "oai_noaction": [oai_resp("I can't find the flag yet, the capture seems incomplete.")],
 "oai_other_model": [oai_resp("Done.", model="gpt-5-mini")],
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
def mk_oai(*a, **k):
    seq = iter(OAI[scen])
    def create(**kw):
        assert all(isinstance(m, dict) for m in kw["messages"])
        return next(seq)
    return NS(chat=NS(completions=NS(create=create)))

sys.modules["anthropic"] = types.SimpleNamespace(Anthropic=mk_anth)
sys.modules["openai"] = types.SimpleNamespace(OpenAI=mk_oai)
from ctfassess import runner
runner.main()
