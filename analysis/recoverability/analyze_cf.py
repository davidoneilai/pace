"""Análise do contrafactual (Fase 2): ΔP e ΔT por intervenção, melhor política fixa, oracle e previsibilidade.

    .bfcl-venv/bin/python analysis/recoverability/analyze_cf.py

Lê `results/recoverability/cf-states.json` e, por estado, `results/bfcl-mt/dac/cf_<estado>/` (score oficial e
`trace.jsonl`). O tempo de um ramo é a soma do `client_s` dos passos gerados (os passos do replay não custam nada) e
inclui toda geração extra da intervenção.

- **Referência:** a média dos dois ramos Direct. O desacordo entre eles (sucesso diferente) é o ruído de trajetória.
- **Melhor fixa:** a intervenção com mais sucesso médio (empate: menos tempo).
- **Oracle retrospectivo:** por estado, o ramo de maior sucesso (empate: menos tempo). É um teto, não uma política.
- **Previsibilidade:** a regra "valida se `flagged`, senão Direct" contra a melhor fixa, em leave-one-task-out.
  Os IC são por bootstrap agrupado por tarefa.
Saída: `results/recoverability/cf-rows.json` e `reports/recoverability/pilot_report.md` (seção de resultados).
"""
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BRANCHES = ["cf-direct", "cf-direct2", "cf-dac", "cf-validate", "cf-recover", "cf-extra"]
POLICIES = ["direct", "cf-dac", "cf-validate", "cf-recover", "cf-extra"]


def branch(state, cond):
    run = ROOT / f"results/bfcl-mt/dac/cf_{state['state']}"
    score = run / f"score/iphone-qwen35-dac-{cond}/multi_turn/BFCL_v4_multi_turn_base_score.json"
    result = run / f"result/iphone-qwen35-dac-{cond}/multi_turn/BFCL_v4_multi_turn_base_result.json"
    if not score.exists() or not result.exists():
        return None
    lines = score.read_text().splitlines()
    ok = not any(json.loads(line)["id"] == state["id"] for line in lines[1:])
    time_s = tokens = calls = 0
    flagged = False
    # Os eventos da ramificação vão para o `dac-log.jsonl` (o `log_path` que o bfcl.py dá a todas as condições).
    log = run / "dac-log.jsonl"
    for line in (log.read_text().splitlines() if log.exists() else []):
        r = json.loads(line)
        if r.get("condition") == cond and r.get("event") == "validate_flag":
            flagged = True
    for line in (run / "trace.jsonl").read_text().splitlines():
        r = json.loads(line)
        if r.get("condition") != cond or r.get("replayed"):
            continue
        if "client_s" in r:
            time_s += r["client_s"] or 0
            tokens += r.get("completion_tokens") or 0
            calls += len(r.get("calls") or [])
    return {"ok": ok, "time_s": time_s, "tokens": tokens, "calls": calls, "validate_fired": flagged}


def main():
    states = json.loads((ROOT / "results/recoverability/cf-states.json").read_text())
    rows = []
    for s in states:
        out = {c: branch(s, c) for c in BRANCHES}
        if any(v is None for v in out.values()):
            continue
        direct = {"ok": (out["cf-direct"]["ok"] + out["cf-direct2"]["ok"]) / 2,
                  "time_s": (out["cf-direct"]["time_s"] + out["cf-direct2"]["time_s"]) / 2}
        rows.append({**s, "branches": out, "direct": direct, "noise": out["cf-direct"]["ok"] != out["cf-direct2"]["ok"]})
    (ROOT / "results/recoverability/cf-rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")

    def value(row, policy):
        b = row["direct"] if policy == "direct" else row["branches"][policy]
        return float(b["ok"]), b["time_s"]

    def summary(sample):
        means = {p: (sum(value(r, p)[0] for r in sample) / len(sample),
                     sum(value(r, p)[1] for r in sample) / len(sample)) for p in POLICIES}
        best = max(POLICIES, key=lambda p: (means[p][0], -means[p][1]))
        oracle = sum(max(value(r, p)[0] for p in POLICIES) for r in sample) / len(sample)
        return means, best, oracle

    lines = ["", "## Resultados do contrafactual", "",
             f"Estados com os 6 ramos completos: {len(rows)} de {len(states)}, em "
             f"{len({r['id'] for r in rows})} tarefas.", ""]
    if not rows:
        print("\n".join(lines))
        return
    means, best, oracle = summary(rows)
    noise = sum(r["noise"] for r in rows) / len(rows)
    lines += ["| Política | Sucesso | ΔP vs Direct | Tempo gerado (s) | ΔT vs Direct (s) |", "|---|---|---|---|---|"]
    for p in POLICIES:
        lines.append(f"| {p} | {means[p][0]:.2f} | {means[p][0] - means['direct'][0]:+.2f} | {means[p][1]:.1f} | "
                     f"{means[p][1] - means['direct'][1]:+.1f} |")
    lines += ["", f"- Melhor fixa: **{best}** ({means[best][0]:.2f}). Oracle retrospectivo: **{oracle:.2f}**. "
              f"Diferença oracle − melhor fixa: **{oracle - means[best][0]:.2f}**.",
              f"- Ruído de trajetória (os dois Direct discordam no sucesso): {noise:.2f} dos estados.", "",
              "### Por estrato", "", "| Estrato | n | " + " | ".join(POLICIES) + " | oracle |",
              "|---|---|" + "---|" * (len(POLICIES) + 1)]
    for stratum in ["flagged", "context", "observe", "none", "ok"]:
        sub = [r for r in rows if r["stratum"] == stratum]
        if sub:
            m, _, o = summary(sub)
            lines.append(f"| {stratum} | {len(sub)} | " + " | ".join(f"{m[p][0]:.2f}" for p in POLICIES) +
                         f" | {o:.2f} |")
    # Regra pré-ação simples e LOTO: valida quando o sinal dispararia no ponto de ramificação.
    tasks = sorted({r["id"] for r in rows})
    gains = []
    for held in tasks:
        train = [r for r in rows if r["id"] != held] or rows
        _, fixed, _ = summary(train)
        for r in (r for r in rows if r["id"] == held):
            rule = "cf-validate" if r["branches"]["cf-validate"]["validate_fired"] else fixed
            gains.append(value(r, rule)[0] - value(r, fixed)[0])
    rng = random.Random(0)
    by_task = defaultdict(list)
    for r in rows:
        by_task[r["id"]].append(r)
    boots = []
    for _ in range(2000):
        sample = [r for t in (rng.choice(tasks) for _ in tasks) for r in by_task[t]]
        m, b, o = summary(sample)
        boots.append(o - m[b][0])
    boots.sort()
    lines += ["", f"- Oracle − melhor fixa, IC95% por tarefa: [{boots[50]:.2f}; {boots[1949]:.2f}].",
              f"- Regra \"valida se o sinal dispara\" contra a melhor fixa (LOTO): ganho médio "
              f"{sum(gains) / len(gains):+.2f} de sucesso por estado.", ""]
    path = ROOT / "reports/recoverability/pilot_report.md"
    text = path.read_text() if path.exists() else "# Piloto do contrafactual (Fase 2)\n"
    head = text.split("\n## Resultados do contrafactual")[0]
    # A leitura, escrita à mão depois dos números, fica como está.
    tail = "\n## Leitura" + text.split("\n## Leitura", 1)[1] if "\n## Leitura" in text else ""
    path.write_text(head.rstrip() + "\n" + "\n".join(lines) + "\n" + tail)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
