#!/bin/zsh
# Retomada do TEST 2 da MTP (PROTOCOL-TEST-mtp2.md) depois da queda do elo USB em 2026-11-11 11:47: a resposta da
# tw1/176 (MTP) foi gerada no iPhone (serve-log 14:47:44Z) mas não chegou ao Mac. Sem apagar prefixos e sem refazer o
# aquecimento tw0: o run_eval.py pula as execuções já gravadas e refaz só as que faltam.
cd "$(dirname "$0")/../../.."  # raiz do repositório
export IPHONE_URL=${IPHONE_URL:-"http://127.0.0.1:18080"}
export OPENAI_BASE_URL=${OPENAI_BASE_URL:-"$IPHONE_URL/v1"}
IDS=$(python3 -c "import json;print(','.join(json.load(open('results/bfcl-mt/slice.json'))['test']))")
P=.bfcl-venv/bin/python
export BENCH_RUNS="tw1@qwen35:dacs-persist-kv+dacs-persist-mtp-kv,tw2@qwen35:dacs-persist-kv+dacs-persist-mtp-kv"
for R in tw1 tw2; do
  BENCH_SLM=qwen35 $P analysis/runtime/run_eval.py $R $IDS dacs-persist-kv dacs-persist-mtp-kv
done
BENCH_SLM=qwen35 $P analysis/bfcl_mt/analyze_dac.py reports/runtime/test-mtp2.md tw1 tw2 \
  --conds dacs-persist-kv,dacs-persist-mtp-kv --ref dacs-persist-kv
python3 analysis/runtime/mtp_decide.py reports/runtime/test-mtp2.json dacs-persist-kv dacs-persist-mtp-kv \
  reports/runtime/test-mtp2-decision.json
echo "$(date +%T) ALL DONE"
