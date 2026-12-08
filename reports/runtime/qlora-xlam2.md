# QLoRA × LoRA no xLAM-2-3B, iPhone 16 Pro (2026-11-15, [protocolo](PROTOCOL-qlora.md))

Acerto em 12 tarefas DEV do BFCL v4 Multi-Turn (`multi_turn_base`), 1 rodada, greedy. Base MLX 4 bits (afim,
grupos de 64) com o adaptador aplicado em runtime. Por modelo: [base](qlora-xb.md), [LoRA](qlora-xl.md),
[QLoRA](qlora-xq.md).

| Modelo | Acerto | Tempo/tarefa | Passos/tarefa | Contexto por passo (mediana · p90 · máx, tokens) |
|---|---|---|---|---|
| xLAM-2-3B base | 4/12 | 71,6 s | 6,5 | 8.499 · 9.830 · 10.285 |
| + LoRA (treino sobre a base bf16) | **6/12** | 81,7 s | 5,2 | 8.332 · 9.930 · 10.327 |
| + QLoRA (treino sobre a base 4 bits NF4) | 3/12 | 88,3 s | 6,1 | 8.197 · 9.883 · 10.326 |

**Pareado por tarefa** (McNemar exato, bilateral):

| Comparação | Acerta só o 1º | Acerta só o 2º | p |
|---|---|---|---|
| LoRA × QLoRA | 3 (11, 163, 169) | 0 | 0,25 |
| base × LoRA | 2 | 4 | 0,69 |
| base × QLoRA | 2 | 1 | 1,00 |

**Onde LoRA e QLoRA divergem:**
- Em 8 de 12 tarefas, as chamadas são idênticas em todos os passos.
- Nas outras 4, a divergência acontece cedo: no passo 0 (169, 197) ou no 2 (11, 163), com 6,1k a 8,2k tokens de
  contexto, a maior parte system + ferramentas.
- Na 163, o QLoRA entrou em laço (21 passos, `force_terminated`); o LoRA fechou em 7 passos.
- Não há sinal de que a diferença cresça com o histórico: as conversas aqui têm de 3 a 8 passos e ~1,5–2k tokens de
  histórico além do system.

**Leitura:** com 12 tarefas, nenhuma diferença é significativa. A direção é LoRA > base > QLoRA, mesmo com o QLoRA
treinado sobre uma base 4 bits. A quantização do aparelho (afim g64 do MLX) não é a do treino do QLoRA (NF4), então
"treinou quantizado" não se traduz em "roda melhor quantizado" aqui.
