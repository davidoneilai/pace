# Métrica graduada: fração de turnos antes do primeiro desvio

Gerado por `analysis/bfcl_mt/graded.py` (definição no cabeçalho do script). Binário = score oficial. Pares = mesmas tarefas, duas condições da mesma rodada. p = exato bilateral (McNemar no binário, sinal no graduado, empates fora).

## Por condição

| Rodada | Modelo | Tarefas | Binário | Graduado | capped |
|---|---|---|---|---|---|
| rv1 | iphone-qwen35-dac-dacs-persist-kv | 40 | 9 | 0.345 | 0 |
| rv1 | iphone-qwen35-dac-rt-base-kv | 40 | 9 | 0.353 | 0 |
| rvm | iphone-minicpm5-dac-nt-dacs-persist-kv | 40 | 3 | 0.296 | 0 |

## Pares dentro da rodada

| Rodada | A | B | n | Disc. binário (B+/B−) | p binário | Disc. graduado (B+/B−) | p graduado | Δ graduado B−A |
|---|---|---|---|---|---|---|---|---|
| rv1 | qwen35-dac-dacs-persist-kv | qwen35-dac-rt-base-kv | 40 | 2 (1/1) | 1.000 | 3 (1/2) | 1.000 | +0.008 |
