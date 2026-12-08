#!/bin/zsh
# Confirmação do Gemma 4 destilado (variante B) nas 60 tarefas `final`, nunca executadas antes
# (reports/distill/PROTOCOL-gemma-final.md). Base com o mesmo template (gemma4_tpl) e destilado B (gemma4_distb),
# ambos com a pilha `nt-dacs-persist-kv`, 1 rodada cada.
cd "$(dirname "$0")/../../.."  # raiz do repositório
export IPHONE_URL=${IPHONE_URL:-"http://127.0.0.1:18080"}
export OPENAI_BASE_URL=${OPENAI_BASE_URL:-"$IPHONE_URL/v1"}
IDS=$(python3 -c "import json;print(','.join(json.load(open('results/bfcl-mt/slice-recov.json'))['final']))")
P=.bfcl-venv/bin/python
export BENCH_RUNS="fgt@gemma4_tpl:nt-dacs-persist-kv,fgb@gemma4_distb:nt-dacs-persist-kv"
BENCH_SLM=gemma4_tpl   $P analysis/runtime/run_eval.py fgt $IDS nt-dacs-persist-kv
BENCH_SLM=gemma4_distb $P analysis/runtime/run_eval.py fgb $IDS nt-dacs-persist-kv
echo "$(date +%T) ALL DONE"
