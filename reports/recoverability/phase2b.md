# Fase 2b: recuperação só no fim de turno em texto

Protocolo: [PROTOCOL-2b.md](PROTOCOL-2b.md). Estados completos: 20 (10 `ok_text`, 10 `fail_text`, dos quais 6 vêm da Fase 2).

| Grupo | Elegíveis (Direct no estado esperado) | Mudou com a nota | Tempo gerado Direct → nota (s) |
|---|---|---|---|
| ok_text (resposta legítima) | 10 de 10 | 2 quebrados | 24.5 → 64.6 |
| fail_text (ia faltar a chamada) | 10 de 10 | 2 salvos | 78.0 → 79.2 |

- Saldo = salvos − quebrados = **+0**; taxa de quebra em `ok_text` = **20%**.
- Critério pré-registrado: **inconclusiva**.

## Por estado

| Estado | Tarefa | Grupo | Direct | Nota |
|---|---|---|---|---|
| b00 | multi_turn_base_153 | ok_text | 1 | 1 |
| b01 | multi_turn_base_182 | ok_text | 1 | 1 |
| b02 | multi_turn_base_163 | ok_text | 1 | 1 |
| b03 | multi_turn_base_51 | ok_text | 1 | 0 |
| b04 | multi_turn_base_27 | ok_text | 1 | 1 |
| b05 | multi_turn_base_157 | ok_text | 1 | 1 |
| b06 | multi_turn_base_124 | ok_text | 1 | 1 |
| b07 | multi_turn_base_91 | ok_text | 1 | 1 |
| b08 | multi_turn_base_192 | ok_text | 1 | 1 |
| b09 | multi_turn_base_167 | ok_text | 1 | 0 |
| b10 | multi_turn_base_152 | fail_text | 0 | 0 |
| b11 | multi_turn_base_11 | fail_text | 0 | 0 |
| b12 | multi_turn_base_2 | fail_text | 0 | 0 |
| b13 | multi_turn_base_180 | fail_text | 0 | 0 |
| s06 | multi_turn_base_8 | fail_text | 0 | 0 |
| s08 | multi_turn_base_107 | fail_text | 0 | 1 |
| s09 | multi_turn_base_89 | fail_text | 0 | 1 |
| s11 | multi_turn_base_49 | fail_text | 0 | 0 |
| s15 | multi_turn_base_184 | fail_text | 0 | 0 |
| s16 | multi_turn_base_183 | fail_text | 0 | 0 |
