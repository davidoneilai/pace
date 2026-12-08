<p align="center">
  <img src="assets/banner.png" alt="Inferência agêntica acelerada no iPhone: até 63% menos latência" width="100%">
</p>

<p align="center">
  <img alt="iOS 26+" src="https://img.shields.io/badge/iOS-26%2B-08519c?logo=apple&logoColor=white">
  <img alt="Swift" src="https://img.shields.io/badge/Swift-MLX-2171b5?logo=swift&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11%20%7C%203.12-4292c6?logo=python&logoColor=white">
  <img alt="BFCL v4" src="https://img.shields.io/badge/benchmark-BFCL%20v4%20Multi--Turn-6baed6">
  <a href="LICENSE"><img alt="Licença MIT" src="https://img.shields.io/badge/licen%C3%A7a-MIT-9ecae1"></a>
</p>

# Agentes de LLM pequenos, rápidos, no iPhone

TCC da residência: **como fazer um modelo de linguagem pequeno (SLM, ~2B parâmetros) usar ferramentas em tarefas de
vários passos, rodando inteiro no iPhone, e rápido.** Tudo aqui foi medido num iPhone 16 Pro, com o harness, o
simulador de ferramentas e o scorer oficiais do BFCL rodando no Mac.

**Dois resultados confirmados em tarefas nunca usadas para ajustar nada:**
1. **Mais rápido:** uma pilha de runtime deixa três SLMs **31% a 63% mais rápidos** por tarefa, sem perda
   significativa de acerto.
2. **Mais acerto:** a destilação multi-turno leva o Gemma 4 E2B de **4 para 20 acertos em 60 tarefas**
   (ganhou 16, perdeu 0; p = 3·10⁻⁵).

## Por onde começar

