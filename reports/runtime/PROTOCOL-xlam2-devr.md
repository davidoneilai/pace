# Protocolo: xLAM-2-3B + LoRA nas 40 `dev_r` (congelado em 2026-11-22, antes de rodar)

Pergunta: um modelo treinado em trajetórias multi-turno geradas por modelos maiores (xLAM-2-3B, com o nosso LoRA
`davidoneil/agent-sft-xlam2-3b-lora`) acerta mais que o Qwen3.5-2B com a pilha nas mesmas tarefas? Este é o teste de
viabilidade antes de investir numa destilação própria no sauron. No DEV 12 ele deu 6/12, contra 4/12 da base, com
p = 0,25 (`reports/runtime/qlora-xlam2.md`).

Rodadas (cadeia `analysis/runtime/chains/devr-xlam2.sh`), nas 40 `dev_r` de `results/bfcl-mt/slice-recov.json`:

- `rvx`: xLAM-2 + LoRA × {`rt-base-kv`, `dacs-persist-kv`}.
- `rvb`: xLAM-2 base × `rt-base-kv`. Mede se o ganho vem do LoRA ou da base.

Comparações, já gravadas: Qwen3.5 em `rv1` (9/40 nas duas condições) e MiniCPM5 em `rvm` (3/40).

**Critério de "a destilação tem chão":** o xLAM-2 + LoRA com a pilha (`dacs-persist-kv`) acerta **pelo menos 12/40**
(+3 sobre o Qwen3.5 com a pilha), sem custar mais que a referência do Qwen3.5 (105,1 s por tarefa). Com 40 tarefas,
um empate ou +1/+2 não separa de ruído. Nesse caso a leitura é "não demonstrado", e a destilação própria só segue se
houver outro motivo.

Métricas secundárias: progresso graduado (`analysis/bfcl_mt/graded.py`) e o Δ de tempo da pilha no xLAM-2.

## Hashes no congelamento

- `analysis/runtime/chains/devr-xlam2.sh`: `16f46098efa3abec45b567fa216905c7e0519d10d0f0a2afc229f2959b26282c`
- `analysis/runtime/run_eval.py`: `6944953c4704e13dceb922fa883d4ce0a0c5638c34c61679c5baff7b910dc63b`
- `MobileLLMCore/SFTAdapters.swift`: `397c2770e76feb35c3188bf6854881c6aa9b8157a7d3282b4d632fab4bb44373`
