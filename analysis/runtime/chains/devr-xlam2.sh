#!/bin/zsh
# Viabilidade da destilação (PROTOCOL-xlam2-devr.md): xLAM-2-3B + LoRA nas 40 dev_r × {rt-base-kv, dacs-persist-kv},
# 1 rodada; depois a base xLAM-2 sem LoRA em rt-base-kv. Comparação: Qwen3.5 em rv1 e MiniCPM5 em rvm.
cd "$(dirname "$0")/../../.."  # raiz do repositório
export IPHONE_URL=${IPHONE_URL:-"http://127.0.0.1:18080"}
export OPENAI_BASE_URL=${OPENAI_BASE_URL:-"$IPHONE_URL/v1"}
IDS=$(python3 -c "import json;print(','.join(json.load(open('results/bfcl-mt/slice-recov.json'))['dev_r']))")
P=.bfcl-venv/bin/python
export BENCH_RUNS="rvx@xlam2_sft:rt-base-kv+dacs-persist-kv,rvb@xlam2:rt-base-kv"
BENCH_SLM=xlam2_sft $P analysis/runtime/run_eval.py rvx $IDS rt-base-kv dacs-persist-kv
BENCH_SLM=xlam2     $P analysis/runtime/run_eval.py rvb $IDS rt-base-kv
echo "$(date +%T) ALL DONE"
