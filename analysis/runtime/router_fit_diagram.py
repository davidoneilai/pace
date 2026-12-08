"""Esquema do roteador logístico: ajuste nas 60 tarefas de desenvolvimento, uso congelado nas 90 inéditas.

    python3 analysis/runtime/router_fit_diagram.py

Escreve `reports/runtime/figures/router-fit.{png,svg}`.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "reports" / "runtime" / "figures"
INK, MUTED, DARK, MID, EDGE, PALE, PANEL = "#0b0b0b", "#52514e", "#08519c", "#2171b5", "#9ecae1", "#deebf7", "#f3f7fb"


def node(ax, x, y, w, h, title, body, style):
    fill, edge, ink = {"data": ("white", MID, INK), "model": (DARK, DARK, "white"),
                       "out": (PALE, MID, INK)}[style]
    ax.add_patch(matplotlib.patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.1",
                                                   facecolor=fill, edgecolor=edge, linewidth=1.3, zorder=2))
    if body:
        ax.text(x + w / 2, y + h - 0.32, title, ha="center", va="center", fontsize=11.5, fontweight="bold",
                color=ink if style == "model" else DARK, zorder=3)
        ax.text(x + w / 2, y + (h - 0.45) / 2, body, ha="center", va="center", fontsize=10.5, color=ink,
                linespacing=1.45, zorder=3)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=12, fontweight="bold",
                color=DARK, zorder=3)


def arrow(ax, start, end):
    ax.annotate("", xy=end, xytext=start, zorder=1, arrowprops={
        "arrowstyle": "-|>,head_width=0.2,head_length=0.4", "color": MID, "linewidth": 1.4, "shrinkA": 0,
        "shrinkB": 0})


def main():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
                         "mathtext.fontset": "dejavusans"})
    fig, ax = plt.subplots(figsize=(10, 5.0))
    # Faixas das duas fases: o que é ajustado e o que só é avaliado.
    for y, h, name in ((3.05, 2.15, "AJUSTE (desenvolvimento)"), (0.25, 2.55, "AVALIAÇÃO EXTERNA")):
        ax.add_patch(matplotlib.patches.FancyBboxPatch((0.1, y), 11.8, h, boxstyle="round,pad=0,rounding_size=0.15",
                                                       facecolor=PANEL, edgecolor="none", zorder=0))
        ax.text(0.3, y + h - 0.22, name, fontsize=9, fontweight="bold", color=MUTED, va="center")

    node(ax, 0.3, 3.25, 3.0, 1.55, "60 tarefas", "25 treino · 15 validação\n20 avaliação interna", "data")
    node(ax, 4.2, 3.25, 3.6, 1.55, "Ajuste logístico", "16 atributos padronizados\nrótulos ponderados", "data")
    node(ax, 0.3, 0.5, 3.0, 1.55, "90 tarefas inéditas", "somente a entrada", "data")
    node(ax, 4.2, 0.5, 3.6, 1.55, "Roteador congelado", r"$p(x) = \sigma\,(b + \mathbf{w}^{\top} z(x))$", "model")
    node(ax, 9.1, 1.4, 2.6, 0.8, "Plan+Act", None, "out")
    node(ax, 9.1, 0.35, 2.6, 0.8, "Direto", None, "out")

    arrow(ax, (3.3, 4.025), (4.2, 4.025))
    arrow(ax, (3.3, 1.275), (4.2, 1.275))
    arrow(ax, (6.0, 3.25), (6.0, 2.05))
    ax.text(6.12, 2.65, r"parâmetros $b$ e $\mathbf{w}$", fontsize=10, color=INK, va="center",
            bbox={"boxstyle": "round,pad=0.2", "fc": PANEL, "ec": "none"}, zorder=3)
    arrow(ax, (7.8, 1.5), (9.1, 1.8))
    arrow(ax, (7.8, 1.05), (9.1, 0.75))
    ax.text(8.45, 1.85, r"$p \geq 0{,}5$", fontsize=10.5, color=INK, ha="center", va="center")
    ax.text(8.45, 0.62, r"$p < 0{,}5$", fontsize=10.5, color=INK, ha="center", va="center")

    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.3)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.text(0.02, 0.025, "As 90 tarefas da avaliação externa não participam do ajuste; o roteador é aplicado "
             "com os parâmetros congelados.", fontsize=9, color=MUTED)
    fig.subplots_adjust(0.01, 0.07, 0.99, 0.99)
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"router-fit.{ext}", dpi=300, facecolor="white")


if __name__ == "__main__":
    main()
