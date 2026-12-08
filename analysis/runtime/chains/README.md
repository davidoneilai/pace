# Cadeias de execução no iPhone

Scripts que encadearam as rodadas dos estudos de runtime (`reports/runtime/`). Cada `run_eval.py` roda uma rodada:
entradas × condições, com a ordem girada, espera térmica e retomada (pula execuções já gravadas em
`results/bfcl-mt/dac/<rodada>/`).

Cada script entra sozinho na raiz do repositório. Antes, deixe o app `MobileLLMBench` aberto no iPhone e o Mac
falando com ele (pelo cabo, com `analysis/runtime/iphone_proxy.py`; ver [`../../../REPRODUZIR.md`](../../../REPRODUZIR.md)),
e o Mac de tampa aberta:

```bash
nohup caffeinate -dims analysis/runtime/chains/<script>.sh > results/runtime/logs/<script>.log.txt 2>&1 &
```

| Script | Estudo | Rodadas |
|---|---|---|
| `overnight.sh` | microbenchmark de prefixo frio/quente + 1ª tentativa de `rt1` | `results/runtime/prefix-cold-warm.jsonl` |
| `rerun.sh` | `rt1`: prefixo persistente e rascunho da gramática em 3 tarefas DEV | `rt1` |
| `stack.sh` | 2×2 prefixo × DACS no Qwen3.5, DEV × 3 rodadas (apaga os prefixos antes) | `st1`–`st3` |
| `sft.sh` | LoRA de SFT: Qwen3.5 SFT, MiniCPM5 base e SFT, DEV | `sf1`, `sfm`, `sfms` |
| `smoke_sft.py` | smoke de 2 chamadas pelo servidor do iPhone (`python3 smoke_sft.py qwen35:direct …`) | — |
| `models.sh` | pilha em LFM2.5, Gemma 4 e Qwen3.5, DEV, fria (A) e quente (B) | `lfA/B`, `gmA/B`, `qpA/B` |
| `test.sh` | **TEST final** (32 tarefas), protocolo `reports/runtime/PROTOCOL-TEST.md` | `tqA/B`, `tmA/B`, `tgA/B` |
| `test-resume.sh` | o mesmo, sem apagar os prefixos (retomada depois da queda de 2026-11-09) | idem |
| `after-test.sh` | espera o `test.sh` terminar, grava a análise, reinicia o iPhone e suspende o Mac | — |
| `lfm3.sh` | LFM3-1.7B no build `mlxmain`: estratégia, pilha fria/quente, Qwen3.5 no mesmo build | `lmR`, `lmA/B`, `qnA/B` |
| `mtp.sh` | MTP, DEV 1 (`PROTOCOL-mtp.md`) | `mtA/B` |
| `test-mtp.sh`, `after-mtp.sh` | TEST da MTP 1 (`PROTOCOL-TEST-mtp.md`), só se o DEV 1 passasse; não rodou | (`tzA/B`) |
| `mtp2.sh` | MTP, DEV 2 com aquecimento (`PROTOCOL-mtp2.md`) | `mw0`–`mw4` |
| `test-mtp2.sh` | MTP, TEST 2 com aquecimento (`PROTOCOL-TEST-mtp2.md`, congelado) | `tw0`–`tw2` |
| `test-mtp2-resume.sh` | retomada do TEST 2 depois da queda do elo USB em 2026-11-11 | `tw1`, `tw2` |
| `qlora.sh` | QLoRA × LoRA no xLAM-2-3B (`PROTOCOL-qlora.md`) | `xb`, `xl`, `xq` |
| `devr.sh` | recuperabilidade, DEV-R: 40 tarefas novas × {rt-base-kv, dacs-persist-kv} | `rv1` |
| `cf.sh` | recuperabilidade, contrafactual: 6 ramos por estado (`CF_SPEC`) | `cf_s00`–`cf_s24` |

`BENCH_RUNS` (formato `rodada@modelo:cond+cond,…`) faz a aba Ao vivo contar a cadeia inteira e prever o término.
Os logs das execuções originais ficam em `results/runtime/logs/` (fora do git).

`test-mtp.sh` e `test-mtp2.sh` estão congelados por hash nos protocolos e ainda têm o caminho absoluto do Mac do autor
na linha do `cd`; para rodá-los em outra máquina, rode a partir da raiz do repositório e ignore essa linha (ou copie o
script). Os outros entram na raiz pelo caminho do próprio script.
