"""Network model v3: the v2 model plus context that lives outside any single diff hunk.

Added to every base network (all inside the same address distributions, so a diff carries no lexical cue):
  customer LANs   /24s on GigabitEthernet1/0 of about half the routers, advertised in the IGP (passive)
  mgmt loopbacks  Loopback1 /32s on about half the routers, advertised in the IGP
  spur routers    1-2 single-homed routers (named like core routers) whose uplink is a bridge
  protect ACLs    1-2 core interfaces filter inbound traffic to one customer LAN (segmentation)
  peer leaks      every eBGP peer also announces one prefix that is an internal LAN (filtered today)
  unannounced     stale prefix-list entries are drawn from the same space as live ones
"""
import random
import model
from model import iface, ip_add

SPACE = ["100.64", "172.16", "192.168", "100.70"]


def fresh(m, rng):
    """A /24 from the shared customer space that is not used anywhere in the network."""
    while True:
        p = f"{rng.choice(SPACE)}.{rng.randint(1, 250)}.0/24"
        if p not in m["used"]:
            m["used"].add(p)
            return p


def _add_router(m, name, idx):
    m["routers"][name] = {
        "ifaces": {"Loopback0": iface(f"10.0.0.{idx}", 32, igp=True)},
        "igp_cfg": {"level": "level-2-only", "passive": ["Loopback0"], "extra": []},
        "rid": f"10.0.0.{idx}", "acls": {}, "plists": {}, "rmaps": {}, "statics": [], "bgp": None,
        "free": list(model.IFACES),
    }


def build3(size, seed, igp):
    m = model.build(size, seed, igp)
    rng = random.Random(seed * 7919 + size * 31 + (igp == "ospf"))
    used = {p for peer in m["peers"].values() for p in peer["announced"]}
    used |= {e["prefix"] for r in m["routers"].values() for pl in r["plists"].values() for e in pl}
    m["used"] = used
    core = sorted(m["routers"], key=lambda n: int(n[1:]))
    m["core"] = list(core)
    # spur routers on bridge links
    m["spurs"], m["bridges"] = [], []
    for k in range(rng.randint(1, 2)):
        idx = size + k + 1
        name = f"C{idx}"
        _add_router(m, name, idx)
        up = rng.choice(core)
        ru, rs = m["routers"][up], m["routers"][name]
        iu, is_ = ru["free"].pop(0), rs["free"].pop(0)
        net = f"10.1.{100 + k}.0"
        metric = rng.choice([10, 10, 10, 20, 30])
        ru["ifaces"][iu] = iface(ip_add(net, 1), 30, f"core link {up}-{name}", True, metric)
        rs["ifaces"][is_] = iface(ip_add(net, 2), 30, f"core link {name}-{up}", True, metric)
        rs["ifaces"]["GigabitEthernet0/8"] = iface(desc="spare")
        link = (up, iu, name, is_, f"{net}/30")
        m["links"].append(link)
        m["bridges"].append(link)
        m["spurs"].append(name)
    # customer LANs (every spur has one, so cutting a bridge strands real prefixes)
    m["lans"] = {}
    lan_hosts = sorted(set(rng.sample(core, k=max(2, len(core) // 2))) | set(m["spurs"]), key=lambda n: int(n[1:]))
    for h in lan_hosts:
        p = fresh(m, rng)
        net = p.split("/")[0]
        r = m["routers"][h]
        r["ifaces"]["GigabitEthernet1/0"] = iface(ip_add(net, 1), 24, "customer LAN", True, 10, p2p=False)
        r["igp_cfg"]["passive"].append("GigabitEthernet1/0")
        m["lans"][p] = h
    # management loopbacks
    m["mgmt"] = {}
    for h in rng.sample(core + m["spurs"], k=max(2, (len(core) + len(m["spurs"])) // 2)):
        ip = f"10.0.{rng.randint(100, 199)}.{rng.randint(1, 254)}"
        while f"{ip}/32" in m["mgmt"]:
            ip = f"10.0.{rng.randint(100, 199)}.{rng.randint(1, 254)}"
        m["routers"][h]["ifaces"]["Loopback1"] = iface(ip, 32, igp=True, p2p=False)
        m["routers"][h]["igp_cfg"]["passive"].append("Loopback1")
        m["mgmt"][f"{ip}/32"] = h
    # protect ACLs: segment one LAN from traffic entering a core interface
    core_ifs = [x for l in m["links"] if l not in m["bridges"] for x in ((l[0], l[1]), (l[2], l[3]))]
    core_ifs = [(h, i) for h, i in core_ifs if not m["routers"][h]["ifaces"][i]["acl_in"]]
    for h, i in rng.sample(core_ifs, k=min(len(core_ifs), rng.randint(1, 2))):
        lan = rng.choice(sorted(p for p, host in m["lans"].items() if host != h))
        net = lan.split("/")[0]
        name = f"PROTECT-{i[-1]}-IN"
        m["routers"][h]["acls"][name] = ["permit icmp any any", f"deny ip any {net} 0.0.0.255", "permit ip any any"]
        m["routers"][h]["ifaces"][i]["acl_in"] = name
    # peer leaks of internal LANs, and stale entries from the shared space
    for pname, peer in m["peers"].items():
        edge = peer["edge"]
        candidates = sorted(p for p, host in m["lans"].items() if host != edge)
        leak = rng.choice(candidates)
        peer["announced"].append(leak)
        m["pools"][pname]["hijack"] = leak
        old = m["pools"][pname]["unannounced"]
        new = fresh(m, rng)
        m["pools"][pname]["unannounced"] = new
        for e in m["routers"][edge]["plists"][f"{pname}-IN"]:
            if e["prefix"] == old:
                e["prefix"] = new
    return m


clone = model.clone
render = model.render
