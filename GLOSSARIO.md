# Glossário

Termos usados nos relatórios, protocolos e nomes de arquivo deste repositório, em ordem alfabética dentro de cada
grupo.

## Modelos e inferência

- **SLM** (*small language model*): modelo de linguagem pequeno, aqui de ~1,7 a 3 bilhões de parâmetros, quantizado em
  4 bits para caber e rodar no iPhone.
- **Prefill:** a parte do passo em que o modelo **lê** o prompt inteiro (instruções, catálogo de ferramentas,
  conversa). No iPhone 16 Pro, ~515 tokens/s.
- **Decode:** a parte em que o modelo **escreve** a resposta, um token por vez (~43 tokens/s no Qwen3.5-2B frio).
  Inclui o raciocínio.
- **KV cache / cache incremental (`kv`):** o estado interno que o modelo guarda do que já leu. Com o cache incremental,
  o passo seguinte só lê o que é novo. É a **referência** de todos os estudos de novembro ("runtime atual"): sem ele,
  uma tarefa levava 380 s em vez de 65 s.
- **Raciocínio / thinking:** texto entre `<think>` e `</think>` que alguns modelos geram antes de responder.
  "Reasoning" = com raciocínio; "NoThink" ou "Direct" = sem.
- **Greedy:** sempre escolher o token mais provável (temperatura 0). Todas as execuções usam greedy, então repetir a
  mesma entrada no mesmo build dá a mesma saída.
- **Térmica (`nominal`, `fair`, `serious`, `critical`):** estado de temperatura que o iOS informa. Quente, o iPhone
  reduz a velocidade: no decode contínuo, 45,8 → 14 tokens/s em ~17 minutos. Os runners esperam o aparelho sair de
  `serious` antes de cada execução.
- **MLX / `mlx-swift-lm`:** biblioteca da Apple para rodar modelos no chip do iPhone. Dois builds: 3.31.4 (estudos até
  o TEST da pilha e o chat) e `main` (LFM3 e MTP).

## A pilha de runtime (o resultado principal)

- **Pilha:** prefixo persistente + DACS, juntos. É a técnica que deixou os SLMs 31–63% mais rápidos no TEST.
- **Prefixo persistente (`persist`):** o estado do modelo depois de ler "sistema + ferramentas" é gravado em disco e
  recarregado em ~15–70 ms, em vez de ~12–15 s de prefill. A saída é idêntica à sem prefixo. Código:
  `MobileLLMCore/PrefixStore.swift`.
- **Frio / quente:** *frio* = a primeira vez que um catálogo de ferramentas aparece (o prefixo ainda não está no
  disco); *quente* = o catálogo já foi visto. Num app de verdade, o catálogo é fixo e o caso normal é o quente.
- **DAC:** política do harness que, na 2ª repetição da mesma chamada ou no 2º erro seguido, injeta uma nota curta e dá
  uma tentativa extra; se repetir de novo, encerra o turno. Nenhuma chamada extra ao modelo.
  Código: `analysis/bfcl_mt/dac.py`.
- **Guardas de decode:** `think_budget` (fecha o raciocínio em 512 tokens sem reprocessar) e `repeat_guard` (corta a
  geração quando a mesma chamada sai de novo na mesma resposta). Código: `MobileLLMCore/ThinkBudget.swift`.
- **DACS:** DAC + guardas de decode ("S" de seletiva).

## Tentativas depois da pilha

- **MTP** (*multi-token prediction*): cabeça extra do Qwen3.5 que chuta o próximo token; o modelo confere o chute.
  Acerto certo = dois tokens pelo custo de quase um.
- **Especulação em pipeline:** conferir o chute sem parar o decode normal (no iPhone, parar para conferir deixava tudo
  mais lento). Código: `MobileLLMCore/MTPHead.swift`, `MTPPipeline.swift`.
- **Escalonador por custo (`gate`):** só chuta quando a confiança da MTP passa de um limiar (0,9), porque um chute
  errado custa mais do que ganha.
