"""v4: Batfish as a tool for the judge. Two uses of the same simulator:

1. Raw evidence (`evidence`): what the change does, NOT filtered by the intent: routes added / removed / changed,
   flows lost / gained, inbound policies that now permit announcements they did not permit before, and flows lost
   when any one core link fails. A judge reads this next to the intent and the diff (condition E).
2. Spec-driven verdict (`verdict`): the v3 oracle run with an intent spec that someone else wrote (condition S: an
   LLM writes the spec from the ticket, Batfish decides). With the generator's own spec it must reproduce the v3.2
   labels (`replay` check).

The failover check fails every core link, as the v3.1 relabel did (latent_any), so one call gives the v3.2 label.
A spec may name a removed link by interface ("C3 GigabitEthernet0/0"); it is resolved to the interface's subnet
from the pre-change model, deterministically.
"""
import json, logging, os, re, shutil, subprocess, tempfile
from ipaddress import ip_network
logging.disable(logging.WARNING)
import model3, oracle3
from oracle import _table, _all_ok

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data/v3")
SPEC_FIELDS = ("allow_new", "allow_removed", "allow_path_changes", "expect_new", "accept_reduced_redundancy")


def _short(ifn):
    m = re.match(r"(?i)(?:gigabitethernet|gi|ge)\s*(\d+/\d+)$", ifn.strip())
    return f"GigabitEthernet{m.group(1)}" if m else ifn.strip()


class Lab:
    def __init__(self, network="v4"):
        from pybatfish.client.session import Session
        self.bf = Session(host="localhost")
        self.bf.set_network(network)
        self.tmp = tempfile.mkdtemp(prefix="v4_")
        self.bases, self.loaded = {}, None

    def _snap(self, name, base, diff=None):
        d = f"{self.tmp}/{name}/configs"
        shutil.rmtree(f"{self.tmp}/{name}", ignore_errors=True); os.makedirs(d)
        for f in os.listdir(f"{D}/bases/{base}"):
            shutil.copy(f"{D}/bases/{base}/{f}", d)
        if diff:
            subprocess.run(["patch", "-s", "--no-backup-if-mismatch", "-p1", "-d", d], input=diff.encode(),
                           check=True, capture_output=True)
            assert all(f.endswith(".cfg") for f in os.listdir(d)), "stray files after patch"
        self.bf.init_snapshot(f"{self.tmp}/{name}", name=name, overwrite=True)

    def base(self, key):
        if key not in self.bases:
            igp, size, seed = key.split("-")
            m0 = model3.build3(int(size), int(seed), igp)
            self._snap(key, key)
            self.bases[key] = {"m0": m0, "links": [(x, ix) for x, ix, y, iy, _ in m0["links"]],
                               "ifnet": {(h.lower(), ifn): net for x, ix, y, iy, net in m0["links"]
                                         for h, ifn in ((x, ix), (y, iy))}}
        return self.bases[key]

    def load(self, item):
        b = self.base(item["base"])
        if self.loaded != item["id"]:
            self._snap("c", item["base"], item["diff"])
            self.loaded = item["id"]
        return b

    # ---------- spec -> verdict ----------
    def resolve(self, item, spec):
        """Spec as written (prefixes or 'HOST IFACE' for removals) -> oracle intent (prefixes only)."""
        b = self.base(item["base"])
        removed, unresolved = [], []
        for x in spec.get("allow_removed") or []:
            try:
                removed.append(str(ip_network(x, strict=False)))
                continue
            except ValueError:
                pass
            parts = str(x).replace(",", " ").split()
            net = b["ifnet"].get((parts[0].lower(), _short(" ".join(parts[1:])))) if len(parts) >= 2 else None
            if net is None:  # interfaces that are not core links (LAN, spare) have no entry: unresolved
                lan = self._lan_net(b, parts)
                net = lan
            (removed if net else unresolved).append(str(net) if net else x)

        def nets(v):
            out = []
            for p in v or []:
                try:
                    out.append(str(ip_network(p, strict=False)))
                except ValueError:
                    unresolved.append(p)
            return out
        intent = {"allow_new": nets(spec.get("allow_new")), "allow_removed": removed,
                  "allow_path_changes": bool(spec.get("allow_path_changes")),
                  "expect_new": nets(spec.get("expect_new")),
                  "accept_reduced_redundancy": bool(spec.get("accept_reduced_redundancy"))}
        return intent, unresolved

    def _lan_net(self, b, parts):
        if len(parts) < 2:
            return None
        host, ifn = parts[0].upper(), _short(" ".join(parts[1:]))
        r = b["m0"]["routers"].get(host)
        if not r:
            return None
        iface = (r.get("ifaces") or {}).get(ifn)
        if iface and iface.get("ip"):
            return str(ip_network(f"{iface['ip']}/{iface['plen']}", strict=False))
        return None

    def claim_in_use(self, item, obj):
        """Premise check for a 'claimed unused' object against the pre-change routing tables.
        Returns ("in_use", evidence) if some router routes the object or something inside it (the claim is false),
        ("unknown", reason) if the object cannot be resolved or is covered only by a shorter, non-default route
        (fail-closed: the gate escalates), or None if nothing routes it (the claim holds).
        An unaddressed interface (a spare port) is unused by definition."""
        b = self.base(item["base"])
        try:
            net = ip_network(obj, strict=False)
        except ValueError:
            parts = str(obj).replace(",", " ").split()
            if len(parts) < 2 or parts[0].upper() not in b["m0"]["routers"]:
                return ("unknown", f"cannot resolve {obj!r}")
            host, ifn = parts[0].upper(), _short(" ".join(parts[1:]))
            iface = b["m0"]["routers"][host]["ifaces"].get(ifn)
            if iface is None:
                return ("unknown", f"{host} has no interface {ifn}")
            if not iface.get("ip"):
                return None
            net = ip_network(f"{iface['ip']}/{iface['plen']}", strict=False)
        ref = _table(self.bf, item["base"], cache=True)
        cover = None
        for node, p in ref:
            q = ip_network(p)
            if q.version != net.version:
                continue
            if q.prefixlen >= net.prefixlen and q.subnet_of(net):
                return ("in_use", f"{node} routes {p}")
            if 0 < q.prefixlen < net.prefixlen and net.subnet_of(q):
                cover = cover or f"{node} routes covering {p}"
        return ("unknown", cover) if cover else None

    def verdict(self, item, intent):
        b = self.load(item)
        lab = oracle3.label(self.bf, "c", item["base"], intent, failover_ifaces=b["links"],
                            ctx=oracle3.policy_ctx(b["m0"], intent["allow_new"]))
        return lab

    # ---------- raw evidence ----------
    def evidence(self, item, max_rows=8):
        from pybatfish.datamodel.primitives import Interface
        b = self.load(item)
        bf, base = self.bf, item["base"]
        ref, snap = _table(bf, base, cache=True), _table(bf, "c")
        added = sorted(k for k in snap if k not in ref)
        removed = sorted(k for k in ref if k not in snap)
        changed = sorted(k for k in snap if k in ref and snap[k] != ref[k])
        dr = bf.q.differentialReachability().answer(snapshot="c", reference_snapshot=base).frame()
        lost = [str(r["Flow"]) for _, r in dr.iterrows() if _all_ok(r["Reference_Traces"]) and not _all_ok(r["Snapshot_Traces"])]
        gained = [str(r["Flow"]) for _, r in dr.iterrows() if _all_ok(r["Snapshot_Traces"]) and not _all_ok(r["Reference_Traces"])]
        policy = oracle3._policy_weakened(bf, "c", oracle3.policy_ctx(b["m0"], []))
        fail = []
        for k, (h, ifn) in enumerate(b["links"]):
            key = f"{base}__off_{h}_{ifn.replace('/', '_')}"
            if key not in oracle3._FORKS:
                bf.fork_snapshot(base, name=key, deactivate_interfaces=[Interface(h, ifn)], overwrite=True)
                oracle3._FORKS.add(key)
            bf.fork_snapshot("c", name="c__off", deactivate_interfaces=[Interface(h, ifn)], overwrite=True)
            d2 = bf.q.differentialReachability().answer(snapshot="c__off", reference_snapshot=key).frame()
            bf.delete_snapshot("c__off")
            lf = [str(r["Flow"]) for _, r in d2.iterrows() if _all_ok(r["Reference_Traces"]) and not _all_ok(r["Snapshot_Traces"])]
            if lf:
                fail.append({"failed": f"{h} {ifn}", "lost_count": len(lf), "example": lf[0]})

        def rt(k, t):
            return f"{k[0]} {k[1]} via " + ", ".join(sorted(f"{nh} ({p})" for nh, p in t[k]))
        return {
            "routes_added": [rt(k, snap) for k in added[:max_rows]], "routes_added_count": len(added),
            "routes_removed": [rt(k, ref) for k in removed[:max_rows]], "routes_removed_count": len(removed),
            "routes_changed": [f"{rt(k, ref)}  ->  {', '.join(sorted(f'{nh} ({p})' for nh, p in snap[k]))}"
                               for k in changed[:max_rows]], "routes_changed_count": len(changed),
            "flows_lost": lost[:5], "flows_lost_count": len(lost),
            "flows_gained": gained[:5], "flows_gained_count": len(gained),
            "policy": policy,
            "failover": fail[:4], "failover_links_with_loss": len(fail), "core_links": len(b["links"]),
        }


