"""QLoRA × LoRA do xLAM-2-3B (mesmos dados, r, α, dropout e seed; só muda o método) em prompts reais do BFCL-MT.

    <venv mlx-lm>/bin/python -I analysis/sft/qlora_vs_lora.py <base bf16> <base 4 bits> <lora> <qlora> \\
        <requests.json> <índices> <saída.json>

Pergunta (Lucas Oliveira, 2026-11-13): a diferença entre QLoRA e LoRA aparece quando o histórico do multi-turn
cresce? No iPhone o adaptador roda sobre a base MLX 4 bits (afim, grupos de 64), aplicado em runtime; o LoRA foi
treinado sobre a base bf16 e o QLoRA sobre uma base 4 bits (NF4 do bitsandbytes), que não é a mesma quantização.

Variantes: base bf16, base 4 bits, cada adaptador fundido em bf16 (W + (α/r)·B·A, o modelo treinado) e cada um em
runtime sobre a base 4 bits (o que roda no aparelho). Para cada prompt (passos crescentes da mesma tarefa): logits do
último token do prompt e 64 tokens greedy. Fidelidade = o 4 bits concorda com o próprio adaptador em bf16.
"""
import gc
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
import mlx.core as mx  # noqa: E402
from lora_check import compare, fuse, peft, runtime, trace  # noqa: E402
from mlx_lm import load  # noqa: E402


def main():
    bf16, q4, lora, qlora, requests, indices, out = sys.argv[1:8]
    items = json.loads(Path(requests).read_text())
    picked = [items[int(i)] for i in indices.split(",")]
    adapters = {"lora": peft(Path(lora)), "qlora": peft(Path(qlora))}
    variants = [("base_bf16", bf16, None, None), ("base_q4", q4, None, None),
                ("lora_bf16", bf16, "lora", fuse), ("qlora_bf16", bf16, "qlora", fuse),
                ("lora_q4", q4, "lora", runtime), ("qlora_q4", q4, "qlora", runtime)]
    traces, prompts = {}, []
    for name, path, adapter, apply in variants:
        started = time.time()
        model, tok = load(path)
        if adapter:
            apply(model, *adapters[adapter])
        if not prompts:
            prompts = [tok.apply_chat_template(x["req"]["messages"], tools=x["req"].get("tools"),
                                               add_generation_prompt=True) for x in picked]
        traces[name] = [trace(model, ids) for ids in prompts]
        texts = [tok.decode(t[1]) for t in traces[name]]
        traces[name + "_text"] = texts
        print(f"{name}: {time.time() - started:.0f} s", flush=True)
        del model
        gc.collect()
        mx.clear_cache()
    rows = []
    for k, item in enumerate(picked):
        get = lambda n: traces[n][k]  # noqa: E731
        rows.append({
            "id": item["id"], "turn": item["turn"], "step": item["step"], "prompt_tokens": len(prompts[k]),
            "fidelity_lora: q4 vs bf16": compare(get("lora_q4"), get("lora_bf16")),
            "fidelity_qlora: q4 vs bf16": compare(get("qlora_q4"), get("qlora_bf16")),
            "control: base q4 vs bf16": compare(get("base_q4"), get("base_bf16")),
            "lora vs qlora (bf16)": compare(get("lora_bf16"), get("qlora_bf16")),
            "lora vs qlora (q4)": compare(get("lora_q4"), get("qlora_q4")),
            "texts": {n: traces[n + "_text"][k] for n, *_ in variants},
        })
        r = rows[-1]
        print(r["prompt_tokens"], {key: r[key]["greedy_prefix_equal"] for key in r if ":" in key or " vs " in key},
              flush=True)
    Path(out).write_text(json.dumps({"lora": lora, "qlora": qlora, "steps": 64, "rows": rows},
                                    ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
