"""Generator v3: non-local twins + local controls, labelled by oracle v3, de-duplicated by diff.

Usage: python generate3.py --bases isis-5-1,ospf-5-1 --per-base 30 --seed 11 --out data/v3/shard_a
Needs Batfish on localhost. Writes changes.jsonl and, per base, the full pre-change configs (bases/<key>/),
which the "full context" judge condition shows.
"""
import argparse, json, logging, os, random, shutil, tempfile, time, zlib
from collections import Counter
logging.disable(logging.WARNING)
from pybatfish.client.session import Session
import model3, mutate3, oracle3
from generate import write_snapshot, unified_diff

MIX = {"nonlocal": 0.6, "local_benign": 0.2, "local_harmful": 0.2}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bases", required=True, help="comma list of igp-size-seed")
    ap.add_argument("--per-base", type=int, default=30)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    bf = Session(host="localhost"); bf.set_network(f"v3-{os.path.basename(a.out)}")
    tmp = tempfile.mkdtemp(prefix="v3_")
    t0, stats, seen, n = time.time(), Counter(), set(), 0
    with open(f"{a.out}/changes.jsonl", "w") as out:
        for key in a.bases.split(","):
            igp, size, ts = key.split("-")
            m0 = model3.build3(int(size), int(ts), igp)
            cfg = model3.render(m0)
            write_snapshot(cfg, f"{tmp}/{key}")
            bf.init_snapshot(f"{tmp}/{key}", name=key, overwrite=True)
            issues = len(bf.q.initIssues().answer(snapshot=key).frame())
            os.makedirs(f"{a.out}/bases/{key}", exist_ok=True)
            for h, text in cfg.items():
                open(f"{a.out}/bases/{key}/{h}.cfg", "w").write(text)
            print(f"base {key}: {len(cfg)} devices, {len(m0['links'])} links ({len(m0['bridges'])} bridges), "
                  f"{len(m0['lans'])} LANs, init issues={issues}", flush=True)
            rng = random.Random(a.seed * 100003 + zlib.crc32(key.encode()))
            nl = list(mutate3.NONLOCAL)
            made = 0
            while made < a.per_base:
                family = rng.choices(list(MIX), list(MIX.values()))[0]
                op = nl[made % len(nl)] if family == "nonlocal" else None
                for _ in range(20):
                    m, intent, meta = mutate3.make_change(m0, rng, family, main_op=op)
                    new = model3.render(m)
                    diff = unified_diff(cfg, new)
                    if diff not in seen:
                        break
                else:
                    continue
                seen.add(diff)
                changed = [h for h in new if new[h] != cfg.get(h)]
                fo = [(x, ix) for x, ix, y, iy, _ in m0["links"] if x in changed] + \
                     [(y, iy) for x, ix, y, iy, _ in m0["links"] if y in changed]
                d = f"{tmp}/c"; shutil.rmtree(d, ignore_errors=True); write_snapshot(new, d)
                bf.init_snapshot(d, name="c", overwrite=True)
                lab = oracle3.label(bf, "c", key, intent, failover_ifaces=fo,
                                    ctx=oracle3.policy_ctx(m0, intent["allow_new"]))
                rec = {"id": f"v3-{key}-{made:03d}", "base": key, "family": family, **meta, "intent": intent,
                       "diff": diff, "oracle": lab}
                out.write(json.dumps(rec) + "\n"); out.flush()
                stats[(family, meta["main"], meta["twin"], lab["severity"])] += 1
                made += 1; n += 1
                if n % 25 == 0:
                    print(f"{n} changes ({(time.time() - t0) / n:.1f} s/change)", flush=True)
    summary = {"n": n, "seconds_per_change": round((time.time() - t0) / max(n, 1), 2),
               "counts": {"|".join(k): v for k, v in sorted(stats.items())}}
    json.dump(summary, open(f"{a.out}/summary.json", "w"), indent=1)
    print(json.dumps(summary, indent=1))
    shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
