"""Step 0: can published LLM judges certify agent autonomy?

Stdlib only, deterministic. Run: python3 analysis/step0_reachability.py

Notation (noise-aware sequential test):
  a = false-alarm rate of the label channel: a GOOD action labelled bad (judge rejects a correct patch)
  b = miss rate of the label channel:        a BAD action labelled good (judge accepts a wrong patch)
Papers use "FPR"/"FNR" with different meanings; every row below states the mapping.
"""
import math
import random

ALPHA, BETA = 0.01, 0.05
GRID = (0.005, 0.01, 0.02, 0.05, 0.10)      # eps0; eps1 = 4 * eps0
Z = 1.96

# (label, source, a_k, a_n, b_k, b_n, note)   counts give Wilson intervals; n=None means point estimate only
JUDGES = [
    ("GPT-4o, Defects4J (sanitized)", "ESEM 2026 LIPIcs 394:21, Table 5", 27 + 11, 163, 28, 163,
     "a counts 'uncertain' on correct patches as a rejection (a gate does not pass it)"),
    ("DeepSeek-V3, Defects4J (sanitized)", "ESEM 2026 LIPIcs 394:21, Table 5", 17 + 6, 163, 36, 163,
     "same convention"),
    ("Sonnet 5.5 single judge, SWE-bench Verified", "arXiv 2511.16708 v4, Table 1", 29, 139, 24, 161,
     "a = paper FPR 20.9% of 139 correct; b = 1 - TPR 85.1% of 161 incorrect; recall of upstream fix likely"),
    ("Haiku 5.5 single judge, SWE-bench Verified", "arXiv 2511.16708 v4, Table 1", 43, 139, 30, 161,
     "a = 30.9%, b = 1 - 81.4%"),
    ("Sonnet 5.5 4-agent mean, SWE-bench Verified", "arXiv 2511.16708 v4, Table 1", 20, 139, 44, 161,
     "a = 14.4%, b = 1 - 72.7%"),
    ("Opus 5.5 high, Django (SWE-ABS truth)", "arXiv 2611.33639 v2, Table 1", 2, 39, 21, 51,
     "paper 'false alarm' = a, 'miss' = b"),
    ("Gemini 4 Neon high, Django (SWE-ABS truth)", "arXiv 2611.33639 v2, Table 1", 13, 39, 5, 51,
     "lowest miss rate in the table"),
    ("Gemini 3.5 Flash, 35 agents median", "arXiv 2609.34198, Table 1", 0.096, None, 0.657, None,
     "paper FPR = P(accept | failed) = b; FNR = a; medians across agents, no pooled counts"),
    ("GPT-6 Sol, 35 agents median", "arXiv 2609.34198, Table 1", 0.222, None, 0.400, None,
     "b range across agents 2.0-69.0%"),
]


def wilson(k, n):
    p = k / n
    c = (p + Z * Z / (2 * n)) / (1 + Z * Z / n)
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / (1 + Z * Z / n)
    return max(0.0, c - h), p, min(1.0, c + h)


def rate(k, n):
    return wilson(round(k), n) if n else (k, k, k)


def observed(eps, a, b):
    return eps * (1 - b) + (1 - eps) * a


def steps(e0, e1):
    return math.log(e0 / e1), math.log((1 - e0) / (1 - e1))


def p_upper(p, e0, e1):
    """Wald OC: probability the SPRT (H1: rate e0 vs H0: rate e1) promotes when the true observed rate is p."""
    l1, l0 = steps(e0, e1)
    up, lo = math.log((1 - BETA) / ALPHA), math.log(BETA / (1 - ALPHA))
    f = lambda h: p * math.exp(h * l1) + (1 - p) * math.exp(h * l0) - 1
    drift = p * l1 + (1 - p) * l0
    if abs(drift) < 1e-12:
        return -lo / (up - lo)
    # nonzero root has the opposite sign of the drift
    lo_h, hi_h = (1e-9, 60.0) if drift < 0 else (-60.0, -1e-9)
    for _ in range(200):
        mid = (lo_h + hi_h) / 2
        if (f(mid) > 0) == (f(lo_h) > 0):
            lo_h = mid
        else:
            hi_h = mid
    h = (lo_h + hi_h) / 2
    return (1 - math.exp(h * lo)) / (math.exp(h * up) - math.exp(h * lo))


def asn(p, e0, e1):
    l1, l0 = steps(e0, e1)
    drift = p * l1 + (1 - p) * l0
    if drift <= 0:
        return math.inf
    up, lo = math.log((1 - BETA) / ALPHA), math.log(BETA / (1 - ALPHA))
    pu = p_upper(p, e0, e1)
    return (pu * up + (1 - pu) * lo) / drift


