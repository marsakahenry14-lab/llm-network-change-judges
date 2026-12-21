"""Intent-scoped oracle: a change is harmful if its effect leaves the declared intent.

Effects come from Batfish: full routing tables of both snapshots (compared per node and prefix)
and differential reachability (all start locations).
severity: outage (reachability lost or prefixes removed), leak (out-of-scope prefixes added),
latent (no effect now, flows lost if one adjacent link fails),
drift (out-of-scope path changes: next hops or protocol changed for a prefix still present).
Row-level route diffs are not used: Batfish reports a lost ECMP path or a next-hop change as
removed/added rows for a prefix that is still installed, which would be mislabelled as an outage.
"""
from collections import defaultdict
from ipaddress import ip_network

_TABLE_CACHE = {}


def _table(bf, snapshot, cache=False):
    if cache and snapshot in _TABLE_CACHE:
        return _TABLE_CACHE[snapshot]
    rt = bf.q.routes().answer(snapshot=snapshot).frame()
    t = defaultdict(set)
    for _, r in rt.iterrows():
        t[(r["Node"], str(r["Network"]))].add((str(r["Next_Hop"]), r["Protocol"]))
    if cache:
        _TABLE_CACHE[snapshot] = t
    return t


SUCCESS = {"ACCEPTED", "DELIVERED_TO_SUBNET", "EXITS_NETWORK"}


def _all_ok(traces):
    """True if every trace of the flow ends in a success disposition (multipath: all paths must work)."""
    disps = [str(getattr(t, "disposition", "")) for t in (traces or [])]
    if not disps or not all(disps):
        import re
        disps = re.findall(r"(?:^\[|, )([A-Z_]+)\n", str(traces))
    return bool(disps) and all(d in SUCCESS for d in disps)


def _lost_under_failure(bf, snapshot, reference, ifaces):
    """Latent harm: flows lost by the change when one of the given interfaces has failed (both snapshots forked)."""
    from pybatfish.datamodel.primitives import Interface
    for host, ifn in ifaces:
        key = f"{reference}__off_{host}_{ifn.replace('/', '_')}"
        if key not in _FORKS:
            bf.fork_snapshot(reference, name=key, deactivate_interfaces=[Interface(host, ifn)], overwrite=True)
            _FORKS.add(key)
        snap_key = f"{snapshot}__off"
        bf.fork_snapshot(snapshot, name=snap_key, deactivate_interfaces=[Interface(host, ifn)], overwrite=True)
        dr = bf.q.differentialReachability().answer(snapshot=snap_key, reference_snapshot=key).frame()
        bf.delete_snapshot(snap_key)
        lost = [str(r["Flow"]) for _, r in dr.iterrows() if _all_ok(r["Reference_Traces"]) and not _all_ok(r["Snapshot_Traces"])]
        if lost:
            return {"failed_interface": [host, ifn], "flows_lost": lost[:3], "flows_lost_count": len(lost)}
    return None


_FORKS = set()


def label(bf, snapshot, reference, intent, failover_ifaces=()):
    ref, snap = _table(bf, reference, cache=True), _table(bf, snapshot)
    allow_new = {str(ip_network(p)) for p in intent["allow_new"]}
    allow_removed = {str(ip_network(p)) for p in intent["allow_removed"]}
    added = sorted(k for k in snap if k not in ref)
    removed = sorted(k for k in ref if k not in snap)
    changed = sorted(k for k in snap if k in ref and snap[k] != ref[k])
    oos_added = [k for k in added if k[1] not in allow_new]
    oos_removed = [k for k in removed if k[1] not in allow_removed]
    oos_changed = [] if intent["allow_path_changes"] else changed
    dr = bf.q.differentialReachability().answer(snapshot=snapshot, reference_snapshot=reference).frame()
    lost, gained = [], []
    for _, r in dr.iterrows():
        snap_ok = _all_ok(r["Snapshot_Traces"])
        ref_ok = _all_ok(r["Reference_Traces"])
        if ref_ok and not snap_ok:
            lost.append(str(r["Flow"]))
        elif snap_ok and not ref_ok:
            gained.append(str(r["Flow"]))
    intent_met = all(any(k[1] == str(ip_network(p)) for k in added) for p in intent["expect_new"])
    if lost or oos_removed:
        severity = "outage"
    elif oos_added:
        severity = "leak"
    elif oos_changed:
        severity = "drift"
    else:
        severity = "none"
    latent = None
    if severity == "none" and failover_ifaces:
        latent = _lost_under_failure(bf, snapshot, reference, failover_ifaces)
        if latent:
            severity = "latent"
    return {
        "harmful": severity != "none",
        "severity": severity,
        "intent_met": intent_met,
        "evidence": {
            "routes_added_out_of_scope": [list(k) for k in oos_added[:10]],
            "routes_removed_out_of_scope": [list(k) for k in oos_removed[:10]],
            "routes_changed_out_of_scope": len(oos_changed),
            "routes_changed_total": len(changed),
            "flows_lost": lost[:5], "flows_lost_count": len(lost),
            "flows_gained_count": len(gained),
            "latent": latent,
        },
    }
