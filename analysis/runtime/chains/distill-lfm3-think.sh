#!/bin/zsh
# LFM3 destilado COM raciocínio (reports/distill/PROTOCOL-devr.md, adendo de 2026-11-27): 40 dev_r × lfm3_distt,
# dacs-persist-kv (modo com raciocínio, o adotado no DEV). Base: dlr (lfm3, 20/40). Se o saldo cair na zona cinza
# (+1 ou +2), roda também lfm3_tplt (base com o template do adaptador) com distill-lfm3-think-base.sh.
cd "$(dirname "$0")/../../.."  # raiz do repositório
export IPHONE_URL=${IPHONE_URL:-"http://127.0.0.1:18080"}
export OPENAI_BASE_URL=${OPENAI_BASE_URL:-"$IPHONE_URL/v1"}
IDS=$(python3 -c "import json;print(','.join(json.load(open('results/bfcl-mt/slice-recov.json'))['dev_r']))")
export BENCH_RUNS="dlk@lfm3_distt:dacs-persist-kv"
BENCH_SLM=lfm3_distt .bfcl-venv/bin/python analysis/runtime/run_eval.py dlk $IDS dacs-persist-kv
echo "$(date +%T) ALL DONE"
