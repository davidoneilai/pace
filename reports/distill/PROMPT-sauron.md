# Prompt para o agente de código no sauron: destilação multi-turno para 4 SLMs

Cole tudo abaixo da linha no agente de código do sauron. Ele deve parar ao fim da Fase 0 e mostrar o plano antes de
gerar dados ou treinar.

---

Você vai preparar uma **destilação de trajetórias agênticas multi-turno** de um modelo professor grande e aberto para
**4 modelos pequenos**, e treinar **um LoRA por modelo**. Os LoRAs vão rodar depois num iPhone, aplicados em tempo de
execução sobre bases MLX de 4 bits. A avaliação final é feita fora daqui, no iPhone, no BFCL v4 Multi-Turn. **Você não
avalia no BFCL.**

Este cluster (sauron) já tem um script de SFT LoRA de uma rodada anterior (adaptadores `davidoneil/agent-sft-*-lora`).
**Comece por ele**: localize-o, leia-o e reaproveite o que der (ambiente, PEFT, submissão de job). Os jobs de GPU são
submetidos a partir desta interface de login. Descubra como (Slurm, outro escalonador ou um script de submissão) olhando
os jobs anteriores, e use o mesmo mecanismo.

## Por que a rodada anterior falhou (não repita)

O SFT anterior (dados: UltraData-SFT-Agent, APIGen-MT-5k, ToolACE, xlam-function-calling-60k; LoRA r=16, α=32, 1
época) **piorou** o acerto multi-turno: Qwen3.5 caiu de 5/12 para 2/12 e MiniCPM5 de 5/12 para 3/12. As causas medidas:

1. **Dados dominados por chamada única.** O modelo aprendeu a "chamar a função óbvia direto" e deixou de consultar o
   estado antes de agir. No BFCL multi-turno, o erro dominante (48% dos primeiros desvios) é o `missing_call`: o
   modelo responde em texto quando deveria chamar uma ferramenta para obter ou alterar o estado.
2. **Template errado no Qwen3.5.** O treino usou o template Hermes `<tool_call>{json}</tool_call>` em vez do formato
   nativo do modelo, e no aparelho esse formato quebrava o JSON. **Desta vez, cada aluno treina com o chat template
   nativo da própria base, sem alterações.**

## Os 4 alunos (treino em bf16; no aparelho, a base é a MLX 4 bits indicada)

| Aluno | Base para treinar (bf16) | Base no iPhone (não mexa) | Formato nativo de chamada | Modo usado no iPhone |
|---|---|---|---|---|
| Qwen3.5-2B | `Qwen/Qwen3.5-2B` | `mlx-community/Qwen3.5-2B-4bit` @674aaa72 | XML `<tool_call>\n<function=nome>\n<parameter=arg>…` | com raciocínio (`<think>`), teto de 512 tokens |
| MiniCPM5-2B | `openbmb/MiniCPM5-2B` | `openbmb/MiniCPM5-2B-MLX` @8a9ad753 | `<function name=…><param name=…>…` | sem raciocínio (`enable_thinking=False`) |
| Gemma 4 E2B | `google/gemma-4-e2b-it` (confirme o nome no HF) | `mlx-community/gemma-4-e2b-it-4bit` @23876752 | formato nativo do Gemma 4 (template) | sem raciocínio |
| LFM3-1.7B | `LiquidAI/LFM3-1.7B` (confirme o nome no HF) | `LiquidAI/LFM3-1.7B-MLX-4bit` @91f34088 | mesmo XML do Qwen3.5 | sem raciocínio |

Confirme que cada base bf16 é exatamente o modelo de origem da versão MLX (mesma arquitetura, mesmo tokenizer). Se
não for, pare e avise.

## Fase 0: inspeção e plano (PARE ao fim e mostre ao usuário)

1. Ache o script de SFT anterior e o mecanismo de submissão de jobs. Mostre os caminhos.
2. Para cada aluno, carregue a base bf16 em CPU ou GPU e liste:
   - os nomes dos módulos lineares candidatos a LoRA, com os caminhos completos (ex.
     `model.language_model.layers.0.self_attn.q_proj`);
   - o chat template: renderize um exemplo com `apply_chat_template(messages, tools=..., add_generation_prompt=False)`
     contendo um system, um user, um assistant com tool call, uma resposta `tool` e um assistant final em texto.
     Mostre o texto renderizado, para confirmarmos o formato nativo de cada um.
   - No LFM3, que é híbrido (convolução + atenção), liste também quais módulos são da convolução.
3. Escolha o professor: **o modelo aberto mais forte em tool calling multi-turno que rode no cluster**. Consulte o
   leaderboard BFCL v4 e o HF, e verifique se o modelo existe e se a licença permite treinar com as saídas. Candidatos
   a verificar: o maior Qwen3.5 instruct disponível (mesma família do aluno principal, o que ajuda no formato) ou outro
   modelo aberto bem colocado no BFCL multi-turn. Sirva com vLLM, com tool calling nativo.
4. Escreva o plano: professor e revisão, fonte das tarefas, tamanho previsto do conjunto, receita de treino,
   estimativa de horas de GPU por fase. **Pare aqui e mostre ao usuário.**

## Fase 1: tarefas de treino SEM contaminação

**Regra dura:** o BFCL v4 Multi-Turn é o conjunto de avaliação.
- Nenhuma tarefa, pergunta, estado inicial ou gabarito dos arquivos `BFCL_v4_multi_turn_*.json` pode entrar no
  treino, de nenhuma categoria (`base`, `miss_func`, `miss_param`, `long_context`). As outras categorias derivam das
  mesmas tarefas base.
