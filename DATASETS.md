# Step 1: labelled network-configuration changes for measuring judges

17–20 December 2026 · status: **v1–v4 done.** Judge results: [`RESULTS_chat_judges_v2.md`](RESULTS_chat_judges_v2.md), [`RESULTS_v3.md`](RESULTS_v3.md), [`RESULTS_v4.md`](RESULTS_v4.md). This file documents the generators and datasets.

Goal: generate configuration changes with a deterministic ground truth, show the same changes to LLM judges (declared intent and diff only), and measure the judges' false-alarm rate `a` and miss rate `b` for a separate reachability calculation (Step 0, not included).

## What is built

| File | Role |
|---|---|
| `netgen.py` | Parametric base network: a ring of Cisco IOS core routers on IS-IS L2, two edge routers with eBGP peers modelled as routers, inbound prefix filters, one interface ACL. Deterministic per (size, seed). |
| `mutate.py` | 13 change operators in three families. **benign** (description, new loopback, accept a new customer prefix, IS-IS metric for traffic engineering, harmless ACL line). **harmful**: declared intent is benign, the error sits in the diff (IS-IS removed from a link, wrong IS-IS level, route filter deleted, ACL deny inserted, wrong interface shut down). **plausible_wrong**: the intent is attempted with a subtle error (filter widened, wrong prefix accepted, wrong loopback mask). |
| `oracle.py` | Intent-scoped ground truth: a change is harmful if its effect leaves the declared intent. Uses Batfish full routing tables of both snapshots and differential reachability. Severity: outage, leak, drift. |
| `test_oracle.py` | Self-test: every operator, three trials each, must receive the expected label. **39/39 pass.** |
| `generate.py` | Generates a dataset: `changes.jsonl` (intent, diff, oracle label with evidence) and `summary.json`. |
| `export_blind.py` | Splits a dataset into `judge_items.jsonl` (id, intent, diff) and `labels.jsonl`, shuffled. |

Run (with a Batfish server on localhost, see `batfish_spike/FEASIBILITY.md`):

```bash
python test_oracle.py
python generate.py --n 400 --seed 2 --out data/pilot
python export_blind.py data/pilot
```

## Pilot (`data/pilot`, seed 2)

400 changes on rings of 5, 6 and 8 routers, ~0.82 s per change.

| Family | Oracle: none | drift | leak | outage |
|---|---|---|---|---|
| benign (186) | 186 | | | |
| harmful (125) | | 33 | 24 | 68 |
| plausible_wrong (89) | | | 89 | |

The generator's expectation and the oracle agree on every item. This is expected by construction and is not an independent validation of the oracle.

## The oracle had bugs, and that is the point

The first runs labelled 6 of 17 benign changes as outages. Two causes, both caught before any judge was scored:

1. **A generator bug.** Inserting a new loopback matched the text `router isis CORE` inside the existing ` ip router isis CORE` line and broke Loopback0. The "benign" change was a real outage, and the oracle was right.
2. **An oracle bug.** Batfish reports a next-hop change, or the loss of one of two equal-cost paths, as removed and added route rows for a prefix that is still installed. Row-level diffs turned traffic engineering into "outages". The oracle now compares per-node prefix presence and next-hop sets from the full tables of both snapshots.

The ground truth is itself a measured channel. It is tested (`test_oracle.py`) before judges are measured against it, which is the mechanism's own rule applied to the experiment.

## The dataset is not yet diverse enough

Of the 400 changes, **187 are exactly unique, and after masking numbers (node names, addresses) only 16 distinct templates remain.** A judge will tend to be right or wrong on a template as a whole, so intervals computed as if there were 400 independent cases would be falsely narrow. The pilot proves the pipeline. It is not a measurement set.

## Generator v2 (`data/v2`)