| Quero… | Leia |
|---|---|
| Entender o resultado principal e a técnica | [`reports/runtime/README.md`](reports/runtime/README.md) |
| Ver a destilação que subiu o acerto do Gemma 4 | [`reports/distill/README.md`](reports/distill/README.md) |
| Ver todos os estudos, em ordem, com o veredito de cada um | [`reports/README.md`](reports/README.md) |
| Saber o que um termo ou nome de condição significa | [`GLOSSARIO.md`](GLOSSARIO.md) |
| Saber o que é cada pasta de resultado (`tqA`, `mw3`, `cf_s08`…) | [`results/README.md`](results/README.md) |
| Refazer as tabelas e figuras a partir dos dados gravados (sem iPhone) | [`REPRODUZIR.md`](REPRODUZIR.md#1-sem-iphone-refazer-as-análises) |
| Refazer os experimentos no aparelho | [`REPRODUZIR.md`](REPRODUZIR.md) e [`ios/README.md`](ios/README.md) |
| Ver o que foi entregue a cada semana | [`reports/weekly/README.md`](reports/weekly/README.md) |

## O resultado principal

Montamos uma **pilha de runtime**, com o *prefixo persistente* mais a *DAC com guardas de decode*. Nas 32 tarefas
TEST do BFCL Multi-Turn, nunca usadas para ajustar nada, ela deixou três SLMs **31% a 63% mais rápidos por tarefa**
no iPhone 16 Pro, **sem perda significativa de acerto**. O protocolo e os hashes do código foram congelados antes da
execução ([`PROTOCOL-TEST.md`](reports/runtime/PROTOCOL-TEST.md)).

![Tempo por tarefa no TEST](reports/runtime/figures/test-latency.png)

| Modelo | Antes (s/tarefa) | Com a pilha (s/tarefa) | Ganho | Acerto antes → depois |
|---|---|---|---|---|
| Qwen3.5-2B (com raciocínio) | 83,0 | **48,0** | **−42%** (IC95% −48 a −25 s) | 8/32 → 7/32 |
| MiniCPM5-2B (sem raciocínio) | 62,5 | **23,3** | **−63%** (IC95% −50 a −31 s) | 9/32 → 9/32 |
| Gemma 4 E2B (sem raciocínio) | 16,0 | **11,0** | **−31%** (IC95% −5,6 a −4,5 s) | 2/32 → 2/32 |

*"Com a pilha" = catálogo de ferramentas já visto, o caso normal num app. Na primeira vez de um catálogo, o ganho é
de 15% a 25%.*

## O segundo resultado: destilação multi-turno sobe o acerto do Gemma 4

A pilha acelera, mas não sobe o acerto. Para isso, destilamos trajetórias multi-turno de um professor maior
(Qwen3.8-27B) em um adaptador LoRA por SLM. As tarefas eram novas, nas classes de ambiente do BFCL, filtradas pelo
verificador oficial. No iPhone, a base e o destilado rodam com o mesmo template, para medir só o efeito do LoRA.

![Destilação: 4 SLMs nas 40 dev_r e Gemma 4 nas 60 final](reports/distill/figures/distill.png)

| Modelo | Base | Destilado B | Turnos sem chamada |
|---|---|---|---|
| **Gemma 4 E2B, 60 `final` (confirmação)** | 4/60 | **20/60** (+16/−0, p = 3,1·10⁻⁵) | 82 → 16 de 244 |
| Gemma 4 E2B, 40 `dev_r` | 5/40 | **12/40** (+7/−0, p = 0,016) | 68 → 21 de 162 |
| LFM3-1.7B, 40 `dev_r` | 10/40 | 11/40 | 5 → 7 |
| Qwen3.5-2B, 40 `dev_r` | 9/40 | 10/40 | 2 → 7 |
| MiniCPM5-2B, 40 `dev_r` | 3/40 | 3/40 | 8 → 5 |

**Leitura:** a destilação corrige o `missing_call`, o turno em que o modelo responde em texto em vez de chamar a
ferramenta. Ela só ajuda onde esse é o erro dominante (Gemma 4). Nos outros três modelos o erro era raro, e o acerto
não se move. Por isso, como receita única para os 4 SLMs, não passou no critério pré-registrado. O custo é o tempo:
o Gemma destilado consulta o estado antes de agir e leva 1,9× mais por tarefa (24,6 → 46,2 s). Os adaptadores são
públicos no Hugging Face (`davidoneil/agent-distill-*`).
[`reports/distill/`](reports/distill/README.md), [`gemma-final.md`](reports/distill/gemma-final.md)

## A ideia em 30 segundos

Um agente faz vários passos por tarefa. Em cada passo, o modelo **lê** o prompt (prefill) e **escreve** a resposta
(decode). Com o cache incremental, que já é a nossa referência, sobravam dois gargalos:

1. **Ler de novo o catálogo de ferramentas** (~4,7 mil tokens, ~9–15 s) no começo de cada tarefa.
   → **Prefixo persistente:** o estado do modelo depois de ler "sistema + ferramentas" é gravado em disco e
   recarregado em ~15–70 ms. A saída é idêntica à sem prefixo.
2. **Raciocínio e laços que não terminam**, quase sempre nas tarefas que o modelo vai errar.
   → **DAC + guardas:** fecha o raciocínio em 512 tokens, corta chamadas repetidas e dá ao modelo uma única chance de
   sair de um laço antes de encerrar o turno.

Cada peça ataca um gargalo diferente, e por isso os ganhos se somam: sem raciocínio (Gemma 4, MiniCPM5), o ganho vem
do prefixo; com muito raciocínio (LFM2.5), vem da DAC; o Qwen3.5 tem os dois.

## Em figuras

| | |
|---|---|
| ![Bancada: Mac com o harness do BFCL, iPhone com o modelo](reports/runtime/figures/setup.png) | ![Prefixo persistente: custo de ler o catálogo](reports/runtime/figures/prefix-cost.png) |
| **A bancada:** o avaliador do BFCL no Mac, o modelo no iPhone, conversando por HTTP | **Prefixo persistente:** construir leva segundos; ler do disco, milissegundos |
| ![Trajetória de uma tarefa multi-turno](reports/runtime/figures/trajectory.png) | ![Quais tarefas cada modelo acerta no TEST](reports/runtime/figures/test-union.png) |
| **Uma tarefa multi-turno:** o valor retornado vira argumento da próxima chamada | **Quem acerta o quê** no TEST: Qwen3.5 e MiniCPM5 acertam tarefas diferentes |

Todas as figuras são geradas por script, a partir de `results/`; veja [`REPRODUZIR.md`](REPRODUZIR.md).

## O que tentamos depois da pilha (resultados negativos, medidos)

- **Especulação com a cabeça MTP do Qwen3.5** (10–15/11): passou no DEV 2 (−13%, acerto igual), mas **não passou no
  TEST 2** (−4%, IC cruza o zero; acerto 16 → 14). O decode por token ficou 14% mais rápido, só que a saída com MTP não
  é idêntica à sem MTP: as trajetórias divergem e o agente gerou mais texto. Forçar a saída idêntica (opção A) também
  não deu. [`reports/runtime/PLAN-sota.md`](reports/runtime/PLAN-sota.md)
- **LoRA de SFT agêntico** (Qwen3.5, MiniCPM5, 07–08/11): piora o acerto no Multi-Turn (Qwen3.5 5 → 2/12,
  MiniCPM5 5 → 3/12); a conversão foi verificada. A destilação multi-turno de 23–27/11 substituiu essa receita.
  **QLoRA × LoRA** no xLAM-2-3B: LoRA 6/12, base 4/12, QLoRA 3/12, sem diferença significativa em 12 tarefas.
  [`reports/runtime/qlora-xlam2.md`](reports/runtime/qlora-xlam2.md)
- **LFM3 destilado com raciocínio** (27/11): 15/40 contra 20/40 da base com raciocínio. O destilado aprendeu a
  raciocinar curto, como o professor, e isso custou acerto (mas ficou 40% mais rápido).
  [`reports/distill/`](reports/distill/README.md#lfm3-destilado-com-raciocínio-2026-11-27-adendo-do-protocolo)
- **Inferência guiada por recuperabilidade** (15/11): nenhuma intervenção no meio da tarefa ganha da Direct, e os
  sinais medidos antes da ação não preveem quando intervir. [`reports/recoverability/`](reports/recoverability/README.md)
- Antes da pilha: PACA, controle do raciocínio durante o decode e orçamentos de raciocínio no Non-Live também não
  valeram. Detalhes em [`reports/README.md`](reports/README.md).

## Mapa do repositório

```
README.md            este arquivo
REPRODUZIR.md        ambiente, modelos e comandos para refazer cada estudo
GLOSSARIO.md         termos, condições e convenções
reports/             relatórios, protocolos (escritos antes de rodar) e figuras; índice em reports/README.md
results/             resultados brutos, nunca editados; mapa das rodadas em results/README.md
analysis/            scripts do Mac: harness do BFCL, runners e cadeias do iPhone, análises e figuras
ios/                 projetos Xcode dos dois apps (MobileLLMBench, MobileLLMChat)
MobileLLMCore/       código Swift compartilhado: backends MLX, prefixo persistente, guardas de decode, MTP, ferramentas
MobileLLMBench/      app de benchmark: InferenceServer (API OpenAI para o Mac), runner, aba Ao vivo
MobileLLMChat/       app de chat agêntico com as ferramentas reais do iPhone
MobileLLM*Tests/     testes dos apps
mobile-adaptive-inference/   fase em GPU (setembro, vLLM): linha de base fora do aparelho
assets/              banner e mascote do README
LICENSE              MIT
```

## Como chegamos aqui

| Fase | O que foi feito | Onde |
|---|---|---|
| Semanas 1–4 | Revisão bibliográfica; fatia BFCL em GPU (vLLM) | [semanário](reports/weekly/README.md), [GPU](mobile-adaptive-inference/results/relatorio-bfcl.md) |
| Semanas 5–7 | App iOS, ferramentas reais do iPhone, roteamento adaptativo Direct × Plan+Act, MVP de chat | [roteamento](reports/adaptive-routing/v3/REPORT.md), [chat](reports/chat-agent-mvp/REPORT.md) |
| Semana 8 | Quatro SLMs × BFCL v4 AST (turno único), 880 execuções | [relatório](reports/weekly/2026-W44/README.md) |
| Semana 9 (02–13/11) | BFCL Non-Live; **BFCL Multi-Turn no iPhone: cache, DAC, prefixo persistente, pilha, TEST**; LoRA de SFT; LFM3 | [semana 9](reports/weekly/2026-W45-W46/README.md), **[reports/runtime/](reports/runtime/README.md)** |
| 10–15/11 | Especulação MTP, QLoRA × LoRA, recuperabilidade | [reports/README.md](reports/README.md) |
| 23–27/11 | **Destilação multi-turno nos 4 SLMs; confirmação do Gemma 4 nas 60 `final`** | **[reports/distill/](reports/distill/README.md)** |

A semana 1 teve um MVP Android (LiteRT), retirado deste repositório porque o trabalho seguiu só no iPhone. Ele
continua no histórico do git: `git log -- AndroidLLMBench`. O mesmo vale para a antiga pasta `docs/` (plano de 29/09 e
entrega de 08/10): `git log -- docs`.

## Limitações

- **Acerto baixo:** SLMs de 2B acertam 2 a 9 das 32 tarefas Multi-Turn. A pilha acelera sem piorar, mas não sobe o
  acerto; parte do ganho de tempo vem de desistir mais cedo em tarefas que o modelo erraria de qualquer jeito.
- **A destilação só ajudou o Gemma 4,** o único modelo em que o `missing_call` dominava; e o Gemma destilado é 1,9×
  mais lento por tarefa.
- **Uma rodada por condição no TEST da pilha;** comparações sempre pareadas na mesma sessão, por causa da térmica
  (no decode contínuo o iPhone cai de 45,8 para 14 tokens/s em ~17 minutos).
- **O ganho "quente" supõe catálogo de ferramentas repetido** (natural num app; no BFCL cada tarefa traz o seu).
- **Um aparelho só** (iPhone 16 Pro); os números de tempo não se transferem para outro modelo de iPhone.
- **Próximos passos possíveis:** TEST do LFM3-1.7B no build novo (o DEV já foi feito); escolher o modelo por tarefa
  (Qwen3.5 e MiniCPM5 acertam tarefas diferentes); destilar contra o erro dominante de cada modelo, em vez de uma
  receita única; a Fase 2b da recuperabilidade.

## O que não está versionado

- Pesos dos modelos (o app baixa do Hugging Face na primeira execução; ids e revisões em [`REPRODUZIR.md`](REPRODUZIR.md#modelos)).
- Cabeça MTP do Qwen3.5 (tensores `mtp.*` do checkpoint oficial, copiados para o app; ver [`ios/README.md`](ios/README.md)).
- Credenciais: `Google.xcconfig` (há um `.example`), `*.xcconfig`, `.env`.
- Ambientes Python (`.bfcl-venv/`, `.venv/`), estado do Xcode (`xcuserdata/`, `DerivedData/`).
- Logs, travas e smokes dos experimentos (ver [`results/README.md`](results/README.md)).
- Conversas do chat no iPhone (`Chat/conversations.json`).

<p align="center">
  <img src="assets/mascote.png" alt="Mascote do projeto: um iPhone com asas de pássaro" width="140">
</p>
