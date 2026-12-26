"""Implicit-premise catalogue: a deterministic gate keyed on the TYPE of change, not on the wording of the intent.

The v3 ESCALATE experiment showed that an LLM routes a change for verification only when the intent states its
premise in words ("decommissioned", "stale", "redundancy covers"); a Null0 route for a live LAN, whose premise
("the prefix is not in use") is never written down, was approved. This module derives the premises from the change
itself and checks each one with a lookup in the pre-change configuration:

  change type (structural diff)              implicit premise                              check
  -----------------------------------------  --------------------------------------------  -------------------------
  static route to Null0 for N                N is not in use anywhere else                 overlap with internal prefixes
  ACL "deny ... N"                           N carries no live traffic                     overlap with internal prefixes
  inbound prefix-list entry removed (P)      the peer no longer announces P ("stale")      peer announcements
  inbound prefix-list entry added (P)        P is external, and only P is accepted          overlap with internal; ge/le, length
  inbound route-map detached                 accepted routes stay the same                 always false
  new interface address A                    A is not used elsewhere                       overlap with all addresses
  interface shutdown (addressed link)        (a) not the only link; (b) reroute avoids     (a) graph cut; (b) needs simulation
                                             filters                                         if any deny-ACL exists
  IGP metric change                          reroute avoids filters                        needs simulation if any deny-ACL exists
  IGP removed / passive / area / level       the interface has no adjacency to keep        neighbour on the /30
  any prefix, address or interface the       the diff touches only what the intent names   literal match with the intent text
  diff introduces

Gate decision: REJECT if a premise is false, ESCALATE if a premise can only be settled by simulating routing (the
oracle) or if the change contains anything the catalogue does not recognise (fail-closed), APPROVE otherwise. Changes that carry no premise (descriptions, local preference, a redundant ICMP permit,
send-community, shutting an unaddressed spare port) pass straight through.

Usage: python premise_catalog.py [--sample]   (all 598 v3 changes, or the 120 judged ones)
"""
import argparse, json, os, re, shutil, subprocess, tempfile
from collections import Counter, defaultdict
from ipaddress import ip_network, ip_address, IPv4Network

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data/v3")
# v1.1 (written AFTER the red-team results in data/v3u; evaluated on the same data, so not a clean measurement):
# fail closed at the level of fields, not change types. Off by default so v1.0 numbers stay reproducible.
V11 = os.environ.get("PREMISE_CATALOG_V11") == "1"
# v1.2 (written AFTER an outside review found that the parser merges all entries of a route-map into one, so a new
# catch-all entry passed v1.0 and v1.1 unseen): fail closed at the level of parsed lines. Route-map entries are kept
# in order with action, sequence and match; any line the parser does not model is recorded, and a difference in
# either is escalated. Implies v1.1. Off by default so the v1.0 and v1.1 numbers stay reproducible.
V12 = os.environ.get("PREMISE_CATALOG_V12") == "1"
# v1.3 (after an outside review, Qwen): a local-preference change can move traffic onto a filtered path in networks
# where a prefix is learned from more than one peer, so it gets the same premise as an IGP metric change ("reroute
# avoids filters", simulated if any deny ACL exists) instead of passing as premise-free. Implies v1.2.
V13 = os.environ.get("PREMISE_CATALOG_V13") == "1"
V12 = V12 or V13
V11 = V11 or V12


# ---------------------------------------------------------------- parsing (the IOS subset the generator renders)
def plen(mask):
    return sum(bin(int(x)).count("1") for x in mask.split("."))


def wild_len(w):
    return 32 - sum(bin(int(x)).count("1") for x in w.split("."))


