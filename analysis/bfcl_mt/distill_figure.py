"""Figura da destilação multi-turno: 4 SLMs nas 40 dev_r e a confirmação do Gemma 4 nas 60 final.

    .bfcl-venv/bin/python analysis/bfcl_mt/distill_figure.py

Lê as mesmas rodadas de `distill_decide.py` (reports/distill/PROTOCOL-devr.md) e as rodadas `fgt`/`fgb`
(PROTOCOL-gemma-final.md); escreve `reports/distill/figures/distill.{png,svg}`. Não usa o iPhone. Só lê o acerto
binário (result + score), então roda no Python do sistema, sem o `bfcl_eval`.
"""
import ast
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.patches  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sft"))
from qlora_figures import FONT, GRID, INK, MUTED, pvalue, wilson  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DAC = ROOT / "results/bfcl-mt/dac"
FILE = "multi_turn/BFCL_v4_multi_turn_base_{}.json"
OUT = ROOT / "reports/distill/figures"
# base clara, A média, B escura: legível em escala de cinza.
SHADES = [("base", "#c6dbef"), ("destilado A", "#6baed6"), ("destilado B", "#08519c")]
FINAL = (("fgt", "gemma4_tpl", "nt-dacs-persist-kv"), ("fgb", "gemma4_distb", "nt-dacs-persist-kv"))


def models():
    """MODELS de distill_decide.py, lido sem importar o módulo (que depende do bfcl_eval)."""
    tree = ast.parse((Path(__file__).with_name("distill_decide.py")).read_text())
    node = next(n for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "MODELS")
    return ast.literal_eval(node.value)


def load(run, slm, cond):
    """{tarefa: acertou} da rodada, como em distill_decide.load."""
    model = f"iphone-{slm}-dac-{cond}"
    res, score = DAC / run / "result" / model / FILE.format("result"), DAC / run / "score" / model / FILE.format("score")
    fails = {json.loads(l)["id"] for l in score.read_text().splitlines()[1:] if l.strip()}
    rows = [json.loads(l) for l in res.read_text().splitlines() if l.strip()]
    return {"ok": {r["id"]: r["id"] not in fails for r in rows if "latency" in r}}


def binom_two_sided(k, n):
    """McNemar exato: binomial bicaudal com p = 0,5 nos pares discordantes."""
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(k, n - k) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def axes_style(ax):
    ax.set_facecolor("white")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(INK)
    ax.tick_params(colors=INK, labelsize=10, direction="out")
    ax.yaxis.grid(True, color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)


def mcnemar(base, other):
    gain = sum(other[t] and not base[t] for t in base)
    loss = sum(base[t] and not other[t] for t in base)
    return gain, loss, binom_two_sided(gain, gain + loss)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(FONT)
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.8), gridspec_kw={"width_ratios": [2.3, 1]})
    fig.patch.set_facecolor("white")
    for ax in (left, right):
        axes_style(ax)

    # (a) 40 dev_r: base, A e B por modelo; todos sem raciocínio, exceto o Qwen3.5 (modo adotado de cada um).
    MODELS = models()
    names = list(MODELS)
    width = 0.26
    for i, name in enumerate(names):
        runs = [load(*spec) for spec in MODELS[name][:3]]
        ids = sorted(runs[0]["ok"])
        for j, ((label, color), data) in enumerate(zip(SHADES, runs)):
            k = sum(data["ok"][t] for t in ids)
            x = i + (j - 1) * width
            left.bar(x, k, width=width * 0.92, color=color, edgecolor=INK, linewidth=0.6, zorder=2,
                     label=label if i == 0 else None)
            left.text(x, k + 0.3, str(k), ha="center", va="bottom", fontsize=9, color=INK)
        gain, loss, p = mcnemar(runs[0]["ok"], runs[2]["ok"])
        if p < 0.05:
            top = max(sum(d["ok"].values()) for d in runs) + 2.2
            left.plot([i - width, i - width, i + width, i + width], [top - 0.6, top, top, top - 0.6],
                      color=INK, linewidth=0.8)
            left.text(i, top + 0.3, f"+{gain}/−{loss},  $p$ = {pvalue(p)}", ha="center", va="bottom", fontsize=9)
    mode = {"Qwen3.5-2B": "com raciocínio"}
    left.set_xticks(range(len(names)), [f"{m}\n({mode.get(m, 'sem raciocínio')})" for m in names], fontsize=10.5)
    left.set_ylim(0, 18)
    left.set_ylabel("tarefas resolvidas (de 40)", fontsize=11)
    left.set_title("(a) 40 tarefas dev_r, 4 SLMs", loc="left", fontsize=12, fontweight="bold", pad=30)
    left.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False, fontsize=10)

    # (b) 60 final, nunca usadas: Gemma 4 base × destilado B, com IC de Wilson.
    base, dist = (load(*spec) for spec in FINAL)
    n = len(base["ok"])
    for x, (data, (label, color)) in enumerate(zip((base, dist), (SHADES[0], SHADES[2]))):
        k = sum(data["ok"].values())
        lo, hi = wilson(k, n)
        right.bar(x, 100 * k / n, width=0.6, color=color, edgecolor=INK, linewidth=0.8, zorder=2)
        right.errorbar(x, 100 * k / n, yerr=[[100 * (k / n - lo)], [100 * (hi - k / n)]], fmt="none",
                       ecolor=INK, elinewidth=1, capsize=5, capthick=1, zorder=3)
        right.text(x + 0.08, 100 * hi + 1, f"{k}/{n}", ha="left", va="bottom", fontsize=10, color=INK, zorder=4)
    gain, loss, p = mcnemar(base["ok"], dist["ok"])
    right.plot([0, 0, 1, 1], [54, 56, 56, 54], color=INK, linewidth=0.8)
    right.text(0.5, 57, f"+{gain}/−{loss},  $p$ = {pvalue(p)}", ha="center", va="bottom", fontsize=9)
    right.set_xticks([0, 1], ["base", "destilado B"], fontsize=10.5)
    right.set_xlim(-0.6, 1.6)
    right.set_ylim(0, 65)
    right.set_ylabel("acurácia (%)", fontsize=11)
    right.set_title("(b) Gemma 4 E2B, 60 final", loc="left", fontsize=12, fontweight="bold", pad=30)

    fig.text(0.01, 0.015, "BFCL v4 Multi-Turn base, iPhone 16 Pro, pilha de runtime, greedy; base e destilado com o "
             "mesmo template. Professor Qwen3.8-27B, LoRA r = 16.\n(a) Colchete: ganhou/perdeu contra a base e $p$ "
             "do McNemar exato bicaudal, só onde $p$ < 0,05. (b) Barras de erro: IC de Wilson a 95%; tarefas nunca "
             "usadas antes.", fontsize=8.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.08, 1, 1), w_pad=3)
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"distill.{ext}", dpi=300, facecolor="white")


if __name__ == "__main__":
    main()
