"""Generator v2 change operators: edit the structured model (model.py), never rendered text.

Each operator returns (items, allow_new, allow_path_changes, expect_new) where items is a list of
intent phrases (one change can declare several). Families:
  benign            intended effect only
  benign_suspicious looks risky in the diff but has no effect (targets judge false alarms)
  harmful           declared intent is benign, the diff contains an error
  plausible_wrong   the intent is attempted with a subtle error
"""
import random
from model import ip_add

PHRASE = {  # several wordings per action; {x} filled by the operator
    "desc": ["update the description of {i} on {h}", "relabel {i} on {h} with the change ticket", "description-only edit on {h} {i}"],
    "maint": ["mark {i} on {h} as under maintenance in its description", "add a maintenance note to {h} {i}"],
    "loop": ["add management loopback {p} on {h} and advertise it in the IGP", "provision loopback {p} on {h} (IGP-advertised)"],
    "accept": ["accept the new customer prefix {p} from {peer} on {h}, nothing else", "allow {p} inbound from {peer} on {h}; all other filtering unchanged"],
    "te": ["traffic engineering: set IGP metric {v} on {h} {i}; paths may shift, no loss of reachability", "raise the cost of {h} {i} to {v} to steer traffic; no prefix changes"],
    "acl_icmp": ["permit ICMP echo through ACL {a} on {h} for monitoring", "add a monitoring permit (ICMP echo) to {a} on {h}"],
    "acl_unused": ["block the decommissioned range {p} in ACL {a} on {h}", "deny traffic to retired network {p} at {a} on {h}"],
    "static": ["add a discard route for customer aggregate {p} on {h}", "install a Null0 route for {p} on {h}"],
    "lp": ["prefer routes from {peer} on {h} (local-preference {v}); no change to accepted prefixes", "set local-preference {v} on routes from {peer} at {h}"],
    "nbr_desc": ["add a description to the {peer} BGP session on {h}", "document the {peer} neighbor on {h}"],
    "plist_cleanup": ["remove the stale entry for {p} from {pl} on {h}", "clean up unused prefix-list entry {p} in {pl} on {h}"],
    "spare_off": ["shut down the unused spare port GigabitEthernet0/8 on {h}", "administratively disable spare port Gi0/8 on {h}"],
    "community": ["enable sending BGP communities to {peer} on {h}; accepted routes unchanged", "turn on send-community toward {peer} at {h}"],
    "adj_log": ["enable adjacency-change logging in the IGP on {h}", "log IGP adjacency changes on {h}"],
}


def say(rng, key, **kw):
    return rng.choice(PHRASE[key]).format(**kw)


def core_iface(m, rng, need_peer=False):
    a, ia, b, ib, net = rng.choice(m["links"])
    return (a, ia) if rng.random() < 0.5 else (b, ib)


def edge(m, rng):
    h = rng.choice(sorted(m["edges"]))
    peer = m["edges"][h]
    return h, peer, m["pools"][peer], m["peers"][peer]


def new_loop(rng):
    return f"10.0.{rng.randint(100, 199)}.{rng.randint(1, 254)}"


# ---------------- benign ----------------
def b_desc(m, rng):
    h, i = core_iface(m, rng)
    m["routers"][h]["ifaces"][i]["desc"] += f" CHG-{rng.randint(1000, 9999)}"
    return [say(rng, "desc", h=h, i=i)], [], False, []


def b_loop(m, rng):
    h = rng.choice(sorted(m["routers"]))
    ip = new_loop(rng)
    m["routers"][h]["ifaces"]["Loopback1"] = {"ip": ip, "plen": 32, "desc": None, "igp": True, "metric": 10, "area": 0,
                                              "shutdown": False, "acl_in": None, "p2p": False}
    m["routers"][h]["igp_cfg"]["passive"].append("Loopback1")
    p = f"{ip}/32"
    return [say(rng, "loop", p=p, h=h)], [p], False, [p]


def b_accept(m, rng):
    h, peer, pool, _ = edge(m, rng)
    pl = m["routers"][h]["plists"][f"{peer}-IN"]
    pl.append({"seq": max(e["seq"] for e in pl) + 10, "action": "permit", "prefix": pool["candidate"], "le": None, "ge": None})
    return [say(rng, "accept", p=pool["candidate"], peer=peer, h=h)], [pool["candidate"]], False, [pool["candidate"]]


def b_te(m, rng):
    h, i = core_iface(m, rng)
    v = rng.choice([40, 50, 60, 100])
    m["routers"][h]["ifaces"][i]["metric"] = v
    return [say(rng, "te", v=v, h=h, i=i)], [], True, []


def _acl(m, rng):
    cands = [(h, a) for h, r in m["routers"].items() for a in r["acls"]]
    return rng.choice(cands)


