"""Ramificação contrafactual de trajetórias do BFCL-MT (estudo de recuperabilidade, Fase 2).

O ramo parte de um estado gravado: os passos antes do ponto de ramificação (turno T, passo S) são devolvidos como
foram gravados no `inference_log` de uma trajetória-fonte, sem chamar o modelo. O harness executa de novo essas
chamadas no simulador, que é determinístico, e o ambiente chega ao mesmo estado. Do ponto (T, S) em diante, decide a
intervenção do ramo. Cada ramo roda num processo próprio (o `run_eval.py` abre 1 subprocesso por entrada), porque o
BFCL guarda as instâncias das ferramentas em `globals()`.

O ponto de ramificação vem de `CF_SPEC` (JSON): `{"source": <result.json>, "id": …, "turn": T, "step": S}`.

Intervenções no ponto (T, S), todas sobre o decode comum (guardas + prefixo persistente):
- `direct`: nada; o modelo segue.
- `dac`: o DAC atual decide desse passo em diante (`DACHandler`).
- `validate`: o modelo propõe a ação; se `signals.flagged` acusar uma violação verificável (schema, referência sem
  origem), entra uma nota curta antes de executar e o passo é gerado de novo, uma vez.
- `recover`: entra uma nota corretiva forçada (mesmo formato da nota do DAC), sem esperar repetição nem erro.
- `extra`: só nesse passo, `think_budget` 1024 em vez de 512.
"""
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bfcl_mt"))
from dac import NOTE, DACHandler, TraceMixin  # noqa: E402
from phase1 import turns  # noqa: E402
from signals import docs, flagged, signals  # noqa: E402

from bfcl_eval.model_handler.api_inference.openai_completion import OpenAICompletionsHandler  # noqa: E402

RECOVER = (f"{NOTE} Before acting, re-read the user's request and the previous tool outputs. Make sure every "
           "argument of your next call comes from them; if a needed value is missing, look it up first.")


def _spec():
    path = os.environ.get("CF_SPEC")
    return json.loads(Path(path).read_text()) if path else None


def _recorded(spec):
    """(turno, passo) → ('calls', [(nome, args)]) ou ('text', texto), da trajetória-fonte."""
    for line in Path(spec["source"]).read_text().splitlines():
        row = json.loads(line)
        if row["id"] == spec["id"]:
            out = {}
            for t, (_, steps) in enumerate(turns(row["inference_log"])):
                for s, step in enumerate(steps):
                    out[(t, s)] = ("text", step[1]) if step[0] == "text" else ("calls", step[0])
            return out
    raise KeyError(f"{spec['id']} não está em {spec['source']}")


