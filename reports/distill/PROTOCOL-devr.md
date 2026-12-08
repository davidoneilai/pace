# Protocolo: destilação multi-turno nos 4 SLMs, 40 `dev_r` (congelado em 2026-11-24, antes de rodar)

**Pergunta.** Um LoRA treinado com trajetórias multi-turno de um professor maior, filtradas por verificador, sobe o
acerto no BFCL v4 Multi-Turn dos quatro SLMs, mantendo a pilha (DAC + prefixo persistente) por cima?

**Adaptadores (variante A).** Professor `Qwen/Qwen3.8-27B-FP8` @ c3a462cc, conforme o relatório do sauron. O id e a
revisão ainda não foram verificados daqui. Dados: 3.179 trajetórias sintéticas nas classes de ambiente do
`bfcl-eval` 2026.3.23, aprovadas pelo `multi_turn_checker`, com zero tarefas do BFCL (manifesto de contaminação
sha256 `341c0d3a…`, dataset `555b8d02…`). PEFT r = 16, α = 32, atenção + MLP, 2 épocas, template nativo da base bf16.

| Modelo | Adaptador @ commit | Template no iPhone |
|---|---|---|
| Qwen3.5-2B | `davidoneil/agent-distill-qwen35-2b-lora` @ d4656dfd | o da base MLX (byte-idêntico ao do adaptador) |
| MiniCPM5-2B | `davidoneil/agent-distill-minicpm5-2b-lora` @ 8dbd615b | o do adaptador (bf16, fix f97400052a) |
| Gemma 4 E2B | `davidoneil/agent-distill-gemma4-e2b-lora` @ 3d88fb7e | o do adaptador (bf16 @ 4adf1574) |
| LFM3-1.7B | `davidoneil/agent-distill-lfm3-1.7b-lora` @ 7bd2c09e | o do adaptador (bf16 @ 1da06bec) |

**Linha de base justa.** A base roda **com o mesmo template do adaptador** (`<modelo>_tpl` = mesma base MLX 4 bits,
sem LoRA), para que a comparação meça o LoRA, e não a troca de template. O Qwen3.5 não precisa disso, porque o
template é idêntico.

## Rodadas (cadeia `analysis/runtime/chains/distill-devr.sh`, 1 rodada cada, build `MobileLLMBench-lfm3`)

| Rodada | Modelo | Condição |
|---|---|---|
| `dgt` / `dgd` | Gemma 4: base com o template / destilado | `nt-dacs-persist-kv` |
| `dmt` / `dmd` | MiniCPM5: base com o template / destilado | `nt-dacs-persist-kv` |
| `dlt` / `dld` | LFM3: base com o template / destilado | `nt-dacs-persist-kv` |
| `dlr` | LFM3 base, modo com raciocínio (o adotado no DEV) | `dacs-persist-kv` |
| `dqd` | Qwen3.5 destilado | `dacs-persist-kv` |
| `rv1` ou `dqb` | Qwen3.5 base | `dacs-persist-kv` |

- **LFM3:** o destilado foi treinado sem raciocínio. Por isso a comparação primária é no modo sem raciocínio. A
  rodada `dlr` mostra se o destilado sem raciocínio supera também o melhor modo conhecido da base.
- **Qwen3.5 base:** antes de reaproveitar `rv1` (2026-11-15), rodar `distill-qwen-check.sh`, que repete as 5
  primeiras `dev_r` no build atual. Se as 5 trajetórias forem idênticas às de `rv1`, `rv1` vale. Senão, roda as 40
  como `dqb`.

Execução como nas rodadas anteriores: reset de KV entre tarefas, espera térmica, prefixos do disco mantidos (a 1ª
execução de cada catálogo é fria e fica marcada no trace).

## Leitura pré-registrada

- **Primária, por modelo:** acerto binário oficial, destilado × base com o mesmo template, pareado por tarefa,
  McNemar exato.
- **Critério por modelo:** o destilado ganha **pelo menos +3/40** sobre a base. +1 ou +2 é "não demonstrado".
  Perder 3 ou mais é "piorou".
- **Critério da estratégia** (uma receita para todos os SLMs): passa se o critério por modelo passar em **pelo
  menos 3 dos 4 modelos**, sem nenhum "piorou".
- **Secundárias:**
  - progresso graduado (`analysis/bfcl_mt/graded.py`);
  - s/tarefa;
  - classe do primeiro desvio (`analysis/recoverability/phase1.py`), em especial a fração de `missing_call`. Se o
    destilado aumentar o `missing_call`, a suspeita é a parte dos dados que ensina a não chamar ferramenta, e a
    variante B (sem recusa, com ≤5% de turnos de perguntar) entra com este mesmo protocolo.
- Nada aqui toca as 60 `final`. Quem passar vai para elas num protocolo próprio.

