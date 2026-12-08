# Gemma 4 destilado nas 60 `final`: confirmação (2026-11-27)

Protocolo: [PROTOCOL-gemma-final.md](PROTOCOL-gemma-final.md), congelado antes de rodar. As 60 tarefas nunca tinham
sido executadas em nenhum modelo. Rodadas `fgt` (base) e `fgb` (destilado B), 60 válidas cada.

| Gemma 4 E2B, 60 `final` | Acerto | s/tarefa | Graduado | Turnos sem chamada |
|---|---|---|---|---|
| Base (mesmo template, sem LoRA) | 4/60 (6,7%) | 24,6 | 0,200 | 82/244 |
| **Destilado B** (`agent-distill-gemma4-e2b-lora-b` @ 98d5d826) | **20/60 (33,3%)** | 46,2 | 0,470 | 16/244 |

- **Pareado:** o destilado ganhou 16 tarefas e **não perdeu nenhuma**. McNemar exato bilateral: p = 3,1 × 10⁻⁵.
- **Critério** (saldo ≥ +3 e p < 0,05): **confirmado.**
- **O mecanismo previsto se repete:** os turnos sem chamada caem de 82 para 16, em 244 turnos com gabarito não vazio.
  O progresso graduado mais que dobra.
- **Custo:** 1,9× o tempo por tarefa (24,6 → 46,2 s). O destilado faz mais passos porque consulta o estado antes de
  agir.

**Leitura.** É o primeiro ganho de acerto do TCC confirmado em dados nunca usados: o Gemma 4 passa de 4 para 20
acertos em 60 tarefas multi-turno no iPhone. O efeito em dados novos (+16/60) é maior que o de desenvolvimento
(+7/40), e não houve nenhuma perda em 100 tarefas somando `dev_r` e `final`. A ressalva do estudo continua: nos
outros três SLMs, que quase não tinham turnos sem chamada, a mesma receita não ajudou
([README.md](README.md)).