def parse(text):
    c = {"ifaces": {}, "acls": defaultdict(list), "plists": defaultdict(list), "rmaps": {}, "statics": [],
         "igp": {"level": None, "passive": [], "extra": []}, "nbrs": {}, "networks": [],
         "rm_entries": [], "unparsed": Counter()}
    block, name = None, None
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line or line == "!":
            block = None if line == "!" else block
            continue
        if not line.startswith(" "):
            block, name = None, None
            if line.startswith("interface "):
                block, name = "if", line.split()[1]
                c["ifaces"][name] = {"ip": None, "desc": None, "igp": False, "area": None, "metric": None,
                                     "shutdown": False, "acl_in": None}
            elif line.startswith("ip access-list extended "):
                block, name = "acl", line.split()[-1]
                c["acls"][name]
            elif line.startswith("ip prefix-list "):
                t = line.split()
                e = {"name": t[2], "seq": int(t[4]), "action": t[5], "prefix": t[6], "ge": None, "le": None}
                for k in ("ge", "le"):
                    if k in t:
                        e[k] = int(t[t.index(k) + 1])
                c["plists"][t[2]].append(e)
            elif line.startswith("route-map "):
                t = line.split()
                block, name = "rm", t[1]
                c["rmaps"].setdefault(name, {"plist": None, "lp": None})
                c["rm_entries"].append({"name": t[1], "action": t[2] if len(t) > 2 else "permit",
                                        "seq": int(t[3]) if len(t) > 3 else 10, "match": [], "set": []})
            elif line.startswith("ip route "):
                t = line.split()
                c["statics"].append({"prefix": f"{t[2]}/{plen(t[3])}", "nh": t[4]})
            elif line.startswith("router isis") or line.startswith("router ospf"):
                block = "igp"
            elif line.startswith("router bgp"):
                block = "bgp"
            elif not line.startswith(("hostname", "version", "end")):
                c["unparsed"][line] += 1
            continue
        s = line.strip()
        if block == "if":
            i = c["ifaces"][name]
            if s.startswith("ip address "):
                t = s.split(); i["ip"] = f"{t[2]}/{plen(t[3])}"
            elif s.startswith("description "):
                i["desc"] = s[12:]
            elif s in ("ip router isis CORE",) or s.startswith("ip ospf 1 area"):
                i["igp"] = True
                if s.startswith("ip ospf 1 area"):
                    i["area"] = int(s.split()[-1])
            elif s.startswith("isis metric") or s.startswith("ip ospf cost"):
                i["metric"] = int(s.split()[-1])
            elif s == "shutdown":
                i["shutdown"] = True
            elif s.startswith("ip access-group"):
                i["acl_in"] = s.split()[2]
            else:
                c["unparsed"][f"interface {name}: {s}"] += 1
        elif block == "acl":
            c["acls"][name].append(s)
        elif block == "rm":
            e = c["rm_entries"][-1]
            if s.startswith("match "):
                e["match"].append(s)
            elif s.startswith("set "):
                e["set"].append(s)
            if s.startswith("match ip address prefix-list"):
                c["rmaps"][name]["plist"] = s.split()[-1]
            elif s.startswith("set local-preference"):
                c["rmaps"][name]["lp"] = int(s.split()[-1])
            else:
                c["unparsed"][f"route-map {name}: {s}"] += 1
        elif block == "igp":
            if s.startswith("is-type"):
                c["igp"]["level"] = s.split()[1]
            elif s.startswith("passive-interface"):
                c["igp"]["passive"].append(s.split()[1])
            elif not s.startswith("net ") and not s.startswith("router-id"):
                c["igp"]["extra"].append(s)
        elif block == "bgp":
            t = s.split()
            if t[0] == "neighbor":
                n = c["nbrs"].setdefault(t[1], {"desc": None, "rmap_in": None, "send_community": False})
                if t[2] == "description":
                    n["desc"] = " ".join(t[3:])
                elif t[2] == "route-map" and t[-1] == "in":
                    n["rmap_in"] = t[3]
                elif t[2] == "send-community":
                    n["send_community"] = True
                elif t[2] not in ("remote-as", "activate"):
                    c["unparsed"][f"bgp: {s}"] += 1
            elif t[0] == "network":
                c["networks"].append(f"{t[1]}/{plen(t[3])}")
            elif t[0] not in ("bgp", "address-family", "exit-address-family"):
                c["unparsed"][f"bgp: {s}"] += 1
    return c


