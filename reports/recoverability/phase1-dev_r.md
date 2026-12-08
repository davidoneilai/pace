# Fase 1: caracterização dos desvios e dos sinais pré-ação (qwen35, dev_r)

Gerado por `analysis/recoverability/phase1.py`. O gabarito entra só como rótulo de análise.

- Trajetórias: 80 (18 certas, 62 erradas), 40 tarefas, 2 execuções (rodada × condição).
- Chamadas analisadas (antes de qualquer nota do DAC): 1010; mudam estado: 429; desviantes: 262.

## 1º desvio nas trajetórias erradas

Localizado em 56 de 62 trajetórias erradas (o resto falha por estado sem chamada desviante identificável no turno reprovado, ou o checker não informa o turno).

| Classe | Tipo | n |
|---|---|---|
| corrigível com o contexto | missing_call | 15 |
| sem recuperação evidente | missing_call | 14 |
| sem recuperação evidente | wrong_args | 10 |
| corrigível com o contexto | wrong_function | 8 |
| exige nova observação | wrong_args | 4 |
| corrigível com o contexto | wrong_args | 2 |
| exige nova observação | wrong_function | 2 |
| sem recuperação evidente | wrong_function | 1 |

Decode gasto depois do 1º desvio: 1963 s de 3706 s de decode das trajetórias erradas (53%).

## Poder preditivo dos sinais (rótulo: chamada desviante)

Só chamadas que mudam o estado. Taxa base = fração delas que desvia. Precisão = P(desviante | sinal); recall = fração das desviantes em que o sinal disparou; lift = precisão / taxa base, com IC95% por bootstrap **por tarefa** (as 12 tarefas se repetem em várias execuções, então chamadas não são independentes).

| Sinal | Disparos | Precisão | Recall | Lift [IC95%] |
|---|---|---|---|---|
| flagged (schema ∨ contradição ∨ ref. sem origem) | 45 | 1.00 | 0.17 | 1.64 [1.45; 1.94] |
| schema | 23 | 1.00 | 0.09 | 1.64 [1.45; 1.94] |
| contradicted | 4 | 1.00 | 0.02 | 1.64 [1.44; 1.92] |
| ungrounded_ref | 20 | 1.00 | 0.08 | 1.64 [1.46; 1.94] |
| unknown_args (qualquer) | 133 | 0.82 | 0.42 | 1.34 [1.20; 1.51] |
| repeat | 117 | 0.70 | 0.31 | 1.15 [0.94; 1.35] |
| after_error | 73 | 0.86 | 0.24 | 1.41 [1.21; 1.72] |

Taxa base: 0.61.

No 1º desvio, o sinal `flagged` disparou em 5 de 27 desvios com chamada.

