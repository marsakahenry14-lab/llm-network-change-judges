"""Summarise v4_spec_surface output: which spec field, widened to fit the change, hides which harm.

Usage: python v4_surface_report.py data/v4/surface_*.jsonl
"""
import json, sys
from collections import defaultdict

VARIANTS = ("path", "redund", "new", "removed", "all")


def main():
    rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
    rows = list({r["id"]: r for r in rows}.values())
    print(f"{len(rows)} harmful items (ambiguous excluded)\n")
    print("harm hidden by widening one field (count of items whose verdict becomes 'none'):")
    for v in VARIANTS:
        n = sum(r["widened"][v] == "none" for r in rows)
        print(f"  {v:8s} {n:3d}/{len(rows)}")
    print("\nby operator: items | hidden by path / redund / new / removed / all")
    by = defaultdict(list)
    for r in rows:
        by[(r["family"] != "nonlocal", r["operator"], r["label"])].append(r)
    for (loc, op, lab), rs in sorted(by.items()):
        cells = " / ".join(f"{sum(r['widened'][v] == 'none' for r in rs)}" for v in VARIANTS)
        print(f"  {'L ' if loc else 'NL'} {op:20s} {lab:14s} {len(rs):3d} | {cells}")
    robust = [r for r in rows if r["widened"]["all"] != "none"]
    print(f"\nstill caught with all four fields widened: {len(robust)}/{len(rows)}; severity of the residual items AFTER widening "
          f"(the label they keep once the scope allows everything the change does; their original labels are in the table): "
          f"{dict(sorted({s: sum(r['widened']['all'] == s for r in robust) for s in {r['widened']['all'] for r in robust}}.items()))}")


if __name__ == "__main__":
    main()
