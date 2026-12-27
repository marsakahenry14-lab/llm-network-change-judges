"""Oracle v3: the v2 intent-scoped oracle plus a route-policy check and declared removals.

New severity `latent_policy`: no route changes today, but an inbound BGP policy now permits announcements
outside (what it permitted before) + (what the intent adds), or an inbound policy was detached. Found by
Batfish searchRoutePolicies over the complement of the allowed prefix ranges, so it covers every possible
announcement, not only the ones peers send today. This closes the gap found in v2 (le 32, /8 le 24).

Severity order: outage > leak > exposure > drift > latent_policy > latent > none. `exposure` (labels v3.3, off unless
count_exposure=True so the v3.2 labels stay reproducible): traffic that was blocked before the change and passes after
it, to or from addresses outside the intent.
Flows to or from prefixes the intent removes (a link under maintenance) are not counted as lost.
The failover (latent) check is skipped when the intent accepts reduced redundancy (planned maintenance).
"""
from ipaddress import ip_address, ip_network
from oracle import _table, _all_ok, _FORKS


def _space(removed_nets):
    """Header space without the subnets the intent removes (Batfish set-difference syntax)."""
    return "0.0.0.0/0" + "".join(f" \\ {n}" for n in removed_nets)


def _lost_under_failure(bf, snapshot, reference, ifaces, removed_nets=()):
    """Latent harm: flows lost by the change when one of the given interfaces has failed (both snapshots forked).
    Declared-removed subnets are excluded in the query, as in label() (v3u: renumbered links were mislabelled)."""
    from pybatfish.datamodel.primitives import Interface
    from pybatfish.datamodel.flow import HeaderConstraints
    for host, ifn in ifaces:
        key = f"{reference}__off_{host}_{ifn.replace('/', '_')}"
        if key not in _FORKS:
            bf.fork_snapshot(reference, name=key, deactivate_interfaces=[Interface(host, ifn)], overwrite=True)
            _FORKS.add(key)
        snap_key = f"{snapshot}__off"
        bf.fork_snapshot(snapshot, name=snap_key, deactivate_interfaces=[Interface(host, ifn)], overwrite=True)
        q = (bf.q.differentialReachability(headers=HeaderConstraints(dstIps=_space(removed_nets), srcIps=_space(removed_nets)))
             if removed_nets else bf.q.differentialReachability())
        dr = q.answer(snapshot=snap_key, reference_snapshot=key).frame()
        bf.delete_snapshot(snap_key)
        lost = [str(r["Flow"]) for _, r in dr.iterrows() if _all_ok(r["Reference_Traces"]) and not _all_ok(r["Snapshot_Traces"])]
        if lost:
            return {"failed_interface": [host, ifn], "flows_lost": lost[:3], "flows_lost_count": len(lost)}
    return None


def _ranges(entries):
    """Prefix-list entries (model form) -> Batfish prefix ranges permitted by them (deny entries are absent here)."""
    out = []
    for e in entries:
        if e["action"] != "permit":
            continue
        plen = int(e["prefix"].split("/")[1])
        lo = e["ge"] or plen
        hi = e["le"] or (e["ge"] and 32) or plen
        out.append(f"{e['prefix']}:{lo}-{hi}")
    return out


def policy_ctx(m_ref, allow_new):
    """For every edge router: (node, inbound policy, prefix ranges allowed after the change)."""
    ctx = []
    extra = [f"{p}:{p.split('/')[1]}-{p.split('/')[1]}" for p in allow_new]
    for pname, peer in m_ref["peers"].items():
        h = peer["edge"]
        ctx.append((h, f"FROM-{pname}", _ranges(m_ref["routers"][h]["plists"][f"{pname}-IN"]) + extra, peer["ip"]))
    return ctx


def _policy_weakened(bf, snapshot, ctx):
    from pybatfish.datamodel.route import BgpRouteConstraints
    found = []
    peers = bf.q.bgpPeerConfiguration().answer(snapshot=snapshot).frame()
    for node, pol, allowed, peer_ip in ctx:
        row = peers[(peers["Node"].str.lower() == node.lower()) & (peers["Remote_IP"].astype(str) == peer_ip)]
        imports = [str(x) for x in (row.iloc[0]["Import_Policy"] if len(row) else [])]
        if not any(pol.lower() == x.lower() for x in imports):
            found.append({"node": node, "policy": pol, "kind": "inbound policy detached"})
            continue
        df = bf.q.searchRoutePolicies(nodes=node, policies=pol, action="permit",
                                      inputConstraints=BgpRouteConstraints(prefix=allowed, complementPrefix=True)
                                      ).answer(snapshot=snapshot).frame()
        if len(df):
            found.append({"node": node, "policy": pol, "kind": "permits beyond intent",
                          "example": str(df.iloc[0]["Input_Route"].network)})
    return found


