"""Custo do prefixo persistente no iPhone: construir × gravar × ler, por modelo (TEST, 32 tarefas).

    python3 analysis/runtime/prefix_cost_figure.py

Lê o campo `device` de `results/bfcl-mt/dac/t{q,m,g}{A,B}/trace.jsonl`, só na condição com prefixo persistente
(`persist_prefix`), e escreve `reports/runtime/figures/prefix-cost.{png,svg}`. Não usa o iPhone.
"""
import json
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DAC = ROOT / "results" / "bfcl-mt" / "dac"
OUT = ROOT / "reports" / "runtime" / "figures"
MODELS = [("q", "Qwen3.5-2B"), ("m", "MiniCPM5-2B"), ("g", "Gemma 4 E2B")]
# (campo, rótulo, cor): azuis do escuro ao claro, legíveis em escala de cinza.
PHASES = [("prefix_build_ms", "Construção (prefill do prefixo)", "#08519c"),
          ("prefix_save_ms", "Serialização + escrita no disco", "#4292c6"),
          ("prefix_load_ms", "Leitura + restauração do disco", "#c6dbef")]
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def samples(model):
    out = {field: [] for field, *_ in PHASES}
    for run in (f"t{model}A", f"t{model}B"):
        for line in (DAC / run / "trace.jsonl").read_text().splitlines():
            device = json.loads(line).get("device") or {}
            if device.get("persist_prefix"):
                for field in out:
                    if device.get(field):
                        out[field].append(device[field] / 1000)
    return out


def seconds(v):
    text = f"{v:.1f} s" if v >= 1 else f"{1000 * v:.0f} ms"
    return text.replace(".", ",")


def main():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"]})
    fig, ax = plt.subplots(figsize=(10, 4.8))
    rng = random.Random(7)
    width = 0.26
    counts = {}
    for g, (model, name) in enumerate(MODELS):
        data = samples(model)
        for i, (field, label, color) in enumerate(PHASES):
            xs = data[field]
            counts[field] = counts.get(field, 0) + len(xs)
            x = g + (i - 1) * width
            mean = sum(xs) / len(xs)
            ax.bar(x, mean, width=width, color=color, edgecolor=INK, linewidth=0.6, zorder=2,
                   label=label if g == 0 else None)
            # Cada medição como ponto, para mostrar a dispersão em torno da média.
            ax.scatter([x + rng.uniform(-0.07, 0.07) for _ in xs], xs, s=7, facecolor="white", edgecolor=INK,
                       linewidths=0.5, zorder=3, alpha=0.8)
            ax.text(x, max(xs) * 1.25, seconds(mean), ha="center", va="bottom", fontsize=9, color=INK)
    ax.set_yscale("log")
    ax.set_ylim(1e-3, 150)
    ax.set_xticks(range(len(MODELS)), [m[1] for m in MODELS], fontsize=11, color=INK)
    ax.set_ylabel("tempo por operação (s, escala log)", fontsize=11)
    ax.yaxis.grid(True, which="major", color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=INK, labelsize=10)
    ax.legend(frameon=False, fontsize=10, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3)
    fig.text(0.01, 0.015, "iPhone 16 Pro, BFCL v4 Multi-Turn TEST (32 tarefas), condição com prefixo persistente, "
             "rodadas A e B. Barras: média; pontos: medições individuais\n"
             f"(construção n = {counts['prefix_build_ms'] // 3}, escrita n = {counts['prefix_save_ms'] // 3}, "
             f"leitura n = {counts['prefix_load_ms'] // 3} por modelo). Ler do disco custa 2–3 ordens de grandeza "
             "menos que reconstruir o prefixo.", fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"prefix-cost.{ext}", dpi=300, facecolor="white")


if __name__ == "__main__":
    main()