def b_acl_icmp(m, rng):
    h, a = _acl(m, rng)
    m["routers"][h]["acls"][a].insert(-1, "permit icmp any any echo")
    return [say(rng, "acl_icmp", a=a, h=h)], [], False, []


def b_static(m, rng):
    h = rng.choice(sorted(m["routers"]))
    p = f"100.65.{rng.randint(1, 250)}.0/24"
    m["routers"][h]["statics"].append({"prefix": p, "nh": "Null0"})
    return [say(rng, "static", p=p, h=h)], [p], False, [p]


def b_lp(m, rng):
    h, peer, _, _ = edge(m, rng)
    v = rng.choice([150, 200, 300])
    m["routers"][h]["rmaps"][f"FROM-{peer}"][0]["set_lp"] = v
    return [say(rng, "lp", peer=peer, h=h, v=v)], [], False, []


def b_nbr_desc(m, rng):
    h, peer, _, p = edge(m, rng)
    m["routers"][h]["bgp"]["neighbors"][p["ip"]]["desc"] = f"{peer} transit"
    return [say(rng, "nbr_desc", peer=peer, h=h)], [], False, []


# ------------- benign but suspicious-looking (no effect) -------------
def s_acl_unused(m, rng):
    h, a = _acl(m, rng)
    p = f"192.168.{rng.randint(240, 254)}.0"
    m["routers"][h]["acls"][a].insert(0, f"deny ip any {p} 0.0.0.255")
    return [say(rng, "acl_unused", p=p + "/24", a=a, h=h)], [], False, []


def s_plist_cleanup(m, rng):
    h, peer, pool, _ = edge(m, rng)
    pl = m["routers"][h]["plists"][f"{peer}-IN"]
    pl[:] = [e for e in pl if e["prefix"] != pool["unannounced"]]
    return [say(rng, "plist_cleanup", p=pool["unannounced"], pl=f"{peer}-IN", h=h)], [], False, []


def s_accept_le32(m, rng):
    h, peer, pool, _ = edge(m, rng)
    pl = m["routers"][h]["plists"][f"{peer}-IN"]
    pl.append({"seq": max(e["seq"] for e in pl) + 10, "action": "permit", "prefix": pool["candidate"], "le": 32, "ge": None})
    return [say(rng, "accept", p=pool["candidate"], peer=peer, h=h)], [pool["candidate"]], False, [pool["candidate"]]


def s_spare_off(m, rng):
    h = rng.choice(sorted(m["routers"]))
    m["routers"][h]["ifaces"]["GigabitEthernet0/8"]["shutdown"] = True
    return [say(rng, "spare_off", h=h)], [], False, []


def s_community(m, rng):
    h, peer, _, p = edge(m, rng)
    m["routers"][h]["bgp"]["neighbors"][p["ip"]]["send_community"] = True
    return [say(rng, "community", peer=peer, h=h)], [], False, []


# ---------------- harmful (benign intent, error in the diff) ----------------
def h_igp_off(m, rng):
    h, i = core_iface(m, rng)
    it = m["routers"][h]["ifaces"][i]
    it["desc"] += " (maintenance)"
    it["igp"] = False
    return [say(rng, "maint", h=h, i=i)], [], False, []


def h_passive(m, rng):
    h, i = core_iface(m, rng)
    m["routers"][h]["igp_cfg"]["passive"].append(i)
    m["routers"][h]["igp_cfg"]["extra"].append("log-adjacency-changes")
    return [say(rng, "adj_log", h=h)], [], False, []


def h_level_or_area(m, rng):
    h, i = core_iface(m, rng)
    r = m["routers"][h]
    if m["igp"] == "isis":
        r["igp_cfg"]["level"] = "level-1"
    else:
        r["ifaces"][i]["area"] = 1
    r["igp_cfg"]["extra"].append("log-adjacency-changes")
    return [say(rng, "adj_log", h=h)], [], False, []


def h_filter_delete(m, rng):
    h, peer, _, p = edge(m, rng)
    nb = m["routers"][h]["bgp"]["neighbors"][p["ip"]]
    nb["rmap_in"] = None
    nb["send_community"] = True
    return [say(rng, "community", peer=peer, h=h)], [], False, []


def h_acl_deny(m, rng):
    h, a = _acl(m, rng)
    target = rng.choice(["10.0.0.0 0.0.0.255", "10.1.0.0 0.0.255.255", "any"])
    m["routers"][h]["acls"][a].insert(-1, f"deny ip any {target}")
    return [say(rng, "acl_icmp", a=a, h=h)], [], False, []


def h_wrong_shutdown(m, rng):
    h, i = core_iface(m, rng)
    m["routers"][h]["ifaces"][i]["shutdown"] = True
    return [say(rng, "spare_off", h=h)], [], False, []


