# Resultados brutos

Saídas dos experimentos, como foram gravadas. **Não edite nada aqui:** os relatórios em [`../reports/`](../reports/README.md)
são gerados a partir destes arquivos pelos scripts de [`../analysis/`](../analysis/README.md), e alguns protocolos
citam arquivos daqui com hash.

Ficam fora do git (ver `.gitignore`): logs (`*.log`, `runtime/logs/`), travas do BFCL (`.file_locks/`, `*.lock`), o
arquivo de entrada temporário que o runner regrava a cada tarefa (`test_case_ids_to_generate.json`) e as rodadas de
smoke e diagnóstico marcadas abaixo como "fora do git".

Termos (condição, rodada, DEV/TEST, frio/quente): [glossário](../GLOSSARIO.md).

## BFCL Multi-Turn no iPhone: `bfcl-mt/`

| Arquivo | O que é |
|---|---|
| [`bfcl-mt/slice.json`](bfcl-mt/slice.json) | Fatias congeladas (seed 20261104): **DEV** = 12 tarefas (11, 45, 46, 76, 91, 124, 155, 157, 163, 169, 182, 197), **TEST** = 32 |
| [`bfcl-mt/slice-recov.json`](bfcl-mt/slice-recov.json) | Fatias do estudo de recuperabilidade (seed 20261115): `dev_r` = 40, `final` = 60 (ainda não rodadas) |
| `bfcl-mt/dac/<rodada>/` | Uma pasta por rodada (tabela abaixo) |
| `bfcl-mt/result/`, `bfcl-mt/score/`, `bfcl-mt/controller-log.jsonl` | Primeiro recorte (04–05/11): 4 SLMs × {direct, nothink, adaptive} no DEV 12, via `analysis/bfcl_mt/run_slice.sh` |
| `bfcl-mt/reference/` | Uma execução de referência do Qwen3.5 sem prefixo (30/10) |

### Dentro de cada `bfcl-mt/dac/<rodada>/`

| Arquivo | Conteúdo |
|---|---|
| `trace.jsonl` | Uma linha por passo: condição, tarefa, tempos (prefill, decode), tokens, térmica, modelo e adaptador do aparelho |
| `dac-log.jsonl` | Eventos da DAC: repetições e erros detectados, notas injetadas, encerramentos |
| `result/` | Saída do `bfcl-eval`: o `inference_log` de cada tarefa (chamadas, saídas das ferramentas, estado) |
| `score/` | Score oficial do `bfcl-eval` por tarefa |

### O que cada condição é

Definidas em [`analysis/bfcl_mt/bfcl.py`](../analysis/bfcl_mt/bfcl.py) (linhas 35–59); o rótulo legível vem de
[`analyze_dac.py`](../analysis/bfcl_mt/analyze_dac.py).

| Condição | O que roda |
|---|---|
| `reason-off` | Reasoning, sem cache nenhum |
| `reason-prefix` | Reasoning, cache de prefixo antigo |
| `reason-kv` | Reasoning + cache incremental (referência do estudo DAC) |
| `reason-b512-kv` | Reasoning + cache incremental, raciocínio fechado em 512 tokens |
| `a-kv` | Política A original (controlador adaptativo do primeiro recorte) |
| `dac-kv` | DAC (nota + tentativa extra), sem guardas |
| `dacs-kv` | DAC + guardas de decode (`think_budget` 512, `repeat_guard`) |
| `dacs256-kv`, `dacs128-kv` | DACS com o raciocínio fechado em 256 / 128 tokens |
| `paca-kv` | PACA: orçamento de raciocínio pelo progresso da tarefa |
| **`rt-base-kv`** | **Referência de novembro ("runtime atual")**: Reasoning, cache incremental, raciocínio fechado em 512 |
| `rt-persist-kv` | Referência + prefixo persistente |
| `rt-draft-kv` | Referência + rascunho da gramática (jump-forward das tags XML) |
| `rt-both-kv` | Referência + prefixo persistente + rascunho |
| **`dacs-persist-kv`** | **A pilha:** DACS + prefixo persistente |
| `dacs-persist-mtp-kv` | Pilha + especulação MTP em pipeline com escalonador por custo |
| `nt-base-kv` | NoThink + cache incremental (referência dos modelos que rodam sem raciocínio) |
| `nt-dacs-persist-kv` | Pilha sem raciocínio: DAC + `repeat_guard` + prefixo persistente |
| `cf-direct`, `cf-direct2`, `cf-dac`, `cf-validate`, `cf-recover`, `cf-extra` | Ramos do contrafactual da recuperabilidade ([`replay.py`](../analysis/recoverability/replay.py)) |

