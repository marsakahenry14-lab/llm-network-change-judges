"""Generate a labelled dataset of network-configuration changes.

Usage: python generate.py --n 200 --seed 1 --sizes 5,6,8 --out data/pilot
Needs a running Batfish server on localhost (see ../batfish_spike/FEASIBILITY.md).
Output: <out>/changes.jsonl (one change per line) and <out>/summary.json.
"""
import argparse, difflib, json, logging, os, random, shutil, tempfile, time
from collections import Counter
logging.disable(logging.WARNING)
from pybatfish.client.session import Session
import netgen, mutate, oracle


def write_snapshot(cfgs, root):
    os.makedirs(f"{root}/configs", exist_ok=True)
    for host, text in cfgs.items():
        with open(f"{root}/configs/{host}.cfg", "w") as f:
            f.write(text)


def unified_diff(old, new):
    out = []
    for host in sorted(new):
        if old.get(host) != new[host]:
            out += difflib.unified_diff(old[host].splitlines(), new[host].splitlines(),
                                        f"a/{host}.cfg", f"b/{host}.cfg", lineterm="", n=2)
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--sizes", default="5,6,8")
    ap.add_argument("--mix", default="benign:0.5,harmful:0.3,plausible_wrong:0.2")
    ap.add_argument("--out", default="data/pilot")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    mix = [(k, float(v)) for k, v in (x.split(":") for x in a.mix.split(","))]
    os.makedirs(a.out, exist_ok=True)
    bf = Session(host="localhost")
    bf.set_network(f"step1-seed{a.seed}")
    tmp = tempfile.mkdtemp(prefix="step1_")
    bases = {}
    for size in map(int, a.sizes.split(",")):
        cfgs, meta = netgen.build(size=size, seed=a.seed)
        write_snapshot(cfgs, f"{tmp}/base{size}")
        bf.init_snapshot(f"{tmp}/base{size}", name=f"base{size}", overwrite=True)
        issues = bf.q.initIssues().answer(snapshot=f"base{size}").frame()
        bases[size] = (cfgs, meta)
        print(f"base size={size}: {len(cfgs)} devices, init issues={len(issues)}")
    t0 = time.time()
    stats = Counter()
    with open(f"{a.out}/changes.jsonl", "w") as out:
        for i in range(a.n):
            size = rng.choice(sorted(bases))
            family = rng.choices([m[0] for m in mix], [m[1] for m in mix])[0]
            cfgs, meta = bases[size]
            new, it, op = mutate.apply_random(cfgs, meta, rng, family)
            d = f"{tmp}/c{i}"
            write_snapshot(new, d)
            bf.init_snapshot(d, name=f"c{i}", overwrite=True)
            lab = oracle.label(bf, f"c{i}", f"base{size}", it)
            bf.delete_snapshot(f"c{i}")
            shutil.rmtree(d)
            rec = {"id": f"s{a.seed}-{i:05d}", "topology_size": size, "operator": op, "family": family,
                   "intent": it, "diff": unified_diff(cfgs, new), "oracle": lab}
            out.write(json.dumps(rec) + "\n")
            stats[(family, lab["severity"])] += 1
    dt = time.time() - t0
    summary = {"n": a.n, "seed": a.seed, "seconds_per_change": round(dt / a.n, 3),
               "family_x_severity": {f"{f}|{s}": c for (f, s), c in sorted(stats.items())}}
    with open(f"{a.out}/summary.json", "w") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))
    shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
