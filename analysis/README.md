# Análise offline e runners (Mac)

Tudo aqui roda no Mac. Só os runners (`runtime/run_eval.py`, `runtime/microbench.py`, `runtime/thermal_soak.py`,
`runtime/mtp_device.py`, `runtime/mtp_head_check.py`) e as cadeias em `runtime/chains/` falam com o iPhone; o resto
relê o que está em `results/`. Comandos completos, por estudo: [`../REPRODUZIR.md`](../REPRODUZIR.md).

Rode sempre a partir da raiz do repositório. Os scripts do BFCL usam o `.bfcl-venv` (`bfcl-eval` 2026.3.23).

## BFCL Multi-Turn no iPhone: harness e tabelas (`bfcl_mt/`)

| Script | O que faz |
|---|---|
| `bfcl_mt/bfcl.py` | CLI oficial do `bfcl-eval` apontado para o `InferenceServer` do iPhone; registra cada condição (`rt-base-kv`, `dacs-persist-kv`…) por modelo. Mapa das condições: [`../results/README.md`](../results/README.md#o-que-cada-condição-é) |
| `bfcl_mt/dac.py` | DAC: nota + tentativa extra na 2ª repetição ou no 2º erro; grava o trace por passo |
| `bfcl_mt/analyze_dac.py` | Tabelas por condição, pareado com McNemar e IC bootstrap; grava `<saída>.json` com as linhas por execução (`BENCH_SLM=<modelo>`) |
| `bfcl_mt/freeze_slice.py` | Congela as fatias DEV/TEST antes de qualquer execução (`results/bfcl-mt/slice.json`) |
| `bfcl_mt/run_slice.sh`, `run_dac.sh`, `status.sh`, `analyze.py`, `controller.py` | Primeiro recorte (política A) e estudo DAC |
| `bfcl_mt/paca.py`, `paca_need.py`, `paca_signals.py`, `decode_signals.py`, `states.py` | PACA e diagnósticos do decode (resultados negativos) |
| `bfcl_mt/prune_errors.py` | Remove entradas que falharam por inferência para o `bfcl-eval` refazê-las |

## Runtime no iPhone: estudo principal e MTP (`runtime/`)

| Script | O que faz |
|---|---|
| `runtime/run_eval.py` | Uma rodada BFCL Multi-Turn no iPhone: entradas × condições, ordem girada, KV apagados entre execuções, espera térmica, retomada, progresso na aba Ao vivo |
| `runtime/iphone_proxy.py` | Repassa `127.0.0.1:<porta>` para o app no iPhone pelo endereço IPv6 do cabo USB |
| `runtime/cold_warm.py` | Pilha fria (rodada A) e quente (rodada B) contra a referência da rodada A |
| `runtime/figures.py` | Figura do TEST (`reports/runtime/figures/test-latency.{png,svg}`) |
| `runtime/microbench.py`, `summarize.py` | Microbenchmarks no iPhone: custo por passada, rascunho da gramática, prefixo frio/quente |
| `runtime/thermal_soak.py` | Decode contínuo por N minutos: tokens/s e térmica |
| `runtime/decode_anatomy.py` | Anatomia do decode sobre logs gravados |
| `runtime/mtp_check.py` | Aceitação da cabeça MTP do Qwen3.5 no Mac (teacher forcing) |
| `runtime/mtp_device.py`, `mtp_summary.py`, `mtp_head_check.py` | Especulação MTP no iPhone: aceitação, custo, ganho por condição |
| `runtime/mtp_decide.py` | Critério pré-registrado dos protocolos da MTP; grava `*-decision.json` |
| `runtime/exact_check.py` | Opção A: onde a verificação em lote discorda do decode comum |
| `runtime/lora_check.py` | Confere a aplicação do LoRA (runtime × somado nos pesos, 4 bits × bf16) |
| `runtime/chains/` | Scripts que encadearam as rodadas no iPhone, um por estudo ([README](runtime/chains/README.md)) |

## Recuperabilidade (`recoverability/`)

| Script | O que faz |
|---|---|
| `recoverability/freeze_slice.py` | Congela `results/bfcl-mt/slice-recov.json` (40 `dev_r` + 60 `final`) |
| `recoverability/signals.py` | Sinais baratos disponíveis antes de executar uma chamada |
| `recoverability/phase1.py` | Fase 1: primeiro desvio, taxonomia e poder preditivo dos sinais |
| `recoverability/select_states.py` | Escolhe os estados do contrafactual e grava um `CF_SPEC` por estado |
| `recoverability/replay.py` | Ramifica uma trajetória gravada a partir de um estado e aplica a intervenção |
| `recoverability/analyze_cf.py` | Fase 2: ΔP e ΔT por intervenção, melhor fixa, oracle e previsibilidade |

## SFT, LoRA e QLoRA (`sft/`)

| Script | O que faz |
|---|---|
| `sft/smoke.py`, `run.sh`, `to_jsonl.py` | Smoke no Mac: os adaptadores carregam e chamam funções? Saída em `results/sft-smoke/` |
| `sft/qlora_vs_lora.py`, `qlora_figures.py` | QLoRA × LoRA no xLAM-2-3B e as figuras de `reports/runtime/figures/qlora-*` |
| `bfcl_mt/distill_decide.py` | Decisão pré-registrada da destilação nas 40 `dev_r`: `reports/distill/devr.md` |
| `bfcl_mt/distill_figure.py` | Figura da destilação (4 SLMs nas `dev_r` + Gemma 4 nas 60 `final`): `reports/distill/figures/` |

## Estudos de turno único

| Pasta | O que faz |
|---|---|
| `bfcl_nonlive/` | BFCL Non-Live: congelamento dos splits, piloto, TESTE, orçamentos de raciocínio em blocos |
| `slm_bfcl/` | Quatro SLMs × BFCL v4 AST: amostra congelada, sessões no app (`device.sh`, `run_sessions.sh`), avaliação e tabelas |
| `iosworld/` | Piloto iOSWorld (uma trajetória) |

## App (protocolo 2, estudos de setembro e outubro)

Lê o JSON exportado pelo app, inclusive o array antigo sem os campos do protocolo 2.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pandas matplotlib
python analysis/analyze.py --check
python analysis/analyze.py --input results/iphone16pro_qwen_thinking_2026-10-08.json --out /tmp/analysis-out
```

Gera `summary.csv`, `failure_analysis.csv`, `pareto.png`, `pareto.svg`, `accuracy_by_category.png`,
`latency_by_strategy.png` e `report.md`. A taxa de sucesso usa só tentativas que rodaram; timeout térmico e
cancelamento ficam em `not_run`. A latência é `totalLatencyMs` (no JSON antigo, `totalMs - modelLoadMs`). Com uma
repetição, o relatório marca a análise como exploratória.

Roteamento adaptativo (oracle + heurística + learned) sobre a sessão cross-model:

```bash
python analysis/adaptive_routing/run_experiment.py --check   # regrava reports/adaptive-routing/ (confira com git diff)
python analysis/adaptive_routing/run_experiment.py --input results/cross-model-2026-10-13.json --out /tmp/adaptive-routing
```

Ver [`adaptive_routing/README.md`](adaptive_routing/README.md) e
[`../reports/adaptive-routing/REPORT.md`](../reports/adaptive-routing/REPORT.md).

Relatório semanal gerado por script (Semana 8; não relança o iPhone):

```bash
python3 analysis/weekly/generate.py 2026-W44
python3 analysis/weekly/generate.py --check
```