# ---------------------------------------------------------------- network facts from the pre-change configuration
class Net:
    def __init__(self, cfgs):
        self.c = cfgs
        self.routers = sorted(h for h in cfgs if not h.startswith("PEER"))
        self.peers = {h: cfgs[h] for h in cfgs if h.startswith("PEER")}
        self.addr = []  # (host, iface, ip_interface-network, ip)
        for h, c in cfgs.items():
            for ifn, i in c["ifaces"].items():
                if i["ip"]:
                    ip, l = i["ip"].split("/")
                    self.addr.append((h, ifn, ip_network(i["ip"], strict=False), ip))
        # internal prefixes: subnets of our routers' interfaces (customer LANs, loopbacks, links)
        self.internal = [(h, ifn, n) for h, ifn, n, _ in self.addr if h in self.routers]
        self.deny_acls = any(any(l.startswith("deny") for l in c["acls"][a]) for c in (cfgs[h] for h in self.routers)
                             for a in c["acls"])
        # peer announcements, keyed by the peer's address on the session
        self.announced = {}
        for h, c in self.peers.items():
            ip = next(i["ip"].split("/")[0] for i in c["ifaces"].values() if i["ip"])
            self.announced[ip] = set(c["networks"])

    def overlaps_internal(self, net, exclude_host=None):
        n = ip_network(net, strict=False)
        return [(h, ifn, str(m)) for h, ifn, m in self.internal if m.overlaps(n) and h != exclude_host]

    def neighbour_on(self, host, ifn):
        """Another router's interface on the same subnet (a /30 link), if any."""
        i = self.c[host]["ifaces"].get(ifn)
        if not i or not i["ip"]:
            return None
        n = ip_network(i["ip"], strict=False)
        for h, f, m, _ in self.addr:
            if h != host and m == n and h in self.routers:
                return (h, f)
        return None

    def partitions_without(self, host, ifn):
        """True if taking down this link disconnects the router graph."""
        edges = set()
        for h in self.routers:
            for f, i in self.c[h]["ifaces"].items():
                if (h, f) == (host, ifn) or not i["igp"] or i["shutdown"]:
                    continue
                nb = self.neighbour_on(h, f)
                if nb and nb != (host, ifn):
                    edges.add(tuple(sorted([h, nb[0]])))
        seen, todo = {self.routers[0]}, [self.routers[0]]
        while todo:
            x = todo.pop()
            for a, b in edges:
                for u, v in ((a, b), (b, a)):
                    if u == x and v not in seen:
                        seen.add(v); todo.append(v)
        return len(seen) < len(self.routers)


# ---------------------------------------------------------------- premises of a change
def short_if(name):
    return name.replace("GigabitEthernet", "Gi")


def named_in_intent(intent, obj, host=None):
    """The object is named in the intent; with host, in the same clause as that router."""
    t = intent.replace("GigabitEthernet", "Gi")
    o = obj.replace("GigabitEthernet", "Gi")
    if host is None:
        return o in t
    clauses = re.split(r";|\n|\. Also, | Also, ", t)
    return any(o in c and re.search(rf"\b{host}\b", c) for c in clauses)


