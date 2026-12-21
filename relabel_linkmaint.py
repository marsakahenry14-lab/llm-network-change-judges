"""v3.2 labels: re-run the fixed oracle (oracle3, removed subnets excluded in the query) on every planned link
shutdown (n_link_maint). The v3.0 oracle dropped whole differential-reachability rows whose example flow went to
the shut link, which hid real losses to other destinations (v3-f8d7be6d, found by two API judges).

Usage: python relabel_linkmaint.py > data/v3/relabel_linkmaint.jsonl
"""
import json, logging, os, shutil, subprocess, sys, tempfile
logging.disable(logging.WARNING)
from pybatfish.client.session import Session
import oracle3

D = os.path.join(os.path.dirname(__file__), "data/v3")


def snap(bf, tmp, name, base, diff=None):
    d = f"{tmp}/{name}/configs"
    shutil.rmtree(f"{tmp}/{name}", ignore_errors=True); os.makedirs(d)
    for f in os.listdir(f"{D}/bases/{base}"):
        shutil.copy(f"{D}/bases/{base}/{f}", d)
    if diff:
        subprocess.run(["patch", "-s", "--no-backup-if-mismatch", "-p1", "-d", d], input=diff.encode(), check=True, capture_output=True)
        assert all(f.endswith(".cfg") for f in os.listdir(d))
    bf.init_snapshot(f"{tmp}/{name}", name=name, overwrite=True)


def main():
    rows = [json.loads(l) for l in open(f"{D}/changes.jsonl") if json.loads(l)["main"] == "n_link_maint"]
    bf = Session(host="localhost"); bf.set_network("v3-relabel-linkmaint")
    tmp = tempfile.mkdtemp()
    for base in sorted({r["base"] for r in rows}):
        snap(bf, tmp, base, base)
        oracle3._TABLE_CACHE.clear() if hasattr(oracle3, "_TABLE_CACHE") else None
        for r in [x for x in rows if x["base"] == base]:
            snap(bf, tmp, "c", base, r["diff"])
            lab = oracle3.label(bf, "c", base, r["intent"])
            print(json.dumps({"id": r["id"], "twin": r["twin"], "old": r["oracle"]["severity"], "new": lab["severity"],
                              "flows_lost_count": lab["evidence"]["flows_lost_count"], "example": (lab["evidence"]["flows_lost"] or [None])[0]}), flush=True)
            print(f"{r['id']} {r['twin']}: {r['oracle']['severity']} -> {lab['severity']}", file=sys.stderr, flush=True)
    shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
