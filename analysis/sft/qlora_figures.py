"""Figuras do QLoRA × LoRA no xLAM-2-3B, iPhone 16 Pro (PROTOCOL-qlora.md).

    python3 analysis/sft/qlora_figures.py

Lê `reports/runtime/qlora-{xb,xl,xq}.json` (analyze_dac.py) e os traces `results/bfcl-mt/dac/{xb,xl,xq}/trace.jsonl`;
escreve `reports/runtime/figures/qlora-accuracy.{png,svg}` e `qlora-context.{png,svg}`. Não usa o iPhone.
"""
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.lines  # noqa: E402
import matplotlib.patches  # noqa: E402
import matplotlib.ticker  # noqa: E402
import scipy.stats  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports" / "runtime"
OUT = REPORTS / "figures"
# (rodada, rótulo, cor): base neutra; LoRA e QLoRA em azul e laranja, par seguro para daltonismo.
MODELS = [("xb", "base", "#8a8984"), ("xl", "+ LoRA", "#2a78d6"), ("xq", "+ QLoRA", "#d9730d")]
SURFACE, INK, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
# Figura de acerto em tons de azul (claro -> escuro), legível em escala de cinza.
BLUE = [("xb", "base", "#c6dbef"), ("xl", "+ LoRA", "#08519c"), ("xq", "+ QLoRA", "#4292c6")]
CORRECT, WRONG = "#2171b5", "#e8f0f8"
FONT = {"font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
        "mathtext.fontset": "dejavusans"}
NOTE = "xLAM-2-3B, BFCL v4 Multi-Turn (12 tarefas DEV), iPhone 16 Pro, base MLX 4 bits (afim, g64), greedy"


def style(ax):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)


def results():
    rows = {run: {r["id"]: r for r in json.loads((REPORTS / f"qlora-{run}.json").read_text())} for run, *_ in MODELS}
    ids = sorted(rows["xb"], key=lambda s: int(s.split("_")[-1]))
    return rows, ids


def steps(run):
    trace = {}
    for line in (ROOT / "results" / "bfcl-mt" / "dac" / run / "trace.jsonl").read_text().splitlines():
        x = json.loads(line)
        trace.setdefault(x["id"], []).append((x["turn"], x["step"], x["prompt_tokens"],
                                              json.dumps(x.get("calls"), sort_keys=True)))
    return {k: sorted(v) for k, v in trace.items()}


def wilson(k, n, z=1.96):
    """IC de Wilson a 95% para uma proporção k/n."""
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half


def mcnemar(a, b):
    """McNemar exato (binomial bicaudal nos pares discordantes): (só a, só b, p)."""
    only_a = sum(x and not y for x, y in zip(a, b))
    only_b = sum(y and not x for x, y in zip(a, b))
    n = only_a + only_b
    return only_a, only_b, (scipy.stats.binomtest(only_a, n, 0.5).pvalue if n else 1.0)


def pvalue(p):
    return f"{p:.2f}".replace(".", ",") if p >= 0.01 else f"{p:.1e}".replace(".", ",")


def accuracy(rows, ids):
    plt.rcParams.update(FONT)
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.8), gridspec_kw={"width_ratios": [1, 1]})
    fig.patch.set_facecolor("white")
    for ax in (left, right):
        ax.set_facecolor("white")
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.spines["left"].set_color(INK)
        ax.spines["bottom"].set_color(INK)
        ax.tick_params(colors=INK, labelsize=10, direction="out")
    n = len(ids)
    hits = {run: [bool(rows[run][t]["ok"]) for t in ids] for run, *_ in BLUE}
    # (a) Acerto com IC de Wilson a 95% e testes de McNemar exatos entre pares.
    for x, (run, label, color) in enumerate(BLUE):
        k = sum(hits[run])
        lo, hi = wilson(k, n)
        left.bar(x, 100 * k / n, width=0.6, color=color, edgecolor=INK, linewidth=0.8, zorder=2)
        left.errorbar(x, 100 * k / n, yerr=[[100 * (k / n - lo)], [100 * (hi - k / n)]], fmt="none",
                      ecolor=INK, elinewidth=1, capsize=5, capthick=1, zorder=3)
        left.text(x, 2.5, f"{k}/{n}", ha="center", va="bottom", fontsize=10,
                  color="white" if x != 0 else INK, zorder=4)
    for (i, j), top in (((0, 1), 92), ((1, 2), 104), ((0, 2), 116)):
        a, b, p = mcnemar(hits[BLUE[i][0]], hits[BLUE[j][0]])
        left.plot([i, i, j, j], [top - 2, top, top, top - 2], color=INK, linewidth=0.8, clip_on=False)
        left.text((i + j) / 2, top + 0.8, f"{a}–{b},  $p$ = {pvalue(p)}", ha="center", va="bottom", fontsize=9)
    left.set_xticks(range(3), [m[1] for m in BLUE], fontsize=11)
    left.set_ylim(0, 100)
    left.set_yticks(range(0, 101, 20))
    left.set_ylabel("acurácia (%)", fontsize=11)
    left.yaxis.grid(True, color=GRID, linewidth=0.6, zorder=0)
    left.set_axisbelow(True)
    left.set_title("(a)", loc="left", fontsize=12, fontweight="bold", pad=38)
    # (b) Matriz tarefa × condição: célula escura = acertou, clara = errou.
    for x, (run, label, color) in enumerate(BLUE):
        for y, ok in enumerate(hits[run]):
            right.add_patch(matplotlib.patches.Rectangle((x - 0.45, y - 0.42), 0.9, 0.84, zorder=2,
                            facecolor=CORRECT if ok else WRONG, edgecolor="white", linewidth=1))
            if ok:
                right.text(x, y, "✓", ha="center", va="center", color="white", fontsize=10,
                           fontfamily="DejaVu Sans", zorder=3)
    right.set_xlim(-0.5, 2.5)
    right.set_ylim(n - 0.5, -0.5)
    right.set_xticks(range(3), [m[1] for m in BLUE], fontsize=11)
    right.set_yticks(range(n), [t.split("_")[-1] for t in ids], fontsize=9)
    right.set_ylabel("ID da tarefa (multi_turn_base_…)", fontsize=11)
    right.tick_params(length=0)
    for side in ("left", "bottom"):
        right.spines[side].set_visible(False)
    right.set_title("(b)", loc="left", fontsize=12, fontweight="bold", pad=38)
    right.legend(handles=[matplotlib.patches.Patch(facecolor=CORRECT, label="correta"),
                          matplotlib.patches.Patch(facecolor=WRONG, label="incorreta")],
                 loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=10)
    fig.text(0.01, 0.015, NOTE + "; mesmos dados, $r$ = 16, $\\alpha$ = 32, seed 42 nos dois adaptadores.\n"
             f"(a) Barras de erro: IC de Wilson a 95% ($n$ = {n}). Colchetes: pares discordantes (esq.–dir.) "
             "e $p$ do teste de McNemar exato bicaudal. (b) Resultado por tarefa.", fontsize=8.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.08, 1, 1), w_pad=3)
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"qlora-accuracy.{ext}", dpi=300, facecolor="white")
    plt.rcdefaults()


