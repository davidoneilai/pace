#!/bin/zsh
# Destilação multi-turno, variante A (reports/distill/PROTOCOL-devr.md): 40 dev_r × {base com o template do
# adaptador, destilado}, ambos com a pilha adotada, nos 4 SLMs; mais o LFM3 base no modo com raciocínio (referência).
# Ordem: modelos rápidos primeiro, para o calor pesar menos nos longos.
cd "$(dirname "$0")/../../.."  # raiz do repositório
export IPHONE_URL=${IPHONE_URL:-"http://127.0.0.1:18080"}
export OPENAI_BASE_URL=${OPENAI_BASE_URL:-"$IPHONE_URL/v1"}
IDS=$(python3 -c "import json;print(','.join(json.load(open('results/bfcl-mt/slice-recov.json'))['dev_r']))")
P=.bfcl-venv/bin/python
export BENCH_RUNS="dgt@gemma4_tpl:nt-dacs-persist-kv,dgd@gemma4_dist:nt-dacs-persist-kv,dmt@minicpm5_tpl:nt-dacs-persist-kv,dmd@minicpm5_dist:nt-dacs-persist-kv,dlt@lfm3_tpl:nt-dacs-persist-kv,dld@lfm3_dist:nt-dacs-persist-kv,dlr@lfm3:dacs-persist-kv,dqd@qwen35_dist:dacs-persist-kv"
BENCH_SLM=gemma4_tpl    $P analysis/runtime/run_eval.py dgt $IDS nt-dacs-persist-kv
BENCH_SLM=gemma4_dist   $P analysis/runtime/run_eval.py dgd $IDS nt-dacs-persist-kv
BENCH_SLM=minicpm5_tpl  $P analysis/runtime/run_eval.py dmt $IDS nt-dacs-persist-kv
BENCH_SLM=minicpm5_dist $P analysis/runtime/run_eval.py dmd $IDS nt-dacs-persist-kv
BENCH_SLM=lfm3_tpl      $P analysis/runtime/run_eval.py dlt $IDS nt-dacs-persist-kv
BENCH_SLM=lfm3_dist     $P analysis/runtime/run_eval.py dld $IDS nt-dacs-persist-kv
BENCH_SLM=lfm3          $P analysis/runtime/run_eval.py dlr $IDS dacs-persist-kv
BENCH_SLM=qwen35_dist   $P analysis/runtime/run_eval.py dqd $IDS dacs-persist-kv
echo "$(date +%T) ALL DONE"
