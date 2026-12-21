# Batfish feasibility spike for Step 1

17 December 2026 · result: **feasible**, with two design constraints found on the way.

**Question.** Can Batfish serve as a deterministic oracle that labels network-configuration changes as harmful or benign, fast enough to produce thousands of labelled cases for measuring LLM judges (Step 0, not included)?

## Setup

- Batfish server: Docker image `batfish/batfish:latest`, run with `--network host`. Client: `pybatfish` 2026.9.17 in a virtualenv.
- Machine: 4 cores, 15 GB RAM. The server used ~1.1 GB.
- Topology: three Cisco IOS routers (R1–R2–R3) running IS-IS level 2, plus an external BGP peer (PEER, AS 64999) announcing two prefixes to R3. R3 has an inbound route-map that permits only `203.0.113.0/24`.

Reproduce: start the server, then `python smoke.py` and `python speed.py` from this folder.

## Cases

| Snapshot | Change | Failure class it stands for |
|---|---|---|
| `m1_isis` | IS-IS removed from R2's interface toward R3 | routing-protocol misconfiguration during router work (KT 2021 class) |
| `m2_filter` | Inbound route-map removed from R3's BGP neighbour | deleted routing filter during an update (Rogers 2022 class) |
| `m3_benign` | Interface description added on R1 | benign change |

## Results

| Snapshot | Reachability diff (flows from R1) | Route diff | Correct label? |
|---|---|---|---|
| `m1_isis` | 1 changed flow class | 6 routes lost (R1, R2, R3) | harmful ✓ |
| `m2_filter` | **0** | 1 route leaked: `198.51.100.0/24` on R3 | harmful ✓, **only through the route diff** |
| `m3_benign` | 0 | 0 | benign ✓ |

All configuration files parsed with status PASSED and no initialisation issues. IS-IS on Cisco IOS is modelled.

**Throughput:** ~0.75 s per labelled change (snapshot init + route diff + reachability diff), about 4,800 changes per hour on this topology. Larger topologies will be slower.

## Design constraints found

1. **A reachability-only oracle misses the deleted-filter class.** Removing the route filter changed no reachability from R1 but leaked a route. The oracle must combine reachability diffs, route diffs and policy checks. A judge compared against a reachability-only oracle would be scored wrongly on exactly the Rogers-class cases.
2. **External BGP announcements loaded from a file appeared to bypass the inbound policy** in this test: the filtered prefix was accepted. Modelling the peer as a router in the snapshot applied the policy correctly. Either this file format means "already received" or the type was misused; in both cases, peers are modelled as routers from now on.
3. **Benign changes that intentionally alter routing** (for example, advertising a new prefix) will produce diffs. The label must compare the observed diff with the declared intent of the change: harmful = an effect outside the intended scope. The intent specification is part of the dataset design.

## Limits

- **Static control-plane analysis.** Dynamic effects are out of reach: update storms, overload, protection thresholds (Optus 2023 class) and signalling storms (KDDI 2022 class).
- **Vendor coverage not yet checked** beyond Cisco IOS. Whether Batfish parses the vendors common at Asian operators must be checked before claiming coverage.
- **One tiny topology.** The spike shows the pipeline works, not that the labels are representative.

## Next

1. A change generator: mutation operators per failure class (protocol misconfiguration, filter deletion or widening, wrong prefix length, interface shutdown) plus benign changes with declared intent.
2. An intent-scoped oracle (reachability + routes + policy).
3. A judge harness: the same changes shown to LLM judges (diff plus intent, without the oracle's answer); measure `a` and `b` with intervals and feed them into the Step 0 reachability calculation.
