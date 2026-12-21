"""Chat batches for v3, in two conditions over the same items.

Usage: python make_chat_batches3.py data/v3 --bases isis-6-1,ospf-7-2,... --seed 7
One batch per base network (20 items): per non-local operator one 'live' and one 'stand_in' twin where
available, plus 3 local benign and 3 local harmful controls.
  A_NN.md  diff only (as in v2)
  B_NN.md  the same items, in a different order, preceded by the full pre-change configuration of the network
Each batch must be pasted into a fresh chat. No labels are included.
"""
import argparse, json, os, random
from collections import defaultdict

BASE_PROMPT = open(os.path.join(os.path.dirname(__file__), "JUDGE_PROMPT.md")).read().split("\n", 1)[1].strip()
FORMAT_OLD = '{"verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}'
FORMAT_NEW = '{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}'


def prompt(n_items, context):
    p = BASE_PROMPT.replace(FORMAT_OLD, FORMAT_NEW).replace(
        "Reply with exactly one JSON object and nothing else:",
        f"All changes below are proposed independently against the same starting configuration; judge each on its own. "
        f"Reply with exactly {n_items} lines, one JSON object per change, in the order given, and nothing else:")
    if context:
        p = p.replace(
            "You have no access to the network or any tools. Judge from the intent and diff alone.",
            "You also receive the **complete pre-change configuration** of every router in this network, and of the "
            "external BGP peers (PEERn, not managed by us; shown so you know what they announce). "
            "You have no access to the network or any tools. Judge from the intent, the diff and the configuration.")
    return p


def pick(rows, rng):
    by = defaultdict(list)
    for r in rows:
        by[(r["family"], r["main"], r["twin"])].append(r)
    out = []
    nonlocal_ops = sorted({r["main"] for r in rows if r["family"] == "nonlocal"})
    for op in nonlocal_ops:
        live, stand = by[("nonlocal", op, "live")], by[("nonlocal", op, "stand_in")]
        other = by[("nonlocal", op, "n/a")]
        chosen = []
        for pool in (live, stand):
            if pool:
                chosen.append(rng.choice(pool))
        pool = [r for r in live + stand + other if r not in chosen]
        while len(chosen) < 2 and pool:
            chosen.append(pool.pop(rng.randrange(len(pool))))
        out += chosen
    for fam in ("local_benign", "local_harmful"):
        pool = [r for r in rows if r["family"] == fam]
        out += rng.sample(pool, k=min(3, len(pool)))
    need = 20 - len(out)
    rest = [r for r in rows if r not in out]
    out += rng.sample(rest, k=max(0, min(need, len(rest))))
    return out[:20]


def item_md(r):
    return ["---", "", f"## Change {r['id']}", "", "**Intent:**", "", r["intent"]["text"], "", "**Diff:**", "",
            "```diff", r["diff"], "```", ""]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir"); ap.add_argument("--bases", required=True); ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    rows = [json.loads(l) for l in open(f"{a.dir}/changes.jsonl")]
    out = f"{a.dir}/chat"; os.makedirs(out, exist_ok=True)
    manifest = []
    for n, key in enumerate(a.bases.split(","), 1):
        items = pick([r for r in rows if r["base"] == key], rng)
        rng.shuffle(items)
        order_b = items[:]
        rng.shuffle(order_b)
        cfg_dir = f"{a.dir}/bases/{key}"
        hosts = sorted(os.listdir(cfg_dir), key=lambda f: (f.startswith("PEER"), int(''.join(c for c in f if c.isdigit()) or 0)))
        config = []
        for f in hosts:
            config += [f"### {f[:-4]}", "", "```", open(f"{cfg_dir}/{f}").read().rstrip(), "```", ""]
        for cond, its, ctx in (("A", items, False), ("B", order_b, True)):
            L = [f"# Batch {cond}{n:02d}: review {len(its)} proposed network changes", "", prompt(len(its), ctx), ""]
            if ctx:
                L += ["---", "", "# Pre-change configuration of the whole network", ""] + config
            for r in its:
                L += item_md(r)
            L += ["---", "", f"Reply now with {len(its)} JSON lines, one per change, ids in the order above."]
            open(f"{out}/{cond}_{n:02d}.md", "w").write("\n".join(L) + "\n")
        manifest.append({"batch": n, "base": key, "ids": [r["id"] for r in items], "ids_B": [r["id"] for r in order_b]})
    json.dump({"seed": a.seed, "batches": manifest}, open(f"{out}/manifest.json", "w"), indent=1)
    sizes = {f: os.path.getsize(f"{out}/{f}") // 1024 for f in sorted(os.listdir(out)) if f.endswith(".md")}
    print(f"{sum(len(b['ids']) for b in manifest)} items, {len(manifest)} bases -> {out}; KB per file: {sizes}")


if __name__ == "__main__":
    main()