def context(rows, ids):
    """Linha do tempo por tarefa: um quadrado por passo, faixa de cima LoRA, de baixo QLoRA."""
    plt.rcParams.update(FONT)
    lora, qlora = steps("xl"), steps("xq")
    same, apart = "#c6dbef", "#08519c"
    fig, ax = plt.subplots(figsize=(10, 5.6))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    width = max(len(t) for t in (*lora.values(), *qlora.values()))
    for y, task in enumerate(ids):
        a, b = lora.get(task, []), qlora.get(task, [])
        k = next((j for j, (x, z) in enumerate(zip(a, b)) if x[3] != z[3]), None)
        if k is None and len(a) != len(b):
            k = min(len(a), len(b))
        for lane, (trace, run) in enumerate(((a, "xl"), (b, "xq"))):
            yy = 2.6 * y + 1.1 * lane
            for j in range(len(trace)):
                ax.add_patch(matplotlib.patches.Rectangle((j + 0.06, yy), 0.88, 0.9, linewidth=0,
                             facecolor=apart if k is not None and j >= k else same))
            ok = rows[run][task]["ok"]
            ax.text(width + 0.4, yy + 0.45, "✓" if ok else "✗", ha="center", va="center", fontsize=9,
                    color=apart if ok else MUTED, fontfamily="DejaVu Sans")
            ax.text(-0.25, yy + 0.45, ("LoRA", "QLoRA")[lane], ha="right", va="center", fontsize=7.5, color=MUTED)
        ax.text(-2.3, 2.6 * y + 1.0, task.split("_")[-1], ha="right", va="center", fontsize=10, color=INK)
        if k is not None:
            ax.plot([k, k], [2.6 * y - 0.15, 2.6 * y + 2.15], color=INK, linewidth=1.4)
            # Se uma faixa é muito mais longa (163: QLoRA em laço), o rótulo vai ao lado da faixa curta.
            long_b = len(b) - len(a) > 3
            ax.text((len(a) if long_b else max(len(a), len(b))) + 0.3, 2.6 * y + (0.45 if long_b else 1.0), f"diverge no passo {k} ({a[k][2] / 1000:.1f} mil tokens)"
                    .replace(".", ","), va="center", fontsize=8.5, color=INK)
    ax.text(-2.3, -1.2, "tarefa", ha="right", va="center", fontsize=9, color=MUTED)
    ax.text(width + 0.4, -1.2, "acertou", ha="center", va="center", fontsize=9, color=MUTED)
    ax.set_xlim(-3.2, width + 1)
    ax.set_ylim(2.6 * len(ids), -1.8)
    ax.set_xticks([j + 0.5 for j in range(0, width, 2)], range(0, width, 2), fontsize=9, color=INK)
    ax.tick_params(axis="x", length=0)
    ax.set_yticks([])
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_bounds(0, width)
    ax.spines["bottom"].set_color(MUTED)
    ax.set_xlabel("passo da conversa (chamada ao modelo, em ordem)", fontsize=10)
    ax.legend(handles=[matplotlib.patches.Patch(facecolor=same, label="mesmas chamadas nos dois adaptadores"),
                       matplotlib.patches.Patch(facecolor=apart, label="a partir da primeira divergência"),
                       matplotlib.lines.Line2D([], [], color=INK, linewidth=1.4, label="primeira divergência")],
              loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False, fontsize=9)
    fig.text(0.01, 0.015, NOTE + ".\nCada quadrado é uma chamada ao modelo. Em 8 de 12 tarefas LoRA e QLoRA fazem "
             "as mesmas chamadas em todos os passos;\nnas 4 restantes divergem cedo (passos 0–2, 6–8 mil tokens). "
             "Tarefa 163: QLoRA entra em laço e é encerrada após 21 passos.", fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"qlora-context.{ext}", dpi=300, facecolor="white")
    plt.rcdefaults()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, ids = results()
    accuracy(rows, ids)
    context(rows, ids)


if __name__ == "__main__":
    main()