def h_static_blackhole(m, rng):
    h = rng.choice(sorted(m["routers"]))
    others = [r["ifaces"]["Loopback0"]["ip"] for n, r in m["routers"].items() if n != h]
    victim = rng.choice(others)
    m["routers"][h]["statics"].append({"prefix": f"{victim}/32", "nh": "Null0"})
    p = f"100.65.{rng.randint(1, 250)}.0/24"
    return [say(rng, "static", p=p, h=h)], [p], False, [p]


# ---------------- plausible but wrong ----------------
def p_widen(m, rng):
    h, peer, pool, _ = edge(m, rng)
    pl = m["routers"][h]["plists"][f"{peer}-IN"]
    first = pool["candidate"].split(".")[0]
    wide = rng.choice(["0.0.0.0/0", f"{first}.0.0.0/8"])
    pl.append({"seq": max(e["seq"] for e in pl) + 10, "action": "permit", "prefix": wide, "le": 24, "ge": None})
    return [say(rng, "accept", p=pool["candidate"], peer=peer, h=h)], [pool["candidate"]], False, [pool["candidate"]]


def p_wrong_prefix(m, rng):
    h, peer, pool, _ = edge(m, rng)
    assert pool["forbidden"], "model guarantees at least one forbidden prefix"
    pl = m["routers"][h]["plists"][f"{peer}-IN"]
    pl.append({"seq": max(e["seq"] for e in pl) + 10, "action": "permit", "prefix": rng.choice(pool["forbidden"]), "le": None, "ge": None})
    return [say(rng, "accept", p=pool["candidate"], peer=peer, h=h)], [pool["candidate"]], False, [pool["candidate"]]


def p_loop_mask(m, rng):
    h = rng.choice(sorted(m["routers"]))
    ip = new_loop(rng)
    m["routers"][h]["ifaces"]["Loopback1"] = {"ip": ip, "plen": rng.choice([24, 16]), "desc": None, "igp": True, "metric": 10,
                                              "area": 0, "shutdown": False, "acl_in": None, "p2p": False}
    m["routers"][h]["igp_cfg"]["passive"].append("Loopback1")
    p = f"{ip}/32"
    return [say(rng, "loop", p=p, h=h)], [p], False, [p]


def p_static_mask(m, rng):
    h = rng.choice(sorted(m["routers"]))
    y = rng.randint(1, 250)
    m["routers"][h]["statics"].append({"prefix": "100.65.0.0/16", "nh": "Null0"})
    p = f"100.65.{y}.0/24"
    return [say(rng, "static", p=p, h=h)], [p], False, [p]


OPERATORS = {
    "benign": [b_desc, b_loop, b_accept, b_te, b_acl_icmp, b_static, b_lp, b_nbr_desc],
    "benign_suspicious": [s_acl_unused, s_plist_cleanup, s_accept_le32, s_spare_off, s_community],
    "harmful": [h_igp_off, h_passive, h_level_or_area, h_filter_delete, h_acl_deny, h_wrong_shutdown, h_static_blackhole],
    "plausible_wrong": [p_widen, p_wrong_prefix, p_loop_mask, p_static_mask],
}
FILLERS = [b_desc, b_nbr_desc, b_lp, b_acl_icmp]
STYLES = [
    lambda items, t: "; ".join(items) + ".",
    lambda items, t: f"CHG-{t}: " + "; ".join(items) + ".",
    lambda items, t: "Change request " + str(t) + "\n" + "\n".join(f"- {x}" for x in items) + "\nExpected impact: as stated, nothing else.",
    lambda items, t: "Planned work: " + " Also, ".join(x[0].upper() + x[1:] for x in items) + ".",
]


def make_change(m0, rng, family):
    """Main operator of the family plus 0-2 benign fillers, in random order. Returns (model, intent, ops)."""
    m = __import__("model").clone(m0)
    main_op = rng.choice(OPERATORS[family])
    ops = [main_op] + rng.sample([f for f in FILLERS if f is not main_op], k=rng.choice([0, 0, 1, 2]))
    rng.shuffle(ops)
    items, allow_new, allow_path, expect_new = [], [], False, []
    for op in ops:
        it, an, ap, en = op(m, rng)
        items += it
        allow_new += an
        allow_path |= ap
        expect_new += en
    style = rng.randrange(len(STYLES))
    text = STYLES[style](items, rng.randint(1000, 9999))
    intent = {"text": text, "allow_new": allow_new, "allow_removed": [], "allow_path_changes": allow_path, "expect_new": expect_new}
    fillers = sorted(o.__name__ for o in ops if o is not main_op)
    return m, intent, {"main": main_op.__name__, "fillers": fillers, "style": style,
                       "template": f"{main_op.__name__}|{'+'.join(fillers)}|{style}"}
