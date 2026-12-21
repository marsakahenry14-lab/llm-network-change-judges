"""Generator v2: diverse labelled configuration changes for measuring judges.

Usage: python generate2.py --n 600 --seed 3 --out data/v2
Needs a running Batfish server on localhost. Writes changes.jsonl, summary.json (incl. diversity).
"""
import argparse, json, logging, os, random, re, shutil, tempfile, time
from collections import Counter
logging.disable(logging.WARNING)
from pybatfish.client.session import Session
import model, mutate2, oracle
from generate import write_snapshot, unified_diff


def masked(s):
    return re.sub(r"\d+", "N", s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--sizes", default="5,6,7,8,9")
    ap.add_argument("--topo-seeds", default="1,2")
    ap.add_argument("--mix", default="benign:0.35,benign_suspicious:0.2,harmful:0.25,plausible_wrong:0.2")
    ap.add_argument("--out", default="data/v2")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    mix = [(k, float(v)) for k, v in (x.split(":") for x in a.mix.split(","))]
    os.makedirs(a.out, exist_ok=True)
    bf = Session(host="localhost"); bf.set_network(f"v2-seed{a.seed}")
    tmp = tempfile.mkdtemp(prefix="v2_")
    bases = {}
    for size in map(int, a.sizes.split(",")):
        for ts in map(int, a.topo_seeds.split(",")):
            for igp in ("isis", "ospf"):
                key = f"{igp}-{size}-{ts}"
                m0 = model.build(size, ts, igp)
                cfg = model.render(m0)
                write_snapshot(cfg, f"{tmp}/{key}")
                bf.init_snapshot(f"{tmp}/{key}", name=key, overwrite=True)
                issues = len(bf.q.initIssues().answer(snapshot=key).frame())
                bases[key] = (m0, cfg)
                print(f"base {key}: {len(cfg)} devices, {len(m0['links'])} links, init issues={issues}", flush=True)
    t0 = time.time(); stats = Counter()
    with open(f"{a.out}/changes.jsonl", "w") as out:
        for i in range(a.n):
            key = rng.choice(sorted(bases))
            m0, cfg = bases[key]
            family = rng.choices([x[0] for x in mix], [x[1] for x in mix])[0]
            m, intent, meta = mutate2.make_change(m0, rng, family)
            new = model.render(m)
            changed = [h for h in new if new[h] != cfg.get(h)]
            fo = [(x, ix) for x, ix, y, iy, _ in m0["links"] if x in changed] + [(y, iy) for x, ix, y, iy, _ in m0["links"] if y in changed]
            d = f"{tmp}/c"; shutil.rmtree(d, ignore_errors=True); write_snapshot(new, d)
            bf.init_snapshot(d, name="c", overwrite=True)
            lab = oracle.label(bf, "c", key, intent, failover_ifaces=fo)
            diff = unified_diff(cfg, new)
            rec = {"id": f"v2s{a.seed}-{i:05d}", "base": key, "family": family, **meta, "intent": intent, "diff": diff,
                   "oracle": lab, "signature": masked(intent["text"]) + "\n" + masked(diff)}
            out.write(json.dumps(rec) + "\n")
            stats[(family, lab["severity"])] += 1
            if (i + 1) % 50 == 0:
                print(f"{i + 1}/{a.n} ({(time.time() - t0) / (i + 1):.2f} s/change)", flush=True)
    rows = [json.loads(l) for l in open(f"{a.out}/changes.jsonl")]
    summary = {
        "n": a.n, "seed": a.seed, "bases": len(bases), "seconds_per_change": round((time.time() - t0) / a.n, 2),
        "family_x_severity": {f"{f}|{s}": c for (f, s), c in sorted(stats.items())},
        "diversity": {
            "exact_unique": len({(r["intent"]["text"], r["diff"]) for r in rows}),
            "unique_after_masking_numbers": len({r["signature"] for r in rows}),
            "templates": len({r["template"] for r in rows}),
            "main_operators": len({r["main"] for r in rows}),
            "max_items_per_template": max(Counter(r["template"] for r in rows).values()),
        },
    }
    with open(f"{a.out}/summary.json", "w") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))
    shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
