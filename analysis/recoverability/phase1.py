"""Fase 1 do estudo de recuperabilidade: estados, taxonomia dos desvios e poder preditivo dos sinais pré-ação.

    .bfcl-venv/bin/python analysis/recoverability/phase1.py [modelo=qwen35]

Lê as trajetórias já gravadas das 12 tarefas DEV (`results/bfcl-mt/dac/<rodada>/result/…`, só entradas DEV de
`slice.json`), e os scores oficiais. O gabarito (`possible_answer`) entra **só como rótulo de análise**.

Por chamada: os sinais de `signals.py` e o rótulo `deviant` (muda estado e não bate com nenhuma chamada do gabarito do
turno, ou bate o nome com argumentos diferentes). Por trajetória errada: o 1º desvio no turno que o checker reprova e
a classe dele (`corrigível com o contexto`, `exige nova observação`, `sem recuperação evidente`), mais o tempo de
decode gasto depois dele. Estados depois da 1ª nota do DAC ficam de fora (a nota não está no `inference_log`).

Saídas: `results/recoverability/phase1-<modelo>.json` (linhas por chamada e por trajetória) e
`reports/recoverability/phase1.md`.
"""
import ast
import glob
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signals import BFCL, docs, flagged, signals  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DAC = ROOT / "results/bfcl-mt/dac"
# Funções que não mudam o estado (consulta/leitura), para separar desvio "inofensivo" de desvio que altera o ambiente.
READ_ONLY = re.compile(r"^(get_|list_|ls$|pwd$|cat$|find$|grep$|wc$|du$|tail$|head$|diff$|display_|check_|search_|"
                       r"view_|show_|retrieve_|estimate_|mean$|sum$|logarithm$|absolute_value$|add$|subtract$|"
                       r"multiply$|divide$|power$|square_root$|standard_deviation$|si_unit_conversion$|"
                       r"round_number$|percentage$|min_value$|max_value$|imperial_si_conversion$|"
                       r"compute_exchange_rate$|verify_|fetch_|filter_|liquid_level$|gallon_to_liter$|"
                       r"liter_to_gallon$|message_get_|read_)")


def gold_calls(text):
    node = ast.parse(text, mode="eval").body
    name = node.func.id if isinstance(node.func, ast.Name) else ast.unparse(node.func)
    return name, {k.arg: ast.literal_eval(k.value) for k in node.keywords}


def canon(args):
    return json.dumps(args, sort_keys=True, default=str)


def decoded(result):
    """`result` do BFCL (por turno, por passo, lista de {fn: args json}) → strings executáveis do checker."""
    out = []
    for turn in result:
        steps = []
        for step in turn if isinstance(turn, list) else []:
            if not isinstance(step, list):
                continue
            calls = []
            for call in step:
                for name, args in call.items():
                    try:
                        values = json.loads(args) if isinstance(args, str) else args
                    except ValueError:
                        values = {}
                    calls.append(f"{name}(" + ",".join(f"{k}={v!r}" for k, v in values.items()) + ")")
            steps.append(calls)
        out.append(steps)
    return out


def first_failing_turn(entry, result, gold_raw, tag):
    """Turno em que o checker oficial reprova (prefixos crescentes de turnos); None se a trajetória passa."""
    from bfcl_eval.eval_checker.multi_turn_eval.multi_turn_checker import multi_turn_checker
    calls = decoded(result)
    if len(calls) != len(gold_raw):
        return None
    for t in range(1, len(gold_raw) + 1):
        try:
            check = multi_turn_checker(calls[:t], gold_raw[:t], entry, "multi_turn_base", f"rec_{tag}_{t}")
        except Exception:  # noqa: BLE001 - o checker levanta em entradas malformadas
            return t - 1
        if not check["valid"]:
            return t - 1
    return None


def load_entries(ids):
    entries = {}
    for line in (BFCL / "data/BFCL_v4_multi_turn_base.json").read_text().splitlines():
        e = json.loads(line)
        if e["id"] in ids:
            entries[e["id"]] = e
    gold, raw = {}, {}
    for line in (BFCL / "data/possible_answer/BFCL_v4_multi_turn_base.json").read_text().splitlines():
        g = json.loads(line)
        if g["id"] in ids:
            gold[g["id"]] = [[gold_calls(c) for c in turn] for turn in g["ground_truth"]]
            raw[g["id"]] = g["ground_truth"]
    return entries, gold, raw