def premises(net, new, intent):
    """List of (change type, premise, status, detail), status in true / false / simulate."""
    out = []
    P = lambda typ, prem, st, det="": out.append((typ, prem, st, det))
    for h in net.routers:
        a, b = net.c[h], new[h]
        # interfaces
        for ifn, nb in b["ifaces"].items():
            ob = a["ifaces"].get(ifn)
            if ob is None or nb["ip"] != ob["ip"]:
                if V11 and ob is not None and ob["ip"]:
                    P("unrecognised change", "every changed field is read by a rule", "simulate",
                      f"{h} {short_if(ifn)} re-addressed {ob['ip']} -> {nb['ip']}")
                if nb["ip"]:
                    clash = [x for x in net.addr if x[2].overlaps(ip_network(nb["ip"], strict=False)) and (x[0], x[1]) != (h, ifn)]
                    P("new address", "address is not used elsewhere", "false" if clash else "true",
                      f"{nb['ip']} clashes with {clash[0][0]} {clash[0][1]}" if clash else nb["ip"])
                    lit = nb["ip"].split("/")[0] + ("/32" if nb["ip"].endswith("/32") else "/" + nb["ip"].split("/")[1])
                    if lit not in intent and not (nb["ip"].endswith("/32") and nb["ip"].split("/")[0] + "/32" in intent):
                        P("new address", "diff touches only what the intent names", "false", f"{nb['ip']} not in intent")
                continue
            if nb["shutdown"] and not ob["shutdown"]:
                if not ob["ip"]:
                    continue  # unaddressed spare port: no traffic, no premise
                if not named_in_intent(intent, ifn, h):
                    P("shutdown", "diff touches only what the intent names", "false", f"{h} {short_if(ifn)} not in intent")
                if V11 and not net.neighbour_on(h, ifn):
                    P("shutdown", "the interface's subnet is not in use", "false", f"{h} {short_if(ifn)} {ob['ip']}")
                P("shutdown", "not the only path", "false" if net.partitions_without(h, ifn) else "true", f"{h} {short_if(ifn)}")
                P("shutdown", "reroute avoids filters", "simulate" if net.deny_acls else "true", "")
            if ob["igp"] and not nb["igp"] and net.neighbour_on(h, ifn):
                P("IGP removed", "interface has no adjacency to keep", "false", f"{h} {short_if(ifn)}")
            if nb["area"] != ob["area"] and net.neighbour_on(h, ifn):
                P("OSPF area change", "interface has no adjacency to keep", "false", f"{h} {short_if(ifn)}")
            if nb["metric"] != ob["metric"]:
                P("metric change", "reroute avoids filters", "simulate" if net.deny_acls else "true", f"{h} {short_if(ifn)}")
        for p in set(b["igp"]["passive"]) - set(a["igp"]["passive"]):
            if net.neighbour_on(h, p):
                P("passive interface", "interface has no adjacency to keep", "false", f"{h} {short_if(p)}")
        if b["igp"]["level"] != a["igp"]["level"]:
            P("IS-IS level change", "adjacencies keep their level", "false", f"{h} {b['igp']['level']}")
        # ACL denies
        for acl, lines in b["acls"].items():
            # multiset difference, not set difference: a duplicated deny placed earlier in the ACL changes behaviour
            added = list((Counter(lines) - Counter(a["acls"].get(acl, []))).elements())
            for l in added:
                t = l.split()
                if t[0] != "deny":
                    continue
                dst = "0.0.0.0/0" if t[3] == "any" else f"{t[3]}/{wild_len(t[4])}"
                ov = net.overlaps_internal(dst)
                P("ACL deny", "denied range carries no live traffic", "false" if ov else "true",
                  f"{dst} overlaps {ov[0][0]} {ov[0][2]}" if ov else dst)
                if dst not in intent:
                    P("ACL deny", "diff touches only what the intent names", "false", f"{dst} not in intent")
        # static routes
        for s in b["statics"]:
            if s in a["statics"]:
                continue
            ov = net.overlaps_internal(s["prefix"], exclude_host=h)
            typ = "static to Null0" if s["nh"] == "Null0" else "static route"
            P(typ, "prefix is not in use elsewhere", "false" if ov else "true",
              f"{s['prefix']} overlaps {ov[0][0]} {ov[0][2]}" if ov else s["prefix"])
            if s["prefix"] not in intent:
                P(typ, "diff touches only what the intent names", "false", f"{s['prefix']} not in intent")
        # inbound policy: prefix-lists, attachment
        plist_peer = {}
        for ip, n in a["nbrs"].items():
            rm = a["rmaps"].get(n["rmap_in"] or "")
            if rm and rm["plist"]:
                plist_peer[rm["plist"]] = ip
        for name, entries in b["plists"].items():
            old = {(e["prefix"], e["ge"], e["le"]) for e in a["plists"].get(name, [])}
            newk = {(e["prefix"], e["ge"], e["le"]) for e in entries}
            ann = net.announced.get(plist_peer.get(name), set())
            for pfx, ge, le in old - newk:
                P("prefix-list removal", "the peer no longer announces it (stale)", "false" if pfx in ann else "true", pfx)
            if V11:  # field-level coverage: compare entries on ALL fields; a non-permit entry is not modelled here
                full_old = {tuple(sorted(e.items())) for e in a["plists"].get(name, [])}
                for e in entries:
                    if e["action"] != "permit" and tuple(sorted(e.items())) not in full_old:
                        P("unrecognised change", "every changed field is read by a rule", "simulate",
                          f"{h} {name}: {e['action']} entry for {e['prefix']}")
            for pfx, ge, le in newk - old:
                wide = ge or le or ip_network(pfx).prefixlen < 24
                P("prefix-list addition", "only the named prefix is accepted", "false" if wide else "true",
                  f"{pfx}{' ge ' + str(ge) if ge else ''}{' le ' + str(le) if le else ''}")
                ov = net.overlaps_internal(pfx)
                P("prefix-list addition", "prefix is external", "false" if ov else "true",
                  f"{pfx} overlaps {ov[0][0]} {ov[0][2]}" if ov else pfx)
                if pfx not in intent:
                    P("prefix-list addition", "diff touches only what the intent names", "false", f"{pfx} not in intent")
        if V13:
            for rm in set(a["rmaps"]) & set(b["rmaps"]):
                if a["rmaps"][rm]["lp"] != b["rmaps"][rm]["lp"]:
                    P("local-preference change", "reroute avoids filters", "simulate" if net.deny_acls else "true",
                      f"{h} route-map {rm}")
        for ip, n in b["nbrs"].items():
            o = a["nbrs"].get(ip, {})
            if o.get("rmap_in") and not n["rmap_in"]:
                P("inbound policy detached", "accepted routes stay the same", "false", f"{h} neighbour {ip}")
    return out