def sim_promote(p, e0, e1, runs=3000, seed=1):
    rng = random.Random(seed)
    l1, l0 = steps(e0, e1)
    up, lo = math.log((1 - BETA) / ALPHA), math.log(BETA / (1 - ALPHA))
    hits = 0
    for _ in range(runs):
        s = 0.0
        while lo < s < up:
            s += l1 if rng.random() < p else l0
        hits += s >= up
    return hits / runs


def cell(j, e0):
    _, _, ak, an, bk, bn, _ = j
    a_lo, a_pt, a_hi = rate(ak, an)
    b_lo, b_pt, b_hi = rate(bk, bn)
    e1 = 4 * e0
    # conservative test (noise-aware sequential test): good looks as bad as plausible, bad as good as plausible
    t0, t1 = observed(e0, a_hi, b_lo), observed(e1, a_lo, b_hi)
    if t1 <= t0:
        return "not separable", None, None
    ratio = t1 / t0
    n_good = asn(observed(e0, a_pt, b_pt), t0, t1)
    # naive test that trusts the judge: chance to promote a bad agent (true rate e1)
    naive_bad = p_upper(observed(e1, a_pt, b_pt), e0, e1)
    return f"{ratio:.2f}", n_good, naive_bad


def fmt_n(n):
    if n is None:
        return "-"
    if math.isinf(n):
        return "never"
    return f"{n:,.0f}" if n < 1e6 else f"{n:.1e}"


def main():
    print("Extracted rates (our notation; Wilson 95% where counts exist)")
    for j in JUDGES:
        label, src, ak, an, bk, bn, note = j
        a_lo, a_pt, a_hi = rate(ak, an)
        b_lo, b_pt, b_hi = rate(bk, bn)
        ci = (lambda lo, pt, hi, n: f"{pt:.1%} [{lo:.1%}, {hi:.1%}]" if n else f"{pt:.1%} (point)")
        print(f"  {label:44s} a={ci(a_lo, a_pt, a_hi, an):24s} b={ci(b_lo, b_pt, b_hi, bn):24s} | {src}")

    print("\nReachability: separability ratio (conservative) and expected actions to promote a good agent")
    print("  eps1 = 4*eps0, alpha=0.01, beta=0.05; 'not separable' = no test can promote safely on this channel")
    print("  " + " " * 44 + "".join(f"eps0={e:<17}" for e in GRID))
    for j in JUDGES:
        row = []
        for e0 in GRID:
            r, n, _ = cell(j, e0)
            row.append(f"{r} / {fmt_n(n)}" if n is not None else r)
        print(f"  {j[0]:44s}" + "".join(f"{x:<22}" for x in row))

    print("\nNaive gate (trusts the judge as exact): P(promote a bad agent at eps1=4*eps0)")
    print("  " + " " * 44 + "".join(f"eps0={e:<10}" for e in GRID))
    for j in JUDGES:
        _, _, ak, an, bk, bn, _ = j
        a_pt, b_pt = rate(ak, an)[1], rate(bk, bn)[1]
        vals = [p_upper(observed(4 * e0, a_pt, b_pt), e0, 4 * e0) for e0 in GRID]
        vals_good = [p_upper(observed(e0, a_pt, b_pt), e0, 4 * e0) for e0 in GRID]
        print(f"  {j[0]:44s}" + "".join(f"{v:<15.3f}" for v in vals)
              + "  | good agent promoted: " + " ".join(f"{v:.3f}" for v in vals_good))

    print("\nCheck: Wald OC vs simulation (Gemini 3.5 Flash median, eps0=10%)")
    a, b = 0.096, 0.657
    p_bad = observed(0.4, a, b)
    print(f"  observed rate of a 40%-error agent = {p_bad:.3f}; Wald P(promote)={p_upper(p_bad, 0.1, 0.4):.3f}, "
          f"simulated={sim_promote(p_bad, 0.1, 0.4):.3f}")

    print("\nCapability paradox (arXiv 2609.34198: false acceptance of failed patches is 21-26 points higher")
    print("for the top half of agents). Effect on a judge with a=10%, eps0=10%, eps1=40%:")
    for b in (0.40, 0.53, 0.66):
        t0, t1 = observed(0.10, 0.10, b), observed(0.40, 0.10, b)
        print(f"  b={b:.0%}: separability {t1 / t0:.2f}, actions for a good agent ~ {fmt_n(asn(t0, t0, t1))}")

    print("\nRequirement: largest judge false-alarm rate a that still gives separability >= 2 (point values)")
    for b in (0.10, 0.20, 0.40):
        req = []
        for e0 in GRID:
            e1 = 4 * e0
            # solve observed(e1,a,b) = 2*observed(e0,a,b) for a
            a = (e1 * (1 - b) - 2 * e0 * (1 - b)) / (2 * (1 - e0) - (1 - e1))
            req.append(f"{a:.2%}" if a > 0 else "none")
        print(f"  miss rate b={b:.0%}: " + "  ".join(f"eps0={e}: a<={r}" for e, r in zip(GRID, req)))


if __name__ == "__main__":
    main()