def failures(score_path):
    """id → tipo de erro do score oficial (só as reprovadas)."""
    out = {}
    if score_path.exists():
        for line in score_path.read_text().splitlines()[1:]:
            row = json.loads(line)
            out[row["id"]] = row["error"].get("error_type")
    return out


def noted_steps(run_dir, cond):
    """(id, turn, step) da 1ª nota do DAC em cada (id, turn)."""
    first = {}
    path = run_dir / "dac-log.jsonl"
    if path.exists():
        for line in path.read_text().splitlines():
            r = json.loads(line)
            if r.get("condition") == cond and r.get("note_chars"):
                first.setdefault((r["id"], r["turn"]), r["step"])
    return first


def decode_ms(run_dir, cond):
    out = {}
    path = run_dir / "trace.jsonl"
    if path.exists():
        for line in path.read_text().splitlines():
            r = json.loads(line)
            if r.get("condition") == cond:
                out[(r["id"], r["turn"], r["step"])] = (r.get("device") or {}).get("decode_ms") or 0
    return out


def turns(inference_log):
    """Por turno: (pedido do usuário, [(chamadas [(nome, args)], saídas [texto]) ou ('text', texto)])."""
    out = []
    for item in inference_log:
        if not isinstance(item, dict) or "begin_of_turn_query" not in item:
            continue
        query = " ".join(m.get("content", "") for m in item["begin_of_turn_query"] if m.get("role") == "user")
        steps = []
        for k in sorted((k for k in item if k.startswith("step_")), key=lambda s: int(s.split("_")[1])):
            msgs = item[k]
            content = next((m["content"] for m in msgs if m.get("role") == "assistant"), "")
            tools = [m["content"] for m in msgs if m.get("role") == "tool"]
            if isinstance(content, list):
                calls = []
                for c in content:
                    for name, args in c.items():
                        try:
                            calls.append((name, json.loads(args) if isinstance(args, str) else args))
                        except ValueError:
                            calls.append((name, {"__raw__": args}))
                steps.append((calls, tools))
            else:
                steps.append(("text", content))
        out.append((query, steps))
    return out


def classify(dev_call, gold_turn, context_text, made):
    """Classe do 1º desvio: corrigível com o contexto, exige observação nova, ou sem recuperação evidente."""
    targets = [g for g in gold_turn if canon(g[1]) not in made.get(g[0], set())]
    if dev_call is not None:
        same = [g for g in targets if g[0] == dev_call[0]]
        targets = same or targets
    if not targets:
        return "sem recuperação evidente", "sem alvo no gabarito"
    name, args = targets[0]
    values = [str(v).lower() for v in args.values() if not isinstance(v, bool) and str(v).strip()]
    missing = [v for v in values if v not in context_text]
    if not missing:
        return "corrigível com o contexto", f"{name}: todos os valores já visíveis"
    lookups = [g for g in gold_turn if READ_ONLY.match(g[0]) and g[0] not in made]
    if lookups:
        return "exige nova observação", f"{name}: faltam {len(missing)} valor(es); gabarito consulta {lookups[0][0]}"
    return "sem recuperação evidente", f"{name}: {len(missing)} valor(es) fora do contexto"


