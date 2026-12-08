"""Decisão pré-registrada da destilação multi-turno nas 40 dev_r (reports/distill/PROTOCOL-devr.md).

    .bfcl-venv/bin/python analysis/bfcl_mt/distill_decide.py

Por modelo: acerto binário oficial de base (com o template do adaptador), variante A e variante B; McNemar exato
pareado; veredito pelo critério (+3/40 passa; perder 3 ou mais é "piorou"); s/tarefa; progresso graduado; e a fração
de turnos sem chamada quando o gabarito tinha chamada (`turno mudo`, aproximação do `missing_call` por turno).
Depois, a escolha entre A e B pela regra do adendo. Saída: reports/distill/devr.md. Só leitura sobre os resultados.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "recoverability"))
from cascade_oracle import flat  # noqa: E402
from graded import binom_two_sided, collect  # noqa: E402
from phase1 import load_entries  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DAC = ROOT / "results/bfcl-mt/dac"
FILE = "multi_turn/BFCL_v4_multi_turn_base_{}.json"
# modelo: (base, A, B, referência extra) como (rodada, slm, condição)
MODELS = {
    "Qwen3.5-2B": (("dqb", "qwen35", "dacs-persist-kv"), ("dqd", "qwen35_dist", "dacs-persist-kv"),
                   ("dqe", "qwen35_distb", "dacs-persist-kv"), None),
    "MiniCPM5-2B": (("dmt", "minicpm5_tpl", "nt-dacs-persist-kv"), ("dmd", "minicpm5_dist", "nt-dacs-persist-kv"),
                    ("dmb", "minicpm5_distb", "nt-dacs-persist-kv"), None),
    "Gemma 4 E2B": (("dgt", "gemma4_tpl", "nt-dacs-persist-kv"), ("dgd", "gemma4_dist", "nt-dacs-persist-kv"),
                    ("dgb", "gemma4_distb", "nt-dacs-persist-kv"), None),
    "LFM3-1.7B": (("dlt", "lfm3_tpl", "nt-dacs-persist-kv"), ("dld", "lfm3_dist", "nt-dacs-persist-kv"),
                  ("dlb", "lfm3_distb", "nt-dacs-persist-kv"), ("dlr", "lfm3", "dacs-persist-kv")),
}


def load(run, slm, cond):
    model = f"iphone-{slm}-dac-{cond}"
    res, score = DAC / run / "result" / model / FILE.format("result"), DAC / run / "score" / model / FILE.format("score")
    if not res.exists() or not score.exists():
        return None
    fails = {json.loads(l)["id"] for l in score.read_text().splitlines()[1:] if l.strip()}
    rows = [json.loads(l) for l in res.read_text().splitlines() if l.strip()]
    rows = {r["id"]: r for r in rows if "latency" in r}
    graded = collect({run})
    return {"model": model, "run": run, "rows": rows, "ok": {t: t not in fails for t in rows},
            "s": {t: sum(flat(r["latency"])) for t, r in rows.items()},
            "g": {t: graded[f"{run}|{model}|{t}"]["k"] / graded[f"{run}|{model}|{t}"]["n"] for t in rows}}


def mute_turns(data, gold):
    """(turnos sem nenhuma chamada com gabarito não vazio, turnos com gabarito não vazio)."""
    mute = total = 0
    for t, r in data["rows"].items():
        for i, turn_gold in enumerate(gold[t]):
            if not turn_gold:
                continue
            total += 1
            turn = r["result"][i] if i < len(r["result"]) else []
            if not any(isinstance(step, list) and step for step in (turn if isinstance(turn, list) else [])):
                mute += 1
    return mute, total


def verdict(gain, loss):
    if gain - loss >= 3:
        return "passa"
    if loss - gain >= 3:
        return "piorou"
    return "não demonstrado"


def main():
    lines = ["# Destilação multi-turno: 40 dev_r", "",
             "Gerado por `analysis/bfcl_mt/distill_decide.py` a partir das rodadas de `reports/distill/PROTOCOL-devr.md`.", "",
             "| Modelo | Variante | Acerto | Δ vs base (ganhou/perdeu) | p McNemar | Veredito | s/tarefa | Graduado | Turnos mudos |",
             "|---|---|---|---|---|---|---|---|---|"]
    passes, totals, missing = {"A": 0, "B": 0}, {"A": 0, "B": 0}, []
    worsened = {"A": False, "B": False}
    for name, (base_spec, a_spec, b_spec, extra_spec) in MODELS.items():
        base = load(*base_spec)
        if base is None:
            missing.append(f"{name} base ({base_spec[0]})")
            continue
        ids = sorted(base["rows"])
        _, _, gold = load_entries(set(ids))
        gold = {t: g for t, g in gold.items()}
        n = len(ids)

        def row(label, data, compare):
            m, tot = mute_turns(data, gold)
            acc = sum(data["ok"][t] for t in ids)
            secs = sum(data["s"][t] for t in ids) / n
            g = sum(data["g"][t] for t in ids) / n
            if not compare:
                return f"| {name} | {label} | {acc}/{n} | – | – | – | {secs:.1f} | {g:.3f} | {m}/{tot} |", None, acc
            gain = sum(data["ok"][t] and not base["ok"][t] for t in ids)
            loss = sum(base["ok"][t] and not data["ok"][t] for t in ids)
            v = verdict(gain, loss)
            return (f"| {name} | {label} | {acc}/{n} | {gain - loss:+d} ({gain}/{loss}) | "
                    f"{binom_two_sided(gain, gain + loss):.3f} | {v} | {secs:.1f} | {g:.3f} | {m}/{tot} |"), v, acc

        lines.append(row("base (template do adaptador)", base, False)[0])
        for label, spec in (("A", a_spec), ("B", b_spec)):
            data = load(*spec)
            if data is None or set(data["rows"]) != set(ids):
                missing.append(f"{name} {label} ({spec[0]})")
                continue
            text, v, acc = row(label, data, True)
            lines.append(text)
            passes[label] += v == "passa"
            worsened[label] |= v == "piorou"
            totals[label] += acc
        if extra_spec and (extra := load(*extra_spec)) is not None and set(extra["rows"]) == set(ids):
            lines.append(row(f"referência: base no modo adotado ({extra_spec[2]})", extra, False)[0])
    lines.append("")
    if missing:
        lines += [f"**Incompleto**, faltam: {', '.join(missing)}. Sem decisão.", ""]
    else:
        order = sorted(["A", "B"], key=lambda v: (passes[v], totals[v], v == "B"), reverse=True)
        chosen = order[0]
        ok = passes[chosen] >= 3 and not worsened[chosen]
        lines += [f"Modelos que passam: A {passes['A']}/4, B {passes['B']}/4. Acerto somado: A {totals['A']}, "
                  f"B {totals['B']}.", "",
                  f"**Variante escolhida: {chosen}.** Critério da estratégia (pelo menos 3/4, nenhum \"piorou\"): "
                  f"**{'passa, vai para as 60 final' if ok else 'não passa, não vai para as 60 final'}**.", ""]
    out = ROOT / "reports/distill/devr.md"
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
