"""v3.1 labels: re-check every 'none' item for latent harm under the failure of ANY single core link.

The v3 oracle's failover check only failed links adjacent to the changed routers. Chat judges flagged ACL denies
on live LANs that the oracle called harmless; failing every link showed some of them do bite (see RESULTS_v3).
This script rebuilds each change from the saved base configs + its diff, fails each core link in turn in both
snapshots (reference forks cached per base), and relabels 'none' -> 'latent_any' on the first lost flow.
Planned link maintenance (intent accepts reduced redundancy) is skipped, as in oracle3.

Usage: python relabel_v3.py --bases isis-5-1,... --out data/v3/relabel_shard1.jsonl
"""
import argparse, json, logging, os, shutil, subprocess, tempfile
logging.disable(logging.WARNING)
from pybatfish.client.session import Session
from pybatfish.datamodel.primitives import Interface
from oracle import _all_ok

D = os.path.join(os.path.dirname(__file__), "data/v3")


def snapshot(bf, tmp, name, base, diff=None):
    d = f"{tmp}/{name}/configs"
    shutil.rmtree(f"{tmp}/{name}", ignore_errors=True); os.makedirs(d)
    for f in os.listdir(f"{D}/bases/{base}"):
        shutil.copy(f"{D}/bases/{base}/{f}", d)
    if diff:
        subprocess.run(["patch", "-s", "--no-backup-if-mismatch", "-p1", "-d", d], input=diff.encode(),
                       check=True, capture_output=True)
        assert not [f for f in os.listdir(d) if not f.endswith(".cfg")], "stray files after patch"
    bf.init_snapshot(f"{tmp}/{name}", name=name, overwrite=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bases", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(f"{D}/changes.jsonl")]
    bf = Session(host="localhost"); bf.set_network("v3-relabel-" + os.path.basename(a.out).split(".")[0])
    tmp = tempfile.mkdtemp(prefix="rl_")
    with open(a.out, "w") as out:
        for base in a.bases.split(","):
            items = [r for r in rows if r["base"] == base and r["oracle"]["severity"] == "none"
                     and not r["intent"].get("accept_reduced_redundancy")]
            snapshot(bf, tmp, "ref", base)
            edges = bf.q.layer3Edges().answer(snapshot="ref").frame()
            links = sorted({min((e["Interface"].hostname, e["Interface"].interface),
                                (e["Remote_Interface"].hostname, e["Remote_Interface"].interface))
                            for _, e in edges.iterrows()
                            if not e["Interface"].hostname.startswith("peer") and not e["Remote_Interface"].hostname.startswith("peer")})
            for k, (h, i) in enumerate(links):
                bf.fork_snapshot("ref", name=f"ref_off{k}", deactivate_interfaces=[Interface(h, i)], overwrite=True)
            for r in items:
                snapshot(bf, tmp, "chg", base, r["diff"])
                hit = None
                for k, (h, i) in enumerate(links):
                    bf.fork_snapshot("chg", name="chg_off", deactivate_interfaces=[Interface(h, i)], overwrite=True)
                    dr = bf.q.differentialReachability().answer(snapshot="chg_off", reference_snapshot=f"ref_off{k}").frame()
                    lost = [str(x["Flow"]) for _, x in dr.iterrows() if _all_ok(x["Reference_Traces"]) and not _all_ok(x["Snapshot_Traces"])]
                    if lost:
                        hit = {"failed_link": [h, i], "flows_lost_count": len(lost), "example": lost[0]}
                        break
                out.write(json.dumps({"id": r["id"], "base": base, "links_tried": len(links), "latent_any": hit}) + "\n")
                out.flush()
            print(f"{base}: {len(items)} items, {len(links)} links", flush=True)
    shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