def main():
    model = sys.argv[1] if len(sys.argv) > 1 else "qwen35"
    split = sys.argv[2] if len(sys.argv) > 2 else "dev"
    if split == "dev":
        dev = set(json.loads((ROOT / "results/bfcl-mt/slice.json").read_text())["dev"])
    else:
        dev = set(json.loads((ROOT / "results/bfcl-mt/slice-recov.json").read_text())[split])
    entries, gold, raw = load_entries(dev)
    calls_rows, traj_rows = [], []
    for result in sorted(glob.glob(str(DAC / f"*/result/iphone-{model}-dac-*/multi_turn/*_result.json"))):
        path = Path(result)
        run_dir, cond = path.parents[3], path.parents[1].name.split("-dac-", 1)[1]
        # Rodadas cf_* são ramos do contrafactual (Fase 2), partindo de estados destas mesmas trajetórias.
        if run_dir.name.startswith("cf_"):
            continue
        fails = failures(run_dir / "score" / path.parents[1].name / "multi_turn" /
                         "BFCL_v4_multi_turn_base_score.json")
        if not (run_dir / "score" / path.parents[1].name).exists():
            continue
        notes, cost = noted_steps(run_dir, cond), decode_ms(run_dir, cond)
        for line in path.read_text().splitlines():
            r = json.loads(line)
            if r["id"] not in dev or "inference_log" not in r:
                continue
            e, g = entries[r["id"]], gold[r["id"]]
            catalog = docs(e["involved_classes"])
            error = fails.get(r["id"])
            ok = error is None
            fail = None if ok else (error, first_failing_turn(
                e, r["result"], raw[r["id"]], f"{run_dir.name}_{cond}_{r['id']}"))
            user_texts, tool_outputs, first_dev = [], [], None
            spent_after = 0.0
            for t, (query, steps) in enumerate(turns(r["inference_log"])):
                user_texts.append(query)
                made = defaultdict(set)
                turn_calls, last_out = set(), None
                gold_turn = g[t] if t < len(g) else []
                gold_names = {name for name, _ in gold_turn}
                gold_keys = {(name, canon(args)) for name, args in gold_turn}
                for s, step in enumerate(steps):
                    if (r["id"], t) in notes and s >= notes[(r["id"], t)]:
                        break
                    if first_dev is not None:
                        spent_after += cost.get((r["id"], t, s), 0)
                    if step[0] == "text":
                        continue
                    calls, outs = step
                    for i, (name, args) in enumerate(calls):
                        if "__raw__" in args:
                            continue
                        sig = signals(name, args, catalog, user_texts, tool_outputs, turn_calls, last_out)
                        state_change = not READ_ONLY.match(name)
                        matches = (name, canon(args)) in gold_keys
                        deviant = state_change and not matches
                        calls_rows.append({"run": run_dir.name, "cond": cond, "id": r["id"], "turn": t, "step": s,
                                           "name": name, "state_change": state_change, "gold_match": matches,
                                           "gold_name": name in gold_names, "deviant": deviant, "task_ok": ok,
                                           **sig, "flagged": flagged(sig)})
                        if (not ok and first_dev is None and deviant
                                and (fail[1] is None or fail[1] == t)):
                            context = (" ".join(user_texts) + " " + " ".join(map(str, tool_outputs))).lower()
                            label, why = classify((name, args), gold_turn, context, made)
                            first_dev = {"turn": t, "step": s, "kind": "wrong_args" if name in gold_names
                                         else "wrong_function", "class": label, "why": why,
                                         "flagged": flagged(sig)}
                        turn_calls.add((name, json.dumps(args, sort_keys=True)))
                        made[name].add(canon(args))
                        out = outs[i] if i < len(outs) else None
                        if out is not None:
                            tool_outputs.append(out)
                            last_out = out
                # Turno reprovado sem chamada desviante: faltou uma chamada do gabarito.
                if not ok and first_dev is None and fail[1] == t:
                    missing = [n for n, a in gold_turn if canon(a) not in made.get(n, set())]
                    if missing:
                        context = (" ".join(user_texts) + " " + " ".join(map(str, tool_outputs))).lower()
                        label, why = classify(None, gold_turn, context, made)
                        # Ponto de decisão: o passo em que o modelo respondeu em texto em vez de chamar.
                        text_step = next((i for i, st in enumerate(steps) if st[0] == "text"), len(steps))
                        first_dev = {"turn": t, "step": None, "decision_step": text_step, "kind": "missing_call",
                                     "class": label, "why": why, "flagged": False}
            total = sum(v for (i, _, _), v in cost.items() if i == r["id"])
            traj_rows.append({"run": run_dir.name, "cond": cond, "id": r["id"], "ok": ok,
                              "error": fail[0] if fail else None, "fail_turn": fail[1] if fail else None,
                              "first_deviation": first_dev, "decode_ms": total, "decode_ms_after": spent_after})
    out = ROOT / "results/recoverability" / f"phase1-{model}-{split}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"calls": calls_rows, "trajectories": traj_rows}, ensure_ascii=False) + "\n")
    report(model, split, calls_rows, traj_rows)


