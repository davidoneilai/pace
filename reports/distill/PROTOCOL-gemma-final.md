# Protocolo: confirmação do Gemma 4 destilado nas 60 `final` (congelado em 2026-11-27, antes de rodar)

**Origem.** Nas 40 `dev_r` ([README.md](README.md)), o Gemma 4 E2B destilado subiu de 5/40 para 11/40 (variante A)
e 12/40 (variante B), sem perder nenhuma tarefa, e os turnos sem chamada caíram de 68 para 21 em 162. A variante foi
escolhida nas `dev_r`. Por isso, o número de lá é de desenvolvimento, não um resultado confirmatório.

**Hipótese, fixada antes de rodar.** Nas 60 tarefas `final` de `results/bfcl-mt/slice-recov.json`, que nunca foram
executadas em nenhum modelo (verificado em 2026-11-27: 0 execuções em `results/`), o Gemma 4 com o adaptador da
variante B acerta mais que a mesma base sem o adaptador.

## Desenho

| Rodada | Modelo | Condição |
|---|---|---|
| `fgt` | `gemma4_tpl`: Gemma 4 E2B MLX 4 bits @ 23876752, sem LoRA, template do adaptador | `nt-dacs-persist-kv` |
| `fgb` | `gemma4_distb`: a mesma base + `davidoneil/agent-distill-gemma4-e2b-lora-b` @ 98d5d826 | `nt-dacs-persist-kv` |

- Cadeia `analysis/runtime/chains/distill-gemma-final.sh`, 1 rodada de cada, base primeiro.
- Mesmo build e mesma execução das `dev_r`: reset de KV entre tarefas, espera térmica e prefixos do disco mantidos.
- Nenhuma outra variante, modelo ou condição roda nestas 60.

## Leitura pré-registrada

- **Primária:** acerto binário oficial (`bfcl-eval` 2026.3.23), pareado por tarefa, McNemar exato bilateral.
- **Critério de sucesso** (as duas condições juntas):
  1. o saldo (ganhas − perdidas) é de pelo menos +3/60;
  2. p < 0,05.

  Se só a 1 valer, o resultado é "ganho na direção prevista, sem significância". Saldo ≤ 0 é "não confirmou".
- **Secundárias:**
  - turnos sem chamada quando o gabarito tinha chamada. A previsão mecanística é que caiam;
  - progresso graduado (`analysis/bfcl_mt/graded.py`);
  - s/tarefa. Nas `dev_r`, o destilado foi cerca de 2× mais lento, porque consulta antes de agir.
- **Análise:** `analysis/bfcl_mt/distill_decide.py`, adaptado só nos nomes de rodada, mais `/tmp/cmp.py`
  (acerto, ganhas e perdidas). A tabela final vai para `reports/distill/gemma-final.md`.

## Hashes no congelamento
- `analysis/runtime/chains/distill-gemma-final.sh`: `06c228e0f5e37e8dfd7d3df5be1f27988aac09f2bd5bf4b7e0431e64941d3253`
- `analysis/runtime/run_eval.py`: `6944953c4704e13dceb922fa883d4ce0a0c5638c34c61679c5baff7b910dc63b`
- `analysis/bfcl_mt/bfcl.py`: `01cb897f5c491006478d7260ac827278f95017a46d57c5f18bc3b539402662ea`
- `analysis/bfcl_mt/dac.py`: `80c76cc881c516c61fa64fd1217d70dbd7e2e3b1b0eaaa41aefd85469497fc45`
- `MobileLLMCore/SFTAdapters.swift`: `2fd1e13da45296cf368abef74a2d3ec36714c262b92759ea264dbd75341c66a6`
- `MobileLLMCore/BenchmarkModels.swift`: `0552806d23483b068c36780debdc322ca5cc67ba54597bf313a1012ad32fce83`
- `MobileLLMCore/MLXPhoneBackend.swift`: `72242fd078ce6e5e1419a7878d4488434f0f0732f2b1554e4555555beffec5be`
- `results/bfcl-mt/slice-recov.json`: `11fd668a5abe37d210e644f5e69fa69863407206c54b114ea9c86a3bb0067628`
