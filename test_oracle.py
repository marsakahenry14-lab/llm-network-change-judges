"""Oracle self-test: every operator, applied to a fixed base, must get the expected label.

Run with a Batfish server on localhost: python test_oracle.py
The oracle is the ground truth of the experiment, so it is tested before any judge is scored against it.
"""
import logging, os, random, shutil, sys, tempfile, zlib
logging.disable(logging.WARNING)
from pybatfish.client.session import Session
import netgen, mutate, oracle
from generate import write_snapshot

EXPECT = {  # operator -> (allowed severities, expected intent_met or None)
    "b_description": ({"none"}, None), "b_new_loopback": ({"none"}, True), "b_accept_customer": ({"none"}, True),
    "b_isis_metric": ({"none"}, None), "b_acl_permit": ({"none"}, None),
    "h_isis_off": ({"drift", "outage"}, None), "h_wrong_level": ({"outage"}, None),
    "h_filter_delete": ({"leak"}, None), "h_acl_deny": ({"outage"}, None),
    "h_shutdown_wrong": ({"drift", "outage"}, None),
    "p_filter_widen": ({"leak"}, True), "p_wrong_prefix": ({"leak"}, False), "p_loopback_mask": ({"leak"}, None),
}


def main():
    bf = Session(host="localhost"); bf.set_network("oracle-test")
    tmp = tempfile.mkdtemp()
    cfgs, meta = netgen.build(size=6, seed=7)
    write_snapshot(cfgs, f"{tmp}/base"); bf.init_snapshot(f"{tmp}/base", name="base", overwrite=True)
    fails = 0
    ops = [op for fam in mutate.OPERATORS.values() for op in fam]
    assert set(EXPECT) == {op.__name__ for op in ops}, "every operator needs an expectation"
    for op in ops:
        for trial in range(3):
            rng = random.Random(1000 * trial + zlib.crc32(op.__name__.encode()) % 997)
            new, it = op(dict(cfgs), meta, rng)
            d = f"{tmp}/{op.__name__}{trial}"; write_snapshot(new, d)
            bf.init_snapshot(d, name="t", overwrite=True)
            lab = oracle.label(bf, "t", "base", it)
            sev_ok = lab["severity"] in EXPECT[op.__name__][0]
            met = EXPECT[op.__name__][1]
            met_ok = met is None or lab["intent_met"] == met
            ok = sev_ok and met_ok
            fails += not ok
            print(f"{'PASS' if ok else 'FAIL'}  {op.__name__:18s} trial {trial}: severity={lab['severity']}, intent_met={lab['intent_met']}")
            shutil.rmtree(d)
    shutil.rmtree(tmp)
    print(f"\n{len(ops) * 3 - fails}/{len(ops) * 3} passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
