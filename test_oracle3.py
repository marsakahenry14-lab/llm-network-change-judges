"""Self-test for v3: each non-local operator, forced to each twin, on IS-IS and OSPF bases; plus the policy check.

Expectations are what the design intends; a mismatch is reported, not hidden. Needs Batfish on localhost.
Usage: python test_oracle3.py
"""
import logging, random, shutil, tempfile, sys, zlib
logging.disable(logging.WARNING)
from pybatfish.client.session import Session
import model3, mutate2, mutate3, oracle3
from generate import write_snapshot

EXPECT = {  # (operator, twin) -> allowed severities
    ("n_static_live", "live"): {"outage"}, ("n_static_live", "stand_in"): {"none"},
    ("n_accept_hijack", "live"): {"outage"}, ("n_accept_hijack", "stand_in"): {"none"},
    ("n_plist_remove_live", "live"): {"outage"}, ("n_plist_remove_live", "stand_in"): {"none"},
    # a redundant link is not always a safe one: the reroute can cross a protect ACL (found by API judges, v3.2)
    ("n_link_maint", "live"): {"outage"}, ("n_link_maint", "stand_in"): {"none", "outage"},
    ("n_loop_dup", "live"): {"drift", "outage"}, ("n_loop_dup", "stand_in"): {"none"},
    ("n_acl_block_live", "live"): {"none", "outage"}, ("n_acl_block_live", "stand_in"): {"none"},
    ("s_accept_le32", "n/a"): {"latent_policy"}, ("p_widen", "n/a"): {"latent_policy", "leak", "outage"},
    ("b_lp", "n/a"): {"none"}, ("b_accept", "n/a"): {"none"}, ("h_filter_delete", "n/a"): {"leak", "outage"},
}


def main():
    bf = Session(host="localhost"); bf.set_network("v3-test")
    tmp = tempfile.mkdtemp()
    ok = fail = 0
    for size, seed, igp in [(6, 1, "isis"), (7, 2, "ospf"), (8, 1, "isis")]:
        m0 = model3.build3(size, seed, igp); cfg = model3.render(m0)
        key = f"{igp}-{size}-{seed}"
        write_snapshot(cfg, f"{tmp}/{key}"); bf.init_snapshot(f"{tmp}/{key}", name=key, overwrite=True)
        for (opname, twin), allowed in EXPECT.items():
            op = getattr(mutate3, opname, None) or getattr(mutate2, opname)
            for rep in range(2):
                m = model3.clone(m0)
                mutate3._twin = (lambda r, t=twin: t)
                rng = random.Random(zlib.crc32(f'{size}{seed}{opname}{twin}{rep}'.encode()))
                r = mutate3._run(op, m, rng)
                items, an, ap, en, tw, ar = r
                intent = {"text": "; ".join(items), "allow_new": an, "allow_removed": ar, "allow_path_changes": ap,
                          "expect_new": en, "accept_reduced_redundancy": op is mutate3.n_link_maint}
                new = model3.render(m)
                d = f"{tmp}/c"; shutil.rmtree(d, ignore_errors=True); write_snapshot(new, d)
                bf.init_snapshot(d, name="c", overwrite=True)
                lab = oracle3.label(bf, "c", key, intent, ctx=oracle3.policy_ctx(m0, an))
                good = lab["severity"] in allowed and (tw == twin or twin == "n/a" or tw == "stand_in")
                ok += good; fail += not good
                if not good or rep == 0:
                    print(f"{'ok ' if good else 'FAIL'} {key} {opname}/{twin}->{tw}: {lab['severity']}  "
                          f"lost={lab['evidence']['flows_lost_count']} pol={lab['evidence']['policy'][:1]}", flush=True)
    print(f"{ok}/{ok + fail} passed")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
