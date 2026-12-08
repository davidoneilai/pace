#!/bin/zsh
# Destilação multi-turno, variante B (reports/distill/PROTOCOL-devr.md, adendo de 2026-11-26): 40 dev_r × destilado B,
# com a pilha adotada nos 4 SLMs. As linhas de base são as mesmas da variante A (dgt, dmt, dlt, rv1/dqb).
cd "$(dirname "$0")/../../.."  # raiz do repositório
export IPHONE_URL=${IPHONE_URL:-"http://127.0.0.1:18080"}
export OPENAI_BASE_URL=${OPENAI_BASE_URL:-"$IPHONE_URL/v1"}
IDS=$(python3 -c "import json;print(','.join(json.load(open('results/bfcl-mt/slice-recov.json'))['dev_r']))")
P=.bfcl-venv/bin/python
export BENCH_RUNS="dgb@gemma4_distb:nt-dacs-persist-kv,dmb@minicpm5_distb:nt-dacs-persist-kv,dlb@lfm3_distb:nt-dacs-persist-kv,dqe@qwen35_distb:dacs-persist-kv"
BENCH_SLM=gemma4_distb   $P analysis/runtime/run_eval.py dgb $IDS nt-dacs-persist-kv
BENCH_SLM=minicpm5_distb $P analysis/runtime/run_eval.py dmb $IDS nt-dacs-persist-kv
BENCH_SLM=lfm3_distb     $P analysis/runtime/run_eval.py dlb $IDS nt-dacs-persist-kv
BENCH_SLM=qwen35_distb   $P analysis/runtime/run_eval.py dqe $IDS dacs-persist-kv
echo "$(date +%T) ALL DONE"
