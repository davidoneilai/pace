"""Esquema do reuso de contexto entre passos e tarefas (prefixo em RAM × prefixo persistido em disco).

    python3 analysis/runtime/prefix_diagram.py

Escreve `reports/runtime/figures/prefix-reuse.{png,svg}`. Diagrama ilustrativo: larguras não são proporcionais
aos tokens.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "reports" / "runtime" / "figures"
INK, MUTED = "#0b0b0b", "#52514e"
# Estado do trecho do contexto -> (preenchimento, cor do texto, hachura, rótulo da legenda).
STATES = {
    "ram": ("#08519c", "white", None, "Reutilizado da RAM (cache KV em memória)"),
    "disk": ("#4292c6", "white", "///", "Recuperado do disco (prefixo persistido)"),
    "new": ("#deebf7", INK, None, "Processado agora (prefill ou geração)"),
}
# (título, [(texto, largura, estado)]).
ROWS = [
    ("Tarefa A, passo 1: catálogo de ferramentas inédito",
     [("Sistema + ferramentas", 4.4, "new"), ("Pedido A", 2.5, "new"), ("Geração", 2.5, "new")]),
    ("Tarefa A, passo 2: mesmo diálogo",
     [("Sistema + ferramentas", 4.4, "ram"), ("Histórico A", 2.5, "ram"), ("Observação + geração", 2.5, "new")]),
    ("Tarefa B, passo 1: catálogo já persistido",
     [("Sistema + ferramentas", 4.4, "disk"), ("Pedido B", 2.5, "new"), ("Geração", 2.5, "new")]),
]


def main():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
                         "hatch.color": "#c6dbef", "hatch.linewidth": 1.0})
    fig, ax = plt.subplots(figsize=(10, 4.6))
    gap, height = 0.1, 0.62
    for r, (title, blocks) in enumerate(ROWS):
        y = -1.25 * r
        ax.text(0, y + height + 0.12, title, fontsize=11, fontweight="bold", color=INK, va="bottom")
        x = 0
        for text, width, state in blocks:
            fill, ink, hatch, _ = STATES[state]
            ax.add_patch(matplotlib.patches.FancyBboxPatch(
                (x, y), width, height, boxstyle="round,pad=0,rounding_size=0.06", facecolor=fill, hatch=hatch,
                edgecolor="#08519c", linewidth=0.9))
            ax.text(x + width / 2, y + height / 2, text, ha="center", va="center", fontsize=10.5, color=ink,
                    bbox={"boxstyle": "round,pad=0.2", "fc": fill, "ec": "none"} if hatch else None)
            x += width + gap
    # Eixo implícito: o contexto cresce da esquerda para a direita.
    bottom = -1.25 * (len(ROWS) - 1) - 0.35
    ax.annotate("", xy=(9.6, bottom), xytext=(0, bottom),
                arrowprops={"arrowstyle": "-|>", "color": MUTED, "linewidth": 0.9})
    ax.text(0, bottom - 0.12, "ordem dos tokens no contexto do passo", fontsize=9, color=MUTED, va="top")
    ax.legend(handles=[matplotlib.patches.Patch(facecolor=f, hatch=h, edgecolor="#08519c", label=lab)
                       for f, _, h, lab in STATES.values()],
              loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=3, frameon=False, fontsize=9.5,
              handlelength=2.2, handleheight=1.2)
    ax.set_xlim(-0.1, 9.8)
    ax.set_ylim(bottom - 0.5, height + 0.6)
    ax.axis("off")
    fig.text(0.01, 0.015, "Esquema ilustrativo; larguras não proporcionais ao número de tokens.",
             fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"prefix-reuse.{ext}", dpi=300, facecolor="white")


if __name__ == "__main__":
    main()
