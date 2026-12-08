# DAC — BFCL Multi-Turn, Qwen3.5-2B no iPhone 16 Pro

Rodadas: xl; entradas: 12. Tempos em s por entrada (média sobre entradas × rodadas).

| Condição | n | Acerto (por rodada) | Tempo | TTFT/passo | Prefill | Decode | Overhead | Tok. entrada | Tok. prefill | Tok. saída | Passos | Loops ≥3 | Teto 1024 | Pico MB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Runtime atual (Reasoning 512, kv) | 12 | 6/12 | 81.7 | 12.11 | 57.4 | 17.7 | 6.2 | 42.4 mil | 8.12 mil | 262 | 5.2 | 0 | 0 | 3503 |

## Pareado contra `rt-base-kv` (entrada × rodada)

| Condição | pares | certa só aqui | certa só na ref. | p (McNemar, por entrada × rodada) | Δ tempo (s) | IC95% | Δ tempo (%) |
|---|---|---|---|---|---|---|---|

## Mecanismos (soma sobre entradas × rodadas)

| Condição | Detecções (repetição/erro) | Recuperadas | Falharam → stop | Stops de A | Raciocínio fechado à força | Corte de chamada repetida | Caracteres de nota | KV reaproveitado (conv/turn/system/none) |
|---|---|---|---|---|---|---|---|---|
| Runtime atual (Reasoning 512, kv) | 0/0 | 0 | 0 | 0 | 0 | 0 | 0 | 51/0/12/0 |

## Por entrada (acertos nas rodadas · tempo médio s)

| Entrada | Runtime atual (Reasoning 512, kv) |
|---|---|
| 11 | 1/1 · 72 |
| 45 | 0/1 · 73 (instance_state_mismatch) |
| 46 | 0/1 · 53 (instance_state_mismatch) |
| 76 | 0/1 · 105 (instance_state_mismatch) |
| 91 | 0/1 · 76 (instance_state_mismatch) |
| 124 | 1/1 · 98 |
| 155 | 0/1 · 59 (instance_state_mismatch) |
| 157 | 1/1 · 107 |
| 163 | 1/1 · 86 |
| 169 | 1/1 · 105 |
| 182 | 1/1 · 54 |
| 197 | 0/1 · 93 (execution_response_mismatch) |

## Modos de falha (entradas × rodadas)

| Condição | force_terminated | instance_state_mismatch | execution_response_mismatch | empty_turn_model_response | outros |
|---|---|---|---|---|---|
| Runtime atual (Reasoning 512, kv) | 0 | 5 | 1 | 0 | 0 |

Térmica ao fim de cada passo (todas as condições): {'nominal': 63}.

## Consistência contra a referência (chamadas e argumentos; texto final = TEXT)

