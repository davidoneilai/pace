"""Cascata simulada MiniCPM5 → Qwen3.5 sobre rodadas já gravadas (reports/PLAN-reinvestimento.md, seção 4).

    .bfcl-venv/bin/python analysis/bfcl_mt/cascade_oracle.py <rodada1> <modelo1> <rodada2> <modelo2> [<rodada_ref> <modelo_ref>]
    ex.: ... tmB iphone-minicpm5-dac-nt-dacs-persist-kv tqB iphone-qwen35-dac-dacs-persist-kv tqA iphone-qwen35-dac-rt-base-kv

As réplicas B são a pilha *quente* (prefixo já visto), que é a coluna adotada em reports/runtime/README.md; as A são a
fria. O acerto é idêntico entre A e B (decode determinístico).

Estágio 1 roda sempre; se o detector dispara, o estágio 2 refaz a tarefa do zero (premissa da simulação: o resultado do
estágio 2 é igual ao dele sozinho) e custa `LOAD_S` de troca de modelo. Detectores, todos observáveis em runtime:
`dac_stop` (a DAC encerrou algum turno), `dac_detect` (a DAC detectou repetição/erro), `toolerr` (alguma ferramenta
devolveu erro). Imprime, por detector, dispara|falha, dispara|acerto e a política resultante, mais oráculo e cascata
ingênua. Só leitura: não grava nada.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from controller import is_error  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DAC = ROOT / "results/bfcl-mt/dac"
FILE = "multi_turn/BFCL_v4_multi_turn_base_{}.json"
LOAD_S = 1.6  # model_load_ms medido (~1,6 s), plano seção 4.3


def flat(x):
    return [v for item in x for v in (flat(item) if isinstance(item, list) else [item])]


def load(run, model):
    res = DAC / run / "result" / model / FILE.format("result")
    score = DAC / run / "score" / model / FILE.format("score")
    fails = {json.loads(l)["id"] for l in score.read_text().splitlines()[1:] if l.strip()}
    cond = model.split("-dac-", 1)[1]
    dac = [json.loads(l) for l in (DAC / run / "dac-log.jsonl").read_text().splitlines() if l.strip()] \
        if (DAC / run / "dac-log.jsonl").exists() else []
    out = {}
    for line in res.read_text().splitlines():
        r = json.loads(line)
        if "latency" not in r:
            continue
        mine = [d for d in dac if d["id"] == r["id"] and d["condition"] == cond]
        # inference_log: [estado inicial, {begin_of_turn_query, step_0: [mensagens], ...} por turno]
        tools = [m.get("content") for turn in r.get("inference_log", []) if isinstance(turn, dict)
                 for key, msgs in turn.items() if key.startswith("step_") for m in msgs
                 if isinstance(m, dict) and m.get("role") == "tool"]
        out[r["id"]] = {
            "ok": r["id"] not in fails, "s": sum(flat(r["latency"])),
            "dac_stop": any(d["strategy"] == "stop" for d in mine),
            "dac_detect": any(d["trigger"].startswith("detect_") for d in mine),
            "toolerr": any(is_error(t) for t in tools),
        }
    return out


def main():
    a = sys.argv[1:]
    s1, s2 = load(a[0], a[1]), load(a[2], a[3])
    ref = load(a[4], a[5]) if len(a) >= 6 else None
    ids = sorted(set(s1) & set(s2) & (set(ref) if ref else set(s1)))
    n = len(ids)
    fail1 = [t for t in ids if not s1[t]["ok"]]
    pass1 = [t for t in ids if s1[t]["ok"]]
    print(f"{n} tarefas. Estágio 1 {a[1]}: {len(pass1)}/{n}; estágio 2 {a[3]}: {sum(s2[t]['ok'] for t in ids)}/{n}")
    print(f"Recuperáveis (1 erra, 2 acerta): {sorted(t for t in fail1 if s2[t]['ok'])}")
    print(f"Perdas possíveis (1 acerta, 2 erra): {len([t for t in pass1 if not s2[t]['ok']])}\n")
    rows = []
    if ref:
        rows.append(("referência " + a[5], sum(ref[t]["s"] for t in ids) / n, sum(ref[t]["ok"] for t in ids), "–"))
    rows.append(("só estágio 1", sum(s1[t]["s"] for t in ids) / n, len(pass1), "–"))
    rows.append(("só estágio 2", sum(s2[t]["s"] for t in ids) / n, sum(s2[t]["ok"] for t in ids), "–"))
    print("| Detector | dispara\\|falha | dispara\\|acerto | tp/fp |")
    print("|---|---|---|---|")
    detectors = {"dac_stop": lambda t: s1[t]["dac_stop"], "dac_detect": lambda t: s1[t]["dac_detect"],
                 "toolerr": lambda t: s1[t]["toolerr"],
                 "dac_stop OU toolerr": lambda t: s1[t]["dac_stop"] or s1[t]["toolerr"]}
    for name, fire in detectors.items():
        tp, fp = sum(fire(t) for t in fail1), sum(fire(t) for t in pass1)
        ratio = "∞" if fp == 0 and tp else (f"{tp / fp:.2f}" if fp else "–")
        print(f"| {name} | {tp}/{len(fail1)} | {fp}/{len(pass1)} | {ratio} |")
        secs = sum(s1[t]["s"] + (s2[t]["s"] + LOAD_S if fire(t) else 0) for t in ids) / n
        acc = sum(s2[t]["ok"] if fire(t) else s1[t]["ok"] for t in ids)
        rows.append((f"cascata {name} (dispara {sum(fire(t) for t in ids)}/{n})", secs, acc, "–"))
    rows.append(("cascata ingênua (roda os dois, fica com o 2)",
                 sum(s1[t]["s"] + s2[t]["s"] + LOAD_S for t in ids) / n, sum(s2[t]["ok"] for t in ids), "–"))
    rows.append(("oráculo (teto)", float("nan"), sum(s1[t]["ok"] or s2[t]["ok"] for t in ids), "–"))
    base = rows[0][1] if ref else None
    print("\n| Política | s/tarefa | Acerto | vs referência |\n|---|---|---|---|")
    for name, secs, acc, _ in rows:
        vs = f"{(secs / base - 1) * 100:+.0f}%" if base and secs == secs else "–"
        print(f"| {name} | {secs:.1f} | {acc}/{n} | {vs} |")


if __name__ == "__main__":
    main()
