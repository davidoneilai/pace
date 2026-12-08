"""Métrica graduada de progresso no BFCL-MT (reports/PLAN-reinvestimento.md, seção 2): fração de turnos concluídos
antes do primeiro desvio.

    .bfcl-venv/bin/python analysis/bfcl_mt/graded.py [rodada ...]

Definição congelada (2026-11-21), uniforme entre tipos de erro por construção: o checker oficial do BFCL roda sobre
prefixos crescentes de turnos; `progresso = k / n`, onde `k` é o maior número de turnos iniciais aprovados e `n` o
número de turnos do gabarito. Tarefa aprovada pelo score oficial vale 1. Se o score oficial reprova mas todos os
prefixos passam (o checker completo tem verificações além das por turno), `k = n - 1`, contado em `capped`. Turnos que
a trajetória não chegou a produzir entram vazios. O binário oficial continua sendo a métrica primária; esta é a
secundária pré-registrada, nunca substituta.

Lê `results/bfcl-mt/dac/<rodada>/{result,score}/<modelo>/…` (todas as rodadas, ou só as pedidas). Saídas:
`results/bfcl-mt/graded.json` (cache por rodada, modelo e tarefa) e `reports/runtime/graded.md` (pares de condições da
mesma rodada: discordantes no binário × no graduado, McNemar exato e teste do sinal exato).
"""
import json
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "recoverability"))
from phase1 import decoded, load_entries  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DAC = ROOT / "results/bfcl-mt/dac"
FILE = "multi_turn/BFCL_v4_multi_turn_base_{}.json"
CACHE = ROOT / "results/bfcl-mt/graded.json"


def progress(entry, result, gold_raw, tag, official_ok):
    from bfcl_eval.eval_checker.multi_turn_eval.multi_turn_checker import multi_turn_checker
    n = len(gold_raw)
    if official_ok:
        return n, n, False
    calls = decoded(result)[:n]
    calls += [[] for _ in range(n - len(calls))]
    k = 0
    for t in range(1, n + 1):
        try:
            check = multi_turn_checker(calls[:t], gold_raw[:t], entry, "multi_turn_base", f"grd_{tag}_{t}")
        except Exception:  # noqa: BLE001 - o checker levanta em entradas malformadas
            break
        if not check["valid"]:
            break
        k = t
    return (n - 1, n, True) if k == n else (k, n, False)


def collect(runs):
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    pending = []
    for run_dir in sorted(p for p in DAC.iterdir() if p.is_dir() and (not runs or p.name in runs)):
        if run_dir.name.startswith("cf_"):  # ramos do contrafactual não são trajetórias (ver phase1.py)
            continue
        for res in sorted((run_dir / "result").glob("*/" + FILE.format("result"))):
            model = res.parts[-3]
            score = run_dir / "score" / model / FILE.format("score")
            if not score.exists():
                continue
            fails = {json.loads(l)["id"] for l in score.read_text().splitlines()[1:] if l.strip()}
            for line in res.read_text().splitlines():
                r = json.loads(line)
                if "latency" not in r:
                    continue
                key = f"{run_dir.name}|{model}|{r['id']}"
                if key not in cache:
                    pending.append((key, r, r["id"] not in fails))
    if pending:
        entries, _, raw = load_entries({r["id"] for _, r, _ in pending})
        for i, (key, r, ok) in enumerate(pending):
            k, n, capped = progress(entries[r["id"]], r["result"], raw[r["id"]], key.replace("|", "_"), ok)
            cache[key] = {"ok": ok, "k": k, "n": n, "capped": capped}
            if i % 50 == 0:
                print(f"{i}/{len(pending)}", file=sys.stderr)
        CACHE.write_text(json.dumps(cache, indent=1, sort_keys=True) + "\n")
    return {k: v for k, v in cache.items() if not runs or k.split("|")[0] in runs}


def binom_two_sided(wins, n):
    """Teste exato do sinal / McNemar exato: P bilateral com p = 0,5."""
    if n == 0:
        return 1.0
    low = min(wins, n - wins)
    return min(1.0, 2 * sum(comb(n, i) for i in range(low + 1)) / 2 ** n)


def report(cache):
    by_run = {}
    for key, v in cache.items():
        run, model, tid = key.split("|")
        by_run.setdefault(run, {}).setdefault(model, {})[tid] = v
    lines = ["# Métrica graduada: fração de turnos antes do primeiro desvio", "",
             "Gerado por `analysis/bfcl_mt/graded.py` (definição no cabeçalho do script). Binário = score oficial. "
             "Pares = mesmas tarefas, duas condições da mesma rodada. p = exato bilateral (McNemar no binário, "
             "sinal no graduado, empates fora).", "",
             "## Por condição", "", "| Rodada | Modelo | Tarefas | Binário | Graduado | capped |", "|---|---|---|---|---|---|"]
    for run, models in sorted(by_run.items()):
        for model, tasks in sorted(models.items()):
            vals = tasks.values()
            lines.append(f"| {run} | {model} | {len(tasks)} | {sum(v['ok'] for v in vals)} | "
                         f"{sum(v['k'] / v['n'] for v in vals) / len(tasks):.3f} | {sum(v['capped'] for v in vals)} |")
    lines += ["", "## Pares dentro da rodada", "",
              "| Rodada | A | B | n | Disc. binário (B+/B−) | p binário | Disc. graduado (B+/B−) | p graduado | Δ graduado B−A |",
              "|---|---|---|---|---|---|---|---|---|"]
    for run, models in sorted(by_run.items()):
        names = sorted(models)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                common = sorted(set(models[a]) & set(models[b]))
                if not common:
                    continue
                A, B = models[a], models[b]
                bp = sum(B[t]["ok"] and not A[t]["ok"] for t in common)
                bm = sum(A[t]["ok"] and not B[t]["ok"] for t in common)
                ga = {t: A[t]["k"] / A[t]["n"] for t in common}
                gb = {t: B[t]["k"] / B[t]["n"] for t in common}
                gp = sum(gb[t] > ga[t] for t in common)
                gm = sum(gb[t] < ga[t] for t in common)
                delta = sum(gb[t] - ga[t] for t in common) / len(common)
                short = lambda m: m.removeprefix("iphone-")  # noqa: E731
                lines.append(f"| {run} | {short(a)} | {short(b)} | {len(common)} | {bp + bm} ({bp}/{bm}) | "
                             f"{binom_two_sided(bp, bp + bm):.3f} | {gp + gm} ({gp}/{gm}) | "
                             f"{binom_two_sided(gp, gp + gm):.3f} | {delta:+.3f} |")
    path = ROOT / "reports/runtime/graded.md"
    path.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    report(collect(set(sys.argv[1:])))