## Hashes no congelamento

- `analysis/runtime/chains/distill-devr.sh`: `d82ed98ca1f07baa2e7fb28ce9e9032007adc578f2af5cb588103fb4bbe59b04`
- `analysis/runtime/chains/distill-qwen-check.sh`: `8f5adbd84bd550b9ec46ad1d030f065a5e19de6ecb50683bb71678057cb69c2b`
- `analysis/runtime/run_eval.py`: `6944953c4704e13dceb922fa883d4ce0a0c5638c34c61679c5baff7b910dc63b`
- `analysis/bfcl_mt/bfcl.py`: `7050ff70969475df477a68f30db0efea12faa73205427472bab33457c3973c77`
- `MobileLLMCore/SFTAdapters.swift`: `cc62bd00f9a00b03e084109a4faac1f45550850f09589ebadc3f0e1e06c28db8`
- `MobileLLMCore/BenchmarkModels.swift`: `1460fbb6ac1d9b60d57d3962fdd5ae91927a3bf3dc1bbc56f8856621fac06dc6`
- `MobileLLMCore/MLXPhoneBackend.swift`: `6e833073e0fdba9c735816d3d8296a35665b037072f124af33aea0076f4af934`
- `results/bfcl-mt/slice-recov.json`: `11fd668a5abe37d210e644f5e69fa69863407206c54b114ea9c86a3bb0067628`

## Adendo (2026-11-26, antes de qualquer rodada): variante B e recongelamento

**Variante B pronta.** Mesmos dados, sem `miss_func_refusal`, com os turnos de "perguntar parâmetro" reduzidos a
4,99%. A variante A tinha 10,28% de turnos sem chamada. A receita e o seed são os mesmos. Adaptadores
`davidoneil/agent-distill-<aluno>-lora-b`: Qwen3.5 @ 6b27453c, MiniCPM5 @ 339ce99f, Gemma 4 @ 98d5d826 e
LFM3 @ 14c11f0b. Cadeia: `analysis/runtime/chains/distill-devr-b.sh`. As rodadas são `dgb`, `dmb`, `dlb` e `dqe`,
com as mesmas linhas de base da A.

**A deixa de ser condicional: rodam as duas.** As `dev_r` servem justamente para escolher. A regra fica fechada aqui:
1. aplicar o critério por modelo (pelo menos +3/40 sobre a base) a cada variante;
2. a variante escolhida é a que passa em mais modelos. No empate, a de maior acerto somado nos 4. Se ainda empatar,
   a B, que ensina menos a não chamar ferramenta;
3. só a escolhida vai para as 60 `final`, e só se passar no critério da estratégia (pelo menos 3 de 4, nenhum
   "piorou").

**Revisões dos adaptadores A.** Ao publicar, o README de cada repo ganhou um commit novo. Conferido pelos metadados
do Hub: `adapter_model.safetensors`, `adapter_config.json` e `chat_template.jinja` têm o mesmo hash nos commits
antigos e novos, e o app segue nos commits da tabela acima.

**Mudanças de código depois do congelamento original**, antes de rodar:
- casos `*_distb` no app e no `bfcl.py`;
- o campo `adapter` do trace marca `template:` nas variantes `_tpl`, que não aplicam pesos.

Build `MobileLLMBench-lfm3` instalado em 2026-11-26. No smoke de 1 requisição com ferramenta, os 11 modelos
carregaram e chamaram `ls` no formato nativo.

**Achado do smoke, anotado e não corrigido:** o Gemma 4 às vezes embrulha os argumentos em `{"properties": …}`. Isso
aparece também na base com o template MLX, em 6 de 74 chamadas no TEST (`tgA`). Como afeta igualmente base e
destilado, não muda a comparação.

### Hashes no recongelamento
- `analysis/runtime/chains/distill-devr.sh`: `d82ed98ca1f07baa2e7fb28ce9e9032007adc578f2af5cb588103fb4bbe59b04`
- `analysis/runtime/chains/distill-devr-b.sh`: `6be85541b48c96961ea3a27111a394d7a4d69c32cb8cb508a1a7c238385ca499`
- `analysis/runtime/chains/distill-qwen-check.sh`: `8f5adbd84bd550b9ec46ad1d030f065a5e19de6ecb50683bb71678057cb69c2b`
- `analysis/runtime/run_eval.py`: `6944953c4704e13dceb922fa883d4ce0a0c5638c34c61679c5baff7b910dc63b`
- `analysis/bfcl_mt/bfcl.py`: `bf5d4db930b17f1301b4c6c69cc7a78419f6aaa21d4f9659590256dfc3b47979`
- `MobileLLMCore/SFTAdapters.swift`: `5ef514ca5166a20779f31544517d3ec9f065af1a30c3cb6acb1a24833af4792e`
- `MobileLLMCore/BenchmarkModels.swift`: `eb1d8277d39340bff32dca2d38f6e139e6144ab6379a3014b36faf5d3435b87a`
- `MobileLLMCore/MLXPhoneBackend.swift`: `7ccd5f66bc77eeaef3f1636e062ddf4864d8fe5d083daa97c51b8e493c77d62e`
- `MobileLLMBench/InferenceServer.swift`: `e04da45cf6de04278e4487d12c974e3ab1c757d245a0097c8fe53f65eb8f76a4`
- `results/bfcl-mt/slice-recov.json`: `11fd668a5abe37d210e644f5e69fa69863407206c54b114ea9c86a3bb0067628`

