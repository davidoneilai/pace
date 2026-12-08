# Piloto do contrafactual (Fase 2)

## Resultados do contrafactual

Estados com os 6 ramos completos: 25 de 25, em 24 tarefas.

| Política | Sucesso | ΔP vs Direct | Tempo gerado (s) | ΔT vs Direct (s) |
|---|---|---|---|---|
| direct | 0.24 | +0.00 | 64.7 | +0.0 |
| cf-dac | 0.24 | +0.00 | 54.4 | -10.3 |
| cf-validate | 0.24 | +0.00 | 72.1 | +7.4 |
| cf-recover | 0.16 | -0.08 | 78.7 | +14.0 |
| cf-extra | 0.24 | +0.00 | 68.2 | +3.5 |

- Melhor fixa: **cf-dac** (0.24). Oracle retrospectivo: **0.32**. Diferença oracle − melhor fixa: **0.08**.
- Ruído de trajetória (os dois Direct discordam no sucesso): 0.00 dos estados.

### Por estrato

| Estrato | n | direct | cf-dac | cf-validate | cf-recover | cf-extra | oracle |
|---|---|---|---|---|---|---|---|
| flagged | 6 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| context | 6 | 0.00 | 0.00 | 0.00 | 0.33 | 0.00 | 0.33 |
| observe | 3 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| none | 4 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| ok | 6 | 1.00 | 1.00 | 1.00 | 0.33 | 1.00 | 1.00 |

- Oracle − melhor fixa, IC95% por tarefa: [0.00; 0.17].
- Regra "valida se o sinal dispara" contra a melhor fixa (LOTO): ganho médio +0.00 de sucesso por estado.


## Leitura (2026-11-15)

**Onde alguma intervenção mudou o desfecho** (`results/recoverability/cf-rows.json`): só a recuperação forçada,
em 6 dos 25 estados.
- **Salvou 2** (s08 / tarefa 107, s09 / tarefa 89). Os dois estavam na classe "corrigível com o contexto" e eram do
  tipo `missing_call`, ou seja, o modelo ia responder em texto em vez de fazer a chamada que faltava.
- **Quebrou 4 dos 6 estados de trajetórias certas** (s19, s21, s23, s24): a nota no meio de uma trajetória que ia
  bem atrapalha.
- **As outras intervenções nunca mudaram o desfecho.** O DAC teve o mesmo sucesso que o Direct, 10 s mais rápido por
  estado. A validação nunca virou nada, e a computação extra também não.
- **As duas réplicas do Direct concordaram em 25/25 estados** (ruído de trajetória = 0).

**Critério de avanço:**
1. Oracle − melhor fixa = 0,08, acima do ruído (0), mas com IC95% por tarefa [0,00; 0,17]: **passa por pouco**.
2. Os sinais pré-ação recuperam essa diferença fora da amostra? Não: a regra "valida se o sinal dispara" ganhou
   +0,00. Os 2 estados salvos são da classe `context`, onde o sinal nunca dispara. **Não passa.**

**Conclusão:** a premissa da hipótese se confirma. O benefício de intervir depende do estado: a mesma nota salva em
2 estados e quebra em 4. Mas **os sinais baratos que propusemos não distinguem esses estados**, então a Fase 3 como
planejada (controlador sobre esses sinais) não se justifica.

**Hipótese que sobra, falsificável e barata (Fase 2b, se o autor quiser):** os 2 salvamentos foram no momento em que
o modelo ia encerrar o turno em texto. Esse momento é observável em runtime, sem gabarito. Teste: recuperação
**só** quando o passo encerra o turno em texto, contra o Direct, em estados desse tipo vindos de trajetórias certas e
erradas. A pergunta é se a nota salva mais `missing_call` do que quebra respostas finais legítimas. Se a taxa de
quebra nas certas for parecida com a destes 4/6, a hipótese cai de vez.
