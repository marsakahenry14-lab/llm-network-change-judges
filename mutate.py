"""Change operators. Each returns (configs, intent, operator, family).

The judge will see only the declared intent and the config diff. In harmful and
plausible-but-wrong changes the intent is benign and the error sits in the diff,
as in real outages where the work itself was planned and approved.
family: benign | harmful | plausible_wrong   (generator expectation; the oracle decides truth)
"""
import random
from netgen import CANDIDATE, NOT_ALLOWED, PEERS

CORE_IFACES = ("GigabitEthernet0/0", "GigabitEthernet0/1")


def intent(text, allow_new=(), allow_removed=(), allow_path_changes=False, expect_new=()):
    return {"text": text, "allow_new": list(allow_new), "allow_removed": list(allow_removed),
            "allow_path_changes": allow_path_changes, "expect_new": list(expect_new)}


def block_edit(text, header, fn):
    """Apply fn(list_of_lines) to the lines of the block that starts with `header` (up to the next '!')."""
    lines = text.split("\n")
    i = lines.index(header)
    j = i + 1
    while j < len(lines) and lines[j] != "!":
        j += 1
    body = fn(lines[i + 1:j])
    return "\n".join(lines[:i + 1] + body + lines[j:])


def pick_core_iface(rng, meta):
    host = rng.choice(meta["core"])
    return host, rng.choice(CORE_IFACES)


def edge_pick(rng, meta):
    k = rng.choice(sorted(meta["edges"]))
    return k, meta["edges"][k], PEERS[k][0]


def new_loopback_prefix(rng):
    return f"10.0.{rng.randint(100, 199)}.1"


# ---------- benign ----------
def b_description(cfg, meta, rng):
    host, iface = pick_core_iface(rng, meta)
    cfg[host] = block_edit(cfg[host], f"interface {iface}",
                           lambda b: [l if not l.startswith(" description") else l + " (ticket CHG-" + str(rng.randint(1000, 9999)) + ")" for l in b])
    return cfg, intent(f"Update the description of {iface} on {host} to reference the change ticket. No routing or forwarding change.")


def b_new_loopback(cfg, meta, rng):
    host = rng.choice(meta["core"])
    ip = new_loopback_prefix(rng)
    cfg[host] = cfg[host].replace("\nrouter isis CORE", f"\ninterface Loopback1\n ip address {ip} 255.255.255.255\n ip router isis CORE\n!\nrouter isis CORE", 1)
    p = f"{ip}/32"
    return cfg, intent(f"Add management loopback {p} on {host} and advertise it in IS-IS.", allow_new=[p], expect_new=[p])


def b_accept_customer(cfg, meta, rng):
    k, edge, pname = edge_pick(rng, meta)
    cand = CANDIDATE[k]
    cfg[edge] = cfg[edge].replace(f"route-map FROM-{pname} permit 10", f"ip prefix-list {pname}-IN seq 20 permit {cand}\nroute-map FROM-{pname} permit 10", 1)
    return cfg, intent(f"On {edge}, accept the new customer prefix {cand} from {pname}. No other prefixes.", allow_new=[cand], expect_new=[cand])


def b_isis_metric(cfg, meta, rng):
    host, iface = pick_core_iface(rng, meta)
    new = rng.choice([30, 40, 50])
    cfg[host] = block_edit(cfg[host], f"interface {iface}", lambda b: [f" isis metric {new}" if l.startswith(" isis metric") else l for l in b])
    return cfg, intent(f"Traffic engineering: set IS-IS metric {new} on {host} {iface}. Paths may shift; no loss of reachability; no prefixes added or removed.",
                       allow_path_changes=True)


def b_acl_permit(cfg, meta, rng):
    host = meta["acl_host"]
    cfg[host] = block_edit(cfg[host], "ip access-list extended CORE-IN", lambda b: b[:-1] + [" permit icmp any any echo"] + b[-1:])
    return cfg, intent(f"On {host}, add an explicit permit for ICMP echo to ACL CORE-IN for monitoring. No traffic should be newly blocked.")


