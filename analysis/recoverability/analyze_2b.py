"""Análise da Fase 2b (reports/recoverability/PROTOCOL-2b.md): a nota de recuperação no passo em que o modelo
encerra o turno em texto salva mais do que quebra?

    .bfcl-venv/bin/python analysis/recoverability/analyze_2b.py

Junta os estados novos (`cf2b-states.json`) com os 6 estados `missing_call` da Fase 2 (`cf-states.json`), que
ramificaram no mesmo tipo de ponto. Para cada um: sucesso do Direct e do recover (score oficial) e tempo gerado.
Saída: `reports/recoverability/phase2b.md`.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_cf import branch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/recoverability"


def main():
    states = json.loads((OUT / "cf2b-states.json").read_text())
    states += [{**s, "stratum": "fail_text", "from": "fase 2"}
               for s in json.loads((OUT / "cf-states.json").read_text()) if s.get("kind") == "missing_call"]
    rows = []
    for s in states:
        d, r = branch(s, "cf-direct"), branch(s, "cf-recover")
        if d and r:
            rows.append({**s, "direct": d, "recover": r})
    ok = [r for r in rows if r["stratum"] == "ok_text"]
    fail = [r for r in rows if r["stratum"] == "fail_text"]
    broken = sum(r["direct"]["ok"] and not r["recover"]["ok"] for r in ok)
    saved = sum(not r["direct"]["ok"] and r["recover"]["ok"] for r in fail)
    # Estados `fail_text` em que o Direct já acerta (o desvio não se repetiu) não contam como "salvos".
    fail_eligible = sum(not r["direct"]["ok"] for r in fail)
    ok_eligible = sum(r["direct"]["ok"] for r in ok)
    rate = broken / ok_eligible if ok_eligible else 0
    balance = saved - broken
    verdict = ("sobrevive" if balance > 0 and rate <= 0.30 else "cai" if rate >= 0.50 else "inconclusiva")
    lines = ["# Fase 2b: recuperação só no fim de turno em texto", "",
             f"Protocolo: [PROTOCOL-2b.md](PROTOCOL-2b.md). Estados completos: {len(rows)} "
             f"({len(ok)} `ok_text`, {len(fail)} `fail_text`, dos quais "
             f"{sum(r.get('from') == 'fase 2' for r in fail)} vêm da Fase 2).", "",
             "| Grupo | Elegíveis (Direct no estado esperado) | Mudou com a nota | Tempo gerado Direct → nota (s) |",
             "|---|---|---|---|"]
    for name, group, eligible, changed in (("ok_text (resposta legítima)", ok, ok_eligible, f"{broken} quebrados"),
                                           ("fail_text (ia faltar a chamada)", fail, fail_eligible,
                                            f"{saved} salvos")):
        if group:
            t0 = sum(r["direct"]["time_s"] for r in group) / len(group)
            t1 = sum(r["recover"]["time_s"] for r in group) / len(group)
            lines.append(f"| {name} | {eligible} de {len(group)} | {changed} | {t0:.1f} → {t1:.1f} |")
    lines += ["", f"- Saldo = salvos − quebrados = **{balance:+d}**; taxa de quebra em `ok_text` = **{rate:.0%}**.",
              f"- Critério pré-registrado: **{verdict}**.", "", "## Por estado", "",
              "| Estado | Tarefa | Grupo | Direct | Nota |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['state']} | {r['id']} | {r['stratum']} | {int(r['direct']['ok'])} | "
                     f"{int(r['recover']['ok'])} |")
    (ROOT / "reports/recoverability/phase2b.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:12]))


if __name__ == "__main__":
    main()
