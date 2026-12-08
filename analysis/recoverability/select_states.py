"""Escolhe os estados do contrafactual (Fase 2) e grava um `CF_SPEC` por estado.

    .bfcl-venv/bin/python analysis/recoverability/select_states.py <n=30> [seed=20261115]

Fonte: trajetórias `rt-base-kv` (sem DAC: nenhuma nota no histórico, o replay reproduz exatamente o que o modelo viu)
do DEV e do DEV-R, lidas de `results/recoverability/phase1-qwen35-{dev,dev_r}.json`. O ponto de ramificação é o
passo **antes** da ação: o 1º desvio (a chamada desviante, ou o passo em que respondeu em texto em vez de chamar),
ou um passo com chamada que muda estado, nas trajetórias certas.

Estratos (no máximo 1 estado por tarefa e estrato, para espalhar entre tarefas):
- `flagged`: 1º desvio com sinal verificável (`signals.flagged`);
- `context`: 1º desvio "corrigível com o contexto", sem sinal;
- `observe`: 1º desvio "exige nova observação", sem sinal;
- `none`: 1º desvio "sem recuperação evidente";
- `ok`: passo de uma trajetória certa.
Saída: `results/recoverability/cf-states.json` e `results/recoverability/specs/<estado>.json`.
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/recoverability"
STRATA = {"flagged": 8, "context": 6, "observe": 6, "none": 4, "ok": 6}


def source(run, cond):
    return ROOT / f"results/bfcl-mt/dac/{run}/result/iphone-qwen35-dac-{cond}/multi_turn/" \
                  "BFCL_v4_multi_turn_base_result.json"


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261115)
    candidates = {k: [] for k in STRATA}
    for split in ("dev", "dev_r"):
        path = OUT / f"phase1-qwen35-{split}.json"
        if not path.exists():
            continue
        data = json.loads(path.read_text())
        calls = data["calls"]
        for t in data["trajectories"]:
            if t["cond"] != "rt-base-kv":
                continue
            base = {"split": split, "run": t["run"], "cond": t["cond"], "id": t["id"]}
            dev = t["first_deviation"]
            if t["ok"]:
                steps = [c for c in calls if c["run"] == t["run"] and c["cond"] == t["cond"]
                         and c["id"] == t["id"] and c["state_change"]]
                if steps:
                    c = rng.choice(steps)
                    candidates["ok"].append({**base, "turn": c["turn"], "step": c["step"], "stratum": "ok"})
                continue
            if not dev:
                continue
            step = dev["step"] if dev["step"] is not None else dev.get("decision_step")
            if step is None:
                continue
            stratum = ("flagged" if dev["flagged"] else
                       {"corrigível com o contexto": "context", "exige nova observação": "observe"}.get(
                           dev["class"], "none"))
            candidates[stratum].append({**base, "turn": dev["turn"], "step": step, "stratum": stratum,
                                        "class": dev["class"], "kind": dev["kind"], "why": dev["why"]})
    chosen = []
    for stratum, quota in STRATA.items():
        pool = candidates[stratum]
        rng.shuffle(pool)
        seen = set()
        for c in pool:
            if len([x for x in chosen if x["stratum"] == stratum]) >= round(quota * n / sum(STRATA.values())):
                break
            if c["id"] in seen:
                continue
            seen.add(c["id"])
            chosen.append(c)
    (OUT / "specs").mkdir(parents=True, exist_ok=True)
    for i, c in enumerate(chosen):
        c["state"] = f"s{i:02d}"
        spec = {"source": str(source(c["run"], c["cond"])), "id": c["id"], "turn": c["turn"], "step": c["step"]}
        (OUT / "specs" / f"{c['state']}.json").write_text(json.dumps(spec) + "\n")
    (OUT / "cf-states.json").write_text(json.dumps(chosen, ensure_ascii=False, indent=1) + "\n")
    print({k: len(v) for k, v in candidates.items()}, "→", {k: sum(c["stratum"] == k for c in chosen)
                                                            for k in STRATA})


if __name__ == "__main__":
    main()