- **Vocabulário reduzido:** a MTP só escolhe entre os tokens do prompt e os mais frequentes, o que corta a projeção de
  6 ms para 0,4 ms.
- **Opção A (especulação exata):** tentativa de fazer a saída com MTP ser idêntica à sem MTP. Encerrada.
- **LoRA / QLoRA / SFT:** adaptadores treinados para ensinar o modelo a agir como agente (SFT = *supervised
  fine-tuning*). LoRA treina sobre a base em precisão cheia; QLoRA, sobre a base já quantizada.
- **Recuperabilidade:** se dá para corrigir a próxima ação de um agente com o que já está no estado. Ver
  `reports/recoverability/`.
- **Contrafactual:** rodar, a partir do **mesmo** estado gravado, vários ramos com intervenções diferentes, para medir
  o efeito de cada uma.
- **`missing_call`:** o modelo responde em texto quando deveria chamar uma ferramenta.

## Benchmark e método

- **BFCL** (*Berkeley Function Calling Leaderboard*) v4: benchmark de chamada de ferramentas.
  - **AST / Non-Live:** turno único; o modelo emite uma chamada e o checker compara a estrutura.
  - **Multi-Turn (`multi_turn_base`):** tarefas de vários turnos e passos, com ferramentas que mudam um estado
    simulado (arquivos, banco, viagem…). O Mac roda o simulador e o scorer oficiais do `bfcl-eval` 2026.3.23.
- **Entrada / tarefa:** um caso do BFCL, identificado pelo número (ex.: `multi_turn_base_163`, ou só 163).
- **DEV / TEST:** DEV = tarefas usadas para escolher e ajustar (12 no Multi-Turn); TEST = tarefas nunca usadas para
  nada antes, só para confirmar (32). Fatias em `results/bfcl-mt/slice.json`.
- **DEV-R / `final`:** fatias do estudo de recuperabilidade (40 e 60 tarefas novas, `results/bfcl-mt/slice-recov.json`).
- **Condição:** uma configuração do runtime comparada no estudo, por nome curto (ex.: `rt-base-kv` = referência,
  `dacs-persist-kv` = pilha). Mapa completo em [`results/README.md`](results/README.md).
- **Rodada:** uma passada completa de entradas × condições, com nome curto (ex.: `tqA`). Cada rodada tem a sua pasta
  em `results/bfcl-mt/dac/<rodada>/`. Mapa completo em [`results/README.md`](results/README.md).
- **Rodada A / B:** no TEST da pilha, A roda a referência e a pilha **fria**; B roda só a pilha, já **quente**.
- **Pareado:** cada tarefa roda em todas as condições na mesma sessão, com a ordem girada; compara-se a diferença por
  tarefa, o que cancela a variação da térmica entre dias.
- **IC95% bootstrap:** intervalo de confiança da diferença de tempo, reamostrando as tarefas 10 000 vezes. Se o
  intervalo inteiro está abaixo de zero, a redução é significativa.
- **McNemar exato:** teste para o acerto pareado; olha só as tarefas em que uma condição acerta e a outra erra.
- **Protocolo congelado:** documento escrito **antes** de rodar, com hipótese, critério de sucesso e hashes sha256 do
  código. Os arquivos com hash não são editados até o fim; um resultado só vale contra o critério escrito antes.
- **Oracle:** teto retrospectivo, escolhendo para cada caso a melhor opção depois de ver o resultado. Não é executável;
  serve para medir quanto uma política poderia ganhar.

## Os apps

- **MobileLLMBench:** app de benchmark no iPhone. Expõe um `InferenceServer` (API compatível com OpenAI) que o harness
  do Mac chama, e mostra o progresso na aba **Ao vivo**.
- **MobileLLMChat:** app de chat agêntico (produto) com ferramentas reais do iPhone.
- **MobileLLMCore:** código compartilhado pelos dois apps (backends, cache, guardas, ferramentas).
- **ToolGate:** a camada do chat que valida, pede confirmação ao usuário e executa cada ação do modelo.