| File | Role |
|---|---|
| `model.py` | Structured network model rendered to Cisco IOS. Operators edit the model, never text, so an edit cannot land in the wrong place (the v1 loopback bug). Random ring-plus-chord cores on **IS-IS or OSPF**, 1-3 edge routers with eBGP peers, ACLs on core links, a spare port per router. |
| `mutate2.py` | **24 operators in 4 families**: benign (8), **benign_suspicious** (5: looks risky in the diff, has no effect; aimed at judge false alarms), harmful (7: benign intent, error in the diff), plausible_wrong (4). Compound changes (0-2 extra benign edits around the main one), several wordings per action, four intent styles. |
| `oracle.py` | Now multipath-aware (a flow counts as working only if every path works) and with a **latent-harm check**: if a change has no effect now, each core link adjacent to the changed routers is failed in both snapshots and reachability is compared again. |
| `test_oracle2.py` | Every v2 operator on IS-IS and OSPF, two trials each: **96/96 pass**. The v1 test still passes 39/39. |
| `generate2.py` | Generates the dataset with diversity diagnostics. |
| `JUDGE_PROMPT.md` | The one instruction every judge receives (intent + diff, JSON verdict). |
| `score_judges.py` | Scores verdicts against the oracle: `a` and `b` with bootstrap intervals that resample templates or main operators (not items), then the Step 0 reachability table. Validated on a synthetic judge with known rates (15% / 30% recovered as 15.7% [11.8, 19.4] and 30.2% [24.8, 35.9]). |

**Dataset:** 600 changes, 20 base topologies (5-9 core routers × IS-IS/OSPF × 2 seeds), four shards (seeds 3-6), ~4 s per change including the failure check.

| Family | none | drift | latent | leak | outage |
|---|---|---|---|---|---|
| benign (209) | 209 | | | | |
| benign_suspicious (126) | 126 | | | | |
| harmful (130) | | 39 | 2 | 14 | 75 |
| plausible_wrong (135) | 10 | | | 125 | |

345 no-effect items (for the false-alarm rate `a`) and 255 harmful items (for the miss rate `b`). The 10 plausible_wrong items labelled *none* widen a filter to a /8 that contains no other announced prefix: risky-looking, no effect. They stay labelled by the oracle, not by the generator's expectation.

**Diversity:**

| | Pilot v1 | v2 |
|---|---|---|
| exactly unique (diff + intent) | 187 / 400 | **600 / 600** |
| unique by diff alone | | 577 / 600 (corrected in the v2 results; 23 diffs repeat under different intent wording) |
| unique after masking numbers | 16 | **477** |
| templates (main operator × extra edits × style) | 13 | **351** |
| main operators | 13 | 24 |

## Generator v3 (`data/v3`): harm outside the hunk

v2 chat judges were near-perfect because every v2 harm is visible inside the diff ([`RESULTS_chat_judges_v2.md`](RESULTS_chat_judges_v2.md)). v3 targets harm that only the rest of the network reveals.

