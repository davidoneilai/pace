# Destilação multi-turno: 40 dev_r

Gerado por `analysis/bfcl_mt/distill_decide.py` a partir das rodadas de `reports/distill/PROTOCOL-devr.md`.

| Modelo | Variante | Acerto | Δ vs base (ganhou/perdeu) | p McNemar | Veredito | s/tarefa | Graduado | Turnos mudos |
|---|---|---|---|---|---|---|---|---|
| Qwen3.5-2B | base (template do adaptador) | 9/40 | – | – | – | 85.9 | 0.345 | 2/162 |
| Qwen3.5-2B | A | 7/40 | -2 (1/3) | 0.625 | não demonstrado | 74.5 | 0.300 | 4/162 |
| Qwen3.5-2B | B | 10/40 | +1 (4/3) | 1.000 | não demonstrado | 77.7 | 0.331 | 7/162 |
| MiniCPM5-2B | base (template do adaptador) | 3/40 | – | – | – | 51.1 | 0.296 | 8/162 |
| MiniCPM5-2B | A | 2/40 | -1 (1/2) | 1.000 | não demonstrado | 86.3 | 0.218 | 3/162 |
| MiniCPM5-2B | B | 3/40 | +0 (2/2) | 1.000 | não demonstrado | 78.4 | 0.232 | 5/162 |
| Gemma 4 E2B | base (template do adaptador) | 5/40 | – | – | – | 23.0 | 0.220 | 68/162 |
| Gemma 4 E2B | A | 11/40 | +6 (6/0) | 0.031 | passa | 51.9 | 0.365 | 32/162 |
| Gemma 4 E2B | B | 12/40 | +7 (7/0) | 0.016 | passa | 51.7 | 0.410 | 21/162 |
| LFM3-1.7B | base (template do adaptador) | 10/40 | – | – | – | 43.3 | 0.415 | 5/162 |
| LFM3-1.7B | A | 11/40 | +1 (3/2) | 1.000 | não demonstrado | 39.5 | 0.440 | 6/162 |
| LFM3-1.7B | B | 11/40 | +1 (3/2) | 1.000 | não demonstrado | 37.3 | 0.455 | 7/162 |
| LFM3-1.7B | referência: base no modo adotado (dacs-persist-kv) | 20/40 | – | – | – | 115.8 | 0.677 | 0/162 |

Modelos que passam: A 1/4, B 1/4. Acerto somado: A 31, B 36.

**Variante escolhida: B.** Critério da estratégia (pelo menos 3/4, nenhum "piorou"): **não passa, não vai para as 60 final**.

