# Fase 2b: recuperação só no fim de turno em texto (registrado em 2026-11-18 10:15, antes de rodar)

**Pergunta.** Na Fase 2, a recuperação forçada salvou 2 estados, os dois em que o modelo ia encerrar o turno
respondendo em texto em vez de chamar a ferramenta, e quebrou 4 de 6 trajetórias certas (aplicada num passo qualquer).
Esse momento é observável em runtime, sem gabarito. **Aplicada só nele, a nota salva mais do que quebra?**

**Estados** (`analysis/recoverability/select_2b.py`; fonte: trajetórias `rt-base-kv` do DEV e do DEV-R):
- `ok_text`: até 10 tarefas certas; o ramo começa no 1º passo em que o modelo encerra um turno em texto (resposta
  legítima). Aqui a nota só pode atrapalhar.
- `fail_text`: até 4 tarefas novas, erradas, cujo 1º desvio é `missing_call`; o ramo começa no passo em texto.
- Somam-se os 6 estados `missing_call` da Fase 2 (s06, s08, s09, s11, s15, s16), que já têm Direct e recuperação a
  partir desse mesmo ponto.

**Ramos:** `cf-direct` e `cf-recover`, 1 réplica. Na Fase 2 as 2 réplicas do Direct concordaram em 25/25.

**Critério:** saldo = (estados `fail_text` salvos) − (estados `ok_text` quebrados).
- **Sobrevive** (merece um teste maior) se saldo > 0 **e** a taxa de quebra em `ok_text` ≤ 30%.
- **Cai** se a taxa de quebra ficar perto da Fase 2 (≥ 50%).
- Entre os dois: inconclusivo.

Com ~20 estados, o resultado decide se vale um teste maior, e não prova a hipótese.
