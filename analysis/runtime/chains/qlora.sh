#!/bin/zsh
# QLoRA × LoRA no xLAM-2-3B (PROTOCOL-qlora.md): 12 DEV × {base, LoRA, QLoRA}, rt-base-kv, 1 rodada cada.
cd "$(dirname "$0")/../../.."  # raiz do repositório
export IPHONE_URL=${IPHONE_URL:-"http://127.0.0.1:18080"}
export OPENAI_BASE_URL=${OPENAI_BASE_URL:-"$IPHONE_URL/v1"}
IDS=$(python3 -c "import json;print(','.join(json.load(open('results/bfcl-mt/slice.json'))['dev']))")
P=.bfcl-venv/bin/python
export BENCH_RUNS="xb@xlam2:rt-base-kv,xl@xlam2_sft:rt-base-kv,xq@xlam2_qsft:rt-base-kv"
BENCH_SLM=xlam2      $P analysis/runtime/run_eval.py xb $IDS rt-base-kv
BENCH_SLM=xlam2_sft  $P analysis/runtime/run_eval.py xl $IDS rt-base-kv
BENCH_SLM=xlam2_qsft $P analysis/runtime/run_eval.py xq $IDS rt-base-kv
for m in "xlam2 xb" "xlam2_sft xl" "xlam2_qsft xq"; do
  a=(${=m}); BENCH_SLM=${a[1]} $P analysis/bfcl_mt/analyze_dac.py reports/runtime/qlora-${a[2]}.md ${a[2]} \
    --conds rt-base-kv --ref rt-base-kv
done
echo "$(date +%T) ALL DONE"
