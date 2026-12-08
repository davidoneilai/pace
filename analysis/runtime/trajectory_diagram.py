"""Esquema de uma trajetória sequencial no BFCL Multi-Turn: a saída de uma chamada vira argumento da próxima.

    python3 analysis/runtime/trajectory_diagram.py

Escreve `reports/runtime/figures/trajectory.{png,svg}`.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "reports" / "runtime" / "figures"
INK, MUTED = "#0b0b0b", "#52514e"
DARK, MID, EDGE, SOFT, PALE = "#08519c", "#2171b5", "#9ecae1", "#c6dbef", "#eef4fa"
SANS = ["Helvetica", "Arial", "DejaVu Sans"]
MONO = ["Menlo", "DejaVu Sans Mono"]
W, GAP, HEAD = 3.9, 0.55, 0.62
COLS = [0.2 + i * (W + GAP) for i in range(3)]
TOP, BOTTOM = (5.0, 3.0), (0.3, 3.4)  # (y, altura) de cada linha de painéis


def rbox(ax, x, y, w, h, fill, edge, lw=1.0, r=0.1, z=2):
    ax.add_patch(matplotlib.patches.FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                                   facecolor=fill, edgecolor=edge, linewidth=lw, zorder=z))


def panel(ax, col, row, number, title):
    x, (y, h) = COLS[col], row
    rbox(ax, x, y, W, h, "white", EDGE, lw=1.2, r=0.14)
    rbox(ax, x, y + h - HEAD, W, HEAD, DARK, DARK, r=0.14, z=3)
    ax.add_patch(matplotlib.patches.Rectangle((x, y + h - HEAD), W, 0.2, facecolor=DARK, linewidth=0, zorder=3))
    ax.add_patch(matplotlib.patches.Circle((x + 0.4, y + h - HEAD / 2), 0.2, facecolor="white", zorder=4))
    ax.text(x + 0.4, y + h - HEAD / 2, str(number), ha="center", va="center", fontsize=11, fontweight="bold",
            color=DARK, zorder=5)
    ax.text(x + 0.75, y + h - HEAD / 2, title, va="center", fontsize=12.5, fontweight="bold", color="white",
            zorder=5)
    return x, y, h


def card(ax, x, y, w, h, label):
    """Caixa interna com faixa de rótulo (ex.: 'Chamada de ferramenta'); devolve o topo da área de conteúdo."""
    rbox(ax, x, y, w, h, "white", EDGE, z=4)
    rbox(ax, x, y + h - 0.45, w, 0.45, PALE, EDGE, z=5)
    ax.text(x + 0.18, y + h - 0.225, label, va="center", fontsize=10.5, fontweight="bold", color=DARK, zorder=6)
    return y + h - 0.45


def inline(ax, x, y, parts, size=10):
    """Escreve pedaços de texto monoespaçado em sequência; os marcados ganham o destaque do valor reutilizado."""
    renderer = ax.figure.canvas.get_renderer()
    for text, mark in parts:
        t = ax.text(x, y, text, va="center", fontsize=size, fontfamily=MONO, color=INK, zorder=7,
                    bbox={"boxstyle": "round,pad=0.18", "fc": SOFT, "ec": MID, "lw": 0.8} if mark else None)
        box = t.get_window_extent(renderer).transformed(ax.transData.inverted())
        # A medida ignora espaços finais; soma a largura deles (fonte monoespaçada).
        trailing = len(text) - len(text.rstrip(" "))
        x = box.x1 + (0.08 if mark else 0) + trailing * (box.width / max(len(text.rstrip(" ")), 1))


def arrow(ax, start, end, dashed=False):
    ax.annotate("", xy=end, xytext=start, zorder=1, arrowprops={
        "arrowstyle": "-|>,head_width=0.22,head_length=0.45", "color": MID, "linewidth": 1.5,
        "linestyle": "--" if dashed else "-", "shrinkA": 0, "shrinkB": 0})


def main():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": SANS})
    fig, ax = plt.subplots(figsize=(10, 6.0))
    ax.set_xlim(0, 13.2)
    ax.set_ylim(0, 8.2)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)

    # 1. Pedido do usuário.
    x, y, h = panel(ax, 0, TOP, 1, "Solicitação")
    ax.text(x + 0.25, y + h - HEAD - 0.35, "pedido do usuário", fontsize=9, color=MUTED, va="center")
    rbox(ax, x + 0.25, y + 0.3, W - 0.5, 1.55, PALE, EDGE, r=0.12, z=4)
    ax.text(x + 0.45, y + 1.08, "“Text Carla: Manda o código.\nLook up the phone first.”", va="center",
            fontsize=10.5, style="italic", color=INK, linespacing=1.5, zorder=5)
    # 2. Primeira chamada.
    x, y, h = panel(ax, 1, TOP, 2, "Rodada 1")
    top = card(ax, x + 0.25, y + 0.45, W - 0.5, 1.5, "Chamada de ferramenta")
    inline(ax, x + 0.45, (y + 0.45 + top) / 2, [("buscarContato(nome: Carla)", False)])
    # 3. Saída do simulador.
    x, y, h = panel(ax, 2, TOP, 3, "Observação")
    top = card(ax, x + 0.25, y + 0.45, W - 0.5, 1.5, "Valor retornado")
    inline(ax, x + 0.45, (y + 0.45 + top) / 2, [("Carla: ", False), ("+15550102", True)])
    p3 = (x + W / 2, y)
    # 4. Segunda chamada, que usa o valor da observação.
    x, y, h = panel(ax, 0, BOTTOM, 4, "Rodada 2")
    top = card(ax, x + 0.25, y + 0.3, W - 0.5, 2.25, "Chamada de ferramenta")
    for k, parts in enumerate([[("enviarMensagem(", False)], [("  numero: ", False), ("+15550102", True), (",", False)],
                               [("  corpo: 'Manda o código.'", False)], [(")", False)]]):
        inline(ax, x + 0.45, top - 0.32 - 0.4 * k, parts)
    p4 = (x + W / 2, y + h)
    # 5. Estado do simulador depois da chamada.
    x, y, h = panel(ax, 1, BOTTOM, 5, "Estado final simulado")
    rbox(ax, x + 0.35, y + 1.05, W - 0.7, 0.75, PALE, EDGE, r=0.12, z=4)
    ax.add_patch(matplotlib.patches.Circle((x + 0.75, y + 1.425), 0.19, facecolor=MID, zorder=5))
    ax.text(x + 0.75, y + 1.425, "✓", ha="center", va="center", color="white", fontsize=11,
            fontfamily="DejaVu Sans", fontweight="bold", zorder=6)
    ax.text(x + 1.1, y + 1.425, "mensagem registrada", va="center", fontsize=11, fontweight="bold", color=INK,
            zorder=5)
    # 6. Critérios da avaliação.
    x, y, h = panel(ax, 2, BOTTOM, 6, "Avaliação")
    for k, item in enumerate(["seleção correta da ferramenta", "dependência respeitada", "efeito produzido no estado"]):
        yy = y + h - HEAD - 0.6 - 0.65 * k
        rbox(ax, x + 0.35, yy - 0.17, 0.34, 0.34, "white", MID, lw=1.3, r=0.05, z=4)
        ax.text(x + 0.52, yy, "✓", ha="center", va="center", color=DARK, fontsize=10, fontfamily="DejaVu Sans",
                fontweight="bold", zorder=5)
        ax.text(x + 0.9, yy, item, va="center", fontsize=10.5, color=INK, zorder=5)

    # Fluxo dentro de cada linha.
    for row in (TOP, BOTTOM):
        mid = row[0] + (row[1] - HEAD) / 2
        for c in range(2):
            arrow(ax, (COLS[c] + W + 0.06, mid), (COLS[c + 1] - 0.06, mid))
    # Dependência: o valor da observação (3) desce até o argumento da rodada 2 (4).
    turn = (TOP[0] + BOTTOM[0] + BOTTOM[1]) / 2
    ax.plot([p3[0], p3[0], p4[0]], [p3[1], turn, turn], color=MID, linewidth=1.5, linestyle="--", zorder=1)
    arrow(ax, (p4[0], turn), (p4[0], p4[1] + 0.04), dashed=True)
    ax.text((p3[0] + p4[0]) / 2, turn, "dependência: o valor retornado vira argumento", ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=DARK, zorder=3,
            bbox={"boxstyle": "round,pad=0.35", "fc": "white", "ec": MID, "lw": 1.0})

    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"trajectory.{ext}", dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.08)


if __name__ == "__main__":
    main()
