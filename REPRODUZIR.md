# Reproduzir

Há dois níveis:
1. **Sem iPhone:** refazer as tabelas, decisões e figuras a partir dos resultados gravados em `results/`. Leva
   minutos e confere se os números dos relatórios saem dos dados.
2. **Com iPhone:** refazer os experimentos no aparelho. Leva horas por estudo e exige o mesmo modelo de aparelho para
   comparar tempos.

Todos os comandos rodam **a partir da raiz do repositório**. Termos: [`GLOSSARIO.md`](GLOSSARIO.md). O que é cada
rodada e condição: [`results/README.md`](results/README.md).

## 0. Ambiente

| Item | Usado nos estudos |
|---|---|
| Mac | Apple Silicon, macOS 26 |
| Python do sistema | 3.11 (com `matplotlib`, para as figuras e scripts sem o BFCL) |
| Ambiente do BFCL | `.bfcl-venv`, CPython 3.12, criado com `uv`, com **`bfcl-eval` 2026.3.23** |
| Xcode | 27.0 (`/Applications/Xcode_27.app`) |
| iPhone | iPhone 16 Pro, iOS 26 |

Criar o ambiente do BFCL:

```bash
uv venv --python 3.12 .bfcl-venv
uv pip install --python .bfcl-venv/bin/python bfcl-eval==2026.3.23
```

O `.bfcl-venv` é gerenciado pelo `uv` e não tem `pip`; use sempre `uv pip … --python .bfcl-venv/bin/python`.

### Modelos

O app baixa os pesos do Hugging Face na primeira execução de cada modelo, sempre na revisão fixada em
[`MobileLLMCore/BenchmarkModels.swift`](MobileLLMCore/BenchmarkModels.swift) e
[`MobileLLMCore/SFTAdapters.swift`](MobileLLMCore/SFTAdapters.swift).

| Chave | Repositório | Revisão |
|---|---|---|
| `qwen35` | `mlx-community/Qwen3.5-2B-4bit` | `674aaa7240b91e8012fcad5d791b7dfe5ba90207` |
| `minicpm5` | `openbmb/MiniCPM5-2B-MLX` | `8a9ad7539ac86281d0ac2b017ba04a5de53fe9a3` |
| `gemma4` | `mlx-community/gemma-4-e2b-it-4bit` | `238767527555cb75a05732a84dff5d6ba0dd6809` |
| `lfm25` | `LiquidAI/LFM2.5-2.6B-MLX-4bit` | `04efa23776ce61ec34ec95ec34c859854c89542b` |
| `lfm3` | `LiquidAI/LFM3-1.7B-MLX-4bit` (só no build `mlxmain`) | `91f34088d6946482cbcae11b85d4657093618c34` |
| `qwen35_sft` | base `qwen35` + `davidoneil/agent-sft-qwen35-2b-lora` | `d8ede2e382442c3435c7129bdae0a5bf395dd556` |
| `minicpm5_sft` | base `minicpm5` + `davidoneil/agent-sft-minicpm5-2b-lora` | `906129558faa95977bde1a528c1ba16d51d320ff` |
| `xlam2` | `Salesforce/xLAM-2-3b-fc-r` (snapshot `be83286f`), convertido no Mac com `mlx_lm.convert -q --q-bits 4 --q-group-size 64` e copiado pelo cabo para `Documents/models/` do app | — |
| `xlam2_sft`, `xlam2_qsft` | base `xlam2` + `davidoneil/agent-sft-xlam2-3b-lora` / `-qlora` | `850f12fb…` / `fe2c275a…` |
| `qwen35_dist`, `qwen35_distb` | base `qwen35` + `davidoneil/agent-distill-qwen35-2b-lora` / `-b` | `d4656dfd…` / `6b27453c…` |
| `minicpm5_dist`, `minicpm5_distb` | base `minicpm5` + `davidoneil/agent-distill-minicpm5-2b-lora` / `-b` | `8dbd615b…` / `339ce99f…` |
| `gemma4_dist`, `gemma4_distb` | base `gemma4` + `davidoneil/agent-distill-gemma4-e2b-lora` / `-b` | `3d88fb7e…` / `98d5d826…` |
| `lfm3_dist`, `lfm3_distb`, `lfm3_distt` | base `lfm3` + `davidoneil/agent-distill-lfm3-1.7b-lora` / `-b` / `-think` | `7bd2c09e…` / `14c11f0b…` / `9013c747…` |
| `minicpm5_tpl`, `gemma4_tpl`, `lfm3_tpl`, `lfm3_tplt` | a mesma base, sem LoRA, com o template do adaptador (linha de base da destilação; o Qwen3.5 não precisa, o template é idêntico) | — |

A cabeça MTP do Qwen3.5 (só para os estudos de MTP) não está no repositório: ver [`ios/README.md`](ios/README.md).

