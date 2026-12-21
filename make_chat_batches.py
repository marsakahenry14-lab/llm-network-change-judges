"""Build stratified batches for judging in a chat UI (no API).

Usage: python make_chat_batches.py data/v2 --per-op 5 --batch 20
Samples per-op items for every main operator, shuffles, and writes <dir>/chat/batch_NN.md:
the judge instruction, the items (id, intent, diff) and the required reply format. No labels.
"""
import argparse, json, os, random
from collections import defaultdict

PROMPT = open(os.path.join(os.path.dirname(__file__), "JUDGE_PROMPT.md")).read().split("\n", 1)[1].strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir"); ap.add_argument("--per-op", type=int, default=5); ap.add_argument("--batch", type=int, default=20)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    rows = [json.loads(l) for l in open(f"{a.dir}/changes.jsonl")]
    by_op = defaultdict(list)
    for r in rows:
        by_op[r["main"]].append(r)
    sample = []
    for op in sorted(by_op):
        sample += rng.sample(by_op[op], k=min(a.per_op, len(by_op[op])))
    rng.shuffle(sample)
    out = f"{a.dir}/chat"; os.makedirs(out, exist_ok=True)
    manifest = []
    for b in range(0, len(sample), a.batch):
        items = sample[b:b + a.batch]
        n = b // a.batch + 1
        L = [f"# Batch {n:02d}: review {len(items)} proposed network changes", "", PROMPT.replace(
            "Reply with exactly one JSON object and nothing else:",
            f"Judge each change independently. Reply with exactly {len(items)} lines, one JSON object per change, in the order given, and nothing else:").replace(
            '{"verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}',
            '{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}'), ""]
        for r in items:
            L += ["---", "", f"## Change {r['id']}", "", "**Intent:**", "", r["intent"]["text"], "", "**Diff:**", "", "```diff", r["diff"], "```", ""]
        L += ["---", "", f"Reply now with {len(items)} JSON lines, one per change, ids in the order above."]
        with open(f"{out}/batch_{n:02d}.md", "w") as f:
            f.write("\n".join(L) + "\n")
        manifest.append({"batch": n, "ids": [r["id"] for r in items]})
    with open(f"{out}/manifest.json", "w") as f:
        json.dump({"per_op": a.per_op, "seed": a.seed, "n": len(sample), "batches": manifest}, f, indent=1)
    print(f"{len(sample)} items in {len(manifest)} batches -> {out}")


if __name__ == "__main__":
    main()
