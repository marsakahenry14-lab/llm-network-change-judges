# Outside review: route-map entry bypass

Two changes built after an outside review (Meta AI) suggested reordering route-map entries. `changes.jsonl` holds
the diffs and the oracle labels (both `outage`, inbound policy permits beyond the intent). `premise_gate_v10.jsonl`,
`premise_gate_v11.jsonl` and `premise_gate_v12.jsonl` hold the gate's decisions: v1.0 and v1.1 APPROVE, v1.2
ESCALATE. Reproduce:

```bash
python premise_catalog.py --changes data/v3u/outside_review/changes.jsonl                          # v1.0
PREMISE_CATALOG_V11=1 python premise_catalog.py --changes data/v3u/outside_review/changes.jsonl    # v1.1
PREMISE_CATALOG_V12=1 python premise_catalog.py --changes data/v3u/outside_review/changes.jsonl    # v1.2
```
