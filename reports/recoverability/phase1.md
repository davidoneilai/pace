# Fase 1: caracterização dos desvios e dos sinais pré-ação (qwen35, DEV)

Gerado por `analysis/recoverability/phase1.py`. O gabarito entra só como rótulo de análise.

- Trajetórias: 589 (236 certas, 353 erradas), 12 tarefas, 60 execuções (rodada × condição).
- Chamadas analisadas (antes de qualquer nota do DAC): 3370; mudam estado: 1273; desviantes: 936.

## 1º desvio nas trajetórias erradas

Localizado em 351 de 353 trajetórias erradas (o resto falha por estado sem chamada desviante identificável no turno reprovado, ou o checker não informa o turno).

| Classe | Tipo | n |
|---|---|---|
| sem recuperação evidente | missing_call | 80 |
| exige nova observação | wrong_function | 63 |
| exige nova observação | missing_call | 54 |
| corrigível com o contexto | wrong_function | 46 |
| sem recuperação evidente | wrong_args | 39 |
| sem recuperação evidente | wrong_function | 35 |
| corrigível com o contexto | missing_call | 34 |

Decode gasto depois do 1º desvio: 9461 s de 17489 s de decode das trajetórias erradas (54%).

## Poder preditivo dos sinais (rótulo: chamada desviante)

Só chamadas que mudam o estado. Taxa base = fração delas que desvia. Precisão = P(desviante | sinal); recall = fração das desviantes em que o sinal disparou; lift = precisão / taxa base, com IC95% por bootstrap **por tarefa** (as 12 tarefas se repetem em várias execuções, então chamadas não são independentes).

| Sinal | Disparos | Precisão | Recall | Lift [IC95%] |
|---|---|---|---|---|
| flagged (schema ∨ contradição ∨ ref. sem origem) | 172 | 1.00 | 0.18 | 1.36 [1.11; 2.12] |
| schema | 66 | 1.00 | 0.07 | 1.36 [1.13; 2.19] |
| contradicted | 0 | 0.00 | 0.00 | 0.00 – |
| ungrounded_ref | 106 | 1.00 | 0.11 | 1.36 [1.10; 2.15] |
| unknown_args (qualquer) | 780 | 0.80 | 0.67 | 1.09 [0.93; 1.30] |
| repeat | 177 | 1.00 | 0.19 | 1.36 [1.10; 2.09] |
| after_error | 301 | 1.00 | 0.32 | 1.36 [1.10; 2.10] |

Taxa base: 0.74.

No 1º desvio, o sinal `flagged` disparou em 72 de 183 desvios com chamada.


## Leitura (DEV, 12 tarefas)

1. **O resultado por tarefa é quase determinístico.** Em ~50 execuções por tarefa (condições e rodadas
   diferentes), 10 das 12 tarefas passam sempre ou falham sempre; só a 163 varia (37/56). Uma intervenção útil tem de
   virar falhas que se repetem, não ruído.
2. **Os sinais verificáveis antes da ação existem, mas cobrem pouco.**
   - `flagged` (schema ou referência sem origem) dispara em 172 chamadas que mudam estado. 91% delas estão em
     tarefas que falham, contra 77% de taxa base. Mas estão concentradas em 5 tarefas (163, 76, 169, 91, 46).
   - **Ressalva:** a precisão de 1,00 contra o rótulo "desviante" é em parte tautológica, porque um argumento
     inexistente ou sem origem nunca bate com o gabarito exato. O teste que importa é o contrafactual da Fase 2.
   - `contradicted` nunca disparou (a heurística de chave igual com valor diferente não pegou nada).
   - `unknown_args` em geral não discrimina (lift 1,09, IC cruza 1).
3. **Onde começam as falhas** (351 primeiros desvios):
   - 48% são `missing_call`: o modelo responde em texto em vez de chamar, e não há chamada para validar;
   - 44% estão na classe "sem recuperação evidente";
   - o 1º desvio é sinalizado em 72 casos (21%), todos em 2 tarefas (163, 169) e na classe "exige nova
     observação";
   - os 80 desvios "corrigíveis com o contexto" nunca são sinalizados.
4. **O desperdício existe:** 54% do decode das trajetórias erradas vem depois do 1º desvio.

**Critério da Fase 1** (os sinais separam parte dos desvios acima da taxa base): **passa, mas fraco e concentrado**.
Nas 12 tarefas DEV, o contrafactual teria só ~2 tarefas com estados sinalizados e potencialmente recuperáveis. Antes
da Fase 2, a caracterização precisa do DEV-R (40 tarefas novas, `results/bfcl-mt/slice-recov.json`).

**Heurísticas** (limitação, conferidas à mão em 20 casos):
- `READ_ONLY` separa consulta de mudança de estado pelo nome da função;
- a proveniência compara texto (subcadeia);
- a classe de recuperabilidade compara os valores do gabarito com o contexto visível;
- `REFERENCE` foi corrigido depois da conferência (`order_type` não é referência).
