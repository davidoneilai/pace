# DAC — BFCL Multi-Turn, Qwen3.5-2B no iPhone 16 Pro

Rodadas: xb; entradas: 12. Tempos em s por entrada (média sobre entradas × rodadas).

| Condição | n | Acerto (por rodada) | Tempo | TTFT/passo | Prefill | Decode | Overhead | Tok. entrada | Tok. prefill | Tok. saída | Passos | Loops ≥3 | Teto 1024 | Pico MB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Runtime atual (Reasoning 512, kv) | 12 | 4/12 | 71.6 | 9.18 | 53.1 | 11.4 | 6.6 | 53.9 mil | 8.11 mil | 224 | 6.5 | 1 | 0 | 3449 |

## Pareado contra `rt-base-kv` (entrada × rodada)

| Condição | pares | certa só aqui | certa só na ref. | p (McNemar, por entrada × rodada) | Δ tempo (s) | IC95% | Δ tempo (%) |
|---|---|---|---|---|---|---|---|

## Mecanismos (soma sobre entradas × rodadas)

| Condição | Detecções (repetição/erro) | Recuperadas | Falharam → stop | Stops de A | Raciocínio fechado à força | Corte de chamada repetida | Caracteres de nota | KV reaproveitado (conv/turn/system/none) |
|---|---|---|---|---|---|---|---|---|
| Runtime atual (Reasoning 512, kv) | 0/0 | 0 | 0 | 0 | 0 | 0 | 0 | 66/0/12/0 |

## Por entrada (acertos nas rodadas · tempo médio s)

| Entrada | Runtime atual (Reasoning 512, kv) |
|---|---|
| 11 | 0/1 · 47 (instance_state_mismatch) |
| 45 | 0/1 · 63 (execution_response_mismatch) |
| 46 | 0/1 · 55 (instance_state_mismatch) |
| 76 | 1/1 · 98 |
| 91 | 0/1 · 111 (force_terminated) |
| 124 | 1/1 · 80 |
| 155 | 0/1 · 57 (instance_state_mismatch) |
| 157 | 1/1 · 87 |
| 163 | 0/1 · 53 (instance_state_mismatch) |
| 169 | 0/1 · 74 (instance_state_mismatch) |
| 182 | 0/1 · 46 (empty_turn_model_response) |
| 197 | 1/1 · 89 |

## Modos de falha (entradas × rodadas)

| Condição | force_terminated | instance_state_mismatch | execution_response_mismatch | empty_turn_model_response | outros |
|---|---|---|---|---|---|
| Runtime atual (Reasoning 512, kv) | 1 | 5 | 1 | 1 | 0 |

Térmica ao fim de cada passo (todas as condições): {'nominal': 67, 'fair': 11}.

## Consistência contra a referência (chamadas e argumentos; texto final = TEXT)

