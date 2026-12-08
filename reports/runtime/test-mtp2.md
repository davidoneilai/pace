# DAC — BFCL Multi-Turn, Qwen3.5-2B no iPhone 16 Pro

Rodadas: tw1, tw2; entradas: 32. Tempos em s por entrada (média sobre entradas × rodadas).

| Condição | n | Acerto (por rodada) | Tempo | TTFT/passo | Prefill | Decode | Overhead | Tok. entrada | Tok. prefill | Tok. saída | Passos | Loops ≥3 | Teto 1024 | Pico MB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DACS + prefixo persistente (pilha completa) | 64 | 8/32 · 8/32 | 41.8 | 1.52 | 7.0 | 30.2 | 4.1 | 43.3 mil | 1.11 mil | 949 | 7.8 | 10 | 0 | 2197 |
| Pilha + MTP em pipeline (escalonador por custo) | 64 | 7/32 · 7/32 | 40.0 | 1.47 | 7.1 | 28.8 | 3.6 | 42.8 mil | 1.04 mil | 1030 | 7.7 | 5 | 0 | 2233 |

## Pareado contra `dacs-persist-kv` (entrada × rodada)

| Condição | pares | certa só aqui | certa só na ref. | p (McNemar, por entrada × rodada) | Δ tempo (s) | IC95% | Δ tempo (%) |
|---|---|---|---|---|---|---|---|
| Pilha + MTP em pipeline (escalonador por custo) | 64 | 0 | 2 | 0.50 | -1.8 | [-4.5; +1.3] | -4% |

## Mecanismos (soma sobre entradas × rodadas)

| Condição | Detecções (repetição/erro) | Recuperadas | Falharam → stop | Stops de A | Raciocínio fechado à força | Corte de chamada repetida | Caracteres de nota | KV reaproveitado (conv/turn/system/none) |
|---|---|---|---|---|---|---|---|---|
| DACS + prefixo persistente (pilha completa) | 36/4 | 12 | 28 | 0 | 6 | 0 | 12798 | 266/128/74/0 |
| Pilha + MTP em pipeline (escalonador por custo) | 30/8 | 12 | 26 | 0 | 14 | 2 | 13324 | 268/128/70/0 |

## Por entrada (acertos nas rodadas · tempo médio s)

| Entrada | DACS + prefixo persistente (pilha completa) | Pilha + MTP em pipeline (escalonador por custo) |
|---|---|---|
| 4 | 0/2 · 25 (instance_state_mismatch) | 0/2 · 25 (instance_state_mismatch) |
| 7 | 0/2 · 57 (instance_state_mismatch) | 0/2 · 51 (instance_state_mismatch) |
| 12 | 2/2 · 49 | 0/2 · 58 (instance_state_mismatch) |
| 13 | 0/2 · 44 (execution_response_mismatch) | 0/2 · 43 (execution_response_mismatch) |
| 21 | 0/2 · 42 (instance_state_mismatch) | 0/2 · 37 (instance_state_mismatch) |
| 23 | 0/2 · 60 (instance_state_mismatch) | 0/2 · 48 (instance_state_mismatch) |
| 29 | 0/2 · 19 (execution_response_mismatch) | 0/2 · 18 (execution_response_mismatch) |
| 30 | 0/2 · 29 (execution_response_mismatch) | 0/2 · 27 (execution_response_mismatch) |
| 37 | 0/2 · 51 (instance_state_mismatch) | 0/2 · 58 (instance_state_mismatch) |
| 42 | 2/2 · 50 | 2/2 · 40 |
| 47 | 0/2 · 29 (execution_response_mismatch) | 0/2 · 25 (execution_response_mismatch) |
| 50 | 0/2 · 19 (empty_turn_model_response) | 0/2 · 12 (empty_turn_model_response) |
| 57 | 2/2 · 26 | 2/2 · 26 |
| 78 | 0/2 · 21 (execution_response_mismatch) | 0/2 · 20 (execution_response_mismatch) |
| 100 | 2/2 · 25 | 2/2 · 23 |
| 101 | 2/2 · 33 | 2/2 · 30 |
| 104 | 0/2 · 28 (execution_response_mismatch) | 0/2 · 28 (execution_response_mismatch) |
| 113 | 2/2 · 30 | 2/2 · 27 |
| 115 | 0/2 · 45 (empty_turn_model_response) | 0/2 · 40 (empty_turn_model_response) |
| 120 | 2/2 · 49 | 2/2 · 52 |
| 132 | 0/2 · 47 (instance_state_mismatch) | 0/2 · 44 (instance_state_mismatch) |
| 133 | 0/2 · 24 (execution_response_mismatch) | 0/2 · 23 (execution_response_mismatch) |
| 139 | 2/2 · 23 | 2/2 · 17 |
| 144 | 0/2 · 22 (execution_response_mismatch) | 0/2 · 19 (execution_response_mismatch) |
| 147 | 0/2 · 34 (instance_state_mismatch) | 0/2 · 36 (instance_state_mismatch) |
| 150 | 0/2 · 74 (instance_state_mismatch) | 0/2 · 61 (instance_state_mismatch) |
| 158 | 0/2 · 66 (instance_state_mismatch) | 0/2 · 57 (execution_response_mismatch) |
| 159 | 0/2 · 55 (instance_state_mismatch) | 0/2 · 70 (empty_turn_model_response) |
| 160 | 0/2 · 77 (instance_state_mismatch) | 0/2 · 73 (instance_state_mismatch) |
| 161 | 0/2 · 34 (empty_turn_model_response) | 0/2 · 83 (instance_state_mismatch) |
| 176 | 0/2 · 62 (instance_state_mismatch) | 0/2 · 47 (instance_state_mismatch) |
| 177 | 0/2 · 88 (empty_turn_model_response) | 0/2 · 62 (empty_turn_model_response) |

## Modos de falha (entradas × rodadas)

| Condição | force_terminated | instance_state_mismatch | execution_response_mismatch | empty_turn_model_response | outros |
|---|---|---|---|---|---|
| DACS + prefixo persistente (pilha completa) | 0 | 24 | 16 | 8 | 0 |
| Pilha + MTP em pipeline (escalonador por custo) | 0 | 24 | 18 | 8 | 0 |

Térmica ao fim de cada passo (todas as condições): {'nominal': 455, 'fair': 479}.

## Consistência contra a referência (chamadas e argumentos; texto final = TEXT)

- Pilha + MTP em pipeline (escalonador por custo): 30 trajetórias idênticas; 262/518 passos iguais antes da divergência.
