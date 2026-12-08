"""Congela os conjuntos do estudo de recuperabilidade a partir das entradas do BFCL-MT `multi_turn_base` que a fatia
`results/bfcl-mt/slice.json` nunca usou (nem DEV nem TEST).

    python3 analysis/recoverability/freeze_slice.py

`dev_r` (40): estados para a caracterização e o contrafactual (Fases 1–2). `final` (60): validação independente
(Fase 5); não roda antes de a metodologia estar congelada. O resto fica de reserva. Sorteio com seed fixa,
estratificado pela categoria de API (a 1ª classe envolvida em cada entrada), para as duas fatias cobrirem os mesmos
domínios. Recusa sobrescrever um arquivo já existente.
"""
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / ".bfcl-venv/lib/python3.12/site-packages/bfcl_eval/data/BFCL_v4_multi_turn_base.json"
OUT = ROOT / "results/bfcl-mt/slice-recov.json"
SEED = 20261115


def main():
    assert not OUT.exists(), f"{OUT} já existe: a fatia é congelada"
    used = {i for part in json.loads((ROOT / "results/bfcl-mt/slice.json").read_text()).values()
            if isinstance(part, list) for i in part}
    entries = [json.loads(line) for line in DATA.read_text().splitlines() if line.strip()]
    free = [e for e in entries if e["id"] not in used]
    by_api = defaultdict(list)
    for e in free:
        by_api[e["involved_classes"][0]].append(e["id"])
    rng = random.Random(SEED)
    order = []
    for api in sorted(by_api):
        ids = sorted(by_api[api], key=lambda s: int(s.split("_")[-1]))
        rng.shuffle(ids)
        order.append(ids)
    # Intercala as categorias para que os primeiros N cubram todos os domínios.
    pool = [i for group in zip(*[g + [None] * (max(map(len, order)) - len(g)) for g in order]) for i in group if i]
    dev_r, final = pool[:40], pool[40:100]
    OUT.write_text(json.dumps({
        "seed": SEED, "source": "BFCL_v4_multi_turn_base, entradas fora de slice.json (dev+test)",
        "free": len(free), "dev_r": sorted(dev_r, key=lambda s: int(s.split("_")[-1])),
        "final": sorted(final, key=lambda s: int(s.split("_")[-1])),
    }, indent=1) + "\n")
    print(len(free), "livres;", len(dev_r), "dev_r;", len(final), "final")


if __name__ == "__main__":
    main()