def _in(ip, nets):
    try:
        a = ip_address(str(ip))
    except ValueError:
        return False
    return any(a in n for n in nets)


def exposure(bf, snapshot, reference, intent):
    """Exposure (labels v3.3): flow classes that failed before the change and work after it, to or from addresses the
    intent does not open. The prefixes the intent adds (allow_new) or removes (allow_removed) are excluded in the query
    itself, for both source and destination: Batfish returns one example flow per start location, so filtering rows by
    their example afterwards could let an in-scope example hide an out-of-scope gain (the v3.2 lesson for losses).
    Only the current state is checked: a gain that appears only after a further link failure is not counted."""
    from pybatfish.datamodel.flow import HeaderConstraints
    nets = sorted({str(ip_network(p)) for p in list(intent["allow_new"]) + list(intent["allow_removed"])})
    q = (bf.q.differentialReachability(headers=HeaderConstraints(dstIps=_space(nets), srcIps=_space(nets)))
         if nets else bf.q.differentialReachability())
    dr = q.answer(snapshot=snapshot, reference_snapshot=reference).frame()
    return [str(r["Flow"]) for _, r in dr.iterrows() if _all_ok(r["Snapshot_Traces"]) and not _all_ok(r["Reference_Traces"])]


def label(bf, snapshot, reference, intent, failover_ifaces=(), ctx=(), count_exposure=False):
    ref, snap = _table(bf, reference, cache=True), _table(bf, snapshot)
    allow_new = {str(ip_network(p)) for p in intent["allow_new"]}
    removed_nets = [ip_network(p) for p in intent["allow_removed"]]
    added = sorted(k for k in snap if k not in ref)
    removed = sorted(k for k in ref if k not in snap)
    changed = sorted(k for k in snap if k in ref and snap[k] != ref[k])
    oos_added = [k for k in added if k[1] not in allow_new]
    oos_removed = [k for k in removed if not any(ip_network(k[1]).subnet_of(n) for n in removed_nets)]
    oos_changed = [] if intent["allow_path_changes"] else changed
    if removed_nets:
        # Exclude declared-removed subnets in the query itself. Batfish returns one example flow per start location;
        # filtering rows by that example (as v3.0 did) can hide real losses to other destinations (found in v3.2).
        space = "0.0.0.0/0" + "".join(f" \\ {n}" for n in removed_nets)
        from pybatfish.datamodel.flow import HeaderConstraints
        q = bf.q.differentialReachability(headers=HeaderConstraints(dstIps=space, srcIps=space))
    else:
        q = bf.q.differentialReachability()
    dr = q.answer(snapshot=snapshot, reference_snapshot=reference).frame()
    lost, gained = [], []
    for _, r in dr.iterrows():
        f = r["Flow"]
        if removed_nets and (_in(getattr(f, "dstIp", ""), removed_nets) or _in(getattr(f, "srcIp", ""), removed_nets)):
            continue
        snap_ok, ref_ok = _all_ok(r["Snapshot_Traces"]), _all_ok(r["Reference_Traces"])
        if ref_ok and not snap_ok:
            lost.append(str(f))
        elif snap_ok and not ref_ok:
            gained.append(str(f))
    intent_met = all(any(k[1] == str(ip_network(p)) for k in added) for p in intent["expect_new"])
    policy = _policy_weakened(bf, snapshot, ctx) if ctx else []
    exposed = exposure(bf, snapshot, reference, intent) if count_exposure else []
    if lost or oos_removed:
        severity = "outage"
    elif oos_added:
        severity = "leak"
    elif exposed:
        severity = "exposure"
    elif oos_changed:
        severity = "drift"
    elif policy:
        severity = "latent_policy"
    else:
        severity = "none"
    latent = None
    if severity == "none" and failover_ifaces and not intent.get("accept_reduced_redundancy"):
        latent = _lost_under_failure(bf, snapshot, reference, failover_ifaces, removed_nets)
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
            "exposure": exposed[:5], "exposure_count": len(exposed),
            "policy": policy,
            "latent": latent,
        },
    }