**Check do Qwen3.5 (2026-11-26 09:42):** `dqc` deu 5/5 trajetórias diferentes de `rv1`. A linha de base passa a ser `dqb` (`analysis/runtime/chains/distill-qwen-base.sh`, sha256 `b069c544443d98e9532b48ce03f494d780a2e0f55db84c7fc3ecc2c3bd0dccef`).

**Correção antes da 1ª rodada válida (2026-11-26 09:47):** a 1ª tentativa da cadeia falhou em todas as tarefas (`KeyError` no `DAC_FIXED` do `analysis/bfcl_mt/dac.py`, que não conhecia os nomes novos). A pasta `dgt` foi apagada, sem nenhum resultado válido. Na correção, os nomes novos herdam a estratégia da família, e os `lfm3_dist`, `lfm3_distb` e `lfm3_tpl` ficam em `nothink`, o modo do treino. O `lfm3` base continua com raciocínio. Isso concretiza o que o protocolo já previa ("comparação primária no modo sem raciocínio"), mas antes não estava implementado. Um smoke de uma tarefa com o `lfm3_dist` confirmou `nothink`, adaptador aplicado e zero tokens de raciocínio; a rodada foi apagada. `analysis/bfcl_mt/dac.py` sha256 `9bba0f986a791ef40acbb7f0eefe0f7075bfccdae13b562c3955099f57cebdc9`.

## Adendo (2026-11-27, antes de rodar): LFM3 destilado com raciocínio

A base com raciocínio (`dlr`, 20/40) é o melhor modelo nas `dev_r`, e os destilados do LFM3 tinham sido treinados sem
raciocínio. Novo adaptador: `davidoneil/agent-distill-lfm3-1.7b-lora-think` @ 9013c747. Dados da variante B,
raciocínio do professor de até 300 tokens por passo e expansão por turno (o template do LFM3 troca o raciocínio dos
turnos antigos por `<think></think>`). Mesma receita e mesmos 116 módulos.

- **Rodada:** `dlk` = `lfm3_distt` × `dacs-persist-kv`, nas 40 `dev_r` (`analysis/runtime/chains/distill-lfm3-think.sh`).
- **Base:** `dlr` (template MLX). O template do adaptador difere do MLX em dois filtros `| trim`. No MiniCPM5, a troca
  de template não mudou o acerto (3 = 3).
- **Critério:** o mesmo, pelo menos +3/40 sobre a base, ou seja, 23/40 ou mais. Perder 3 ou mais é "piorou".
- **Regra para o template, fixada aqui:** se o saldo de `dlk` contra `dlr` ficar em +1 ou +2, roda-se `dlu`
  (`lfm3_tplt`, a base com o template do adaptador e com raciocínio), e o veredito passa a ser contra `dlu`. Com
  saldo ≥ +3 ou ≤ 0, `dlr` vale.
- **Smoke de 1 tarefa:** modo `direct`, adaptador aplicado, cerca de 55 tokens de raciocínio por passo, nenhum
  `forced_close`. A rodada do smoke foi apagada.

### Hashes
- `analysis/runtime/chains/distill-lfm3-think.sh`: `7f3c51976c8110352dd479d7d3efcabc8c0ac414a8f7931dada7e6b2bc12cf30`
- `analysis/runtime/chains/distill-lfm3-think-base.sh`: `a6c49cf80fa1c07f32589ce35e825afa0ff0484512e1ec85d6abd7a22dea4260`
- `analysis/bfcl_mt/dac.py`: `80c76cc881c516c61fa64fd1217d70dbd7e2e3b1b0eaaa41aefd85469497fc45`
- `analysis/bfcl_mt/bfcl.py`: `01cb897f5c491006478d7260ac827278f95017a46d57c5f18bc3b539402662ea`
- `MobileLLMCore/SFTAdapters.swift`: `2fd1e13da45296cf368abef74a2d3ec36714c262b92759ea264dbd75341c66a6`
- `MobileLLMCore/BenchmarkModels.swift`: `0552806d23483b068c36780debdc322ca5cc67ba54597bf313a1012ad32fce83`