## 1. Sem iPhone: refazer as análises

Os scripts abaixo releem `results/` e **regravam** os arquivos de `reports/` que já estão no repositório. A
verificação de reprodução é rodar e conferir que o `git diff` sai vazio (diferenças esperadas listadas em cada caso).
Todos foram executados em 2026-11-18 e reproduziram os arquivos versionados.

### Estudo principal: a pilha, TEST final

```bash
P=.bfcl-venv/bin/python; A=analysis/bfcl_mt/analyze_dac.py
BENCH_SLM=qwen35   $P $A reports/runtime/test-qwen35.md   tqA tqB --conds rt-base-kv,dacs-persist-kv --ref rt-base-kv
BENCH_SLM=minicpm5 $P $A reports/runtime/test-minicpm5.md tmA tmB --conds nt-base-kv,nt-dacs-persist-kv --ref nt-base-kv
BENCH_SLM=gemma4   $P $A reports/runtime/test-gemma4.md   tgA tgB --conds nt-base-kv,nt-dacs-persist-kv --ref nt-base-kv
python3 analysis/runtime/cold_warm.py reports/runtime/test-qwen35.json rt-base-kv dacs-persist-kv tqA tqB   # frio × quente
python3 analysis/runtime/figures.py                                       # reports/runtime/figures/test-latency.*
git diff --stat reports/runtime
```

Esperado: as tabelas e os `.json` iguais; o PNG idêntico; o SVG muda só a data e os ids internos. O
`test-cold-warm.txt` junta a saída do `cold_warm.py` dos três modelos (o laço está em
[`analysis/runtime/chains/after-test.sh`](analysis/runtime/chains/after-test.sh)).

### Qualquer outra tabela do BFCL Multi-Turn

Toda tabela em `reports/runtime/*.md` e `reports/dac/*.md` com cabeçalho "Rodadas: …" sai do mesmo script:

```bash
BENCH_SLM=<modelo> .bfcl-venv/bin/python analysis/bfcl_mt/analyze_dac.py <saída.md> <rodada…> --conds <a,b> --ref <ref>
```

As rodadas e condições estão no cabeçalho do próprio `.md` e em [`results/README.md`](results/README.md); `BENCH_SLM`
é o modelo da rodada (`qwen35`, `minicpm5`, `gemma4`, `lfm25`, `lfm3`, `qwen35_sft`, `minicpm5_sft`, `xlam2`,
`xlam2_sft`, `xlam2_qsft`). Sem `--ref`, a referência é `reason-kv` (estudo DAC). Das 26 tabelas, 25 reproduzem
idênticas; em `dac/cache-diag.json` muda só um campo acrescentado ao script depois (`recovered_turns`).

### Especulação MTP: decisões pré-registradas

```bash
P=.bfcl-venv/bin/python
BENCH_SLM=qwen35 $P analysis/bfcl_mt/analyze_dac.py reports/runtime/mtp-dev2.md mw1 mw2 mw3 mw4 \
  --conds dacs-persist-kv,dacs-persist-mtp-kv --ref dacs-persist-kv
python3 analysis/runtime/mtp_decide.py reports/runtime/mtp-dev2.json dacs-persist-kv dacs-persist-mtp-kv \
  reports/runtime/mtp-dev2-decision.json                                   # passa: sai com código 0

BENCH_SLM=qwen35 $P analysis/bfcl_mt/analyze_dac.py reports/runtime/test-mtp2.md tw1 tw2 \
  --conds dacs-persist-kv,dacs-persist-mtp-kv --ref dacs-persist-kv
python3 analysis/runtime/mtp_decide.py reports/runtime/test-mtp2.json dacs-persist-kv dacs-persist-mtp-kv \
  reports/runtime/test-mtp2-decision.json                                  # não passa: sai com código 1 (esperado)
```

### Destilação multi-turno

```bash
.bfcl-venv/bin/python analysis/bfcl_mt/distill_decide.py   # 40 dev_r: reports/distill/devr.md e a decisão A × B
python3 analysis/bfcl_mt/distill_figure.py                  # reports/distill/figures/distill.{png,svg} (inclui as 60 final)
```

As rodadas estão em `results/bfcl-mt/dac/` (`dqb`/`dqd`/`dqe`, `dmt`/`dmd`/`dmb`, `dgt`/`dgd`/`dgb`, `dlt`/`dld`/`dlb`,
`dlr`, `dlk`; nas 60 `final`, `fgt` e `fgb`). As cadeias que as geraram estão em `analysis/runtime/chains/distill-*.sh`.

### Recuperabilidade