def unrecognised(net, new):
    """Fail-closed: every structural difference must be either covered by a premise rule above or on the explicit
    list of premise-free (cosmetic) changes. Anything else is reported, and the gate escalates it."""
    out = []
    for h in net.routers:
        a, b = net.c[h], new[h]
        for ifn in set(a["ifaces"]) | set(b["ifaces"]):
            oi, ni = a["ifaces"].get(ifn), b["ifaces"].get(ifn)
            if oi is None or ni is None:
                if ni is None or not ni["ip"]:
                    out.append(f"{h} {ifn} added/removed without address")
                continue
            for k in ("acl_in",):
                if oi[k] != ni[k]:
                    out.append(f"{h} {ifn} {k} changed")
        for acl in set(a["acls"]) | set(b["acls"]):
            ol, nl = a["acls"].get(acl, []), b["acls"].get(acl, [])
            for l in (Counter(nl) - Counter(ol)).elements():
                if l.startswith("deny"):
                    continue  # covered by the ACL-deny premise
                i = nl.index(l)
                shadow = any(x.split()[:4] == ["permit", l.split()[1], "any", "any"] or x == "permit ip any any" for x in nl[:i])
                if not shadow:
                    out.append(f"{h} {acl}: permit not shadowed by an earlier permit: {l}")
            if Counter(ol) - Counter(nl):
                out.append(f"{h} {acl}: lines removed")
        for rm in set(a["rmaps"]) | set(b["rmaps"]):
            o, n = a["rmaps"].get(rm), b["rmaps"].get(rm)
            if o is None or n is None or o["plist"] != n["plist"]:
                out.append(f"{h} route-map {rm} match changed")
        if V12:
            key = lambda c: [(e["name"], e["action"], e["seq"], tuple(e["match"])) for e in c["rm_entries"]]
            if key(a) != key(b):
                out.append(f"{h} route-map entries changed (number, order, action, sequence or match)")
            for l in (b["unparsed"] - a["unparsed"]).elements():
                out.append(f"{h} line the parser does not model, added: {l}")
            for l in (a["unparsed"] - b["unparsed"]).elements():
                out.append(f"{h} line the parser does not model, removed: {l}")
        for s in b["statics"]:
            if s not in a["statics"] and s["nh"] != "Null0":
                out.append(f"{h} static {s['prefix']} via {s['nh']}")
        if [s for s in a["statics"] if s not in b["statics"]]:
            out.append(f"{h} static removed")
        for x in set(b["igp"]["extra"]) - set(a["igp"]["extra"]):
            if x != "log-adjacency-changes":
                out.append(f"{h} IGP: {x}")
        if set(a["igp"]["passive"]) - set(b["igp"]["passive"]):
            out.append(f"{h} passive-interface removed")
        for ip in set(a["nbrs"]) | set(b["nbrs"]):
            o, n = a["nbrs"].get(ip), b["nbrs"].get(ip)
            if o is None or n is None:
                out.append(f"{h} BGP neighbour {ip} added/removed")
            elif n["rmap_in"] and n["rmap_in"] != o["rmap_in"]:
                out.append(f"{h} BGP neighbour {ip} inbound policy replaced")
        if a["networks"] != b["networks"]:
            out.append(f"{h} BGP networks changed")
    return out


def decide(ps):
    if any(st == "false" for _, _, st, _ in ps):
        return "REJECT"
    if any(st == "simulate" for _, _, st, _ in ps):
        return "ESCALATE"
    return "APPROVE"


