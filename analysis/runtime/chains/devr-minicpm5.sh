#!/bin/zsh
# Estágio 1 da cascata MiniCPM5 → Qwen3.5 (reports/PLAN-reinvestimento.md, seção 4): MiniCPM5 com a pilha adotada nas
# 40 tarefas dev_r (results/bfcl-mt/slice-recov.json), 1 rodada. O Qwen3.5 nas mesmas tarefas já está em rv1.
cd "$(dirname "$0")/../../.."  # raiz do repositório
export IPHONE_URL=${IPHONE_URL:-"http://127.0.0.1:18080"}
export OPENAI_BASE_URL=${OPENAI_BASE_URL:-"$IPHONE_URL/v1"}
IDS=$(python3 -c "import json;print(','.join(json.load(open('results/bfcl-mt/slice-recov.json'))['dev_r']))")
P=.bfcl-venv/bin/python
export BENCH_RUNS="rvm@minicpm5:nt-dacs-persist-kv"
BENCH_SLM=minicpm5 $P analysis/runtime/run_eval.py rvm $IDS nt-dacs-persist-kv
echo "$(date +%T) ALL DONE"