- **Pode usar as classes de ambiente** do pacote `bfcl-eval` (versão `2026.3.23`): `GorillaFileSystem`,
  `TwitterAPI`, `MessageAPI`, `PostingAPI`, `TicketAPI`, `MathAPI`, `TradingBot`, `TravelAPI`,
  `VehicleControlAPI`. Elas executam as ferramentas e mantêm o estado. Use-as para gerar tarefas novas.
- Deduplicação: rejeite toda tarefa gerada cuja pergunta tenha similaridade alta com qualquer pergunta do BFCL
  multi-turno, em qualquer categoria. Use 5-gramas de palavras com Jaccard > 0,3, ou embedding com cosseno > 0,85.
  Grave a lista de rejeitadas.
- Grave um manifesto: hashes dos arquivos do BFCL usados para deduplicar e a contagem de rejeitadas.

Geração das tarefas, com o professor:
1. Para cada tarefa, sorteie 1 a 3 ambientes e um **estado inicial novo** (não copie estados do BFCL).
2. O professor escreve 2 a 4 turnos de usuário e, para cada turno, a **sequência gabarito de chamadas**.
3. **Valide o gabarito executando-o** nas classes de ambiente: todas as chamadas executam sem erro e o estado muda
   quando deveria. Descarte o que falhar.
4. Força a distribuição do que queremos ensinar:
   - pelo menos metade das tarefas exige **consultar o estado antes de agir** (ex. listar arquivos antes de mover,
     ler o saldo antes de comprar, autenticar antes de postar);
   - inclua turnos em que a resposta certa é chamar a ferramenta, e não responder de memória (o `missing_call`);
   - inclua alguns turnos em que falta um parâmetro e o certo é perguntar ao usuário.

## Fase 2: trajetórias do professor com filtro por verificador (rejection sampling)

1. O professor resolve cada tarefa **como agente, sem ver o gabarito**: recebe as ferramentas, chama, recebe as
   respostas reais das classes de ambiente e segue turno a turno. Gere 4 amostras por tarefa (temperatura ≈ 0,7).
2. **Aceite só as trajetórias que passam no verificador.** Use a mesma lógica do checker multi-turno do `bfcl-eval`
   (`multi_turn_checker`): o estado final de cada turno e as respostas de execução batem com os da execução do
   gabarito. Entre as aprovadas, fique com a mais curta.
3. Alvo: **2 a 5 mil trajetórias aprovadas**, 100% multi-turno. Grave a taxa de aprovação por ambiente.
4. Raciocínio:
   - para os alunos **sem** raciocínio (MiniCPM5, Gemma 4, LFM3), grave as trajetórias **sem** conteúdo de raciocínio;
   - para o Qwen3.5, que roda com `<think>`, mantenha um raciocínio curto do professor (no máximo ~300 tokens por passo).
     Se o professor não produzir raciocínio, use bloco de pensamento vazio, como o template do Qwen3.5 faz com
     `enable_thinking`.

## Fase 3: dados por aluno e treino

1. Converta cada trajetória para o **chat template nativo de cada aluno**, com `apply_chat_template(...,
   tools=...)` do tokenizer da base, sem template próprio. Guarde o `chat_template.jinja` da base junto com o
   adaptador, idêntico ao da base.
2. **A perda vai só nos tokens do assistant** (chamadas e textos do modelo). System, ferramentas, usuário e respostas
   de ferramenta ficam mascarados. Confirme mostrando a máscara de um exemplo.
3. Comprimento: os prompts reais têm de 6 a 10 mil tokens (o catálogo de ferramentas sozinho tem ~4,7 mil). Use
   comprimento máximo de 12 mil tokens. Não trunque trajetórias: descarte as que passarem disso e conte quantas foram.
4. Receita inicial, igual à anterior para ser comparável: PEFT LoRA em bf16, r = 16, α = 32, dropout 0,05,
   seed 42. Alvos: projeções de atenção e MLP (`q/k/v/o/gate/up/down` ou os equivalentes de cada arquitetura).
   **No LFM3, não aplique LoRA nos módulos de convolução** (só atenção e MLP). Use lr 1e-4, cosine, 2 épocas.
   - Separe 5% das tarefas geradas como validação interna e reporte a perda nela. **Não avalie no BFCL.**
5. Smoke de formato, em bf16, nas tarefas de validação: o aluno com LoRA gera chamadas **parseáveis no formato
   nativo** em pelo menos 95% dos passos. Compare a taxa de aprovação no verificador do aluno com LoRA contra a
   base, nessas tarefas geradas.

## Entregáveis

Para cada aluno, um repositório **privado** no HF: `davidoneil/agent-distill-<aluno>-lora`, com `<aluno>` em
`qwen35-2b`, `minicpm5-2b`, `gemma4-e2b` e `lfm3-1.7b`. Cada um contém:
- `adapter_config.json`, `adapter_model.safetensors` (PEFT) e `chat_template.jinja` (cópia exata do da base);
- `README.md`: base e revisão, professor e revisão, hash do conjunto de dados, receita, perda final, resultado do smoke.

Mostre ao usuário, num resumo final:
1. O **commit hash** de cada repo de adaptador.
2. A lista exata de nomes de módulos que receberam LoRA em cada aluno, porque o app no iPhone precisa remapear esses
   caminhos.
3. O conjunto de dados (`.jsonl`) e o manifesto de contaminação, com caminho e sha256.
4. Taxa de aprovação do professor, número de trajetórias, descartadas por comprimento, perda de validação e smoke de
   formato por aluno.

## Proibido

- Avaliar ou ajustar qualquer coisa nas tarefas do BFCL multi-turno.
- Template de chat diferente do nativo da base.
- Repositório público. Os adaptadores ficam privados até o usuário decidir.
