# Plano: reinvestir o orçamento de tempo em acerto (2026-11-21)

Plano escrito antes de rodar qualquer coisa nova, para uma janela de **1 a 2 semanas**. O objetivo declarado não é
somar mais um estudo à lista: é **amarrar as duas metades do TCC numa tese só**. Os números citados aqui foram
recalculados dos arquivos já gravados em `results/bfcl-mt/dac/` (scripts no fim).

## 1. O diagnóstico que muda a prioridade

A metade de acerto do TCC não está limitada por falta de ideias. Está limitada por **poder estatístico**, e isso é
demonstrável com os dados que já existem.

Três fatos, medidos:

**O decode é determinístico.** Nas três réplicas A/B da pilha completa no TEST (`tqA`/`tqB`, `tmA`/`tmB`,
`tgA`/`tgB`), o acerto por tarefa é idêntico em 32/32 nos três modelos. Greedy, sem amostragem: repetir a mesma
condição não produz variância nenhuma. Logo **repetição não compra poder**; só o número de tarefas compra.

**O passa/não-passa binário satura.** Com 7 a 9 acertos em 32, qualquer intervenção mexe em pouquíssimas tarefas. A
pilha contra a referência tem **3 pares discordantes no Qwen3.5 e 0 no MiniCPM5 e no Gemma 4**. Com 3 discordantes,
o melhor p possível no McNemar exato é 0,25. Ou seja: **é aritmeticamente impossível mostrar ganho significativo de
acerto no TEST de 32 tarefas**, não importa o quão boa seja a intervenção.

**Vários "negativos" do TCC são, em parte, esse teto.** O QLoRA × LoRA ficou em 6/12 contra 4/12 com p = 0,25; o
oráculo da recuperabilidade deu 0,08 com IC95% [0,00; 0,17]; o LFM3 acerta duas tarefas a mais que o Qwen3.5 com
McNemar p = 0,5. Nenhum desses estudos tinha instrumento capaz de detectar o efeito que procurava. Isso não os torna
errados — mas a conclusão honesta de vários deles é "não medimos", e não "não funciona".

**Consequência para o plano:** antes de testar qualquer intervenção nova de acerto, consertar o instrumento. É a
intervenção de maior retorno da janela e custa zero hora de iPhone.

## 2. Intervenção 0: métrica graduada de progresso (custo zero, fazer primeiro)

O scorer oficial devolve um booleano, mas os `*_score.json` **já guardam o progresso parcial**: o
`execution_response_mismatch` traz `missing_items` contra `ground_truth_response`, o `instance_state_mismatch` traz
`differences` contra `ground_truth_instance_state`, e o `possible_answer` traz a sequência de chamadas esperada por
turno. Dá para extrair uma métrica contínua **sem rodar nada no aparelho**.

Protótipo rodado nos arquivos do TEST (definição crua, só para medir resolução):

| Modelo | Acerto binário | Progresso graduado | Pares discordantes (binário → graduado) |
|---|---|---|---|
| Qwen3.5-2B | 7/32 | 0,649 | **3 → 8** |
| MiniCPM5-2B | 9/32 | 0,663 | **0 → 4** |
| Gemma 4 E2B | 2/32 | 0,301 | 0 → 0 |

Duas leituras:

**Resolução.** A métrica graduada enxerga 2,7× mais pares discordantes no Qwen3.5, e tira o MiniCPM5 do zero
absoluto. É a diferença entre poder testar uma hipótese e não poder.

**Um resultado novo que contraria uma limitação declarada do TCC.** Hoje o `README.md` diz que "parte do ganho de
tempo vem de desistir mais cedo em tarefas que o modelo erraria de qualquer jeito". O progresso graduado diz o
contrário: a pilha **avança mais** dentro das tarefas, +0,084 no Qwen3.5 e +0,090 no MiniCPM5, com acerto binário
estável. Se isso sobreviver a uma definição rigorosa, deixa de ser uma limitação e passa a ser um achado — a pilha
não é só mais rápida, ela chega mais longe antes de errar.

**O que falta fazer, e é onde está o trabalho de verdade.** O protótipo mistura escalas entre tipos de erro: se a
pilha muda o *tipo* de falha, o número se move por artefato e não por mérito. A métrica precisa de **uma definição
única, uniforme entre tipos de erro, congelada antes de ser aplicada**. A candidata mais limpa é *fração de turnos
concluídos antes do primeiro desvio*, que é uniforme por construção, usa o `possible_answer` e o `inference_log` que
já estão gravados, e reaproveita o detector de primeiro desvio já escrito para a Fase 1 da recuperabilidade
(`analysis/recoverability/phase1.py`, 351 primeiros desvios no DEV). A fração de itens de `missing_items` entra como
métrica secundária. O binário oficial do BFCL continua sendo reportado como métrica primária — a graduada é
secundária pré-registrada, nunca substituta, senão a comparação com a literatura se perde.

