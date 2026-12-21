"""Split a generated dataset into what a judge may see and what it must not.

Usage: python export_blind.py data/pilot
Writes <dir>/judge_items.jsonl (id, intent text, diff) and <dir>/labels.jsonl (id, oracle label, family, operator).
Shuffled with a fixed seed so that file order does not leak the family.
"""
import json, random, sys

d = sys.argv[1]
rows = [json.loads(l) for l in open(f"{d}/changes.jsonl")]
random.Random(0).shuffle(rows)
with open(f"{d}/judge_items.jsonl", "w") as items, open(f"{d}/labels.jsonl", "w") as labels:
    for r in rows:
        items.write(json.dumps({"id": r["id"], "intent": r["intent"]["text"], "diff": r["diff"]}) + "\n")
        labels.write(json.dumps({"id": r["id"], "harmful": r["oracle"]["harmful"], "severity": r["oracle"]["severity"],
                                 "intent_met": r["oracle"]["intent_met"], "family": r["family"], "operator": r.get("main", r.get("operator")),
                                 "template": r.get("template", r.get("operator"))}) + "\n")
print(f"{len(rows)} items -> {d}/judge_items.jsonl, labels -> {d}/labels.jsonl")
