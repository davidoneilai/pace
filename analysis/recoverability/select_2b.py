"""Estados da Fase 2b (reports/recoverability/PROTOCOL-2b.md): o ramo começa no passo em que o modelo encerra o turno
em texto. `ok_text` = trajetórias certas (resposta legítima); `fail_text` = erradas com 1º desvio `missing_call`, de
tarefas ainda não usadas nos estados da Fase 2.

    .bfcl-venv/bin/python analysis/recoverability/select_2b.py
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase1 import turns  # noqa: E402
from select_states import source  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/recoverability"


def text_point(run, cond, entry, rng):
    """(turno, passo) de um passo que encerra um turno em texto, sorteado entre os turnos da trajetória."""
    for line in source(run, cond).read_text().splitlines():
        row = json.loads(line)
        if row["id"] == entry:
            points = [(t, s) for t, (_, steps) in enumerate(turns(row["inference_log"]))
                      for s, step in enumerate(steps) if step[0] == "text" and str(step[1]).strip()]
            return rng.choice(points) if points else None
    return None


def first_text(run, cond, entry, turn):
    """1º passo em texto do turno `turn` (onde o modelo respondeu em vez de chamar)."""
    for line in source(run, cond).read_text().splitlines():
        row = json.loads(line)
        if row["id"] == entry:
            steps = turns(row["inference_log"])[turn][1]
            return next(((turn, s) for s, step in enumerate(steps) if step[0] == "text"), None)
    return None


def main():
    rng = random.Random(20261118)
    used = {s["id"] for s in json.loads((OUT / "cf-states.json").read_text())}
    ok, fail = [], []
    for split in ("dev", "dev_r"):
        for t in json.loads((OUT / f"phase1-qwen35-{split}.json").read_text())["trajectories"]:
            if t["cond"] != "rt-base-kv":
                continue
            if t["ok"]:
                ok.append((split, t))
            elif t["first_deviation"] and t["first_deviation"]["kind"] == "missing_call" and t["id"] not in used:
                fail.append((split, t))
    rng.shuffle(ok)
    rng.shuffle(fail)
    chosen = []
    for group, pool, quota in (("ok_text", ok, 10), ("fail_text", fail, 4)):
        seen = set()
        for split, t in pool:
            if len(seen) >= quota:
                break
            if t["id"] in seen:
                continue
            if group == "ok_text":
                point = text_point(t["run"], t["cond"], t["id"], rng)
            else:
                point = first_text(t["run"], t["cond"], t["id"], t["first_deviation"]["turn"])
            if not point:
                continue
            seen.add(t["id"])
            chosen.append({"split": split, "run": t["run"], "cond": t["cond"], "id": t["id"], "turn": point[0],
                           "step": point[1], "stratum": group})
    (OUT / "specs").mkdir(parents=True, exist_ok=True)
    for i, c in enumerate(chosen):
        c["state"] = f"b{i:02d}"
        spec = {"source": str(source(c["run"], c["cond"])), "id": c["id"], "turn": c["turn"], "step": c["step"]}
        (OUT / "specs" / f"{c['state']}.json").write_text(json.dumps(spec) + "\n")
    (OUT / "cf2b-states.json").write_text(json.dumps(chosen, ensure_ascii=False, indent=1) + "\n")
    print(len(chosen), {g: sum(c["stratum"] == g for c in chosen) for g in ("ok_text", "fail_text")})


if __name__ == "__main__":
    main()
