"""Esquema conceitual: roteamento entre modelos (a) × entre estratégias do mesmo modelo (b).

    python3 analysis/runtime/routing_diagram.py

Escreve `reports/runtime/figures/routing.{png,svg}`.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "reports" / "runtime" / "figures"
INK, MUTED, DARK, MID, EDGE, PALE = "#0b0b0b", "#52514e", "#08519c", "#2171b5", "#9ecae1", "#deebf7"
# (letra, título, roteador, saídas, nota à direita).
PANELS = [
    ("a", "Roteamento entre modelos", "Roteador", ["Modelo A", "Modelo B"], "Escolhe quais pesos\nexecutar"),
    ("b", "Roteamento entre estratégias do mesmo modelo", "Roteador\nlogístico", ["Direto", "Plan+Act"],
     "Qwen3-1.7B\npesos inalterados"),
]


def node(ax, x, y, w, h, text, fill, edge, ink):
    ax.add_patch(matplotlib.patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.1",
                                                   facecolor=fill, edgecolor=edge, linewidth=1.3, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=11.5, color=ink, linespacing=1.3,
            fontweight="bold" if fill == DARK else "normal", zorder=3)


def arrow(ax, start, end):
    ax.annotate("", xy=end, xytext=start, zorder=1, arrowprops={
        "arrowstyle": "-|>,head_width=0.2,head_length=0.4", "color": MID, "linewidth": 1.4, "shrinkA": 0,
        "shrinkB": 0})


def main():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"]})
    fig, ax = plt.subplots(figsize=(10, 5.2))
    for k, (letter, title, router, outs, note) in enumerate(PANELS):
        base = 3.45 - 3.3 * k  # centro vertical do painel
        ax.text(0.2, base + 1.35, f"({letter})", fontsize=12.5, fontweight="bold", color=INK, va="center")
        ax.text(0.75, base + 1.35, title, fontsize=12.5, fontweight="bold", color=DARK, va="center")
        node(ax, 0.2, base - 0.45, 2.2, 0.9, "Solicitação", "white", MID, INK)
        node(ax, 3.1, base - 0.45, 2.3, 0.9, router, DARK, DARK, "white")
        arrow(ax, (2.4, base), (3.1, base))
        for j, out in enumerate(outs):
            yy = base + (0.55 if j == 0 else -0.55)
            node(ax, 6.3, yy - 0.36, 2.6, 0.72, out, PALE, MID, INK)
            arrow(ax, (5.4, base), (6.3, yy))
        # Chave que agrupa as saídas e a nota do que muda entre elas.
        ax.plot([9.15, 9.3, 9.3, 9.15], [base + 0.91, base + 0.91, base - 0.91, base - 0.91], color=MUTED,
                linewidth=1.0)
        ax.plot([9.3, 9.45], [base, base], color=MUTED, linewidth=1.0)
        ax.text(9.6, base, note, fontsize=10.5, color=MUTED, va="center", linespacing=1.35)
    ax.plot([0.2, 11.8], [1.85, 1.85], color=EDGE, linewidth=0.8)
    ax.set_xlim(0, 12)
    ax.set_ylim(-0.95, 5.0)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.text(0.02, 0.03, "Esquema conceitual: em ambos os casos a seleção ocorre antes da primeira inferência.",
             fontsize=9, color=MUTED)
    fig.subplots_adjust(0.01, 0.07, 0.99, 0.99)
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"routing.{ext}", dpi=300, facecolor="white")


if __name__ == "__main__":
    main()
