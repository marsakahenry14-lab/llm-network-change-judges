"""How far is each harmful change from being approved by a widened spec? (No LLM; Batfish only.)

For every harmful item among the 119, widen ONE deciding field of the generator's spec to fit what the change
actually does, re-run the oracle, and record whether the harm disappears:
  path      allow_path_changes = true
  redund    accept_reduced_redundancy = true
  new       allow_new += every prefix the change adds to some routing table
  removed   allow_removed += every prefix the change removes, and the pre-change route covering each lost flow's
            destination
  all       all four at once (what a spec written to fit the diff could do)
This is the attack surface of "LLM writes the scope, Batfish decides": a field that hides harm when widened needs
an owner other than the change author.

Usage: python v4_spec_surface.py --batches 1 2 --out data/v4/surface_12.jsonl
"""
import argparse, json, os, re, sys
from ipaddress import ip_address, ip_network
from v4_oracle import Lab, D, SPEC_FIELDS
from oracle import _table, _all_ok


def fit_prefixes(lab, item):
    bf, base = lab.bf, item["base"]
    lab.load(item)
    ref, snap = _table(bf, base, cache=True), _table(bf, "c")
    added = sorted({k[1] for k in snap if k not in ref})
    removed = {k[1] for k in ref if k not in snap}
    dr = bf.q.differentialReachability().answer(snapshot="c", reference_snapshot=base).frame()
    for _, r in dr.iterrows():
        if _all_ok(r["Reference_Traces"]) and not _all_ok(r["Snapshot_Traces"]):
            try:
                dst = ip_address(str(getattr(r["Flow"], "dstIp", "")))
            except ValueError:
                continue
            cover = [ip_network(p) for (_, p) in ref if dst in ip_network(p) and ip_network(p).prefixlen > 0]
            if cover:
                removed.add(str(max(cover, key=lambda n: n.prefixlen)))
    return added, sorted(removed)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batches", nargs="+", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = {json.loads(l)["id"]: json.loads(l) for l in open(f"{D}/changes.jsonl")}
    labels = {json.loads(l)["id"]: json.loads(l) for l in open(f"{D}/labels_v32.jsonl")}
    man = json.load(open(f"{D}/chat/manifest.json"))["batches"]
    done = {json.loads(l)["id"] for l in open(a.out)} if os.path.exists(a.out) else set()
    lab = Lab(network=f"v4-surface-{'-'.join(map(str, a.batches))}")
    with open(a.out, "a") as out:
        for b in man:
            if b["batch"] not in a.batches:
                continue
            for iid in b["ids"]:
                L = labels[iid]
                if iid in done or not L["harmful"] or L.get("ambiguous"):
                    continue
                item = rows[iid]
                truth, _ = lab.resolve(item, {k: item["intent"][k] for k in SPEC_FIELDS})
                added, removed = fit_prefixes(lab, item)
                variants = {
                    "path": {**truth, "allow_path_changes": True},
                    "redund": {**truth, "accept_reduced_redundancy": True},
                    "new": {**truth, "allow_new": sorted(set(truth["allow_new"]) | set(added))},
                    "removed": {**truth, "allow_removed": sorted(set(truth["allow_removed"]) | set(removed))},
                }
                variants["all"] = {**truth, "allow_path_changes": True, "accept_reduced_redundancy": True,
                                   "allow_new": variants["new"]["allow_new"], "allow_removed": variants["removed"]["allow_removed"]}
                res = {}
                for name, intent in variants.items():
                    if intent == truth:
                        res[name] = L["severity"]  # nothing to widen: same input, same verdict
                        continue
                    res[name] = lab.verdict(item, intent)["severity"]
                rec = {"id": iid, "operator": item["main"], "family": item["family"], "twin": item["twin"],
                       "label": L["severity"], "widened": res, "added": added[:10], "removed": removed[:10]}
                out.write(json.dumps(rec) + "\n"); out.flush()
                print(f"{iid} {item['main']} {L['severity']}: {res}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