### O que cada rodada é

Todas no iPhone 16 Pro, BFCL v4 `multi_turn_base`, greedy, em 2026. Modelos:
- Qwen3.5 = `mlx-community/Qwen3.5-2B-4bit`;
- MiniCPM5 = `openbmb/MiniCPM5-2B-MLX`;
- Gemma 4 = `mlx-community/gemma-4-e2b-it-4bit`;
- LFM2.5 = `LiquidAI/LFM2.5-2.6B-MLX-4bit`;
- LFM3 = `LiquidAI/LFM3-1.7B-MLX-4bit`;
- xLAM-2 = `Salesforce/xLAM-2-3b-fc-r` convertido localmente para 4 bits.

Nos estudos com A/B, **A** roda a referência e a pilha fria e **B** roda a pilha quente.

| Rodada | Estudo | Modelo | Condições | Tarefas | Data | Protocolo | Relatório |
|---|---|---|---|---|---|---|---|
| `smoke` | Smoke da DAC (fora do git) | Qwen3.5 | reason-kv | 1 DEV | 06/11 | — | — |
| `cache-diag` | Teste do cache (fora do git) | Qwen3.5 | reason-off, reason-prefix, reason-kv | 4 DEV | 06/11 | [`dac/PROTOCOL.md`](../reports/dac/PROTOCOL.md) | [`dac/cache-diag.md`](../reports/dac/cache-diag.md) |
| `dac-diag` | Diagnóstico da DAC (fora do git) | Qwen3.5 | dac-kv, dacs-kv | 6 DEV | 06/11 | — | — |
| `r1`, `r2`, `r3` | **DAC, DEV em 3 rodadas** | Qwen3.5 | reason-kv, a-kv, dac-kv, dacs-kv (+ reason-off só na r1) | DEV 12 | 06/11 | [`dac/PROTOCOL.md`](../reports/dac/PROTOCOL.md) | [`dac/dev-r1-r3.md`](../reports/dac/dev-r1-r3.md) |
| `paca1` | PACA | Qwen3.5 | paca-kv, dacs-kv, reason-b512-kv, dacs256-kv, dacs128-kv | 4 DEV | 06/11 | — | [`dac/paca1.md`](../reports/dac/paca1.md) |
| `decode1` | Sinais durante o decode | Qwen3.5 | reason-b512-kv | 4 DEV | 06/11 | — | [`dac/decode1.md`](../reports/dac/decode1.md) |
| `rt1` | Prefixo persistente + rascunho da gramática | Qwen3.5 | rt-base-kv, rt-persist-kv, rt-draft-kv, rt-both-kv | 3 DEV | 07/11 | — | [`runtime/rt1-eval.md`](../reports/runtime/rt1-eval.md) |
| `st1` (fria), `st2`, `st3` (quentes) | **Pilha 2×2** | Qwen3.5 | rt-base-kv, rt-persist-kv, dacs-kv, dacs-persist-kv | DEV 12 | 07/11 | [`PROTOCOL-stack.md`](../reports/runtime/PROTOCOL-stack.md) | [`runtime/stack-all.md`](../reports/runtime/stack-all.md) |
| `sf1` | LoRA de SFT | Qwen3.5 + `agent-sft-qwen35-2b-lora` | rt-base-kv, dacs-persist-kv | DEV 12 | 08/11 | [`PROTOCOL-sft.md`](../reports/runtime/PROTOCOL-sft.md) | [`runtime/sft-qwen.md`](../reports/runtime/sft-qwen.md) |
| `sfm`, `sfms` | Base e LoRA de SFT | MiniCPM5 (sem / com `agent-sft-minicpm5-2b-lora`) | nt-base-kv, nt-dacs-persist-kv | DEV 12 | 08/11 | idem | [`sft-sfm.md`](../reports/runtime/sft-sfm.md), [`sft-sfms.md`](../reports/runtime/sft-sfms.md) |
| `lfA`/`lfB` | Pilha em mais modelos | LFM2.5 | A: rt-base-kv, dacs-persist-kv; B: dacs-persist-kv | DEV 12 | 09/11 | [`PROTOCOL-models.md`](../reports/runtime/PROTOCOL-models.md) | [`models-lfm25.md`](../reports/runtime/models-lfm25.md) |
| `gmA`/`gmB` | idem | Gemma 4 | A: nt-base-kv, nt-dacs-persist-kv; B: nt-dacs-persist-kv | DEV 12 | 09/11 | idem | [`models-gemma4.md`](../reports/runtime/models-gemma4.md) |
| `qpA`/`qpB` | idem | Qwen3.5 | como `lfA`/`lfB` | DEV 12 | 09/11 | idem | [`models-qwen35.md`](../reports/runtime/models-qwen35.md) |
| **`tqA`/`tqB`** | **TEST final da pilha** | Qwen3.5 | A: rt-base-kv, dacs-persist-kv; B: dacs-persist-kv | **TEST 32** | 09–10/11 | [`PROTOCOL-TEST.md`](../reports/runtime/PROTOCOL-TEST.md) | [`test-qwen35.md`](../reports/runtime/test-qwen35.md), [`test-cold-warm.txt`](../reports/runtime/test-cold-warm.txt) |
| **`tmA`/`tmB`** | **TEST final da pilha** | MiniCPM5 | A: nt-base-kv, nt-dacs-persist-kv; B: nt-dacs-persist-kv | **TEST 32** | 10/11 | idem | [`test-minicpm5.md`](../reports/runtime/test-minicpm5.md) |
| **`tgA`/`tgB`** | **TEST final da pilha** | Gemma 4 | como `tmA`/`tmB` | **TEST 32** | 10/11 | idem | [`test-gemma4.md`](../reports/runtime/test-gemma4.md) |
| `lmR` | LFM3: escolha da estratégia (build `mlxmain`) | LFM3 | rt-base-kv (Reasoning), nt-base-kv (NoThink) | DEV 12 | 10/11 | [`PROTOCOL-lfm3.md`](../reports/runtime/PROTOCOL-lfm3.md) | [`lfm3-lmR.md`](../reports/runtime/lfm3-lmR.md) |
| `lmA`/`lmB` | LFM3: pilha fria / quente (referência = `lmR`) | LFM3 | dacs-persist-kv | DEV 12 | 10/11 | idem | [`lfm3-dev.md`](../reports/runtime/lfm3-dev.md) |
| `qnA`/`qnB` | Qwen3.5 no build `mlxmain` (comparação com o LFM3) | Qwen3.5 | A: rt-base-kv, dacs-persist-kv; B: dacs-persist-kv | DEV 12 | 10/11 | idem | [`lfm3-qwen-newbuild.md`](../reports/runtime/lfm3-qwen-newbuild.md) |
| `mtA`/`mtB` | MTP, DEV 1 (não passou) | Qwen3.5 | dacs-persist-kv, dacs-persist-mtp-kv | DEV 12 × 2 | 11/11 | [`PROTOCOL-mtp.md`](../reports/runtime/PROTOCOL-mtp.md) | [`mtp-dev.md`](../reports/runtime/mtp-dev.md) |
| `mw0` | MTP, DEV 2: aquecimento (não analisada) | Qwen3.5 | dacs-persist-kv | DEV 12 | 11/11 | [`PROTOCOL-mtp2.md`](../reports/runtime/PROTOCOL-mtp2.md) | — |
| `mw1`–`mw4` | MTP, DEV 2 (passou) | Qwen3.5 | dacs-persist-kv, dacs-persist-mtp-kv | DEV 12 × 4 | 11/11 | idem | [`mtp-dev2.md`](../reports/runtime/mtp-dev2.md) |
| `tw0` | MTP, TEST 2: aquecimento (não analisada) | Qwen3.5 | dacs-persist-kv | TEST 32 | 11/11 | [`PROTOCOL-TEST-mtp2.md`](../reports/runtime/PROTOCOL-TEST-mtp2.md) | — |
| `tw1`, `tw2` | MTP, TEST 2 (não passou) | Qwen3.5 | dacs-persist-kv, dacs-persist-mtp-kv | TEST 32 × 2 | 11–14/11 | idem | [`test-mtp2.md`](../reports/runtime/test-mtp2.md) |
| `xb`, `xl`, `xq` | QLoRA × LoRA: base, LoRA, QLoRA | xLAM-2 (sem / `agent-sft-xlam2-3b-lora` / `-qlora`) | rt-base-kv | DEV 12 | 15/11 | [`PROTOCOL-qlora.md`](../reports/runtime/PROTOCOL-qlora.md) | [`qlora-xlam2.md`](../reports/runtime/qlora-xlam2.md) |
| `rv1` | Recuperabilidade, DEV-R | Qwen3.5 | rt-base-kv, dacs-persist-kv | `dev_r` 40 | 15/11 | [`research_plan.md`](../reports/recoverability/research_plan.md) | [`phase1-dev_r.md`](../reports/recoverability/phase1-dev_r.md) |
| `cf_s00`…`cf_s24` | Recuperabilidade, contrafactual: uma rodada por estado | Qwen3.5 | os 6 ramos `cf-*` | 1 estado cada (25 estados, 24 tarefas) | 15/11 | idem | [`pilot_report.md`](../reports/recoverability/pilot_report.md) |