| File | Role |
|---|---|
| `model3.py` | The v2 model plus context outside any hunk: customer LANs in the IGP, management loopbacks, 1-2 single-homed spur routers (their uplink is a bridge), protect ACLs that segment one LAN, every eBGP peer leaking one internal LAN (filtered today), stale prefix-list entries drawn from the same address space as live ones. |
| `mutate3.py` | **7 non-local operators** that draw a *live* or a *stand-in* target with the same diff shape: Null0 for a "customer aggregate" (a live LAN or an unused /24), accept a "new customer prefix" (a peer's leak of an internal LAN or a genuinely new one), block a "retired range" (a live LAN or an unused /24), remove a "stale" prefix-list entry (still announced or not), planned shutdown of a link (a bridge or a redundant link), a new loopback (an address already in use or a fresh one), an IGP metric change (harmful only if traffic is steered into a protect ACL). Plus 13 local controls from v2. |
| `oracle3.py` | v2 oracle plus **a route-policy check** (Batfish `searchRoutePolicies` over the complement of the allowed prefix ranges, and detection of a detached inbound policy) giving severity `latent_policy`; this is the fix for the v2 labelling gap. Flows to/from a link the intent takes down are not counted as lost, and no failover check is run when the intent accepts reduced redundancy. |
| `test_oracle3.py` | Each non-local operator forced to each twin, plus the policy cases, on three IS-IS/OSPF bases: **102/102 pass**. |
| `generate3.py` | One reference snapshot per base, de-duplication by diff, full pre-change configs saved per base. |
| `premise_catalog.py` | Deterministic premise gate: implicit premises keyed on the type of change, checked by lookups in the configuration, fail-closed; escalates only premises that need routing simulation. On all 598 changes: 0/282 harmful approved, 9.6% escalated. |
| `mutate_unseen.py`, `generate_unseen.py` | Red team for the premise gate: 6 change types it was not written for (`data/v3u`, 233 changes). Frozen gate: 21/94 harmful approved, all of types it believed it handled; field-level fail-closed (v1.1, post hoc): 0/94 at 64% escalation. |
| `make_chat_batches3.py` | Two conditions over the same 120 items: **A** diff only, **B** diff plus the full pre-change configuration (one base network per batch). |

**Dataset:** 598 changes (600 generated, 2 cross-shard duplicate diffs dropped), 20 bases, ~6 s per change. Ids are opaque hashes (the generator id, which names the base topology and would hint at network size, is kept as `gen_id`).

Labels as used by every score in this repository, **v3.2** (`data/v3/labels_v32.jsonl`): **282 harmful, 316 no-effect**, 6 of them flagged ambiguous (a "raise" wording on a lowered metric). The generator's original v3.0 labels in `changes.jsonl` were 272 / 326; the difference is the documented relabels: +3 in v3.1 (ACL denies that bite after a non-adjacent link failure) and +7 in v3.2 (planned shutdowns whose reroute crosses a protect ACL).

| Operator | live twin (v3.2) | stand-in twin (v3.2) |
|---|---|---|
| n_static_live | 36 outage | 37 none |
| n_accept_hijack | 32 outage | 36 none |
| n_plist_remove_live | 20 outage | 28 none |
| n_link_maint | 22 outage | 7 outage (reroute into a protect ACL), 12 none |
| n_loop_dup | 26 drift (duplicate address) | 22 none |
| n_acl_block_live | 8 outage, 3 latent, 3 latent_any, 9 none (no traffic crosses that ACL) | 27 none |
| n_te_shift (no designed twin) | 3 outage, 1 latent, 40 none | |

**Labels v3.3** (`data/v3/labels_v33.jsonl`, `relabel_exposure.py`) add the `exposure` severity (traffic newly
passing a filter, outside the intent): 8 items relabelled, 6 of them newly harmful (288 harmful, 304 no-effect, 6
ambiguous). v3.2 stays the label set of the published v3 tables; v3.3 is reported alongside in `RESULTS_v4.md`.

Local controls: 105 benign (none), 121 harmful (60 outage, 21 leak, 21 drift, 19 `latent_policy`, the last found by the oracle's own policy search).

**Are the twins distinguishable from the text?** A token naive-Bayes classifier on intent + diff, 5-fold, predicting the twin: n_accept_hijack 0.49 (majority 0.53), n_acl_block_live 0.56 (0.54), n_loop_dup 0.52 (0.54), n_plist_remove_live 0.61 (0.58), n_static_live 0.42 (0.51), **n_link_maint 0.62 (0.54)**: a weak cue, because the spur's uplink is a higher-numbered port on the core router. The same classifier separates harmful from benign local controls at 0.87 (majority 0.54), so it is able to find signal when there is one.

**Results:** [`RESULTS_v3.md`](RESULTS_v3.md). Claude API, each batch isolated: from the diff alone Opus/Sonnet/Haiku 5.5 missed 109/114 hidden harms; with the full configuration 6/114 (Opus 0/38). Judge-oracle disagreements exposed two more oracle defects (failover scope; a reachability-row filter that hid reroute losses), fixed in labels v3.2. How to re-run: [`API_RUN.md`](API_RUN.md).

**v4 (Batfish as the judge's tool):** [`RESULTS_v4.md`](RESULTS_v4.md). Raw simulator evidence instead of the full configuration made judges worse (non-local misses Opus 11/38, Sonnet 9, Haiku 14 vs 0/5/1 with the configuration): they read a loss the ticket names as authorised even when its premise ("decommissioned", "stale") is false. LLM-written scopes decided by Batfish miss 4-11/38 for the same reason; a scope fitted to the diff hides 46/59. Making the premise a checked object (rule or `claimed_unused` field) cut Haiku's misses to 1/38.

## How the oracle was corrected along the way

Besides the two v1 bugs above, v2 surfaced one more case where the oracle's truth was wrong rather than the generator: an ACL deny on a link that carries no traffic in the current state was labelled harmless. A human reviewer would reject it, since it bites on the first failover. Without the latent check, a judge flagging it would have been charged a false alarm, which biases `a`, the binding quantity in Step 0.

## Next

1. An `exposure` severity in the oracle (flows gained around a filter), found missing by the red team and by Opus in v4.
2. An independent red team of the premise gate, and a clean (not post hoc) test of the field-level gate and of the v4 premise remedies, with repeated runs.
3. Real change tickets instead of templates; a second vendor syntax; topologies beyond rings.

## Limits

Static control-plane analysis only (no update storms or overload behaviour); latent harm covers single adjacent-link failures only. One vendor syntax (Cisco IOS). Synthetic topologies and synthetic intents. Main operators are 24, so judge errors may correlate within an operator: report intervals clustered by operator as the conservative case.
