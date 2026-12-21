"""v4 step 1: for every judged item (the 119 of data/v3/chat/manifest.json), compute the raw Batfish evidence and
replay the oracle with the generator's own spec (must reproduce the v3.2 label).

Usage: python v4_prepare.py --batches 1 2 --out data/v4/prep_12.jsonl
"""
import argparse, json, os, sys, time
from v4_oracle import Lab, D, SPEC_FIELDS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batches", nargs="+", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    man = json.load(open(f"{D}/chat/manifest.json"))["batches"]
    rows = {json.loads(l)["id"]: json.loads(l) for l in open(f"{D}/changes.jsonl")}
    labels = {json.loads(l)["id"]: json.loads(l) for l in open(f"{D}/labels_v32.jsonl")}
    done = set()
    if os.path.exists(a.out):
        done = {json.loads(l)["id"] for l in open(a.out)}
    lab = Lab(network=f"v4-prep-{'-'.join(map(str, a.batches))}")
    with open(a.out, "a") as out:
        for b in man:
            if b["batch"] not in a.batches:
                continue
            for iid in b["ids"]:
                if iid in done:
                    continue
                t0 = time.time()
                item = rows[iid]
                ev = lab.evidence(item)
                spec = {k: item["intent"][k] for k in SPEC_FIELDS}
                intent, unresolved = lab.resolve(item, spec)
                v = lab.verdict(item, intent)
                rec = {"id": iid, "batch": b["batch"], "evidence": ev, "replay_severity": v["severity"],
                       "replay_harmful": v["harmful"], "label_severity": labels[iid]["severity"],
                       "label_harmful": labels[iid]["harmful"], "seconds": round(time.time() - t0, 1)}
                out.write(json.dumps(rec) + "\n"); out.flush()
                flag = "" if rec["replay_harmful"] == rec["label_harmful"] else "  MISMATCH"
                print(f"{iid}: replay {v['severity']} / label {rec['label_severity']} ({rec['seconds']} s){flag}",
                      file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
