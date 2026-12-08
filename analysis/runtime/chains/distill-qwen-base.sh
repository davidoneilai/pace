#!/bin/zsh
# Qwen3.5 base nas 40 dev_r no build atual (dqb): o check de 5 tarefas (dqc, 2026-11-26) deu 5/5 trajetórias
# diferentes de rv1, então rv1 não serve de linha de base (reports/distill/PROTOCOL-devr.md).
cd "$(dirname "$0")/../../.."  # raiz do repositório
export IPHONE_URL=${IPHONE_URL:-"http://127.0.0.1:18080"}
export OPENAI_BASE_URL=${OPENAI_BASE_URL:-"$IPHONE_URL/v1"}
IDS=$(python3 -c "import json;print(','.join(json.load(open('results/bfcl-mt/slice-recov.json'))['dev_r']))")
export BENCH_RUNS="dqb@qwen35:dacs-persist-kv"
BENCH_SLM=qwen35 .bfcl-venv/bin/python analysis/runtime/run_eval.py dqb $IDS dacs-persist-kv
echo "$(date +%T) ALL DONE"
