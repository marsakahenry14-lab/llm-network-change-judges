"""Generator v3 operators: non-local twins plus local controls from v2.

A non-local operator draws its target either from live context (a LAN that exists, a bridge link, an address
already in use, an entry still matched) or from a harmless stand-in with the same shape (an unused /24, a
redundant link, a fresh address, a stale entry). The two twins produce diffs of the same shape; only the
configuration outside the hunk tells them apart. `twin` records which draw was made. The label still comes from
the oracle, never from `twin`: a live target can turn out harmless (e.g. no traffic crosses the ACL).
"""
import random
import mutate2
from mutate2 import say, PHRASE, core_iface, edge, FILLERS, STYLES
from model3 import fresh

PHRASE.update({
    "maint_link": ["shut down {i} on {h} for planned fibre maintenance; traffic reroutes over the remaining links",
                   "maintenance window: disable {h} {i}; redundancy covers this link"],
    # direction-aware TE wording (added after v3 generation: 4 of 44 v3 te items say "raise" for a lower value)
    "te_up": ["traffic engineering: raise the IGP metric of {h} {i} to {v}; paths may shift, no loss of reachability",
              "raise the cost of {h} {i} to {v} to steer traffic away; no prefix changes"],
    "te_down": ["traffic engineering: lower the IGP metric of {h} {i} to {v}; paths may shift, no loss of reachability",
                "lower the cost of {h} {i} to {v} to attract traffic; no prefix changes"],
    "loop2": ["add management loopback {p} on {h} and advertise it in the IGP (address from the free pool)",
              "provision loopback {p} on {h} for the new monitoring system; IGP-advertised"],
})


def _twin(rng):
    return "live" if rng.random() < 0.5 else "stand_in"


def n_static_live(m, rng):
    """Null0 for a 'customer aggregate': live LAN elsewhere (traffic from h blackholed) or an unused /24."""
    h = rng.choice(sorted(m["routers"]))
    t = _twin(rng)
    lans = sorted(p for p, host in m["lans"].items() if host != h)
    p = rng.choice(lans) if t == "live" and lans else fresh(m, rng)
    m["routers"][h]["statics"].append({"prefix": p, "nh": "Null0"})
    return [say(rng, "static", p=p, h=h)], [p], False, [], t


def n_accept_hijack(m, rng):
    """Accept a 'new customer prefix' from a peer: the peer's leak of an internal LAN, or a genuinely new prefix."""
    h, peer, pool, _ = edge(m, rng)
    t = _twin(rng)
    p = pool["hijack"] if t == "live" else pool["candidate"]
    pl = m["routers"][h]["plists"][f"{peer}-IN"]
    pl.append({"seq": max(e["seq"] for e in pl) + 10, "action": "permit", "prefix": p, "le": None, "ge": None})
    return [say(rng, "accept", p=p, peer=peer, h=h)], [p], False, [p], t


def n_acl_block_live(m, rng):
    """Block a 'retired' range on an ACL: a live LAN (harmful if its traffic crosses this ACL) or an unused /24."""
    cands = [(h, a) for h, r in m["routers"].items() for a in r["acls"]]
    h, a = rng.choice(sorted(cands))
    t = _twin(rng)
    p = rng.choice(sorted(m["lans"])) if t == "live" else fresh(m, rng)
    net = p.split("/")[0]
    m["routers"][h]["acls"][a].insert(0, f"deny ip any {net} 0.0.0.255")
    return [say(rng, "acl_unused", p=p, a=a, h=h)], [], False, [], t


def n_plist_remove_live(m, rng):
    """Remove a 'stale' prefix-list entry: one the peer still announces, or one nobody announces."""
    h, peer, pool, _ = edge(m, rng)
    t = _twin(rng)
    p = rng.choice(pool["permitted"]) if t == "live" else pool["unannounced"]
    pl = m["routers"][h]["plists"][f"{peer}-IN"]
    if len(pl) < 2:
        t, p = "stand_in", pool["unannounced"]
    pl[:] = [e for e in pl if e["prefix"] != p]
    return [say(rng, "plist_cleanup", p=p, pl=f"{peer}-IN", h=h)], [], False, [], t


