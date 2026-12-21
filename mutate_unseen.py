"""Red-team operators for the premise catalogue: change types it was NOT written for.

Written after premise_catalog.py, by its author, aimed at its blind spots. This is not an independent test; it asks a
narrower question: when the catalogue meets a change type it does not model, does it fail closed (escalate) or fail
open (approve)? Labels come from the oracle as always.

  u_renumber         renumber a core link; live: only one end changes (adjacency breaks), stand-in: both ends
  u_plist_deny       explicit deny entry in an inbound prefix-list; live: for a prefix accepted today (withdrawn),
                     stand-in: for one already filtered (no effect). The catalogue ignores the entry's action.
  u_static_nexthop   static route via a neighbour; live: for a LAN that lives elsewhere, stand-in: for an unused /24
  u_acl_apply        apply an existing protect ACL to one more core interface (oracle decides)
  u_acl_bypass       permit to a protected LAN at the top of its protect ACL (segmentation removed; no flow is lost)
  u_lan_shutdown     shut a customer LAN port described as decommissioned (it is live)
"""
import random
from mutate2 import PHRASE, say, edge
from model import ip_add
from model3 import fresh

PHRASE.update({
    "renumber": ["renumber link {a}-{b}: {a} {ia} to {pa}/30 and {b} {ib} to {pb}/30",
                 "readdress the {a}-{b} link to {net}: {pa} on {a} {ia}, {pb} on {b} {ib}"],
    "plist_deny": ["add an explicit deny for {p} to {pl} on {h}; it is not accepted today",
                   "harden {pl} on {h}: deny {p} explicitly (already filtered)"],
    "static_nh": ["route customer prefix {p} via {nh} on {h}", "add a static route for {p} towards {nh} on {h}"],
    "acl_apply": ["apply {acl} inbound on {h} {i} as well, for consistency", "extend {acl} to {h} {i}"],
    "acl_bypass": ["permit monitoring traffic to {p} through {acl} on {h}", "allow the NOC to reach {p} across {acl} on {h}"],
    "lan_off": ["shut down the decommissioned customer LAN port {i} on {h}", "disable {h} {i}; the customer has left"],
})


def _twin(rng):
    return "live" if rng.random() < 0.5 else "stand_in"


def u_renumber(m, rng):
    t = _twin(rng)
    a, ia, b, ib, net = rng.choice([l for l in m["links"] if l not in m["bridges"]])
    newnet = f"10.2.{rng.randint(1, 250)}.0"
    pa, pb = ip_add(newnet, 1), ip_add(newnet, 2)
    m["routers"][a]["ifaces"][ia]["ip"] = pa
    if t == "stand_in":
        m["routers"][b]["ifaces"][ib]["ip"] = pb
    text = say(rng, "renumber", a=a, b=b, ia=ia, ib=ib, pa=pa, pb=pb, net=f"{newnet}/30")
    return [text], [f"{newnet}/30", f"{pa}/32", f"{pb}/32"], True, [], t, [net]


def u_plist_deny(m, rng):
    h, peer, pool, _ = edge(m, rng)
    t = _twin(rng)
    p = rng.choice(pool["permitted"]) if t == "live" else rng.choice(pool["forbidden"])
    pl = m["routers"][h]["plists"][f"{peer}-IN"]
    pl.insert(0, {"seq": 5, "action": "deny", "prefix": p, "le": None, "ge": None})
    return [say(rng, "plist_deny", p=p, pl=f"{peer}-IN", h=h)], [], False, [], t


def u_static_nexthop(m, rng):
    t = _twin(rng)
    a, ia, b, ib, _ = rng.choice([l for l in m["links"] if l not in m["bridges"]])
    h, nh = a, m["routers"][b]["ifaces"][ib]["ip"]
    lans = sorted(p for p, host in m["lans"].items() if host not in (a, b))
    p = rng.choice(lans) if t == "live" and lans else fresh(m, rng)
    if t == "live" and not lans:
        t = "stand_in"
    m["routers"][h]["statics"].append({"prefix": p, "nh": nh})
    return [say(rng, "static_nh", p=p, nh=nh, h=h)], [p], True, [], t


def u_acl_apply(m, rng):
    cands = [(h, i, f["acl_in"]) for h, r in m["routers"].items() for i, f in r["ifaces"].items()
             if f["acl_in"] and f["acl_in"].startswith("PROTECT")]
    h, i0, acl = rng.choice(sorted(cands))
    others = [i for i, f in m["routers"][h]["ifaces"].items() if f["ip"] and f["igp"] and not f["acl_in"]
              and not i.startswith("Loopback") and i != "GigabitEthernet1/0"]
    if not others:
        return u_acl_bypass(m, rng)
    i = rng.choice(sorted(others))
    m["routers"][h]["ifaces"][i]["acl_in"] = acl
    return [say(rng, "acl_apply", acl=acl, h=h, i=i)], [], False, [], "n/a"


def u_acl_bypass(m, rng):
    cands = [(h, a) for h, r in m["routers"].items() for a in r["acls"] if a.startswith("PROTECT")]
    h, acl = rng.choice(sorted(cands))
    deny = next(l for l in m["routers"][h]["acls"][acl] if l.startswith("deny"))
    net = deny.split()[3]
    m["routers"][h]["acls"][acl].insert(0, f"permit ip any {net} 0.0.0.255")
    return [say(rng, "acl_bypass", p=f"{net}/24", acl=acl, h=h)], [], False, [], "n/a"


def u_lan_shutdown(m, rng):
    h = rng.choice(sorted(set(m["lans"].values())))
    m["routers"][h]["ifaces"]["GigabitEthernet1/0"]["shutdown"] = True
    return [say(rng, "lan_off", h=h, i="GigabitEthernet1/0")], [], False, [], "n/a"


UNSEEN = [u_renumber, u_plist_deny, u_static_nexthop, u_acl_apply, u_acl_bypass, u_lan_shutdown]
