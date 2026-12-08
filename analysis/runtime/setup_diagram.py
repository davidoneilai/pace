"""Esquema do arranjo experimental: avaliador BFCL no Mac, inferência no iPhone.

    python3 analysis/runtime/setup_diagram.py

Escreve `reports/runtime/figures/setup.{png,svg}`.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "reports" / "runtime" / "figures"
INK, MUTED, DARK, MID, LIGHT, PANEL = "#0b0b0b", "#52514e", "#08519c", "#6baed6", "#deebf7", "#f3f7fb"
# (x, y, título, itens, estilo): estilo "main" = componente que conversa pela rede, "sub" = o que ele aciona.
BOXES = [
    (0.5, 3.0, "Avaliador BFCL", ["Orquestração dos turnos", "DAC", "Simulador com estado"], "main"),
    (0.5, 0.6, "Verificação", ["Checagem oficial do BFCL", "Estado e resultados", "Métricas por tarefa"], "sub"),
    (7.5, 3.0, "Servidor de inferência", ["Servidor HTTP", "MLX", "GPU Metal (fila serial)"], "main"),
    (7.5, 0.6, "Gestão de contexto", ["Cache de sistema, turno e conversa", "Persistência em disco",
                                       "Guardas de geração"], "sub"),
]
W, H = 4.0, 1.9


def box(ax, x, y, title, items, style):
    fill, edge = (LIGHT, DARK) if style == "main" else ("white", MID)
    ax.add_patch(matplotlib.patches.FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0,rounding_size=0.12",
                                                   facecolor=fill, edgecolor=edge, linewidth=1.4, zorder=2))
    ax.text(x + W / 2, y + H - 0.38, title, ha="center", va="center", fontsize=12, fontweight="bold",
            color=DARK, zorder=3)
    ax.text(x + W / 2, y + H / 2 - 0.2, "\n".join(items), ha="center", va="center", fontsize=10.5,
            color=INK, linespacing=1.5, zorder=3)


def arrow(ax, start, end, label=None, above=True):
    ax.annotate("", xy=end, xytext=start, zorder=1,
                arrowprops={"arrowstyle": "-|>,head_width=0.25,head_length=0.5", "color": DARK, "linewidth": 1.4,
                            "shrinkA": 0, "shrinkB": 0})
    if label:
        ax.text((start[0] + end[0]) / 2, start[1] + (0.14 if above else -0.14), label, ha="center",
                va="bottom" if above else "top", fontsize=10, color=INK)


def main():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"]})
    fig, ax = plt.subplots(figsize=(10, 4.9))
    # Um painel por máquina, com o nome no topo.
    for x, name in ((0.2, "Mac (host do benchmark)"), (7.2, "iPhone 16 Pro (dispositivo)")):
        ax.add_patch(matplotlib.patches.FancyBboxPatch((x, 0.3), W + 0.6, 5.25, zorder=0, facecolor=PANEL,
                     edgecolor="none", boxstyle="round,pad=0,rounding_size=0.18"))
        ax.text(x + 0.25, 5.25, name, fontsize=11, color=MUTED, va="center", fontweight="bold")
    for b in BOXES:
        box(ax, *b)
    left, right = 0.5 + W, 7.5
    arrow(ax, (left, 4.35), (right, 4.35), "Mensagens e ferramentas")
    arrow(ax, (right, 3.55), (left, 3.55), "Chamadas + telemetria", above=False)
    ax.text((left + right) / 2, 3.95, "HTTP", ha="center", va="center", fontsize=9, color=MUTED, style="italic")
    for x in (0.5, 7.5):
        arrow(ax, (x + W / 2, 3.0), (x + W / 2, 0.6 + H))
    ax.set_xlim(0, 12)
    ax.set_ylim(0.1, 5.7)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout(pad=0.3)
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"setup.{ext}", dpi=300, facecolor="white")


if __name__ == "__main__":
    main()
