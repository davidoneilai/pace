# Recoverability-Aware Adaptive Inference — plano de pesquisa (2026-11-15)

Plano aprovado: `~/.claude/plans/tranquil-drifting-quail.md` (cópia resumida aqui).

## Hipótese

O benefício de gastar computação extra num passo de um agente depende de uma intervenção conseguir corrigir a próxima
ação com a informação já disponível no estado, e não só da dificuldade ou da incerteza do passo.

Formulação: a\*_t = argmax_a [ΔP̂_sucesso(s_t, a) − λ·ΔT̂(s_t, a)], com a ∈ {Direct, DAC, validação pré-ação,
recuperação dirigida, computação extra}. É uma formulação de trabalho, não um estimador validado.

## Trabalhos relacionados (verificados no arXiv em 2026-11-15)

| Trabalho | O que faz | Diferença que buscamos |
|---|---|---|
| TAB, 2604.05164 | orçamento de raciocínio por turno, via GRPO | sem treino; benefício contrafactual em vez de dificuldade |
| TSDS, 2607.26865 | parada por convergência da ação + deferral calibrado (edge) | controle por recuperabilidade, não por incerteza |
| ERR, 2601.22352 | medida formal de recuperabilidade após falhas | política de inferência medida no aparelho |
| CASEL, 2610.36570 | seleção de modo de execução por consequência e risco (só simulação) | intervenções e ganhos medidos com SLMs no iPhone |
| Agent-X, 2605.10380 | prefix caching de agente + especulação sem LLM no aparelho (1,61×) | **o mais próximo da nossa pilha atual: precisa entrar como comparação** |
| 2511.03728 | gestão adaptativa de contexto on-device | a conferir |
| Devil's Advocate, 2405.16334 | reflexão antecipatória | a conferir |

## Infraestrutura (Fase 0)

- **Handlers:** `analysis/bfcl_mt/bfcl.py:34-89`, `analysis/bfcl_mt/dac.py:97-175`.
- **Loop:** `bfcl_eval/model_handler/base_handler.py:95-391` (`_query_FC` 1× por passo). As ferramentas executam em
  `multi_turn_eval/multi_turn_utils.py:13-100`, com instâncias em `globals()` por (modelo, entrada): **1 processo por
  ramo**.
- **Determinismo:** os simuladores usam RNG semeado. Repetir as k chamadas reproduz o estado, exceto
  `_last_modified` (ignorado pelo checker) e `datetime.today()` em `travel_booking.py:771`.
- **Replay:** o `inference_log` dos resultados tem as chamadas, as saídas de ferramenta e os snapshots de estado.
  Não tem raciocínio, ids de chamada, nem as notas do DAC.
- **Checker:** `multi_turn_checker` (oficial) aplicado a prefixos de turnos dá o turno reprovado
  (`phase1.py:first_failing_turn`).

## Conjuntos

`results/bfcl-mt/slice-recov.json` (sha256 `11fd668a5abe37d2`, seed 20261115): 153 entradas nunca usadas, das quais
40 formam o `dev_r` (Fases 1–2) e 60 o `final` (Fase 5, não roda antes da metodologia congelada). O TEST antigo de
32 tarefas não é usado para nada neste estudo.

## Fases e critérios

1. **Caracterização** ([phase1.md](phase1.md)): sinais pré-ação × desvio, taxonomia, custo depois do desvio.
2. **Contrafactual:** os mesmos estados × as 5 intervenções (Direct ×2), mais o oracle retrospectivo.
   - **Avança se** oracle − melhor fixa for maior que o ruído entre as réplicas do Direct **e** os sinais pré-ação
     recuperarem parte dessa diferença fora da amostra.
3. **Só com evidência da Fase 2:** controlador mínimo, ablações e validação no `final`.
