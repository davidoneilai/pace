# Destilação multi-turno nos 4 SLMs: 40 `dev_r` (2026-11-26)

Protocolo: [PROTOCOL-devr.md](PROTOCOL-devr.md), congelado antes de rodar, com os adendos. Tabela completa, gerada
por script: [devr.md](devr.md) (`analysis/bfcl_mt/distill_decide.py`).

## Resultado

Pelo critério pré-registrado (+3/40 em pelo menos 3 dos 4 modelos, nenhum "piorou"), **a estratégia não passa em
nenhuma das duas variantes e não vai para as 60 `final`**. A e B passam cada uma em 1 de 4 modelos. A variante B tem
o maior acerto somado (36 contra 31).

| Modelo | Base | A | B | Turnos mudos: base → B |
|---|---|---|---|---|
| Gemma 4 E2B | 5/40 | **11/40** (+6/0, p = 0,031) | **12/40** (+7/0, p = 0,016) | **68 → 21** de 162 |
| LFM3-1.7B (sem raciocínio) | 10/40 | 11/40 | 11/40 | 5 → 7 |
| Qwen3.5-2B | 9/40 | 7/40 | 10/40 | 2 → 7 |
| MiniCPM5-2B | 3/40 | 2/40 | 3/40 | 8 → 5 |

Referência: o LFM3 base **com** raciocínio (o modo adotado no DEV) faz **20/40**, a 115,8 s por tarefa.

## Leitura

**O mecanismo aparece com nitidez.** A destilação foi desenhada contra o `missing_call`, o turno em que o modelo
responde em texto sem chamar a ferramenta. "Turno mudo" é a aproximação desse erro por turno.
- O **Gemma 4** é o único modelo em que esse era o erro dominante: 68 de 162 turnos mudos na base. A destilação cai
  para 21, e o acerto sobe +7 sem perder nenhuma tarefa.
- Nos outros três, a base quase não tinha turnos mudos (2 a 8). Não havia esse erro para consertar, e o acerto não se
  move.

Então a destilação não falhou como técnica: ela conserta exatamente o erro que mira, e só ajuda quem tem esse erro.

**Para o TCC**, a frase honesta é: "a destilação multi-turno corrige o `missing_call`. No modelo em que ele domina
(Gemma 4), o acerto mais que dobra (5 → 12/40, p = 0,016). Nos modelos em que ele é raro, não há ganho. Como receita
única para todos os SLMs, não passa no critério".

**Custo de tempo.** O Gemma 4 destilado leva 51,7 s por tarefa, contra 23,0 s da base. Ele faz mais passos porque
consulta antes de agir: é a troca de orçamento que a seção 3 do plano descreve. O MiniCPM5 destilado também ficou
mais lento (78 a 86 s contra 51 s), sem ganho. O LFM3 e o Qwen3.5 ficaram um pouco mais rápidos.

**O achado lateral mais importante é o LFM3 com raciocínio: 20/40.** É o melhor modelo nas `dev_r` por larga margem.
O destilado do LFM3 foi treinado sem raciocínio por erro de especificação meu, e por isso não testa a destilação
no modo que importa. O adaptador com raciocínio foi treinado e testado depois: ficou em 15/40, abaixo da base. Ver a
seção "LFM3 destilado com raciocínio" no fim.

## Ressalvas

- O Qwen3.5 base foi rerodado no build atual (`dqb`), porque o check de 5 tarefas não reproduziu a rodada `rv1`.
- Os prefixos persistidos foram apagados pelo iOS no meio da rodada `dgt` (Gemma 4 base). Isso afeta só o tempo
  das primeiras execuções de cada catálogo, não o acerto.
- Os 40 `dev_r` dão pouca potência: só efeitos de +6 ou mais chegam a p < 0,05. O protocolo mira exatamente isso.

## LFM3 destilado com raciocínio (2026-11-27, adendo do protocolo)

| LFM3 nas 40 `dev_r` | Acerto | s/tarefa | Graduado |
|---|---|---|---|
| Base com raciocínio (`dlr`) | **20/40** | 115,8 | 0,677 |
| **Destilado com raciocínio (`dlk`)** | 15/40 (ganhou 5, perdeu 10; McNemar p = 0,30) | **69,4** | 0,550 |
| Base sem raciocínio (`dlt`) | 10/40 | 43,3 | 0,415 |

**Veredito pelo critério: "piorou"** (saldo −5). Com saldo ≤ 0, a regra do adendo dispensa a rodada `dlu`.

**Leitura.** O destilado aprendeu a raciocinar curto, como o professor foi instruído a fazer (até 300 tokens por
passo), e isso custou acerto. O LFM3 precisa do raciocínio longo dele: 20/40 a 116 s. O destilado cai no meio da
fronteira, com 15/40 a 69 s, acima do modo sem raciocínio (10/40 a 43 s). É um ponto novo de custo × acerto, mas
não supera a base no modo adotado. Para o LFM3, a destilação nesta receita não compensa.
