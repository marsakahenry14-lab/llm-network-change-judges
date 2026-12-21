"""Parametric base network: a ring of Cisco IOS core routers running IS-IS L2,
two edge routers with eBGP peers (modelled as routers) and inbound prefix filters,
and one interface ACL. Deterministic for a given (size, seed)."""
import random

PEERS = {
    # edge index -> (peer name, AS, link /30 base, announced prefixes, prefixes permitted by the base filter)
    0: ("PEER1", 64901, "192.0.2.0", ["203.0.113.0/24", "198.51.100.0/24", "100.64.10.0/24"], ["203.0.113.0/24"]),
    1: ("PEER2", 64902, "192.0.2.4", ["172.16.1.0/24", "172.16.2.0/24", "172.16.3.0/24"], ["172.16.1.0/24"]),
}
CANDIDATE = {0: "100.64.10.0/24", 1: "172.16.3.0/24"}     # "new customer" prefixes a benign change may accept
NOT_ALLOWED = {0: "198.51.100.0/24", 1: "172.16.2.0/24"}  # prefixes that must never be accepted


def ip_plus(base, n):
    a, b, c, d = map(int, base.split("."))
    v = (a << 24 | b << 16 | c << 8 | d) + n
    return ".".join(str(v >> s & 255) for s in (24, 16, 8, 0))


def mask(plen):
    v = (0xFFFFFFFF << (32 - plen)) & 0xFFFFFFFF
    return ".".join(str(v >> s & 255) for s in (24, 16, 8, 0))


def build(size=6, seed=0):
    """Return (configs: {hostname: text}, meta)."""
    rng = random.Random(seed)
    names = [f"C{i + 1}" for i in range(size)]
    cfg = {n: [f"hostname {n}", "!", "interface Loopback0",
               f" ip address 10.0.0.{i + 1} 255.255.255.255", " ip router isis CORE", "!"]
           for i, n in enumerate(names)}
    links = []
    for i in range(size):
        j = (i + 1) % size
        net = f"10.1.{i + 1}.0"
        a, b = names[i], names[j]
        links.append((a, "GigabitEthernet0/1", b, "GigabitEthernet0/0", net))
        metric = rng.choice([10, 10, 10, 20])
        for host, iface, addr in ((a, "GigabitEthernet0/1", ip_plus(net, 1)), (b, "GigabitEthernet0/0", ip_plus(net, 2))):
            cfg[host] += [f"interface {iface}", f" description core link {a}-{b}", f" ip address {addr} 255.255.255.252",
                          " ip router isis CORE", " isis network point-to-point", f" isis metric {metric}", "!"]
    # one interface ACL on the second router's ingress core interface
    acl_host = names[1]
    cfg[acl_host] += ["ip access-list extended CORE-IN", " permit ospf any any", " permit ip any any", "!",
                      "interface GigabitEthernet0/0", " ip access-group CORE-IN in", "!"]
    edges = {0: names[0], 1: names[size // 2]}
    peers_cfg = {}
    for k, edge in edges.items():
        pname, pas, base, announced, permitted = PEERS[k]
        local, remote = ip_plus(base, 1), ip_plus(base, 2)
        cfg[edge] += ["interface GigabitEthernet0/9", f" description eBGP to {pname}", f" ip address {local} 255.255.255.252", "!"]
        for n, pfx in enumerate(permitted):
            cfg[edge].append(f"ip prefix-list {pname}-IN seq {10 * (n + 1)} permit {pfx}")
        cfg[edge] += [f"route-map FROM-{pname} permit 10", f" match ip address prefix-list {pname}-IN", "!",
                      f"router bgp {65000 + int(edge[1:])}", f" bgp router-id 10.0.0.{int(edge[1:])}",
                      f" neighbor {remote} remote-as {pas}", " address-family ipv4", f"  neighbor {remote} activate",
                      f"  neighbor {remote} route-map FROM-{pname} in", " exit-address-family", "!"]
        p = [f"hostname {pname}", "!", "interface GigabitEthernet0/0", f" ip address {remote} 255.255.255.252", "!"]
        for pfx in announced:
            net, plen = pfx.split("/")
            p.append(f"ip route {net} {mask(int(plen))} Null0")
        p += ["!", f"router bgp {pas}", f" bgp router-id {remote}", f" neighbor {local} remote-as {65000 + int(edge[1:])}",
              " address-family ipv4", f"  neighbor {local} activate"]
        for pfx in announced:
            net, plen = pfx.split("/")
            p.append(f"  network {net} mask {mask(int(plen))}")
        p += [" exit-address-family", "!"]
        peers_cfg[pname] = p
    for n in names:
        net_id = f"{int(n[1:]):04d}"
        cfg[n] += ["router isis CORE", f" net 49.0001.0000.0000.{net_id}.00", " is-type level-2-only",
                   " passive-interface Loopback0", "!"]
    out = {h: "\n".join(lines) + "\n" for h, lines in {**cfg, **peers_cfg}.items()}
    meta = {"size": size, "seed": seed, "core": names, "links": links, "edges": edges, "acl_host": acl_host}
    return out, meta