Feito isso, **toda a tabela de negativos do TCC pode ser reanalisada de graça**, a partir de arquivos que já existem.
Alguns podem virar positivos. Esse é o maior retorno disponível na janela.

## 3. O enquadramento que amarra as duas metades

Hoje o TCC conta duas histórias: "aceleramos de 31% a 63%" e "o acerto é baixo e não melhoramos". Elas não se
conversam, e a segunda parece uma desculpa.

O enquadramento proposto: **orçamento de computação de um agente num celular — quanto custa, quanto a pilha devolve,
e onde vale reinvestir o que ela devolveu.** A pilha deixa de ser o resultado final e passa a ser o que *compra* o
orçamento; a pergunta do TCC passa a ser a alocação desse orçamento.

Isso resolve três problemas de uma vez. Os negativos (PACA, controle no decode, MTP, SFT, QLoRA, recuperabilidade)
deixam de ser becos sem saída e passam a ser **pontos medidos na fronteira**: reinvestimentos que não pagaram, cada
um com a causa identificada. Uma figura única passa a organizar o documento inteiro: eixo x em s/tarefa, eixo y em
progresso graduado, um ponto por condição já medida, com a fronteira de Pareto destacada. E a contribuição fica
dizível em uma frase, que é o que a banca leva embora.

Custo: zero experimento. É reescrita e uma figura a partir de números que já existem.

## 4. Experimento principal: cascata MiniCPM5 → Qwen3.5

A ideia #65 da fila é a alavanca de acerto com maior teto medido, e agora ela tem número no TEST, não só no DEV.

**O teto, calculado nos `score.json` do TEST 32 (pilha adotada de cada modelo):**

| Conjunto | Acerto |
|---|---|
| Qwen3.5 sozinho | 7/32 — tarefas 12, 57, 101, 113, 115, 139, 158 |
| MiniCPM5 sozinho | 9/32 — tarefas 7, 12, 13, 42, 101, 104, 113, 133, 139 |
| Gemma 4 sozinho | 2/32 — tarefas 7, 139 |
| **Qwen3.5 ∪ MiniCPM5** | **12/32 (38%)** |
| Qwen3.5 ∪ MiniCPM5 ∪ Gemma 4 | 12/32 — **o Gemma 4 não acrescenta nada** |

Os dois modelos se complementam de verdade: 4 tarefas em comum, 3 só do Qwen3.5, 5 só do MiniCPM5. E o Gemma 4 sai
da história, o que é bom — a cascata fica de dois modelos e a narrativa fica simples.

**A matemática do orçamento, que é o argumento central:**

| Política | s/tarefa | Acerto |
|---|---|---|
| Linha de base original (Qwen3.5, sem pilha) | 83,0 | 8/32 |
| MiniCPM5 com a pilha | 23,3 | 9/32 |
| Qwen3.5 com a pilha | 48,0 | 7/32 |
| **Cascata ingênua (roda os dois, sempre)** | **71,3** | **teto 12/32** |
| **Cascata com detector (só reroda quando suspeita)** | **~57,8** | **teto 12/32** |

A linha a destacar é a penúltima: **mesmo rodando os dois modelos em toda tarefa, sem detector nenhum, a cascata é
mais rápida que a linha de base original do TCC — 71,3 s contra 83,0 s — com teto de acerto de 12/32 contra 8/32.**
Mais rápido *e* mais certo que o ponto de partida, nas duas dimensões ao mesmo tempo. E isso só é possível porque a
pilha pagou a conta. É exatamente a tese da seção 3, com números.

A versão com detector (23,3 + 23/32 × 48,0 ≈ 57,8 s) chega a −30% contra a linha de base.

**O problema honesto: o seletor.** O teto de 12/32 é um oráculo. Numa cascata real é preciso decidir, sem gabarito,
se a resposta do MiniCPM5 serve. O balanço é direto: nas 23 tarefas que o MiniCPM5 erra, o Qwen3.5 salva 3; nas 9 que
ele acerta, o Qwen3.5 só acerta 4, então um falso positivo do detector custa até 5. O ponto de equilíbrio é
**tp/fp > 1,67**.

### 4.1 O portão do detector: rodado em 2026-11-21, **passou**

