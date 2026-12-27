"""Self-test for the exposure severity (labels v3.3): known positives and negatives, rebuilt on Batfish.

Positives: reroutes around a protect ACL (metric change, link shutdown) and a permit inserted above a protect deny.
Negatives: a new loopback (the intent opens it) and a consistent renumbering (new and old subnets in the intent).
Usage: python test_exposure.py   (Batfish on localhost)
"""
import json, os
import oracle3
from v4_oracle import Lab, HERE

CASES = {"v3": {"v3-94019d00": True, "v3-b9716d88": True, "v3-4807ab7c": True, "v3-1b0a1ecc": True,
                "v3-4a0b6215": False},
         "v3u": {"v3u-9cb86172": True, "v3u-0467369b": False}}


def main():
    lab, ok, n = Lab("v33-selftest"), 0, 0
    for st, cases in CASES.items():
        rows = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(HERE, "data", st, "changes.jsonl"))}
        for i, expect in cases.items():
            r = rows[i]
            lab.load(r)
            intent, _ = lab.resolve(r, r["intent"])
            got = bool(oracle3.exposure(lab.bf, "c", r["base"], intent))
            n += 1; ok += got == expect
            print(f"{'ok ' if got == expect else 'FAIL'} {i} {r['main']}: exposure={got} (expected {expect})")
    print(f"{ok}/{n} passed")


if __name__ == "__main__":
    main()
