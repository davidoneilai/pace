# Protocolo: QLoRA × LoRA no xLAM-2-3B, no iPhone (2026-11-14, registrado antes da execução)

**Pergunta (Lucas Oliveira, e-mail de 2026-11-13).** Um adaptador QLoRA 4 bits se comporta diferente de um LoRA
normal nas chamadas multi-turn, rodando no aparelho?

## Modelos

Os dois adaptadores têm os mesmos dados (UltraData-SFT-Agent, APIGen-MT-5k, ToolACE, xlam-function-calling-60k), o
mesmo r = 16, α = 32, dropout 0,05, seed 42 e 1 época, nos mesmos módulos (q/k/v/o/gate/up/down). Só muda o método.

| Rodada | Modelo | Adaptador |
|---|---|---|
| `xb` | `xlam2`: xLAM-2-3b-fc-r base | nenhum |
| `xl` | `xlam2_sft` | `davidoneil/agent-sft-xlam2-3b-lora` @850f12f (LoRA, treinado sobre a base bf16) |
| `xq` | `xlam2_qsft` | `davidoneil/agent-sft-xlam2-3b-qlora` @fe2c275 (QLoRA, base 4 bits NF4 no treino) |

- **Base no iPhone:** `Salesforce/xLAM-2-3b-fc-r` @be83286f convertida no Mac (`mlx_lm.convert -q --q-bits 4
  --q-group-size 64`, quantização afim do MLX). Não está no Hub; foi copiada pelo cabo para `Documents/models/`.
- **Adaptadores:** aplicados em runtime sobre essa base, sem fundir (`QLoRALinear`).
- **Ressalva:** a quantização do aparelho (afim g64) não é a do treino do QLoRA (NF4).

## Execução

- 12 tarefas DEV (`results/bfcl-mt/slice.json`), 1 rodada por modelo, condição `rt-base-kv`.
- O xLAM não tem modo de raciocínio: o `think_budget` não se aplica e a estratégia direta é o decode comum.
- `bfcl-eval` 2026.3.23 `multi_turn_base`, greedy, teto 1024 por passo; iPhone 16 Pro pelo cabo.
- Build `MLX_LM_MAIN` de 2026-11-14.
- Registrar o contexto por passo (`prompt_tokens`) e a quantização, como o Lucas pediu.

## Leitura

- **Primária:** acerto por entrada, LoRA × QLoRA e cada um × base (pareado, McNemar exato).
- **Secundária:** onde a diferença aparece em função do contexto: passo em que a trajetória diverge e tamanho do
  prompt nesse passo.
- **Ressalva de tamanho:** com 12 tarefas, ±1–2 é ruído; o estudo é descritivo e responde a uma pergunta externa.
  Não entra em nenhuma decisão da pilha.