```bash
P=.bfcl-venv/bin/python
$P analysis/recoverability/phase1.py qwen35          # Fase 1, DEV: results/recoverability/phase1-qwen35-dev.json
$P analysis/recoverability/phase1.py qwen35 dev_r    # Fase 1, DEV-R: + reports/recoverability/phase1-dev_r.md
$P analysis/recoverability/analyze_cf.py             # Fase 2: cf-rows.json + números do pilot_report.md
```

Esperado: a Fase 2 e o `phase1-dev_r.md` idênticos (a seção "Leitura", escrita à mão, é preservada). No DEV, o
`phase1-qwen35-dev.json` ganha o campo `decision_step`, acrescentado ao script depois do relatório. Como o
`phase1.md` já tem a leitura escrita, a tabela do DEV sai num arquivo à parte, `reports/recoverability/phase1-dev-tables.md`
(apague depois de comparar).

### Outros

```bash
.bfcl-venv/bin/python analysis/bfcl_mt/decode_signals.py decode1 reason-b512-kv   # dac/decode1.md; precisa do tokenizer do Qwen3.5 no cache do HF
python3 analysis/weekly/generate.py --check                                     # Semana 8 (reports/weekly/2026-W44/)
```

O relatório da Semana 8 regera `README.md` e `tables.md` idênticos; o `MANIFEST.md` muda a data, o commit e os hashes
de três arquivos editados depois de 28/10. BFCL Non-Live e SLM × AST: comandos em
[`reports/bfcl-nonlive/REPORT.md`](reports/bfcl-nonlive/REPORT.md) e [`analysis/README.md`](analysis/README.md).

## 2. Com iPhone: refazer um experimento

### 2.1 Instalar o app e abrir o servidor

1. Compile e instale o `MobileLLMBench` ([`ios/README.md`](ios/README.md)). Use o build certo:
   - `ios/MobileLLMBench/` (`mlx-swift-lm` 3.31.4) para os estudos até o TEST da pilha;
   - `ios/MobileLLMBench-mlxmain/` (`mlx-swift-lm` `ec4c966a`, flag `MLX_LM_MAIN`) para LFM3, MTP e QLoRA (e,
     provavelmente, a recuperabilidade, cujo build não foi registrado). Os protocolos chamam esse build de `~/VSCODE/MobileLLMBench-lfm3`, a pasta que o autor usou fora
     do repositório; é o mesmo projeto e a mesma revisão.

   **Não compare tempos entre os dois builds:** o Qwen3.5 dá outra saída greedy no build novo.
2. Abra o app em modo servidor: crie `Documents/auto-run.json` com `{"run":"serve","port":8080}` (ou lance com
   `--run=serve`). O app passa a responder em `http://<iPhone>:8080` (API compatível com OpenAI).

### 2.2 Ligar o Mac ao iPhone

- **Pela mesma rede Wi-Fi:** os scripts usam por padrão `http://<nome-do-iPhone>.local:8080` (mDNS). Ajuste
  `IPHONE_URL` e `OPENAI_BASE_URL` para o nome do seu aparelho.
- **Pelo cabo USB (recomendado; foi o usado nos estudos de novembro):** o cliente HTTP do BFCL não aceita o endereço
  IPv6 com zona do cabo (`fe80::…%enN`), então um proxy local repassa:

  ```bash
  dns-sd -G v6 <nome-do-iPhone>.local                   # descobre o fe80::…%enN do cabo
  python3 analysis/runtime/iphone_proxy.py "fe80::…%enN" 8080 18080 &
  export IPHONE_URL=http://127.0.0.1:18080 OPENAI_BASE_URL=http://127.0.0.1:18080/v1
  curl $IPHONE_URL/v1/health                            # deve devolver o estado térmico
  ```

  Se o cabo cair e voltar, o endereço muda: descubra o novo e reinicie o proxy. O `run_eval.py` retoma sozinho.

| Variável | O que é | Padrão |
|---|---|---|
| `IPHONE_URL` | Base do servidor (health, reset, progresso) | `http://iPhone-de-David.local:8080` |
| `OPENAI_BASE_URL` | Endpoint que o `bfcl-eval` chama | `$IPHONE_URL/v1` |
| `OPENAI_API_KEY` | Qualquer valor (o servidor não confere) | `iphone` |
| `BENCH_SLM` | Modelo da rodada (tabela de modelos acima) | `qwen35` |
| `BENCH_RUNS` | `rodada@modelo:cond+cond,…`: faz a aba Ao vivo contar a cadeia inteira e prever o término | — |
| `BFCL_MT_ROOT` | Pasta de trabalho do `bfcl-eval` | `results/bfcl-mt` |
| `CF_SPEC` | Estado de onde parte um ramo do contrafactual (só recuperabilidade) | — |

### 2.3 Rodar uma rodada