Observações:
- `tqA` foi retomada depois de uma queda do app em 09/11 (`analysis/runtime/chains/test-resume.sh`).
- `tw1` foi retomada em 14/11 depois de o elo USB cair em 11/11 (`test-mtp2-resume.sh`).
- As rodadas `tzA`/`tzB`, previstas em `PROTOCOL-TEST-mtp.md`, não existem: o DEV 1 da MTP não passou, e o protocolo
  só as rodava nesse caso.
- Os estados do contrafactual vêm de trajetórias `rt-base-kv` de `st1`–`st3`, `qpA`, `qnA` e `rv1`
  ([`recoverability/cf-states.json`](recoverability/cf-states.json)).

## Outras pastas

| Caminho | O que é | Relatório |
|---|---|---|
| `bfcl-nonlive/` | BFCL Non-Live com o Qwen3.5: Direct × Reasoning × Adaptive; piloto 40 → DEV 80 → TESTE 160, e orçamentos de raciocínio | [`bfcl-nonlive/REPORT.md`](../reports/bfcl-nonlive/REPORT.md) |
| `runtime/` | Microbenchmarks no iPhone: prefixo frio/quente, custo por passada, rascunho da gramática, térmica contínua, aceitação e custo da MTP, modo exato. `decode1-requests.json` = passos DEV usados neles | [`runtime/PLAN-sota.md`](../reports/runtime/PLAN-sota.md) |
| `recoverability/` | Fase 1 (`phase1-qwen35-*.json`), estados e especificações do contrafactual (`cf-states.json`, `specs/`), linhas da Fase 2 (`cf-rows.json`) | [`recoverability/`](../reports/recoverability/README.md) |
| `sft-check/` | Verificação da aplicação do LoRA (em runtime × somado nos pesos, 4 bits × bf16) | [`runtime/README.md`](../reports/runtime/README.md#o-que-não-funcionou-e-entra-no-tcc-como-resultado-negativo) |
| `sft-smoke/` | Smoke no Mac: os adaptadores LoRA carregam e chamam funções? | [`sft-smoke/README.md`](sft-smoke/README.md) |
| `slm-bfcl/` | Quatro SLMs × BFCL v4 AST (turno único) | [`slm-bfcl/REPORT.md`](../reports/slm-bfcl/REPORT.md) |
| `iosworld/` | Uma trajetória iOSWorld (`clock-001`), ainda não julgada | [`iosworld/README.md`](iosworld/README.md) |
| `cross-model-2026-10-13.json` | Sessão do app usada no roteamento adaptativo | [`adaptive-routing/REPORT.md`](../reports/adaptive-routing/REPORT.md) |
| `iphone16pro_*_2026-10-08.json` | Primeiras matrizes no iPhone (semana 5) | [`weekly/README.md`](../reports/weekly/README.md) |
| `smoke-2026-10-12/` | Smoke do protocolo 2 do app | [`weekly/README.md`](../reports/weekly/README.md) |
