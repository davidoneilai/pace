#!/bin/zsh
# Fase 2b (reports/recoverability/PROTOCOL-2b.md): Direct × recuperação a partir do passo em que o modelo encerra o
# turno em texto, nos estados de results/recoverability/cf2b-states.json. Retomável.
cd "$(dirname "$0")/../../.."
export IPHONE_URL=${IPHONE_URL:-"http://127.0.0.1:18080"}
export OPENAI_BASE_URL=${OPENAI_BASE_URL:-"$IPHONE_URL/v1"}
P=.bfcl-venv/bin/python
STATES=($(python3 -c "import json;print(' '.join(s['state']+':'+s['id'] for s in json.load(open('results/recoverability/cf2b-states.json'))))"))
for item in $STATES; do
  S=${item%%:*}; ID=${item#*:}
  CF_SPEC=$PWD/results/recoverability/specs/$S.json BENCH_SLM=qwen35 \
    $P analysis/runtime/run_eval.py cf_$S $ID cf-direct cf-recover
done
echo "CF2B DONE"
