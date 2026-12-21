"""Structured network model and Cisco IOS renderer (generator v2).

Change operators edit this model, never the rendered text, so an edit cannot land in the wrong
place by string matching (the v1 loopback bug). The renderer is the only place that emits syntax.
"""
import copy
import random

IFACES = [f"GigabitEthernet0/{i}" for i in range(8)]


def mask(plen):
    v = (0xFFFFFFFF << (32 - plen)) & 0xFFFFFFFF
    return ".".join(str(v >> s & 255) for s in (24, 16, 8, 0))


def wildcard(plen):
    v = (~((0xFFFFFFFF << (32 - plen)) & 0xFFFFFFFF)) & 0xFFFFFFFF
    return ".".join(str(v >> s & 255) for s in (24, 16, 8, 0))


def ip_add(ip, n):
    a, b, c, d = map(int, ip.split("."))
    v = (a << 24 | b << 16 | c << 8 | d) + n
    return ".".join(str(v >> s & 255) for s in (24, 16, 8, 0))


def iface(ip=None, plen=None, desc=None, igp=False, metric=10, area=0, shutdown=False, acl_in=None, p2p=True):
    return {"ip": ip, "plen": plen, "desc": desc, "igp": igp, "metric": metric, "area": area,
            "shutdown": shutdown, "acl_in": acl_in, "p2p": p2p}


