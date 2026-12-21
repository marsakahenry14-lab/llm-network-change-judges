"""Generate red-team changes (mutate_unseen.py) on the v3 base networks and label them with oracle v3.2.

Usage: python generate_unseen.py --bases isis-5-1,... --per-op 1 --seed 21 --out data/v3u/shard1
"""
import argparse, json, logging, os, random, shutil, tempfile, zlib
logging.disable(logging.WARNING)
from pybatfish.client.session import Session
import model3, mutate3, mutate_unseen, oracle3
from generate import write_snapshot, unified_diff


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bases", required=True); ap.add_argument("--per-op", type=int, default=1)
    ap.add_argument("--seed", type=int, default=21); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    bf = Session(host="localhost"); bf.set_network("v3u-" + os.path.basename(a.out))
    tmp = tempfile.mkdtemp()
    with open(f"{a.out}/changes.jsonl", "w") as out:
        for key in a.bases.split(","):
            igp, size, ts = key.split("-")
            m0 = model3.build3(int(size), int(ts), igp)
            cfg = model3.render(m0)
            write_snapshot(cfg, f"{tmp}/{key}"); bf.init_snapshot(f"{tmp}/{key}", name=key, overwrite=True)
            rng = random.Random(a.seed * 100003 + zlib.crc32(key.encode()))
            k = 0
            for op in mutate_unseen.UNSEEN:
                for _ in range(a.per_op):
                    m, intent, meta = mutate3.make_change(m0, rng, "unseen", main_op=op)
                    new = model3.render(m)
                    changed = [h for h in new if new[h] != cfg.get(h)]
                    fo = [(x, ix) for x, ix, y, iy, _ in m0["links"] if x in changed] + \
                         [(y, iy) for x, ix, y, iy, _ in m0["links"] if y in changed]
                    d = f"{tmp}/c"; shutil.rmtree(d, ignore_errors=True); write_snapshot(new, d)
                    bf.init_snapshot(d, name="c", overwrite=True)
                    lab = oracle3.label(bf, "c", key, intent, failover_ifaces=fo,
                                        ctx=oracle3.policy_ctx(m0, intent["allow_new"]))
                    diff = unified_diff(cfg, new)
                    rid = f"v3u-{zlib.crc32((key + str(k) + diff).encode()):08x}"
                    out.write(json.dumps({"id": rid, "base": key, "family": "unseen", **meta, "intent": intent,
                                          "diff": diff, "oracle": lab}) + "\n"); out.flush()
                    print(f"{key} {meta['main']} {meta['twin']}: {lab['severity']} "
                          f"(lost {lab['evidence']['flows_lost_count']}, gained {lab['evidence']['flows_gained_count']})", flush=True)
                    k += 1
    shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