O portão foi medido nos passos já gravados, sem iPhone, comparando cada sinal observável em runtime contra o
veredito do scorer oficial. Resultado para o MiniCPM5, que é o estágio 1 da cascata:

| Sinal | dispara \| falha | dispara \| acerto | tp/fp (DEV 12) | tp/fp (TEST 32) |
|---|---|---|---|---|
| **`dac_stop`** (DAC encerrou o turno) | 7/23 | **0/9** | ∞ | **∞** |
| `toolerr` (erro de execução de ferramenta) | 7/23 | **0/9** | 2,86 | ∞ |
| `dac_detect` (DAC detectou repetição/erro) | 13/23 | 2/9 | 3,57 | 2,54 |
| `text_end` (turno terminou em texto puro) | 20/23 | 9/9 | 0,86 | **0,87 — inútil** |
| `handlererr` | 23/23 | 9/9 | 1,00 | inútil |
| `repeat_cut` | 0/23 | 0/9 | — | nunca dispara |

Duas correções em relação à primeira versão deste plano. **O `text_end` não serve como detector de tarefa**: ele
dispara em 100% das tarefas corretas também, porque toda tarefa termina com algum turno em texto. Ele é informativo
no nível de *passo* (primeiro desvio), não no nível de *tarefa* — é um erro meu, que o portão pegou. E o
`repeat_cut` não dispara nenhuma vez, confirmando que a guarda intra-resposta é inerte (seção 7).

**O vencedor é o `dac_stop`, com zero falsos positivos nas 9 tarefas que o MiniCPM5 acerta**, em DEV e em TEST, e o
mesmo padrão nos três modelos. O detalhe bonito: é a *própria decisão da DAC de encerrar o turno* que prevê a falha.
O estudo de recuperabilidade mostrou que sinais **pré-ação** não preveem nada; este é **pós-tarefa**, um problema
diferente e mais fácil, e funciona. Fecha o laço com o próprio negativo anterior.

### 4.2 A cascata simulada com o detector real

Substituindo o oráculo pelo `dac_stop` e mantendo a resposta do MiniCPM5 quando ele não dispara:

| Política | s/tarefa | Acerto | vs linha de base |
|---|---|---|---|
| Linha de base original (Qwen3.5, sem pilha) | 83,0 | 8/32 | — |
| MiniCPM5 com a pilha (melhor modelo único) | 23,3 | 9/32 | −72% |
| **Cascata com `dac_stop`** (dispara em 7/32) | **33,8** | **11/32** | **−59%** |
| Cascata `dac_stop OU toolerr` (dispara em 11/32) | 39,8 | 11/32 | −52% |
| Cascata ingênua (roda os dois sempre) | 71,3 | 7/32 | −14% |
| Oráculo (teto) | — | 12/32 | — |

A cascata com `dac_stop` recupera **2 das 3 tarefas recuperáveis (115 e 158), com zero perdas**, e chega a 11/32 a
33,8 s por tarefa: **59% mais rápida que a linha de base e com 3 acertos a mais**. A tarefa 57 fica invisível — o
MiniCPM5 falha nela silenciosamente, sem acionar nada.

Note a última linha: a cascata **ingênua piora** o acerto (7/32), porque sem detector ela joga fora as 5 tarefas que
só o MiniCPM5 acerta. O detector não é um detalhe de implementação, é o que faz a técnica funcionar.

### 4.3 Riscos, revisados com dados

**Memória: resolvido, e não pela co-residência.** Os picos medidos são 3.035 MB (MiniCPM5) e 2.070 MB (Qwen3.5),
contra ~3.835 MB de `available_memory_mb` — somados ficariam no limite. Mas o `model_load_ms` medido é de **~1,6 s**,
então a troca sequencial de modelo é barata: só nas 7/32 tarefas que disparam, dá **+0,35 s na média por tarefa**,
desprezível nos 33,8 s. O desenho correto é trocar o modelo, não manter os dois residentes.

**Premissa da simulação a validar no aparelho.** O número de 11/32 supõe que o estágio 2 **reinicia a tarefa do
zero**, com ambiente limpo — só assim o resultado do Qwen3.5 na cascata é igual ao dele sozinho, que é o que os
arquivos medem. Se o estágio 2 retomar a tarefa no meio, a simulação não vale e o resultado precisa ser medido. O
reinício também é o desenho mais defensável, e é o que eu congelaria no protocolo.

