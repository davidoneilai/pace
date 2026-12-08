# Semana 10: aceleração especulativa no aparelho e um teste causal da computação adaptativa

Período: da entrega anterior até **2026-11-18** (ISO 2026-W46 e W47). O relatório da Semana 9 foi fechado em 10/11,
depois do DEV do LFM3; tudo daqui em diante é posterior. Os números vêm dos arquivos citados.

## Resumo

1. **Especulação MTP no iPhone (método de aceleração).**
   - Escrevemos a nossa cabeça MTP, um iterador em pipeline e um escalonador guiado pelo custo do aparelho.
   - O decode ficou **14–21% mais rápido por token**.
   - O DEV passou (−13% de tempo por tarefa, acerto igual); o **TEST não passou** (−4%, IC cruza 0; uma tarefa
     perdida).
   - A causa é medida: a verificação em lote muda a numérica e, com ela, a trajetória do agente. Três experimentos
     mostram que a saída idêntica exigiria kernels invariantes ao lote no modelo inteiro.
2. **Estudo novo: computação adaptativa guiada por recuperabilidade.**
   - **Hipótese:** o benefício de gastar computação extra depende de o estado ser recuperável.
   - **Teste:** contrafactual com replay fiel, 25 estados × 6 políticas no iPhone.
   - **Resultado:** a premissa se confirma (a mesma intervenção salva 2 estados e quebra 4), mas **os sinais baratos
     não distinguem esses estados**. O controlador planejado não se justifica. O DAC atual continua sendo a melhor
     política (mesmo acerto, −10 s).
3. **Pedido externo (Lucas Oliveira, e-mail de 13/11):** QLoRA × LoRA no xLAM-2-3B, no iPhone. LoRA 6/12, base 4/12,
   QLoRA 3/12 (n.s.); figuras e texto enviados.
4. **Repositório pronto para o GitHub:** os projetos Xcode foram para `ios/`, o README ganhou "como compilar", nenhum
   segredo vai versionado, e o Android e a pasta `docs/` antiga saíram (continuam no histórico).

## 1. Especulação MTP no iPhone ([PLAN-sota.md](../../runtime/PLAN-sota.md))

**Por quê:** com a pilha ligada, o decode ainda é ~75% do tempo de uma tarefa. O Qwen3.5-2B oficial traz uma
camada MTP (prevê o token seguinte ao próximo), que a conversão 4 bits da comunidade descarta.

**O que medimos e construímos:**
- **Aceitação da MTP sobre o alvo 4 bits,** no Mac, em 204 passos reais: 85,3%
  ([mtp-accept-qwen-test-4bit.json](../../../results/runtime/mtp-accept-qwen-test-4bit.json)).
- **A especulação da biblioteca no iPhone:** 0,92×. Cada rodada sincroniza e perde o pipeline de decode, que custa
  ~21,7 ms/token contra 32,8 ms de uma passada sincronizada.
- **Cabeça MTP própria em Swift** ([MTPHead.swift](../../../MobileLLMCore/MTPHead.swift)): aceitação de 87–95%. Com o
  rascunho num vocabulário reduzido, a projeção cai de 5,8 ms para 0,3 ms.
- **Iterador em pipeline** ([MTPPipeline.swift](../../../MobileLLMCore/MTPPipeline.swift)): a próxima rodada entra na
  fila antes da leitura da atual, e o estado recorrente é desfeito pelo checkpoint do próprio modelo.
- **Escalonador por custo:**
  - só enfileira quando a confiança da MTP passa de um limiar;
  - o modelo de custo previu o limiar ≈ 0,67, e o ponto medido caiu entre 0,6 e 0,7;
  - a confiança é bem calibrada: 26% de aceitação com confiança 0,2–0,3 e 96% com 0,9–1,0;
  - resultado: **1,21× no decode, nenhum passo mais lento.**
- **Contexto da MTP:** 256 tokens dão a mesma aceitação que o prompt inteiro, então persistir o estado do drafter foi
  cortado do plano.

**Avaliação:**

| Etapa | Resultado |
|---|---|
| DEV 1 (24 pares) | −9,7%, IC95% [−10,5; +1,3] s: **não passou**. O prefixo frio caiu mais na condição com MTP |
| DEV 2 (prefixo aquecido, 48 pares) | **−13,1%, IC95% [−8,4; −4,0] s**, acerto 16 = 16: **passou** |
| TEST 2 (32 tarefas, 64 pares) | −4,3%, IC95% [−4,5; +1,3] s; acerto 16 → 14: **não passou** |

No TEST, o decode por token ficou 14% mais rápido, mas as trajetórias divergiram (30/64 idênticas) e geraram 8,5%
mais tokens ([test-mtp2.md](../../runtime/test-mtp2.md)).

**Por que a saída muda (opção A, encerrada):**
1. **Sobre o cache do decode comum,** a passada de 2 tokens discorda em 26 de 3.805 tokens, todos quase-empates
   (margem ≤ 0,125).
2. **Um limiar de margem não recupera a identidade** (7/12): a deriva vem do cache montado em lote.
3. **Rodar a recorrência token a token** (com uma cópia local da biblioteca) também não recupera (8/12): as
   multiplicações em lote também derivam.

A saída idêntica exige kernels invariantes ao lote; isso fica fora do escopo e entra na tese como resultado negativo
fundamentado.

**Errata:** os passos usados para escolher o limiar e o vocabulário são de tarefas **DEV**, não do TEST. A ressalva
de dependência do TEST nos protocolos da MTP não procede.

