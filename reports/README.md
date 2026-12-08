# Relatórios: índice dos estudos

Cada pasta é um estudo. A tabela segue a ordem em que foram feitos; o veredito resume o que o estudo concluiu, e o link
leva ao relatório que explica o porquê. Os números vêm dos arquivos de cada pasta, gerados por scripts de
[`analysis/`](../analysis/README.md) a partir de [`results/`](../results/README.md).

Termos como pilha, DAC, prefixo frio/quente, DEV/TEST e rodada A/B estão no [glossário](../GLOSSARIO.md).

## Linha principal: agentes multi-turno rápidos no iPhone (novembro)

| Data | Estudo | Veredito | Relatório |
|---|---|---|---|
| 05/11 | BFCL Non-Live: Direct × Reasoning × Adaptive (Qwen3.5, 160 tarefas TESTE) | Adaptive mantém o acerto da Reasoning, mas não economiza; orçamentos de raciocínio não passam no portão pré-registrado | [`bfcl-nonlive/REPORT.md`](bfcl-nonlive/REPORT.md) |
| 06/11 | DAC: cache incremental e guardas de decode (Qwen3.5, DEV 12 × 3 rodadas) | Cache incremental: 380 → 65 s por tarefa (vira a referência). DACS: −16%, acerto igual | [`dac/dev-r1-r3.md`](dac/dev-r1-r3.md), [`dac/PROTOCOL.md`](dac/PROTOCOL.md) |
| 06/11 | PACA e sinais durante o decode | Não valem a pena (resultado negativo) | [`dac/paca1.md`](dac/paca1.md), [`dac/decode1.md`](dac/decode1.md) |
| 07–09/11 | Pilha (prefixo persistente + DACS): 2×2 no Qwen3.5 e em 4 SLMs | −39% no Qwen3.5, efeitos aditivos; −22% a −44% nos 4 SLMs | [`runtime/README.md`](runtime/README.md) |
| 07–08/11 | LoRA de SFT agêntico (Qwen3.5, MiniCPM5) | Piora o acerto no Multi-Turn; a conversão do LoRA foi verificada | [`runtime/README.md#o-que-não-funcionou-e-entra-no-tcc-como-resultado-negativo`](runtime/README.md#o-que-não-funcionou-e-entra-no-tcc-como-resultado-negativo) |
| **09–10/11** | **TEST final da pilha (32 tarefas, 3 SLMs, protocolo congelado)** | **31% a 63% mais rápido por tarefa, sem perda significativa de acerto** | **[`runtime/README.md`](runtime/README.md)**, [`runtime/PROTOCOL-TEST.md`](runtime/PROTOCOL-TEST.md) |
| 10/11 | LFM3-1.7B num build novo | 6/12 contra 4/12 do Qwen3.5 no mesmo build; pilha −32% | [`runtime/lfm3-dev.md`](runtime/lfm3-dev.md) |
| 10–15/11 | Especulação com a cabeça MTP do Qwen3.5 (DEV1, DEV2, TEST2, opção A) | Passou no DEV2 (−13%), **não passou no TEST2** (−4%, IC cruza o zero, acerto 16 → 14) | [`runtime/PLAN-sota.md`](runtime/PLAN-sota.md), [`runtime/test-mtp2.md`](runtime/test-mtp2.md) |
| 15/11 | QLoRA × LoRA no xLAM-2-3B (DEV 12) | LoRA 6/12, base 4/12, QLoRA 3/12; nenhuma diferença significativa com 12 tarefas | [`runtime/qlora-xlam2.md`](runtime/qlora-xlam2.md) |
| 15/11 | Inferência guiada por recuperabilidade (Fases 1 e 2) | Nenhuma intervenção ganha da Direct; sinais antes da ação não preveem quando intervir; Fase 3 não se justifica | [`recoverability/README.md`](recoverability/README.md) |
| 23–26/11 | Destilação multi-turno nos 4 SLMs (40 `dev_r`, variantes A e B) | Não passa como receita única (1/4 modelos); Gemma 4 5 → 12/40 (+7/−0, p = 0,016), corrigindo o `missing_call` | [`distill/README.md`](distill/README.md), [`distill/devr.md`](distill/devr.md), [`distill/PROTOCOL-devr.md`](distill/PROTOCOL-devr.md) |
| 27/11 | LFM3 destilado com raciocínio (40 `dev_r`) | Piorou: 15/40 contra 20/40 da base com raciocínio (mais rápido, 69 × 116 s) | [`distill/README.md`](distill/README.md#lfm3-destilado-com-raciocínio-2026-11-27-adendo-do-protocolo) |
| **27/11** | **Gemma 4 destilado B nas 60 `final` (protocolo congelado)** | **Confirmado: 4 → 20/60, ganhou 16 e perdeu 0, p = 3,1·10⁻⁵; 1,9× o tempo** | **[`distill/gemma-final.md`](distill/gemma-final.md)**, [`distill/PROTOCOL-gemma-final.md`](distill/PROTOCOL-gemma-final.md) |

## Antes: app, ferramentas do iPhone e roteamento (setembro a outubro)

| Quando | Estudo | Veredito | Relatório |
|---|---|---|---|
| sem. 4 (29/09) | Fatia BFCL v4 em GPU (vLLM), Qwen3-1.7B e Gemma 4 E2B | Linha de base fora do aparelho | [`../mobile-adaptive-inference/results/relatorio-bfcl.md`](../mobile-adaptive-inference/results/relatorio-bfcl.md) |
| sem. 6–7 (12–25/10) | Roteamento adaptativo Direct × Plan+Act (360 execuções, 3 modelos) | Exploratório; roteador leve a partir do prompt | [`adaptive-routing/REPORT.md`](adaptive-routing/REPORT.md) |
| sem. 7 (19–25/10) | Roteamento v2 (variância, 3 repetições) e v3 (held-out 90, roteador congelado) | Avaliação externa do roteador | [`adaptive-routing/v2/REPORT.md`](adaptive-routing/v2/REPORT.md), [`adaptive-routing/v3/REPORT.md`](adaptive-routing/v3/REPORT.md), [`adaptive-routing/on-device/`](adaptive-routing/on-device/) |
| sem. 7 (19/10) | MVP de chat agêntico e piloto de roteamento no chat | O modelo local decide a ferramenta, o usuário confirma e o EventKit executa | [`chat-agent-mvp/REPORT.md`](chat-agent-mvp/REPORT.md), [`chat-adaptive-pilot/REPORT.md`](chat-adaptive-pilot/REPORT.md) |
| sem. 7–8 (19/10–01/11) | Inferência adaptativa por passo (pilotos: orçamento reativo na sem. 7; AdaptiveStep e ActionAware na sem. 8) | Exploratórios, 12 a 20 tarefas | [`adaptive-inference/`](adaptive-inference/) |
| sem. 8 (26/10–01/11) | Quatro SLMs × BFCL v4 AST (turno único, 880 execuções) | Escolha dos SLMs e políticas fixas | [`slm-bfcl/REPORT.md`](slm-bfcl/REPORT.md), [`weekly/2026-W44/`](weekly/2026-W44/README.md) |
| 29/10 | Status da residência (inclui por que o iOSWorld completo é inviável) | Orientação | [`status/2026-10-29.md`](status/2026-10-29.md) |

## Relatórios semanais (entregas)

[`weekly/README.md`](weekly/README.md): uma linha por semana, de entrega a entrega, apontando para as evidências acima.

## Convenções dos arquivos

- `PROTOCOL-*.md`: escrito **antes** de rodar, com hipótese, critério de sucesso e, nos TEST, os hashes sha256 do código.
  Arquivos citados com hash não são editados depois; um protocolo congelado nunca é alterado.
- `<estudo>.md` + `<estudo>.json`: tabela gerada por `analysis/bfcl_mt/analyze_dac.py` e as linhas por execução que a
  geraram. Para regenerar, veja [`../REPRODUZIR.md`](../REPRODUZIR.md).
- `*-decision.json`: saída do script de decisão pré-registrado (`analysis/runtime/mtp_decide.py`).
- `figures/`: figuras geradas por script (nunca editadas à mão).