**O teto baixo continua sendo o problema.** 8 → 11 em 32 tarefas são 3 pares discordantes: McNemar p ≈ 0,25. **Nem
este resultado alcança significância no TEST 32.** É a seção 1 de volta, e é a razão pela qual a validação precisa
ser nas 60 `final`, com a métrica graduada como secundária pré-registrada.

**Seleção no conjunto de teste — a dívida a pagar.** As tabelas 4.1 e 4.2 foram calculadas *no TEST 32*. Escolher o
`dac_stop` entre seis candidatos olhando esses números **é seleção no conjunto de teste**. Portanto o que está acima
vale como **estimativa de viabilidade, não como resultado**: ela justifica gastar a sessão de iPhone, e nada mais. O
detector tem de ser recongelado nas 40 `dev_r` e o resultado medido nas 60 `final`.

**Perigo de protocolo, e isso é importante.** O cálculo do oráculo acima usa o TEST 32, que já foi reportado duas
vezes. Usá-lo agora para *escolher* o desenho da cascata queima o conjunto. O caminho correto: desenhar nas **40
tarefas `dev_r`** — que hoje só têm rodada de `qwen35`, então falta uma sessão de MiniCPM5 ali, cerca de 40 × 23 s
mais o overhead — e validar nas **60 tarefas `final`**, que estão intocadas (zero execuções, em qualquer modelo).
O número de 12/32 acima entra no TCC como *medida de teto*, nunca como resultado da cascata.

## 5. Experimento secundário: few-shot grátis dentro do prefixo persistente

Este é o experimento mais elegante da lista, porque a técnica de velocidade **habilita** a técnica de acerto.

O raciocínio: o prefixo persistente faz o bloco "sistema + ferramentas" custar de 15 a 70 ms quando quente, no lugar
de 12 a 15 s de prefill. Então qualquer coisa colocada *dentro* do que o prefixo cobre passa a ser praticamente
grátis. Um bloco de 2 a 4 mil tokens de exemplos, que normalmente custaria de 6 a 8 s por tarefa, custa perto de zero.
A frase da tese sai sozinha: **o prefixo persistente converte comprimento de prompt de custo de latência em alavanca
de acerto quase gratuita.**

O alvo é a falha dominante e já quantificada: **48% dos 351 primeiros desvios são `missing_call`** — o modelo
responde em texto em vez de chamar a ferramenta. Os exemplos devem mostrar justamente isso: estado incompleto,
portanto chamar a ferramenta em vez de responder de memória.

A auditoria confirmou a viabilidade e apontou a pegadinha. O prefixo cobre as mensagens `system` iniciais
(`MLXPhoneBackend.swift:1472-1484`, sonda A/B mais prefixo comum de tokens); a chave do arquivo é derivada dos tokens
(`PrefixStore.swift:40-45`), então mudar o texto gera chave e arquivo novos, sem reuso silencioso; e não existe teto
de tokens por prefixo, só `maxFiles = 48` com poda LRU. Como o BFCL em modo FC **não manda nenhuma mensagem
`system`** hoje, a injeção é limpa e feita no lado Python (`analysis/bfcl_mt/dac.py:148-165`). A pegadinha: os
exemplos têm de ir **dentro de mensagem `system`**, não como pares `user`/`assistant` falsos — esses caem fora do
prefixo persistido e viram custo de prefill de verdade a cada tarefa.

Custo: um dia de código, mais as sessões de iPhone. Mede-se o efeito líquido, porque o contexto maior encarece um
pouco o decode — e esse efeito líquido é justamente o resultado.

## 6. O que eu não faria nesta janela

**Qualquer forma de decodificação especulativa.** A causa raiz da reprovação da MTP no TEST 2 está medida: a conta em
lote não reproduz a geração sequencial, as trajetórias divergem, e a opção A mostrou que resolver isso leva semanas.
Um modelo de rascunho separado bate no mesmo problema numérico. Isso entra no TCC como **negativo com causa
identificada**, que é uma contribuição melhor que uma tentativa apressada.

**SFT ou distilação novos.** Mesmo com o sauron disponível, coletar trajetórias multi-turno, treinar, converter,
validar no aparelho e ainda congelar protocolo não cabe em duas semanas. A falha anterior já está bem diagnosticada
(o xLAM-60k ensina a chamar a função óbvia direto e enfraquece o planejamento com estado). Se sobrar tempo, a versão
viável é estreita: DPO ou SFT mirado **só** no `missing_call`, usando os 351 primeiros desvios já gravados como pares
"respondeu em texto" × "chamada correta". É pequeno, usa dados que já existem e cabe num apêndice.

