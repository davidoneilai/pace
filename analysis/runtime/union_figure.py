"""Complementaridade entre Qwen3.5 (Q), MiniCPM5 (M) e Gemma4 (G) nas 32 tarefas do TEST, por configuração.

    python3 analysis/runtime/union_figure.py

Contagens transcritas da figura original (o script que a gerava não está no repositório);
escreve `reports/runtime/figures/test-union.{png,svg}`.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "reports" / "runtime" / "figures"
GROUPS = ["Só Q", "Só M", "Só G", "Q+M", "Q+G", "M+G", "Q+M+G", "Falhas\ncomuns"]
# (rótulo, cor, contagens por grupo): azuis do claro ao escuro, legíveis em escala de cinza.
CONFIGS = [
    ("Referência (união 14)", "#c6dbef", [5, 5, 0, 2, 0, 1, 1, 18]),
    ("Pilha adotada (união 12)", "#08519c", [3, 4, 0, 3, 0, 1, 1, 20]),
    ("Pilha com Qwen em versão nova (união 12)", "#4292c6", [3, 3, 0, 4, 0, 1, 1, 20]),
]
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def main():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"]})
    fig, ax = plt.subplots(figsize=(10, 4.8))
    width = 0.26
    for i, (label, color, counts) in enumerate(CONFIGS):
        xs = [g + (i - 1) * width for g in range(len(GROUPS))]
        ax.bar(xs, counts, width=width, color=color, edgecolor=INK, linewidth=0.6, label=label, zorder=2)
        for x, c in zip(xs, counts):
            ax.text(x, c + 0.3, str(c), ha="center", va="bottom", fontsize=9, color=INK if c else MUTED)
    ax.set_xticks(range(len(GROUPS)), GROUPS, fontsize=10, color=INK)
    ax.set_ylabel("tarefas (n = 32)", fontsize=11)
    ax.set_ylim(0, 23)
    ax.yaxis.grid(True, color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=INK, labelsize=10)
    ax.legend(frameon=False, fontsize=10, loc="upper left")
    fig.text(0.01, 0.015, "Cada tarefa é contada em um único grupo, conforme os modelos que a acertam "
             "(Q = Qwen3.5, M = MiniCPM5, G = Gemma4). União = tarefas acertadas por pelo menos um modelo.",
             fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"test-union.{ext}", dpi=300, facecolor="white")


if __name__ == "__main__":
    main()