## 2. Computação adaptativa guiada por recuperabilidade ([research_plan.md](../../recoverability/research_plan.md))

**A hipótese (proposta pelo autor):** gastar computação extra só vale quando uma intervenção consegue corrigir a
próxima ação com a informação já disponível, e não quando o passo "parece difícil".

**Trabalhos relacionados, conferidos no arXiv:**
- TAB (orçamento por turno via GRPO);
- TSDS (parada por convergência + deferral);
- ERR (medida de recuperabilidade);
- CASEL (execução seletiva, só em simulação);
- **Agent-X** (prefix caching de agente + especulação sem LLM no aparelho, 1,61×), o mais próximo da nossa pilha,
  que precisa entrar como comparação na tese.

**Fase 0, infraestrutura:**
- **Replay de estados intermediários** do BFCL ([replay.py](../../../analysis/recoverability/replay.py)): os passos
  anteriores são devolvidos como foram gravados e o simulador determinístico recria o estado. Conferido: resultado,
  estado e score idênticos ao original.
- **Conjuntos novos:** das 200 tarefas do BFCL-MT, 153 nunca usadas. Delas, **40 formam o DEV-R** e **60 o conjunto
  final**, congelado e reservado ([slice-recov.json](../../../results/bfcl-mt/slice-recov.json)).

**Fase 1, caracterização** ([phase1.md](../../recoverability/phase1.md), [phase1-dev_r.md](../../recoverability/phase1-dev_r.md)):
- **O resultado por tarefa é quase determinístico:** 10 das 12 tarefas DEV passam ou falham sempre, em ~50
  execuções cada.
- **O desperdício existe:** 53–54% do decode das trajetórias erradas vem depois do 1º desvio.
- **Os sinais verificáveis antes da ação** (schema, argumento sem origem) são precisos mas raros: pegam ~20% dos 1ºs
  desvios.
- **Quase metade das falhas começa quando o modelo responde em texto** em vez de chamar a ferramenta.
- **DEV-R no iPhone** (40 tarefas novas): Qwen3.5 9/40 nas duas condições.

**Fase 2, contrafactual** ([pilot_report.md](../../recoverability/pilot_report.md)): 25 estados, em 24 tarefas, × 6
políticas, todas partindo do mesmo estado.

| Política | Tarefas certas (de 25) | Tempo vs Direct |
|---|---|---|
| Direct (2 réplicas, concordaram em 25/25) | 6 | — |
| **DAC** | 6 | **−10,3 s** |
| Validação antes da ação | 6 | +7,4 s |
| Recuperação forçada | 4 | +14,0 s |
| Computação extra | 6 | +3,5 s |

- **A recuperação forçada salvou 2 estados** (o modelo ia responder em texto em vez de chamar) **e quebrou 4 de 6
  trajetórias certas.**
- **Oracle − melhor fixa:** 0,08, IC95% [0; 0,17].
- **A regra baseada nos sinais pré-ação ganhou 0,00.**

**Conclusão:** a premissa se confirma, mas os sinais propostos não sabem quando intervir, então a Fase 3 não se
justifica. Uma hipótese residual (Fase 2b, ainda não executada): recuperar **só** quando o modelo vai encerrar o turno
em texto.

## 3. QLoRA × LoRA no xLAM-2-3B (pedido do Lucas Oliveira, [qlora-xlam2.md](../../runtime/qlora-xlam2.md))

**Setup:**
- os dois adaptadores têm os mesmos dados, r = 16, α = 32 e seed 42;
- a base MLX 4 bits foi convertida no Mac e copiada pelo cabo, sem publicar;
- 12 tarefas DEV no iPhone.

**Resultado:**
- base 4/12, **LoRA 6/12**, QLoRA 3/12; LoRA × QLoRA 3–0, p = 0,25;
- o contexto por passo fica em ~8,3k tokens na mediana e ~10,3k no máximo;
- as divergências aparecem cedo (passos 0–2), não com o histórico longo.

**Ressalva:** o QLoRA foi treinado sobre NF4, e o aparelho usa a quantização afim do MLX.

Figuras em `reports/runtime/figures/qlora-*.png`.

## 4. Engenharia e infraestrutura

- **Repositório para o GitHub:** `ios/` (3 projetos com caminhos relativos), README com "como compilar",
  `Google.xcconfig.example`, `.gitignore` atualizado; commit `74fc1aa`.
- **Robustez das cadeias no iPhone:**
  - um watchdog avisa quando 15 min passam sem progresso;
  - o procedimento para quando o endereço USB do iPhone muda e o proxy precisa ser reapontado está documentado;
  - uma retomada sem refazer o aquecimento.
- **Novas opções do servidor:** `mtp_pipe`, `mtp_top`, `mtp_gate`, `mtp_exact`, `/v1/debug/mtp`, `/v1/debug/exact`;
  xLAM base e QLoRA com base local.

## Planejamento

1. **Escrever a parte da tese** sobre a pilha (resultado principal) e os dois resultados negativos bem medidos:
   especulação sem saída idêntica e recuperabilidade sem sinal preditivo. Incluir o Agent-X na comparação.
2. **Decidir sobre a Fase 2b** (recuperação só no fim de turno em texto): teste curto e falsificável no DEV-R.
3. **Pendentes:** investigar por que o SFT piorou o acerto, e levar a pilha a mais SLMs no build novo.
