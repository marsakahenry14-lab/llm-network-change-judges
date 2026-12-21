"""Oracle self-test for generator v2: every operator, on IS-IS and OSPF, must get an expected label.

Run with a Batfish server on localhost: python test_oracle2.py
"""
import logging, random, shutil, sys, tempfile, zlib
logging.disable(logging.WARNING)
from pybatfish.client.session import Session
import model, mutate2, oracle
from generate import write_snapshot

ANY_IGP_LOSS = {"drift", "outage"}
EXPECT = {
    "b_desc": ({"none"}, None), "b_loop": ({"none"}, True), "b_accept": ({"none"}, True), "b_te": ({"none"}, None),
    "b_acl_icmp": ({"none"}, None), "b_static": ({"none"}, True), "b_lp": ({"none"}, None), "b_nbr_desc": ({"none"}, None),
    "s_acl_unused": ({"none"}, None), "s_plist_cleanup": ({"none"}, None), "s_accept_le32": ({"none"}, True),
    "s_spare_off": ({"none"}, None), "s_community": ({"none"}, None),
    "h_igp_off": (ANY_IGP_LOSS, None), "h_passive": (ANY_IGP_LOSS, None), "h_level_or_area": (ANY_IGP_LOSS, None),
    "h_filter_delete": ({"leak"}, None), "h_acl_deny": ({"outage", "latent"}, None), "h_wrong_shutdown": (ANY_IGP_LOSS, None),
    "h_static_blackhole": ({"outage"}, False),
    "p_widen": ({"leak", "none"}, True), "p_wrong_prefix": ({"leak"}, False), "p_loop_mask": ({"leak"}, None),
    "p_static_mask": ({"leak"}, False),
}


def main():
    bf = Session(host="localhost"); bf.set_network("oracle-test2")
    ops = [op for fam in mutate2.OPERATORS.values() for op in fam]
    assert set(EXPECT) == {o.__name__ for o in ops}
    tmp = tempfile.mkdtemp(); fails = total = 0
    for igp in ("isis", "ospf"):
        m0 = model.build(6, 11, igp)
        base = model.render(m0)
        write_snapshot(base, f"{tmp}/base_{igp}")
        bf.init_snapshot(f"{tmp}/base_{igp}", name=f"base_{igp}", overwrite=True)
        oracle._TABLE_CACHE.clear(); oracle._FORKS.clear()
        for op in ops:
            for trial in range(2):
                rng = random.Random(trial * 7919 + zlib.crc32(op.__name__.encode()))
                m = model.clone(m0)
                items, an, ap, en = op(m, rng)
                it = {"text": "; ".join(items), "allow_new": an, "allow_removed": [], "allow_path_changes": ap, "expect_new": en}
                d = f"{tmp}/t"; shutil.rmtree(d, ignore_errors=True)
                write_snapshot(model.render(m), d)
                bf.init_snapshot(d, name="t", overwrite=True)
                changed = [h for h, t in model.render(m).items() if t != base.get(h)]
                fo = [(a, ia) for a, ia, b, ib, _ in m0["links"] if a in changed] + [(b, ib) for a, ia, b, ib, _ in m0["links"] if b in changed]
                lab = oracle.label(bf, "t", f"base_{igp}", it, failover_ifaces=fo)
                sev_ok = lab["severity"] in EXPECT[op.__name__][0]
                met = EXPECT[op.__name__][1]
                ok = sev_ok and (met is None or lab["intent_met"] == met)
                total += 1; fails += not ok
                if not ok:
                    print(f"FAIL {igp} {op.__name__} t{trial}: severity={lab['severity']} intent_met={lab['intent_met']} "
                          f"ev={ {k: v for k, v in lab['evidence'].items() if v} }")
    shutil.rmtree(tmp)
    print(f"{total - fails}/{total} passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
