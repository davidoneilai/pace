"""Opção A (especulação exata): onde a verificação em lote (2 tokens) discorda do decode comum (1 token)?

    IPHONE_URL=http://127.0.0.1:18080 python3 analysis/runtime/exact_check.py <requests.json> <saída.jsonl> \\
        <índices> [max_tokens] [modelo]

Cada requisição gravada (DEV) roda em `/v1/debug/exact` (`MLXPhoneBackend.benchExact`): trajetória greedy do decode
comum e, em cada passo, a mesma posição numa passada de 2 tokens. Grava as discordâncias com a margem top-1 − top-2
dos logits do decode comum e da passada em lote, e a distribuição das margens de todos os passos.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from microbench import cool, post  # noqa: E402


def main():
    items = json.loads(Path(sys.argv[1]).read_text())
    out_path, indices = Path(sys.argv[2]), [int(i) for i in sys.argv[3].split(",")]
    limit = int(sys.argv[4]) if len(sys.argv) > 4 else 256
    model = sys.argv[5] if len(sys.argv) > 5 else "qwen35:direct"
    with out_path.open("a") as out:
        for index in indices:
            waited = cool()
            resp = post("/v1/debug/exact", {**items[index]["req"], "model": model, "max_tokens": limit}, timeout=1800)
            row = {"index": index, "id": items[index]["id"], "cooled_s": waited, **resp.get("result", resp),
                   "thermal": resp.get("thermal")}
            out.write(json.dumps(row) + "\n")
            out.flush()
            print(index, row.get("steps"), "discordâncias:", [(f["position"], round(f["seq_margin"], 3))
                                                              for f in row.get("flips", [])],
                  "p05 margem:", row.get("margin_quantiles", {}).get("p05"), "replay≠:", row.get("replay_mismatches"),
                  flush=True)


if __name__ == "__main__":
    main()
