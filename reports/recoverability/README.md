# Inferência guiada por recuperabilidade (2026-11-15)

**Pergunta.** Gastar computação extra num passo de um agente vale a pena quando uma intervenção consegue corrigir a
próxima ação com a informação que já está no estado? Ou seja: o que importa é a **recuperabilidade** do passo, e não
só a dificuldade ou a incerteza dele.

**Resposta curta.** A premissa se confirma: a mesma intervenção salva alguns estados e quebra outros. Mas nenhuma
intervenção fixa ganha da Direct, e os sinais baratos medidos antes da ação **não** distinguem os estados que dá para
salvar. A Fase 3 (um controlador sobre esses sinais) não se justifica. Sobra uma hipótese estreita e testável
(Fase 2b, abaixo).

Modelo: Qwen3.5-2B-4bit no iPhone 16 Pro, BFCL v4 Multi-Turn (`multi_turn_base`), harness e scorer oficiais no Mac.

## Arquivos

| Arquivo | O que tem |
|---|---|
| [`research_plan.md`](research_plan.md) | Hipótese, trabalhos relacionados (conferidos no arXiv), fases e critérios de avanço escritos antes |
| [`phase1.md`](phase1.md) | Fase 1 nas 12 tarefas DEV |
| [`phase1-dev_r.md`](phase1-dev_r.md) | Fase 1 nas 40 tarefas novas do DEV-R |
| [`pilot_report.md`](pilot_report.md) | Fase 2: contrafactual de 25 estados × 6 ramos, com a leitura e o critério |

## Fase 1: onde as trajetórias erram e se dá para ver antes

- **O desfecho por tarefa é quase determinístico:** em ~50 execuções por tarefa, 10 das 12 tarefas DEV passam sempre
  ou falham sempre. Uma intervenção útil precisa virar falhas que se repetem, não ruído.
- **O primeiro desvio** (351 primeiros desvios no DEV): 48% são `missing_call`, o modelo responde em texto em vez de
  chamar a ferramenta, e por isso não há chamada para validar.
- **Custo do erro:** 53–54% do decode das trajetórias erradas é gasto depois do primeiro desvio.
- **Sinais pré-ação** (schema inválido, referência sem origem, argumentos desconhecidos): disparam em poucas tarefas e
  nunca nos desvios "corrigíveis com o contexto".

## Fase 2: contrafactual

Do mesmo estado gravado, seis ramos: Direct (duas réplicas), DAC, validação pré-ação, recuperação forçada e
computação extra. O replay reexecuta as chamadas gravadas no simulador determinístico, então todos os ramos partem do
mesmo estado.

- Sucesso: Direct 0,24 = DAC 0,24 (10 s mais rápido) = validação = computação extra; recuperação 0,16.
- A recuperação **salvou 2** estados (`missing_call` corrigível com o contexto) e **quebrou 4 dos 6** estados de
  trajetórias que estavam certas.
- Oracle retrospectivo − melhor fixa = 0,08, IC95% por tarefa [0,00; 0,17]. As duas réplicas do Direct concordaram em
  25/25 estados.
- A regra "valida se o sinal dispara" ganhou +0,00: os sinais não recuperam a diferença.

**Hipótese que sobra (Fase 2b):** os dois salvamentos aconteceram quando o modelo ia encerrar o turno em texto, um
momento observável em runtime sem gabarito. Teste: recuperar **só** nesse momento e medir se salva mais `missing_call`
do que quebra respostas finais legítimas.

## Reproduzir

Conjuntos congelados em [`results/bfcl-mt/slice-recov.json`](../../results/bfcl-mt/slice-recov.json) (sha256
`11fd668a5abe37d2`, seed 20261115): 40 tarefas `dev_r` para as Fases 1–2 e 60 `final` reservadas para a validação, que
não roda antes de a metodologia ser congelada. O TEST de 32 tarefas não é usado neste estudo.

Sem iPhone, a partir das trajetórias gravadas:

```bash
.bfcl-venv/bin/python analysis/recoverability/phase1.py qwen35        # Fase 1 (lê results/bfcl-mt/dac/<rodada>/)
.bfcl-venv/bin/python analysis/recoverability/analyze_cf.py          # Fase 2 (lê results/recoverability/ e cf_<estado>/)
```

Com iPhone (ver [`../../REPRODUZIR.md`](../../REPRODUZIR.md) para ligar o aparelho ao Mac):

```bash
python3 analysis/recoverability/freeze_slice.py                       # só uma vez; recusa sobrescrever
analysis/runtime/chains/devr.sh                                       # DEV-R: 40 tarefas × {rt-base-kv, dacs-persist-kv}
.bfcl-venv/bin/python analysis/recoverability/select_states.py 30     # escolhe os estados e grava um CF_SPEC por estado
analysis/runtime/chains/cf.sh                                         # 6 ramos por estado (rodadas cf_<estado>)
```

Código: sinais em [`signals.py`](../../analysis/recoverability/signals.py), replay e intervenções em
[`replay.py`](../../analysis/recoverability/replay.py).