```bash
IDS=$(python3 -c "import json;print(','.join(json.load(open('results/bfcl-mt/slice.json'))['dev']))")   # ou ['test']
BENCH_SLM=qwen35 .bfcl-venv/bin/python analysis/runtime/run_eval.py minha-rodada $IDS rt-base-kv dacs-persist-kv
BENCH_SLM=qwen35 .bfcl-venv/bin/python analysis/bfcl_mt/analyze_dac.py /tmp/minha-rodada.md minha-rodada \
  --conds rt-base-kv,dacs-persist-kv --ref rt-base-kv
```

Para cada tarefa e cada condição, com a ordem das condições girada, o `run_eval.py`:
1. espera o iPhone sair da térmica `serious`;
2. apaga os KV em memória (`POST /v1/debug/reset`);
3. roda o `bfcl-eval` contra o aparelho, com até 3 tentativas;
4. no fim, avalia com o scorer oficial.

Ele pula o que já está gravado, então pode ser interrompido e relançado. A saída vai para
`results/bfcl-mt/dac/minha-rodada/`. Para medir o prefixo **frio**, apague os prefixos do disco antes:
`curl -X POST -H 'content-type: application/json' -d '{"disk": true}' $IPHONE_URL/v1/debug/reset`.

### 2.4 Refazer um estudo inteiro

Cada estudo tem uma cadeia que roda todas as rodadas e a análise, na ordem do protocolo:

```bash
nohup caffeinate -dims analysis/runtime/chains/<cadeia>.sh > /tmp/<cadeia>.log 2>&1 &
```

| Estudo | Protocolo | Cadeia | Build |
|---|---|---|---|
| DAC (DEV 12 × 3) | [`reports/dac/PROTOCOL.md`](reports/dac/PROTOCOL.md) | `analysis/bfcl_mt/run_dac.sh` | 3.31.4 |
| Pilha 2×2 | [`PROTOCOL-stack.md`](reports/runtime/PROTOCOL-stack.md) | `stack.sh` | 3.31.4 |
| LoRA de SFT | [`PROTOCOL-sft.md`](reports/runtime/PROTOCOL-sft.md) | `sft.sh` | 3.31.4 |
| Pilha em 4 SLMs | [`PROTOCOL-models.md`](reports/runtime/PROTOCOL-models.md) | `models.sh` | 3.31.4 |
| **TEST final da pilha** | [`PROTOCOL-TEST.md`](reports/runtime/PROTOCOL-TEST.md) | `test.sh`, depois `after-test.sh` para a análise | 3.31.4 |
| LFM3 | [`PROTOCOL-lfm3.md`](reports/runtime/PROTOCOL-lfm3.md) | `lfm3.sh` | `mlxmain` |
| MTP DEV 1 / DEV 2 | [`PROTOCOL-mtp.md`](reports/runtime/PROTOCOL-mtp.md), [`PROTOCOL-mtp2.md`](reports/runtime/PROTOCOL-mtp2.md) | `mtp.sh`, `mtp2.sh` | `mlxmain` + cabeça MTP |
| MTP TEST 2 | [`PROTOCOL-TEST-mtp2.md`](reports/runtime/PROTOCOL-TEST-mtp2.md) | `test-mtp2.sh` | `mlxmain` + cabeça MTP |
| QLoRA × LoRA | [`PROTOCOL-qlora.md`](reports/runtime/PROTOCOL-qlora.md) | `qlora.sh` | `mlxmain` |
| Recuperabilidade | [`research_plan.md`](reports/recoverability/research_plan.md) | `devr.sh`, `select_states.py`, `cf.sh` ([detalhes](reports/recoverability/README.md#reproduzir)) | não registrado (provavelmente `mlxmain`, o build em uso em 15/11; **não verificado**) |

As cadeias ficam em [`analysis/runtime/chains/`](analysis/runtime/chains/README.md). As duas congeladas por hash
(`test-mtp.sh`, `test-mtp2.sh`) ainda fazem `cd` para o caminho do Mac do autor: rode-as a partir da raiz e ignore o
erro dessa linha, ou copie o script.

### 2.5 Cuidados que mudaram números

- **Térmica:** o iPhone quente fica até 69% mais lento. Use cabo direto, Auto-Lock em "Nunca", o Mac com
  `caffeinate` e a tampa aberta (o Mac suspenso derruba a cadeia). Compare só condições da mesma sessão, pareadas.
- **Rodadas de aquecimento:** nos estudos com prefixo, a primeira passada grava os prefixos (fria). Os protocolos da
  MTP têm uma rodada de aquecimento (`mw0`, `tw0`) que não entra na análise.
- **O iOS pode apagar os prefixos e os pesos** quando falta espaço (ficam em Caches). Antes de uma rodada quente,
  confira quantos prefixos há no disco: `POST /v1/debug/reset` (sem `"disk"`) devolve `prefix_files`.
- **Simulador não serve:** o MLX aborta ao iniciar o Metal no simulador; testes e experimentos rodam no aparelho.
