# Protocolo: cascata MiniCPM5 → Qwen3.5 (congelado em 2026-11-21, antes de ver a rodada `rvm`)

Origem: [PLAN-reinvestimento.md](../PLAN-reinvestimento.md), seção 4. As tabelas 4.1 e 4.2 do plano foram calculadas no
TEST 32 e valem só como estimativa de viabilidade. Este protocolo escolhe o detector nas 40 `dev_r` e valida nas 60
`final` de `results/bfcl-mt/slice-recov.json`, que nunca foram executadas em nenhum modelo.

## Desenho

- **Estágio 1:** MiniCPM5-2B com a pilha adotada (`nt-dacs-persist-kv`), sempre.
- **Estágio 2:** Qwen3.5-2B com a pilha adotada (`dacs-persist-kv`), só quando o detector dispara. Ele **refaz a
  tarefa do zero**, com ambiente limpo, e a resposta final passa a ser a dele. O modelo é trocado, não fica residente.
- **Referência:** Qwen3.5-2B sem pilha (`rt-base-kv`), a linha de base original do TCC.

## Fase D: escolha do detector nas `dev_r` (simulada, sem código novo no aparelho)

Dados: `rvm` (MiniCPM5, estágio 1, rodada de 2026-11-21) e `rv1` (Qwen3.5, estágio 2 e referência, já gravada).
Script: `analysis/bfcl_mt/cascade_oracle.py rvm iphone-minicpm5-dac-nt-dacs-persist-kv rv1
iphone-qwen35-dac-dacs-persist-kv rv1 iphone-qwen35-dac-rt-base-kv`.

Candidatos, fechados aqui e todos observáveis em runtime, ao fim da execução do estágio 1:

1. `dac_stop`: a DAC encerrou algum turno.
2. `toolerr`: alguma resposta de ferramenta contém um sinal de erro (`controller.is_error`).
3. `dac_stop OU toolerr`.

Regra de escolha:

1. Descartar os candidatos cujo acerto simulado nas `dev_r` não supere o do estágio 1 sozinho.
2. Entre os que sobrarem, ficar com o de maior acerto simulado. No empate, ficar com o de menor s/tarefa.
3. Se nenhum sobrar, **a cascata não segue para a validação**. O resultado é registrado como negativo, e o TEST 32
   entra no TCC só como medida de teto (oráculo 12/32).

## Fase V: validação nas 60 `final` (executada no iPhone)

Rodadas, com ordem girada e reset de KV entre tarefas, como no TEST:

- MiniCPM5 `nt-dacs-persist-kv` nas 60. A primeira tarefa aquece o prefixo, e a comparação usa a pilha quente.
- Qwen3.5 `dacs-persist-kv` nas 60. Rodar o estágio 2 em todas permite medir também o oráculo e a cascata ingênua. A
  política só usa as tarefas em que o detector dispara.
- Qwen3.5 `rt-base-kv` nas 60, como referência.

A cascata é avaliada **por simulação sobre essas rodadas**, sob a mesma premissa de reinício do zero. Só será preciso
código novo de troca de modelo no runner se a Fase V passar. Nesse caso, um smoke de 5 tarefas confirma que a cascata
real reproduz a simulada.

**Métrica primária:** acerto binário oficial do BFCL. **Secundárias, pré-registradas:** progresso graduado
(`analysis/bfcl_mt/graded.py`, fração de turnos aprovados antes do primeiro desvio) e s/tarefa.

**Critério de sucesso** (as três condições juntas):

1. O acerto da cascata é maior que o da referência e maior que o do MiniCPM5 sozinho.
2. O McNemar exato contra o MiniCPM5 sozinho tem p < 0,05. Se isso falhar e o item 1 passar, o resultado é reportado
   como "ganho na direção prevista, sem significância".
3. O s/tarefa médio da cascata fica abaixo do da referência.

## Hashes no congelamento

- `analysis/bfcl_mt/cascade_oracle.py`: `bc36bf1cdcfb0892b0e214cd0f30adbaee9babebf88ab5fd933921fdd017e06c`
- `analysis/bfcl_mt/graded.py`: `69e65d57229617149c4e7b320e5afb1e5388e27a0ab8059d2e2ce8dd66da3433`
- `analysis/bfcl_mt/controller.py`: `c192f99fe2eb8745a0ed86a3100967203b5e6ab721b0b0387aae76773ba546ff`
- `analysis/bfcl_mt/dac.py`: `b0cf2762d310cc9e937e5e46f6ac1db72d7c3e0b8f4e3e4bed430fc45036a5a5`
- `results/bfcl-mt/slice-recov.json`: `11fd668a5abe37d210e644f5e69fa69863407206c54b114ea9c86a3bb0067628`
- Commit base: `74fc1aa`, com a árvore de trabalho modificada (ver `git status`).

## Resultado da Fase D (2026-11-21, 21:07; acrescentado depois do congelamento acima, que não foi alterado)

Na rodada `rvm` (40 `dev_r`), o MiniCPM5 com a pilha acertou **3/40**. O Qwen3.5 com a pilha (`rv1`) acertou **9/40**.
A ordem entre os dois modelos se inverte em relação ao TEST 32 (9 contra 7).

| Política (estágio 1 MiniCPM5) | s/tarefa | Acerto |
|---|---|---|
| Referência Qwen3.5 `rt-base-kv` | 105,1 | 9/40 |
| Qwen3.5 com a pilha sozinho | 78,7 | 9/40 |
| MiniCPM5 com a pilha sozinho | 45,4 | 3/40 |
| Cascata `dac_stop` (dispara 12/40, 0 falsos positivos) | 66,3 | 5/40 |
| Cascata `toolerr` (dispara 33/40) | 110,1 | 8/40 |
| Cascata `dac_stop OU toolerr` (dispara 33/40) | 110,1 | 8/40 |
| Oráculo | – | 11/40 |

Aplicando a regra ao pé da letra, os três candidatos superam o estágio 1 sozinho, e o escolhido seria o `toolerr`
(8/40; empata com `dac_stop OU toolerr` em acerto e em tempo, e fica o mais simples). **Mas a regra tinha uma
lacuna:** ela compara só com o estágio 1. Nas próprias `dev_r`, a cascata escolhida já reprova nos itens 1 e 3 do
critério de sucesso, porque fica abaixo da referência em acerto (8 contra 9) e acima dela em tempo (110,1 contra
105,1 s). A cascata invertida, com Qwen3.5 → MiniCPM5 e decidida aqui só como verificação, também não ganha nada:
fica em 9/40 com qualquer detector.

**Leitura:** a complementaridade do TEST 32 (oráculo 12/32) não se repete como ganho realizável nas `dev_r`. O
`dac_stop` continua com zero falsos positivos (0/3), mas o estágio 1 é fraco demais nessas tarefas, que são mais
longas (até 5 turnos). Recomendação: **não gastar as 60 `final` nesta cascata.**