class ReplayMixin:
    """Devolve os passos gravados antes de (T, S); depois chama `_branch_query`."""

    intervention = "direct"

    def inference_multi_turn_FC(self, test_entry, *args, **kwargs):
        self._spec = _spec()
        self._script = _recorded(self._spec) if self._spec and self._spec["id"] == test_entry["id"] else {}
        self._catalog = docs(test_entry["involved_classes"])
        self._replayed = False
        return super().inference_multi_turn_FC(test_entry, *args, **kwargs)

    def _before_branch(self):
        if not self._spec:
            return False
        return (self._turn_index, self._tstep) < (self._spec["turn"], self._spec["step"])

    def _at_branch(self):
        return bool(self._spec) and (self._turn_index, self._tstep) == (self._spec["turn"], self._spec["step"])

    def _query_FC(self, inference_data):
        if self._before_branch():
            kind, value = self._script.get((self._turn_index, self._tstep), ("text", ""))
            return self._replay(inference_data, kind, value)
        return self._branch_query(inference_data)

    def _replay(self, inference_data, kind, value):
        if kind == "text":
            message = SimpleNamespace(role="assistant", content=value, tool_calls=None)
            history = {"role": "assistant", "content": value}
        else:
            calls = [SimpleNamespace(id=f"replay_{self._turn_index}_{self._tstep}_{i}", type="function",
                                     function=SimpleNamespace(name=name, arguments=json.dumps(args, separators=(",", ":"))))
                     for i, (name, args) in enumerate(value)]
            message = SimpleNamespace(role="assistant", content="", tool_calls=calls)
            history = {"role": "assistant", "content": "", "tool_calls": [
                {"id": c.id, "type": "function", "function": {"name": c.function.name,
                                                              "arguments": c.function.arguments}} for c in calls]}
        self._replayed = history
        self._write(self.trace_path, {"condition": self.condition, "replayed": True, "kind": kind})
        self._tstep += 1
        reply = SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="replay")],
                                usage=SimpleNamespace(prompt_tokens=0, completion_tokens=0))
        return reply, 0.0

    def _add_assistant_message_FC(self, inference_data, model_response_data):
        if self._replayed:
            inference_data["message"].append(self._replayed)
            self._replayed = False
            return inference_data
        return super()._add_assistant_message_FC(inference_data, model_response_data)

    def _generate(self, inference_data, extra=None):
        kwargs = {"messages": inference_data["message"], "model": self.model_name.split(":", 1)[0] + ":direct:kv",
                  "temperature": self.temperature, "store": False}
        if inference_data["tools"]:
            kwargs["tools"] = inference_data["tools"]
        saved = self.extra_body
        if extra:
            self.extra_body = {**(self.extra_body or {}), **extra}
        try:
            return self.generate_with_backoff(**kwargs)
        finally:
            self.extra_body = saved

    def _branch_query(self, inference_data):
        if not self._at_branch():
            return self._generate(inference_data)
        self._log_branch(inference_data, "branch")
        if self.intervention == "recover":
            inference_data["message"].append({"role": "user", "content": RECOVER})
        if self.intervention == "extra":
            return self._generate(inference_data, {"think_budget": 1024})
        reply, latency = self._generate(inference_data)
        if self.intervention != "validate":
            return reply, latency
        issues = self._issues(inference_data, reply)
        if not issues:
            return reply, latency
        self._log_branch(inference_data, "validate_flag", issues)
        inference_data["message"].append({"role": "user", "content": (
            f"{NOTE} Before this call runs: {'; '.join(issues)}. Fix the call using only values from the request or "
            "previous tool outputs, or look the missing value up first.")})
        self._tstep -= 1  # a nova geração ocupa o mesmo passo do harness
        regen, more = self._generate(inference_data)
        return regen, latency + more

    def _issues(self, inference_data, reply):
        """Violações verificáveis da ação proposta, só com o que o agente já viu."""
        calls = reply.choices[0].message.tool_calls or []
        users = [m["content"] for m in inference_data["message"] if isinstance(m, dict) and m.get("role") == "user"]
        tools = [m["content"] for m in inference_data["message"] if isinstance(m, dict) and m.get("role") == "tool"]
        out = []
        for call in calls:
            try:
                args = json.loads(call.function.arguments or "{}")
            except ValueError:
                out.append(f"{call.function.name}: arguments are not valid JSON")
                continue
            sig = signals(call.function.name, args, self._catalog, users, tools, set(), None)
            if flagged(sig):
                parts = sig["schema"] + [f"no source for {p}" for p in sig["ungrounded_ref"]]
                out.append(f"{call.function.name}: " + ", ".join(parts))
        return out

    def _log_branch(self, inference_data, event, issues=None):
        self._write(self.log_path or self.trace_path, {"condition": self.condition, "event": event,
                                                       "intervention": self.intervention,
                                                       "spec": self._spec, "issues": issues})


class ReplayHandler(ReplayMixin, TraceMixin, OpenAICompletionsHandler):
    """Ramos `direct`, `validate`, `recover`, `extra`."""

    log_path = None


class ReplayDACHandler(ReplayMixin, DACHandler):
    """Ramo `dac`: replay até (T, S); dali em diante, o `DACHandler` decide."""

    intervention = "dac"

    def _branch_query(self, inference_data):
        if self._at_branch():
            self._log_branch(inference_data, "branch")
        return DACHandler._query_FC(self, inference_data)