def report(model, split, calls, trajs):
    lines = [f"# Fase 1: caracterização dos desvios e dos sinais pré-ação ({model}, {split})", "",
             "Gerado por `analysis/recoverability/phase1.py`. O gabarito entra só como rótulo de análise.", ""]
    ok = [t for t in trajs if t["ok"]]
    bad = [t for t in trajs if not t["ok"]]
    lines += [f"- Trajetórias: {len(trajs)} ({len(ok)} certas, {len(bad)} erradas), "
              f"{len({t['id'] for t in trajs})} tarefas, {len({(t['run'], t['cond']) for t in trajs})} "
              "execuções (rodada × condição).",
              f"- Chamadas analisadas (antes de qualquer nota do DAC): {len(calls)}; mudam estado: "
              f"{sum(c['state_change'] for c in calls)}; desviantes: {sum(c['deviant'] for c in calls)}.", ""]
    found = [t for t in bad if t["first_deviation"]]
    lines += ["## 1º desvio nas trajetórias erradas", "",
              f"Localizado em {len(found)} de {len(bad)} trajetórias erradas (o resto falha por estado sem chamada "
              "desviante identificável no turno reprovado, ou o checker não informa o turno).", "",
              "| Classe | Tipo | n |", "|---|---|---|"]
    for (cls, kind), n in Counter((t["first_deviation"]["class"], t["first_deviation"]["kind"])
                                  for t in found).most_common():
        lines.append(f"| {cls} | {kind} | {n} |")
    after = sum(t["decode_ms_after"] for t in found) / 1000
    total = sum(t["decode_ms"] for t in bad) / 1000
    lines += ["", f"Decode gasto depois do 1º desvio: {after:.0f} s de {total:.0f} s de decode das trajetórias "
              f"erradas ({100 * after / max(total, 1):.0f}%).", "",
              "## Poder preditivo dos sinais (rótulo: chamada desviante)", "",
              "Só chamadas que mudam o estado. Taxa base = fração delas que desvia. Precisão = P(desviante | sinal); "
              "recall = fração das desviantes em que o sinal disparou; lift = precisão / taxa base, com IC95% por "
              "bootstrap **por tarefa** (as 12 tarefas se repetem em várias execuções, então chamadas não são "
              "independentes).", "",
              "| Sinal | Disparos | Precisão | Recall | Lift [IC95%] |", "|---|---|---|---|---|"]
    # A decisão que importa é antes de uma chamada que muda o estado: só essas entram.
    calls = [c for c in calls if c["state_change"]]
    base = sum(c["deviant"] for c in calls) / max(len(calls), 1)
    tests = {"flagged (schema ∨ contradição ∨ ref. sem origem)": lambda c: c["flagged"],
             "schema": lambda c: bool(c["schema"]), "contradicted": lambda c: bool(c["contradicted"]),
             "ungrounded_ref": lambda c: bool(c["ungrounded_ref"]),
             "unknown_args (qualquer)": lambda c: bool(c["unknown_args"]),
             "repeat": lambda c: c["repeat"], "after_error": lambda c: c["after_error"]}
    positives = sum(c["deviant"] for c in calls)
    by_task = defaultdict(list)
    for c in calls:
        by_task[c["id"]].append(c)
    tasks = sorted(by_task)

    def lift(sample, test):
        hit = [c for c in sample if test(c)]
        rate = sum(c["deviant"] for c in sample) / max(len(sample), 1)
        return (sum(c["deviant"] for c in hit) / len(hit)) / rate if hit and rate else None

    rng = random.Random(0)
    for label, test in tests.items():
        hit = [c for c in calls if test(c)]
        tp = sum(c["deviant"] for c in hit)
        prec = tp / len(hit) if hit else 0
        boots = []
        for _ in range(2000):
            sample = [c for t in (rng.choice(tasks) for _ in tasks) for c in by_task[t]]
            value = lift(sample, test)
            if value is not None:
                boots.append(value)
        boots.sort()
        ci = f"[{boots[int(0.025 * len(boots))]:.2f}; {boots[int(0.975 * len(boots)) - 1]:.2f}]" if boots else "–"
        lines.append(f"| {label} | {len(hit)} | {prec:.2f} | {tp / max(positives, 1):.2f} | "
                     f"{prec / base if base else 0:.2f} {ci} |")
    lines += ["", f"Taxa base: {base:.2f}.", "",
              "No 1º desvio, o sinal `flagged` disparou em "
              f"{sum(t['first_deviation']['flagged'] for t in found)} de "
              f"{sum(1 for t in found if t['first_deviation']['step'] is not None)} desvios com chamada.", ""]
    name = "phase1.md" if split == "dev" else f"phase1-{split}.md"
    path = ROOT / "reports/recoverability" / name
    if split == "dev" and path.exists() and "## Leitura" in path.read_text():
        name = "phase1-dev-tables.md"  # não sobrescreve a leitura escrita à mão
        path = ROOT / "reports/recoverability" / name
    path.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
