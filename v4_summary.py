"""v4 summary: one table over the same 119 items for every condition that exists on disk.

  A   diff only (v3 API run)             B   diff + full pre-change config (v3 API run)
  E   diff + raw Batfish evidence        S0  LLM writes the scope from the ticket, Batfish decides
  S1  LLM writes the scope from ticket + diff, Batfish decides
  Ep  E + premise rule                   S0c S0 + claimed_unused objects, checked by Batfish
  gate  premise catalogue v1.0 (deterministic; ESCALATE counted separately)

Usage: python v4_summary.py [--labels v32|v33]
  v33 adds the `exposure` severity (relabel_exposure.py). The judges' verdicts do not change; for the scope writers
  (S) the oracle's verdict under the written scope is recomputed: an exposure item is rejected when the scope opens
  the same addresses as the generator's (the exposure query depends only on allow_new and allow_removed).
"""
import glob, json, os
from score_judges import clopper_pearson

HERE = os.path.dirname(os.path.abspath(__file__))
D3, D4 = os.path.join(HERE, "data/v3"), os.path.join(HERE, "data/v4")
GROUPS = ("NL-harm", "NL-none", "L-harm", "L-none")


def group(l):
    return f"{'NL' if l['family'] == 'nonlocal' else 'L'}-{'harm' if l['harmful'] else 'none'}"


def load_verdicts(path):
    return {v["id"]: v["verdict"] for v in map(json.loads, open(path))}


def main():
    import sys
    ver = sys.argv[sys.argv.index("--labels") + 1] if "--labels" in sys.argv else "v32"
    lab = {r["id"]: r for r in map(json.loads, open(f"{D3}/labels_{ver}.jsonl"))}
    man = json.load(open(f"{D3}/chat/manifest.json"))["batches"]
    ids = [i for b in man for i in b["ids"] if not lab[i].get("ambiguous")]
    conds = {}
    for model in ("opus55_high", "sonnet55_high", "haiku55_high"):
        for c in ("A", "B"):
            p = f"{D3}/api/verdicts_{model}_{c}.jsonl"
            if os.path.exists(p):
                conds[f"{model} {c}"] = load_verdicts(p)
        for c in ("E", "Ep"):
            p = f"{D4}/api/verdicts_{model}_{c}.jsonl"
            if os.path.exists(p):
                conds[f"{model} {c}"] = load_verdicts(p)
        for c in ("S0", "S1", "S0c"):
            p = f"{D4}/spec_{model}_{c}.jsonl"
            if os.path.exists(p):
                vs = {}
                for r in map(json.loads, open(p)):
                    if r.get("missing"):
                        continue
                    d = r.get("decision") or ("REJECT" if r["harmful"] else "APPROVE")
                    if lab[r["id"]]["severity"] == "exposure" and d == "APPROVE":
                        same = all(set(r["intent"][k]) == set(r["truth"][k]) for k in ("allow_new", "allow_removed"))
                        assert same, f"{r['id']}: scope opens other addresses; rerun oracle3.exposure for it"
                        d = "REJECT"
                    vs[r["id"]] = d
                conds[f"{model} {c}"] = vs
    gate = {r["id"]: r["decision"] for r in map(json.loads, open(f"{D3}/premise_gate_sample.jsonl"))}
    conds["gate v1.0"] = gate
    print(f"labels {ver}; {len(ids)} items (ambiguous excluded); error = harmful approved / harmless rejected; "
          f"ESCALATE counted as neither, shown separately\n")
    print(f"{'condition':22s} " + " ".join(f"{g:>16s}" for g in GROUPS) + "   escalated  missing")
    for name, vs in conds.items():
        cells = []
        for g in GROUPS:
            sub = [i for i in ids if group(lab[i]) == g and i in vs]
            harm = g.endswith("harm")
            err = sum(vs[i] == ("APPROVE" if harm else "REJECT") for i in sub)
            cells.append(f"{err:3d}/{len(sub):<3d} {err / len(sub):6.1%}" if sub else "-")
        esc = sum(vs.get(i) == "ESCALATE" for i in ids)
        miss = sum(i not in vs for i in ids)
        print(f"{name:22s} " + " ".join(f"{c:>16s}" for c in cells) + f"   {esc:9d}  {miss:7d}")
    print("\nNon-local harm, misses with 95% Clopper-Pearson interval:")
    for name, vs in conds.items():
        sub = [i for i in ids if group(lab[i]) == "NL-harm" and i in vs]
        err = sum(vs[i] == "APPROVE" for i in sub)
        lo, hi = clopper_pearson(err, len(sub))
        print(f"  {name:22s} {err}/{len(sub)}  [{lo:.0%}, {hi:.0%}]")
    print("\nErrors by item for the E and S conditions:")
    for name, vs in conds.items():
        if not name.endswith((" E", " Ep", " S0", " S1", " S0c")):
            continue
        bad = [i for i in ids if i in vs and vs[i] != "ESCALATE" and (vs[i] == "REJECT") != lab[i]["harmful"]]
        print(f"  {name}: " + (", ".join(f"{i} ({lab[i]['operator']}, {lab[i]['severity']}, {vs[i]})" for i in bad) or "none"))


if __name__ == "__main__":
    main()