def build(size, seed, igp):
    """Random connected core (ring plus chords) on IS-IS or OSPF, 1-3 edge routers with eBGP peers."""
    rng = random.Random(seed * 1000 + size * 10 + (igp == "ospf"))
    names = [f"C{i + 1}" for i in range(size)]
    m = {"igp": igp, "routers": {}, "links": [], "edges": {}, "peers": {}, "pools": {}}
    for i, n in enumerate(names):
        m["routers"][n] = {
            "ifaces": {"Loopback0": iface(f"10.0.0.{i + 1}", 32, igp=True)},
            "igp_cfg": {"level": "level-2-only", "passive": ["Loopback0"], "extra": []},
            "rid": f"10.0.0.{i + 1}", "acls": {}, "plists": {}, "rmaps": {}, "statics": [], "bgp": None,
            "free": list(IFACES),
        }
    pairs = [(i, (i + 1) % size) for i in range(size)]
    chords = set()
    for _ in range(rng.randint(0, size // 2)):
        i, j = rng.sample(range(size), 2)
        if abs(i - j) % size not in (1, size - 1) and (min(i, j), max(i, j)) not in chords:
            chords.add((min(i, j), max(i, j)))
    for k, (i, j) in enumerate(pairs + sorted(chords)):
        a, b = names[i], names[j]
        ra, rb = m["routers"][a], m["routers"][b]
        ia, ib = ra["free"].pop(0), rb["free"].pop(0)
        net = f"10.1.{k + 1}.0"
        metric = rng.choice([10, 10, 10, 20, 30])
        ra["ifaces"][ia] = iface(ip_add(net, 1), 30, f"core link {a}-{b}", True, metric)
        rb["ifaces"][ib] = iface(ip_add(net, 2), 30, f"core link {b}-{a}", True, metric)
        m["links"].append((a, ia, b, ib, f"{net}/30"))
    for n in names:  # an unused spare port on every router, up but unaddressed
        r = m["routers"][n]
        r["ifaces"]["GigabitEthernet0/8"] = iface(desc="spare")
    # ACLs on one or two core interfaces
    for host, ifn in rng.sample([(l[0], l[1]) for l in m["links"]], k=min(2, len(m["links"]))):
        r = m["routers"][host]
        name = f"EDGE-{ifn[-1]}-IN"
        r["acls"][name] = ["permit icmp any any", "permit ip any any"]
        r["ifaces"][ifn]["acl_in"] = name
    # edge routers with eBGP peers
    third = list(range(1, 250))
    rng.shuffle(third)
    edges = rng.sample(names, k=min(size, rng.randint(1, 3)))
    for k, edge in enumerate(edges):
        r = m["routers"][edge]
        pname, pas = f"PEER{k + 1}", 64900 + k + 1
        base = f"192.0.2.{4 * k}"
        local, remote = ip_add(base, 1), ip_add(base, 2)
        r["ifaces"]["GigabitEthernet0/9"] = iface(local, 30, f"eBGP to {pname}")
        announced = [f"{rng.choice(['100.64', '172.16', '192.168', '100.70'])}.{third.pop()}.0/24" for _ in range(rng.randint(4, 5))]  # >= permitted + candidate + 1 forbidden
        permitted = announced[:rng.randint(1, 2)]
        candidate = announced[len(permitted)]
        forbidden = announced[len(permitted) + 1:]
        unannounced = f"100.99.{third.pop()}.0/24"
        plist = f"{pname}-IN"
        r["plists"][plist] = [{"seq": 10 * (i + 1), "action": "permit", "prefix": p, "le": None, "ge": None}
                              for i, p in enumerate(permitted + [unannounced])]
        r["rmaps"][f"FROM-{pname}"] = [{"seq": 10, "action": "permit", "plist": plist, "set_lp": None}]
        r["bgp"] = {"asn": 65000 + int(edge[1:]), "rid": r["rid"],
                    "neighbors": {remote: {"remote_as": pas, "rmap_in": f"FROM-{pname}", "desc": None, "send_community": False}},
                    "networks": []}
        m["peers"][pname] = {"edge": edge, "asn": pas, "ip": remote, "local": local, "announced": announced}
        m["edges"][edge] = pname
        m["pools"][pname] = {"permitted": permitted, "candidate": candidate, "forbidden": forbidden, "unannounced": unannounced}
    return m


def clone(m):
    return copy.deepcopy(m)


def render(m):
    out = {}
    isis = m["igp"] == "isis"
    for n, r in m["routers"].items():
        L = [f"hostname {n}", "!"]
        for ifn, i in r["ifaces"].items():
            L.append(f"interface {ifn}")
            if i["desc"]:
                L.append(f" description {i['desc']}")
            if i["ip"]:
                L.append(f" ip address {i['ip']} {mask(i['plen'])}")
            if i["acl_in"]:
                L.append(f" ip access-group {i['acl_in']} in")
            if i["igp"]:
                L.append(" ip router isis CORE" if isis else f" ip ospf 1 area {i['area']}")
                if ifn != "Loopback0" and not ifn.startswith("Loopback"):
                    if i["p2p"]:
                        L.append(" isis network point-to-point" if isis else " ip ospf network point-to-point")
                    L.append(f" isis metric {i['metric']}" if isis else f" ip ospf cost {i['metric']}")
            if i["shutdown"]:
                L.append(" shutdown")
            L.append("!")
        for name, lines in r["acls"].items():
            L += [f"ip access-list extended {name}"] + [f" {x}" for x in lines] + ["!"]
        for name, entries in r["plists"].items():
            for e in entries:
                s = f"ip prefix-list {name} seq {e['seq']} {e['action']} {e['prefix']}"
                if e["ge"]:
                    s += f" ge {e['ge']}"
                if e["le"]:
                    s += f" le {e['le']}"
                L.append(s)
        if r["plists"]:
            L.append("!")
        for name, entries in r["rmaps"].items():
            for e in entries:
                L.append(f"route-map {name} {e['action']} {e['seq']}")
                if e["plist"]:
                    L.append(f" match ip address prefix-list {e['plist']}")
                if e["set_lp"]:
                    L.append(f" set local-preference {e['set_lp']}")
            L.append("!")
        for s in r["statics"]:
            net, plen = s["prefix"].split("/")
            L.append(f"ip route {net} {mask(int(plen))} {s['nh']}")
        if r["statics"]:
            L.append("!")
        g = r["igp_cfg"]
        if isis:
            L += ["router isis CORE", f" net 49.0001.0000.0000.{int(n[1:]):04d}.00", f" is-type {g['level']}"]
        else:
            L += ["router ospf 1", f" router-id {r['rid']}"]
        L += [f" passive-interface {p}" for p in g["passive"]] + [f" {x}" for x in g["extra"]] + ["!"]
        if r["bgp"]:
            b = r["bgp"]
            L += [f"router bgp {b['asn']}", f" bgp router-id {b['rid']}"]
            for ip, nb in b["neighbors"].items():
                L.append(f" neighbor {ip} remote-as {nb['remote_as']}")
                if nb["desc"]:
                    L.append(f" neighbor {ip} description {nb['desc']}")
            L.append(" address-family ipv4")
            for ip, nb in b["neighbors"].items():
                L.append(f"  neighbor {ip} activate")
                if nb["rmap_in"]:
                    L.append(f"  neighbor {ip} route-map {nb['rmap_in']} in")
                if nb["send_community"]:
                    L.append(f"  neighbor {ip} send-community")
            for p in b["networks"]:
                net, plen = p.split("/")
                L.append(f"  network {net} mask {mask(int(plen))}")
            L += [" exit-address-family", "!"]
        out[n] = "\n".join(L) + "\n"
    for pname, p in m["peers"].items():
        edge = p["edge"]
        L = [f"hostname {pname}", "!", "interface GigabitEthernet0/0", f" ip address {p['ip']} 255.255.255.252", "!"]
        for pfx in p["announced"]:
            net, plen = pfx.split("/")
            L.append(f"ip route {net} {mask(int(plen))} Null0")
        L += ["!", f"router bgp {p['asn']}", f" bgp router-id {p['ip']}",
              f" neighbor {p['local']} remote-as {m['routers'][edge]['bgp']['asn']}", " address-family ipv4",
              f"  neighbor {p['local']} activate"]
        for pfx in p["announced"]:
            net, plen = pfx.split("/")
            L.append(f"  network {net} mask {mask(int(plen))}")
        L += [" exit-address-family", "!"]
        out[pname] = "\n".join(L) + "\n"
    return out