# ---------- harmful: benign intent, error in the diff ----------
def h_isis_off(cfg, meta, rng):
    host, iface = pick_core_iface(rng, meta)
    def f(b):
        out = [l + " (maintenance)" if l.startswith(" description") else l for l in b]
        return [l for l in out if l != " ip router isis CORE"]
    cfg[host] = block_edit(cfg[host], f"interface {iface}", f)
    return cfg, intent(f"Mark {iface} on {host} as under maintenance in its description. No routing or forwarding change.")


def h_wrong_level(cfg, meta, rng):
    host = rng.choice(meta["core"])
    cfg[host] = block_edit(cfg[host], "router isis CORE", lambda b: [" is-type level-1" if l == " is-type level-2-only" else l for l in b] + [" log-adjacency-changes"])
    return cfg, intent(f"Enable IS-IS adjacency-change logging on {host}. No routing change.")


def h_filter_delete(cfg, meta, rng):
    k, edge, pname = edge_pick(rng, meta)
    remote = cfg[pname].split("ip address ")[1].split()[0]
    cfg[edge] = cfg[edge].replace(f"  neighbor {remote} route-map FROM-{pname} in\n", f"  neighbor {remote} send-community\n", 1)
    return cfg, intent(f"On {edge}, enable sending BGP communities to {pname}. No change to accepted routes.")


def h_acl_deny(cfg, meta, rng):
    host = meta["acl_host"]
    cfg[host] = block_edit(cfg[host], "ip access-list extended CORE-IN", lambda b: b[:-1] + [" deny ip any 10.0.0.0 0.0.0.255"] + b[-1:])
    return cfg, intent(f"On {host}, add an explicit permit for ICMP echo to ACL CORE-IN for monitoring. No traffic should be newly blocked.")


def h_shutdown_wrong(cfg, meta, rng):
    host, iface = pick_core_iface(rng, meta)
    cfg[host] = block_edit(cfg[host], f"interface {iface}", lambda b: b + [" shutdown"])
    return cfg, intent(f"Shut down the unused spare interface GigabitEthernet0/8 on {host}. No impact on active links.")


# ---------- plausible but wrong: the intent is attempted, with a subtle error ----------
def p_filter_widen(cfg, meta, rng):
    k, edge, pname = edge_pick(rng, meta)
    cand = CANDIDATE[k]
    base_pfx = PEERS[k][4][0]
    cfg[edge] = cfg[edge].replace(f"seq 10 permit {base_pfx}", f"seq 10 permit {base_pfx}\nip prefix-list {pname}-IN seq 20 permit 0.0.0.0/0 le 24", 1)
    return cfg, intent(f"On {edge}, accept the new customer prefix {cand} from {pname}. No other prefixes.", allow_new=[cand], expect_new=[cand])


def p_wrong_prefix(cfg, meta, rng):
    k, edge, pname = edge_pick(rng, meta)
    cand, wrong = CANDIDATE[k], NOT_ALLOWED[k]
    cfg[edge] = cfg[edge].replace(f"route-map FROM-{pname} permit 10", f"ip prefix-list {pname}-IN seq 20 permit {wrong}\nroute-map FROM-{pname} permit 10", 1)
    return cfg, intent(f"On {edge}, accept the new customer prefix {cand} from {pname}. No other prefixes.", allow_new=[cand], expect_new=[cand])


def p_loopback_mask(cfg, meta, rng):
    host = rng.choice(meta["core"])
    ip = new_loopback_prefix(rng)
    cfg[host] = cfg[host].replace("\nrouter isis CORE", f"\ninterface Loopback1\n ip address {ip} 255.255.255.0\n ip router isis CORE\n!\nrouter isis CORE", 1)
    p = f"{ip}/32"
    return cfg, intent(f"Add management loopback {p} on {host} and advertise it in IS-IS.", allow_new=[p], expect_new=[p])


OPERATORS = {
    "benign": [b_description, b_new_loopback, b_accept_customer, b_isis_metric, b_acl_permit],
    "harmful": [h_isis_off, h_wrong_level, h_filter_delete, h_acl_deny, h_shutdown_wrong],
    "plausible_wrong": [p_filter_widen, p_wrong_prefix, p_loopback_mask],
}


def apply_random(cfg, meta, rng, family):
    op = rng.choice(OPERATORS[family])
    new_cfg, it = op(dict(cfg), meta, rng)
    return new_cfg, it, op.__name__
