#!/bin/zsh
# Contrafactual da Fase 2 (reports/recoverability/research_plan.md): para cada estado escolhido por
# analysis/recoverability/select_states.py, os 6 ramos a partir do mesmo estado gravado (CF_SPEC), cada um num
# processo novo do bfcl (run_eval.py). Rodada cf_<estado> por estado; retomável (o run_eval pula o que já gravou).
cd "$(dirname "$0")/../../.."  # raiz do repositório
export IPHONE_URL=${IPHONE_URL:-"http://127.0.0.1:18080"}
export OPENAI_BASE_URL=${OPENAI_BASE_URL:-"$IPHONE_URL/v1"}
P=.bfcl-venv/bin/python
BRANCHES=(cf-direct cf-direct2 cf-dac cf-validate cf-recover cf-extra)
STATES=($(python3 -c "import json;print(' '.join(s['state']+':'+s['id'] for s in json.load(open('results/recoverability/cf-states.json'))))"))
export BENCH_RUNS=$(python3 -c "import json;print(','.join('cf_'+s['state']+'@qwen35:'+'+'.join('${BRANCHES[*]}'.split()) for s in json.load(open('results/recoverability/cf-states.json'))))")
for item in $STATES; do
  S=${item%%:*}; ID=${item#*:}
  CF_SPEC=$PWD/results/recoverability/specs/$S.json BENCH_SLM=qwen35 \
    $P analysis/runtime/run_eval.py cf_$S $ID $BRANCHES
done
echo "$(date +%T) ALL DONE"