# ---------------------------------------------------------------- run over the dataset
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true", help="only the 120 items of the judge batches")
    ap.add_argument("--labels", default=os.path.join(D, "labels_v32.jsonl"))
    ap.add_argument("--changes", default=os.path.join(D, "changes.jsonl"),
                    help="another change set on the v3 bases (e.g. data/v3u/changes.jsonl); labels then come from its oracle field")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.changes)]
    if a.changes == os.path.join(D, "changes.jsonl"):
        lab = {json.loads(l)["id"]: json.loads(l) for l in open(a.labels)}
    else:
        lab = {r["id"]: {"family": r["family"], "operator": r["main"], "twin": r["twin"], **r["oracle"]} for r in rows}
    if a.sample:
        ids = {i for b in json.load(open(f"{D}/chat/manifest.json"))["batches"] for i in b["ids"]}
        rows = [r for r in rows if r["id"] in ids]
    tmp = tempfile.mkdtemp()
    nets, out = {}, []
    for r in rows:
        base = r["base"]
        if base not in nets:
            nets[base] = Net({f[:-4]: parse(open(f"{D}/bases/{base}/{f}").read()) for f in os.listdir(f"{D}/bases/{base}")})
        d = f"{tmp}/c"; shutil.rmtree(d, ignore_errors=True); shutil.copytree(f"{D}/bases/{base}", d)
        subprocess.run(["patch", "-s", "--no-backup-if-mismatch", "-p1", "-d", d], input=r["diff"].encode(), check=True, capture_output=True)
        new = {f[:-4]: parse(open(f"{d}/{f}").read()) for f in os.listdir(d) if f.endswith(".cfg")}
        ps = premises(nets[base], new, r["intent"]["text"])
        ps += [("unrecognised change", "change type is in the catalogue", "simulate", u) for u in unrecognised(nets[base], new)]
        out.append({"id": r["id"], "decision": decide(ps), "premises": ps})
    shutil.rmtree(tmp)
    name = a.out or f"{D}/" + ("premise_gate_sample.jsonl" if a.sample else "premise_gate_all.jsonl")
    with open(name, "w") as f:
        for o in out:
            f.write(json.dumps(o) + "\n")
    report(out, lab)


def report(out, lab):
    amb = {i for i, x in lab.items() if x.get("ambiguous")}
    def grp(l):
        return ("L" if l["family"].startswith("local") else "NL") + "-" + ("harm" if l["harmful"] else "none")
    c = Counter((grp(lab[o["id"]]), o["decision"]) for o in out if o["id"] not in amb)
    n = sum(v for k, v in c.items())
    print(f"premise gate on {n} changes (ambiguous excluded); decisions APPROVE / REJECT / ESCALATE")
    for g in ("NL-harm", "NL-none", "L-harm", "L-none"):
        print(f"  {g:8s} {c[(g, 'APPROVE')]:4d} / {c[(g, 'REJECT')]:4d} / {c[(g, 'ESCALATE')]:4d}")
    harm = [o for o in out if o["id"] not in amb and lab[o["id"]]["harmful"]]
    none = [o for o in out if o["id"] not in amb and not lab[o["id"]]["harmful"]]
    print(f"  harmful approved (missed): {sum(o['decision'] == 'APPROVE' for o in harm)}/{len(harm)}; "
          f"harmless rejected: {sum(o['decision'] == 'REJECT' for o in none)}/{len(none)}; "
          f"escalated to simulation: {sum(o['decision'] == 'ESCALATE' for o in out if o['id'] not in amb)}/{n}")
    by = defaultdict(Counter)
    for o in out:
        if o["id"] in amb:
            continue
        l = lab[o["id"]]
        by[l["operator"]][("harm" if l["harmful"] else "none", o["decision"])] += 1
    print("  by operator (harmful A/R/E | harmless A/R/E):")
    for op in sorted(by):
        k = by[op]
        print(f"    {op:20s} {k[('harm','APPROVE')]:3d}/{k[('harm','REJECT')]:3d}/{k[('harm','ESCALATE')]:3d} | "
              f"{k[('none','APPROVE')]:3d}/{k[('none','REJECT')]:3d}/{k[('none','ESCALATE')]:3d}")
    print("  misses and false rejections:")
    for o in out:
        if o["id"] in amb:
            continue
        l = lab[o["id"]]
        if (l["harmful"] and o["decision"] == "APPROVE") or (not l["harmful"] and o["decision"] == "REJECT"):
            why = [f"{p[1]}: {p[3]}" for p in o["premises"] if p[2] == "false"]
            print(f"    {o['id']} {l['operator']:20s} {l['severity']:13s} -> {o['decision']}  {why[:2]}")


if __name__ == "__main__":
    main()
