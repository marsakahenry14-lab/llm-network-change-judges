"""Labels v3.3: add the `exposure` severity (oracle3.exposure) to the v3.2 labels.

Exposure ranks below outage and leak, so only items labelled none, drift, latent_policy, latent or latent_any can
change. For each of them the change is rebuilt from the saved base configs and its diff, and one differential-
reachability query (with the intent's added and removed prefixes excluded on both ends) looks for flow classes that
were blocked before and pass after. Any such gain relabels the item `exposure` (harmful).

Usage:
  python relabel_exposure.py --set v3  --bases isis-5-1,... --out data/v3/relabel_exposure_1.jsonl
  python relabel_exposure.py --set v3u --bases ...          --out data/v3u/relabel_exposure_1.jsonl
  python relabel_exposure.py --merge v3                      # writes data/v3/labels_v33.jsonl from the shards
"""
import argparse, glob, json, os, sys
from v4_oracle import Lab, HERE

CAN_CHANGE = {"none", "drift", "latent_policy", "latent", "latent_any"}


def sources(name):
    d = os.path.join(HERE, "data", name)
    rows = [json.loads(l) for l in open(f"{d}/changes.jsonl")]
    if name == "v3":
        labels = {json.loads(l)["id"]: json.loads(l) for l in open(f"{d}/labels_v32.jsonl")}
    else:
        labels = {r["id"]: {"id": r["id"], "family": r["family"], "operator": r["main"], "twin": r["twin"],
                            "harmful": r["oracle"]["harmful"], "severity": r["oracle"]["severity"]} for r in rows}
    return d, rows, labels


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="v3", choices=["v3", "v3u"])
    ap.add_argument("--bases", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--merge", default="", choices=["", "v3", "v3u"])
    a = ap.parse_args()
    if a.merge:
        d, rows, labels = sources(a.merge)
        hits = {}
        for f in glob.glob(f"{d}/relabel_exposure_*.jsonl"):
            for l in open(f):
                r = json.loads(l)
                hits[r["id"]] = r
        missing = [i for i, L in labels.items() if L["severity"] in CAN_CHANGE and i not in hits]
        assert not missing, f"{len(missing)} candidates not checked, e.g. {missing[:3]}"
        n = 0
        with open(f"{d}/labels_v33.jsonl", "w") as out:
            for i, L in labels.items():
                L = dict(L)
                h = hits.get(i)
                if h and h["exposure_count"]:
                    L.update(harmful=True, severity="exposure", v32_severity=L["severity"],
                             exposure_example=h["exposure"][0], exposure_count=h["exposure_count"])
                    n += 1
                out.write(json.dumps(L) + "\n")
        print(f"{d}/labels_v33.jsonl: {len(labels)} items, {n} relabelled exposure")
        return
    d, rows, labels = sources(a.set)
    bases = set(a.bases.split(",")) if a.bases else {r["base"] for r in rows}
    done = {json.loads(l)["id"] for l in open(a.out)} if os.path.exists(a.out) else set()
    lab = Lab(network=f"v33-{a.set}-{os.path.basename(a.out).split('.')[0]}")
    import oracle3
    with open(a.out, "a") as out:
        for r in rows:
            L = labels[r["id"]]
            if r["base"] not in bases or L["severity"] not in CAN_CHANGE or r["id"] in done:
                continue
            lab.load(r)
            intent, _ = lab.resolve(r, r["intent"])
            ex = oracle3.exposure(lab.bf, "c", r["base"], intent)
            out.write(json.dumps({"id": r["id"], "operator": r["main"], "twin": r["twin"], "v32": L["severity"],
                                  "exposure_count": len(ex), "exposure": ex[:5]}) + "\n")
            out.flush()
            print(f"{r['id']} {r['main']}/{r['twin']} {L['severity']}: exposure {len(ex)}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