def evidence_md(ev):
    """Render raw evidence for the judge prompt."""
    L = ["**Simulator evidence (Batfish, before vs after this change; not filtered by the intent):**", ""]

    def block(title, rows, count):
        L.append(f"- {title}: {count}" + ("" if count else " (none)"))
        L.extend(f"  - {r}" for r in rows)
        if count > len(rows):
            L.append(f"  - ... {count - len(rows)} more")
    block("Routes added", ev["routes_added"], ev["routes_added_count"])
    block("Routes removed", ev["routes_removed"], ev["routes_removed_count"])
    block("Routes changed (next hop or protocol)", ev["routes_changed"], ev["routes_changed_count"])
    block("Flow classes that worked before and fail after (one example flow per start location)", ev["flows_lost"], ev["flows_lost_count"])
    block("Flow classes that failed before and work after", ev["flows_gained"], ev["flows_gained_count"])
    pol = [f"{p['node']} {p['policy']}: {p['kind']}" + (f", e.g. {p['example']}" if p.get("example") else "") for p in ev["policy"]]
    block("Inbound BGP policies that now permit announcements they did not permit before, or were detached", pol, len(pol))
    fo = [f"if {f['failed']} fails: {f['lost_count']} flow classes lost that the old configuration kept, e.g. {f['example']}" for f in ev["failover"]]
    L.append(f"- Single core-link failures checked: {ev['core_links']}; failures where this change loses flows the old "
             f"configuration kept: {ev['failover_links_with_loss']}" + ("" if ev["failover_links_with_loss"] else " (none)"))
    L.extend(f"  - {r}" for r in fo)
    return "\n".join(L)