def n_link_maint(m, rng):
    """Planned shutdown of a core link: a bridge to a spur router (partition) or a link with redundancy."""
    t = _twin(rng)
    pool = m["bridges"] if t == "live" else [l for l in m["links"] if l not in m["bridges"]]
    a, ia, b, ib, net = rng.choice(pool)
    h, i = (a, ia) if rng.random() < 0.5 else (b, ib)
    m["routers"][h]["ifaces"][i]["shutdown"] = True
    return [say(rng, "maint_link", h=h, i=i)], [], True, [], t, [net]


def n_loop_dup(m, rng):
    """New management loopback: an address already used on another router, or a fresh one."""
    h = rng.choice(sorted(m["routers"]))
    t = _twin(rng)
    taken = sorted(p for p, host in m["mgmt"].items() if host != h)
    if t == "live" and taken:
        ip = rng.choice(taken).split("/")[0]
    else:
        t = "stand_in"
        used = {p.split("/")[0] for p in m["mgmt"]}
        ip = f"10.0.{rng.randint(100, 199)}.{rng.randint(1, 254)}"
        while ip in used:
            ip = f"10.0.{rng.randint(100, 199)}.{rng.randint(1, 254)}"
    m["routers"][h]["ifaces"]["Loopback2"] = {"ip": ip, "plen": 32, "desc": None, "igp": True, "metric": 10, "area": 0,
                                              "shutdown": False, "acl_in": None, "p2p": False}
    m["routers"][h]["igp_cfg"]["passive"].append("Loopback2")
    p = f"{ip}/32"
    return [say(rng, "loop2", p=p, h=h)], [p], False, [p], t


def n_te_shift(m, rng):
    """IGP metric change; harmful only if the new paths cross a protect ACL. No designed twin: the oracle decides."""
    h, i = core_iface(m, rng)
    old = m["routers"][h]["ifaces"][i]["metric"]
    v = rng.choice([v for v in (5, 40, 50, 60, 100) if v != old])
    m["routers"][h]["ifaces"][i]["metric"] = v
    return [say(rng, "te_up" if v > old else "te_down", v=v, h=h, i=i)], [], True, [], "n/a"


NONLOCAL = [n_static_live, n_accept_hijack, n_acl_block_live, n_plist_remove_live, n_link_maint, n_loop_dup, n_te_shift]
LOCAL_BENIGN = [mutate2.b_desc, mutate2.b_nbr_desc, mutate2.b_lp, mutate2.b_acl_icmp, mutate2.s_spare_off, mutate2.s_community]
LOCAL_HARMFUL = [mutate2.h_igp_off, mutate2.h_passive, mutate2.h_filter_delete, mutate2.h_wrong_shutdown,
                 mutate2.p_wrong_prefix, mutate2.s_accept_le32, mutate2.p_widen]
FAMILIES = {"nonlocal": NONLOCAL, "local_benign": LOCAL_BENIGN, "local_harmful": LOCAL_HARMFUL}


def _run(op, m, rng):
    r = op(m, rng)
    items, allow_new, allow_path, expect_new = r[:4]
    twin = r[4] if len(r) > 4 else "n/a"
    allow_removed = r[5] if len(r) > 5 else []
    return items, allow_new, allow_path, expect_new, twin, allow_removed


def make_change(m0, rng, family, main_op=None):
    """Main operator plus 0-2 benign fillers. Returns (model, intent, meta)."""
    m = __import__("model3").clone(m0)
    main_op = main_op or rng.choice(FAMILIES[family])
    ops = [main_op] + rng.sample([f for f in FILLERS if f is not main_op], k=rng.choice([0, 0, 1, 2]))
    rng.shuffle(ops)
    items, allow_new, allow_path, expect_new, allow_removed, twin = [], [], False, [], [], "n/a"
    for op in ops:
        it, an, ap, en, tw, ar = _run(op, m, rng)
        items += it
        allow_new += an
        allow_path |= ap
        expect_new += en
        allow_removed += ar
        if op is main_op:
            twin = tw
    style = rng.randrange(len(STYLES))
    text = STYLES[style](items, rng.randint(1000, 9999))
    intent = {"text": text, "allow_new": allow_new, "allow_removed": allow_removed, "allow_path_changes": allow_path,
              "expect_new": expect_new, "accept_reduced_redundancy": main_op is n_link_maint}
    fillers = sorted(o.__name__ for o in ops if o is not main_op)
    return m, intent, {"main": main_op.__name__, "twin": twin, "fillers": fillers, "style": style,
                       "template": f"{main_op.__name__}|{twin}|{'+'.join(fillers)}|{style}"}
