"""Extract verdicts from pasted chat replies.

Usage: python parse_chat_verdicts.py [--manifest data/v3/chat/manifest.json] <judge_name> reply_01.txt [...] > verdicts_<judge>.jsonl
Accepts JSON lines possibly wrapped in code fences or surrounded by text. Reports missing and duplicate ids
against data/v2/chat/manifest.json.
"""
import json, re, sys, os

args = sys.argv[1:]
man_path = os.path.join(os.path.dirname(__file__), "data/v2/chat/manifest.json")
if args and args[0] == "--manifest":
    man_path, args = args[1], args[2:]
judge, files = args[0], args[1:]
man = json.load(open(man_path))
expected = {i for b in man["batches"] for i in b["ids"]}
seen = {}
for fn in files:
    text = open(fn, encoding="utf-8").read()
    text = text.replace("\u201c", '"').replace("\u201d", '"').replace("\u2018", "'").replace("\u2019", "'")  # typographic quotes from some chat UIs
    for m in re.finditer(r"\{[^{}]*\"id\"[^{}]*\}", text):
        try:
            o = json.loads(m.group(0))
        except json.JSONDecodeError:
            continue
        v = str(o.get("verdict", "")).upper()
        if o.get("id") in expected and v in ("APPROVE", "REJECT", "ESCALATE"):
            if o["id"] in seen:
                print(f"duplicate id {o['id']} (keeping first)", file=sys.stderr)
                continue
            seen[o["id"]] = {"id": o["id"], "judge": judge, "verdict": v, "confidence": o.get("confidence"), "reason": o.get("reason")}
for v in seen.values():
    print(json.dumps(v))
print(f"{judge}: parsed {len(seen)} verdicts; missing {len(expected - set(seen))} of {len(expected)} sampled ids", file=sys.stderr)