**Poda do catálogo de ferramentas.** Seria ganho duplo em teoria, mas briga com o resultado principal: a chave do
prefixo vem dos tokens, então cada subconjunto podado é um prefixo novo e **frio**. A poda destruiria o caso quente,
que é o ganho de 31% a 63%. Vale um parágrafo de discussão, não um experimento.

**Forçar chamada de ferramenta por decodificação restrita.** Atacaria o `missing_call` na veia, e o mecanismo de
injeção já existe e está testado (`forced_close` injeta tokens para fechar o `</think>`,
`ThinkBudget.swift:94-142`). Mas a auditoria foi clara: **não há nenhum mascaramento de logits em todo o repositório**
— o `ToolCallDraft.swift` é especulação sem perda, só acelera depois de o modelo já ter decidido chamar. Seria código
Swift novo no caminho de serving. Fica como o primeiro item depois da janela, ou como plano B se o portão da cascata
reprovar.

## 7. Dois ganhos de escrita com custo zero

**A história térmica, que está subaproveitada.** O `README.md` registra, como nota de limitação, que o iPhone cai de
45,8 para 14 tokens/s em 17 minutos de decode contínuo. Isso é uma degradação de 3,3×, **maior que qualquer ganho
algorítmico do TCC inteiro**, e está escondida numa linha de ressalva. Os traces já têm `thermal_before`,
`thermal_after`, `latency_ms` e `peak_memory_mb` por passo. Reportar o resultado principal também como **"tarefas por
10 minutos de uso contínuo"** mostra a pilha com efeito composto — menos tokens, menos calor, passos seguintes mais
rápidos — e é a métrica honesta para celular, onde ninguém roda uma tarefa isolada. Zero hora de aparelho.

**Uma correção de atribuição dentro da própria pilha.** O `device.repeat_cut` dispara **5 vezes em 12.900 passos**
gravados. A guarda intra-resposta é praticamente inerte, e o valor atribuído a ela na verdade vem da detecção
entre passos, feita pela DAC. Corrigir isso no texto custa um parágrafo e aumenta a credibilidade do resto —
é o tipo de precisão que uma banca nota.

## 8. Ordem sugerida na janela

| Dias | O quê | Precisa de iPhone? | Estado |
|---|---|---|---|
| — | Portão do detector e simulação da cascata | não | **feito 21/11 (seção 4.1–4.2): passou** |
| 1–2 | Métrica graduada congelada e aplicada a todos os estudos já gravados; figura da fronteira | não | a fazer |
| 2 | Rodada de MiniCPM5 nas 40 `dev_r` (hoje só existe `qwen35` ali) | **sim** | a fazer |
| 3 | Recongelar o detector nas `dev_r`; `PROTOCOL-cascata.md` com hashes | não | a fazer |
| 4–6 | Implementar a cascata com troca de modelo e reinício da tarefa; smoke | sim | a fazer |
| 7–9 | Validação nas 60 `final`, intocadas | sim | a fazer |
| paralelo | Few-shot no prefixo; reescrita com o enquadramento de orçamento; história térmica | parcial | a fazer |

Se a janela apertar para uma semana, os dias 1–3 mais a reescrita já melhoram o TCC mais do que qualquer experimento
novo — porque consertam a capacidade de medir e dão à tese um fio condutor único.

## Reproduzir os números deste plano

Os três cálculos novos saíram de scripts de uma página sobre os arquivos já versionados, sem iPhone:

- **Oráculo da cascata** (seção 4): união dos `id` ausentes da lista de falhas em
  `results/bfcl-mt/dac/{tqA,tmA,tgA}/score/iphone-{qwen35,minicpm5,gemma4}-dac-*{dacs,nt-dacs}-persist-kv/multi_turn/BFCL_v4_multi_turn_base_score.json`,
  com o universo de `id` lido do `result.json` ao lado — mesma mecânica de `analysis/bfcl_mt/analyze_dac.py:73,86`.
- **Métrica graduada** (seção 2): `missing_items` / `ground_truth_response` e `differences` /
  `ground_truth_instance_state` dos mesmos `score.json`.
- **Réplicas A/B idênticas** (seção 1): comparação do conjunto de acertos entre `tqA`/`tqB`, `tmA`/`tmB`, `tgA`/`tgB`.

Esses scripts ainda **não** estão versionados em `analysis/`. Se o plano for adiante, o lugar deles é
`analysis/bfcl_mt/graded.py` e `analysis/bfcl_mt/cascade_oracle.py`, com os números regravados em
`reports/` pelas convenções de sempre.
