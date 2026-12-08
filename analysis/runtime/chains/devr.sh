#!/bin/zsh
# DEV-R do estudo de recuperabilidade (reports/recoverability/research_plan.md): 40 tarefas novas
# (results/bfcl-mt/slice-recov.json, dev_r) × {rt-base-kv, dacs-persist-kv}, Qwen3.5, 1 rodada. Trajetórias para a
# Fase 1 ampliada e fonte dos estados do contrafactual (Fase 2).
cd "$(dirname "$0")/../../.."  # raiz do repositório
export IPHONE_URL=${IPHONE_URL:-"http://127.0.0.1:18080"}
export OPENAI_BASE_URL=${OPENAI_BASE_URL:-"$IPHONE_URL/v1"}
IDS=$(python3 -c "import json;print(','.join(json.load(open('results/bfcl-mt/slice-recov.json'))['dev_r']))")
P=.bfcl-venv/bin/python
export BENCH_RUNS="rv1@qwen35:rt-base-kv+dacs-persist-kv"
BENCH_SLM=qwen35 $P analysis/runtime/run_eval.py rv1 $IDS rt-base-kv dacs-persist-kv
echo "$(date +%T) ALL DONE"
