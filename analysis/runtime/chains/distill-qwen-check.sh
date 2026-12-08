#!/bin/zsh
# Antes de reaproveitar o Qwen3.5 base de rv1 (2026-11-15) como linha de base da destilação: as 5 primeiras dev_r no
# build atual. Se as 5 trajetórias forem idênticas às de rv1, rv1 vale; senão, roda as 40 (dqb).
cd "$(dirname "$0")/../../.."  # raiz do repositório
export IPHONE_URL=${IPHONE_URL:-"http://127.0.0.1:18080"}
export OPENAI_BASE_URL=${OPENAI_BASE_URL:-"$IPHONE_URL/v1"}
IDS=$(python3 -c "import json;print(','.join(json.load(open('results/bfcl-mt/slice-recov.json'))['dev_r'][:5]))")
export BENCH_RUNS="dqc@qwen35:dacs-persist-kv"
BENCH_SLM=qwen35 .bfcl-venv/bin/python analysis/runtime/run_eval.py dqc $IDS dacs-persist-kv
echo "$(date +%T) ALL DONE"
