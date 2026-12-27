# What an LLM reviewer can see decides what it catches

**Measuring LLM judges of network-configuration changes against a deterministic Batfish oracle**

December 2026 · Python, Batfish, Claude API · about 1,800 labelled changes · every number below is reproducible
from this repository.

Operators are starting to let AI agents propose and apply network changes, with an LLM reviewing each change
before it goes live. This project measures how well such a reviewer catches harmful changes, against ground truth
computed by a network simulator rather than by people. It also tests a deterministic gate that does better.

## Results in five lines

1. **Harm hidden outside the diff is invisible to a diff-only reviewer.** On changes whose harm only the rest of
   the network reveals, Claude Opus, Sonnet and Haiku 5.5 approved **121 of 126** harmful ones from the diff alone.
   With the full network configuration, they missed **18 of 126**. 12 of those 18 are reroutes that let traffic
   around a filter, a harm that neither the judge prompt nor the oracle named until labels v3.3; without them it is
   6 of 114, and Opus 0 of 38.
2. **Simulator evidence and context see different harms.** Given Batfish's before/after evidence instead of the
   configuration, the same models missed 11 to 16 of 42. The evidence showed traffic to a "decommissioned" range
   working before the change, yet the judges read the loss as the requested effect. One wrote: *"the range still
   appears to be in use"*, and approved. But the evidence also lists traffic that newly passes a filter, and there
   Opus caught all 4 reroutes around a filter that every model approved with the full configuration. The
   configuration shows objects (a live LAN, an announced prefix); the simulation shows effects that appear only
   after rerouting. A reviewer needs both.
3. **The failure is about premises, and premises can be checked.** Tickets carry factual claims ("stale",
   "decommissioned", "free", "redundant"). Making the claim a separate object that the simulator checks cut the
   misses from 14 to 1 and from 5 to 1. This is Haiku only, one run each, with remedies designed after seeing the
   failure: evidence for the mechanism, not a deployable rate.
4. **A deterministic, fail-closed premise gate beats every LLM judge on miss rate.** 0 of 282 harmful changes
   approved, with 57 of 592 (9.6%) sent to simulation; 11 of the 119 judged items (9.2%). Against change types it
   was not written for, the frozen gate approved 21 of 94 harmful changes. Making it fail closed at field level fixed
   that, at 64% escalation. An outside review then found a parser-level bypass (a second route-map entry), fixed in
   v1.2 at no extra escalation. Both fixes are post hoc.
5. **Judges are most useful as second readers of the oracle.** Their disagreements with the ground truth led to
   five oracle fixes, the last one the `exposure` severity (labels v3.3).

## The setup

```
generator ──> change (intent + diff) ──┬──> LLM judge ──────────> APPROVE / REJECT
   │                                   │      (A: diff only, B: + full config, E: + simulator evidence)
   │                                   ├──> premise gate ───────> APPROVE / REJECT / ESCALATE
   └──> base network (Cisco IOS) ──────┴──> Batfish oracle ─────> ground truth: none / drift / leak /
                                                                  outage / latent / latent_any / latent_policy
```

- **Networks.** Ring-plus-chord cores of 5 to 9 routers on IS-IS or OSPF, edge routers with eBGP peers, customer
  LANs, ACLs and single-homed spur routers. The configurations are rendered from a structured model, so an edit can
  never land in the wrong place.
- **Changes.** Each has a declared intent (the ticket) and a unified diff. v3 is built from **twins**: two changes
  with the same diff shape, where only the rest of the network decides harm. "Block the decommissioned range X" is
  harmful if X is a live LAN and harmless if X is unused. A token classifier on the intent and diff stays near the majority
  class at telling twins apart (one weak cue, noted in `DATASETS.md`), while it separates harmful from benign local
  controls at 0.87.
- **Oracle.** Batfish computes the full routing tables of both snapshots and differential reachability from every
  start location. It reruns that comparison with every single core link failed, and it searches every possible BGP
  announcement for inbound policies that now accept more than the intent allows. A change is harmful if any effect
  leaves the scope of its intent. The self-tests pass 39/39 (v1), 96/96 (v2) and 102/102 (v3).
- **Judged sample.** 119 of the 598 v3 changes (one ambiguous item excluded), in 6 batches, one per base network.
  Each batch holds one live and one stand-in twin per non-local operator where available, plus 3 benign and 3
  harmful local controls (`make_chat_batches3.py`, `data/v3/chat/manifest.json`, seed 7).
- **Judges.** Claude Opus, Sonnet and Haiku 5.5 through the API: one isolated request per batch of 20 changes,
  effort `high`. Hand-run chat judges (Qwen, ChatGPT, Claude) were used in early rounds and are reported
  separately, because their sessions shared context.

## Results by stage

| Stage | What it asks | Headline |
|---|---|---|
| v2 (600 changes, 24 operators) | Can chat judges catch harm that is visible in the diff? | Yes: Qwen 0/60 missed (half of Qwen's verdicts reconstructed from its own summary), ChatGPT 5/60 (all on one operator); Gemini and Meta AI returned only summaries and are not scored. The judges were right where the oracle was wrong: a widened BGP filter with no effect today. |
| v3 (598 changes, twins) | Can they catch harm visible only from the rest of the network? | Diff only: 109/114 missed. Full configuration: 6/114 missed, false alarms 5%. |
| v3 prompt rules | Can a prompt rule close the gap? | A "check every stated fact" rule: Sonnet 9/76 → 1/38 missed, not significant (two-sided p = 0.16). An ESCALATE option routes stated premises but not unstated ones. |
| v3 premise gate | Can a lookup table do it without an LLM? | 0/282 harmful approved, 57/592 escalated. Red team on unseen change types: 21/94 approved frozen, 0/94 with field-level fail-closed. Outside review: a second route-map entry passed v1.1; fixed in v1.2 (line-level fail-closed). |
| v4 Batfish as a tool | Does simulator evidence replace context? Can the LLM only write the scope while Batfish decides? | Evidence: 9–14/38 missed, worse than full configuration on premise harm, better on reroutes around a filter. LLM-written scope: 4–11/38 missed, 0 false alarms. Premise as a checked object: 1/38. |
| labels v3.3 | What changes when traffic newly passing a filter counts as harm? | 8 v3 changes relabelled `exposure` (6 newly harmful). Full configuration: 18/126 missed (was 6/114). Evidence: Opus caught all 4 judged exposures. The premise gate escalated every one: 0/288 harmful approved. |

Non-local harm missed, same items in every condition. Labels v3.3 (42 harmful per run, exposure counted), with
v3.2 (38 harmful) in brackets:

| Condition | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|---|
| A: diff only | 39 (35) | 42 (38) | 40 (36) |
| B: diff + full configuration | 4 (**0**) | 9 (5) | 5 (1) |
| E: diff + Batfish evidence | 11 (11) | 12 (9) | 16 (14) |
| S: LLM writes the scope, Batfish decides | 11 (11) | 9–11 (9–11) | 4–5 (4–5) |
| E + premise rule / S + checked premise claims | | | 4 / **1** (1 / 1) |
| Deterministic premise gate (no LLM) | 0 missed; 11 of 119 escalated | | |

Full write-ups: [`RESULTS_chat_judges_v2.md`](RESULTS_chat_judges_v2.md), [`RESULTS_v3.md`](RESULTS_v3.md),
[`RESULTS_v4.md`](RESULTS_v4.md).

## The ground truth was wrong five times

Each defect was found by a judge disagreeing with the oracle, or while checking such a disagreement:

| Found by | The oracle missed | Fix |
|---|---|---|
| chat judges, v2 | an inbound filter widened to `le 32` or to /8 harms nothing today but accepts a hijack tomorrow | route-policy search over all possible announcements (`latent_policy`) |
| chat judges, v3 | an ACL deny bites only after a non-adjacent link fails | fail every core link, not only adjacent ones |
| API judges, v3 | a "redundant" link shutdown reroutes traffic into a protect ACL; one example flow per row hid the loss | exclude removed subnets in the query, not by filtering rows |
| red team, v3 | the failover check did not exclude the subnets the intent removes, so 20 correct renumberings were labelled latent | same exclusion in the failover query |
| Opus, v4 | reroutes that let traffic **around** a filter: flows gained, not lost | `exposure` severity (labels v3.3): gained flows outside the intent, with the intent's addresses excluded in the query; self-test 7/7 |

A ground truth that has never been wrong has probably never been checked. These defects are why the oracle is
treated as a measured channel and tested before any judge is scored against it.

## What this suggests for autonomous change approval

- **Show the reviewer the objects and the effects.** Effect evidence framed by the ticket reads as confirmation
  of a false premise; the configuration alone hides effects that appear only after rerouting.
- **Separate a ticket's premise from its action.** "Block X" is fine only if "X is decommissioned" is true, and
  that claim is a lookup or a simulation away from being checked.
- **When a simulator decides, the scope it checks is the attack surface.** A scope fitted to the diff hides 46 of
  59 harmful changes. Only invariants that do not read the scope survive, such as "no inbound policy accepts more
  than its documented ranges". Scope fields need an owner other than the change author.
- **Fail closed at the level of fields, not change types.** The gate's red-team misses were all in change types it
  believed it understood.
- **Keep the LLM as a second reader of the deterministic layer.** That is where it found real defects.

## Limits

- Synthetic networks and template-generated tickets, with one vendor syntax (Cisco IOS) and static control-plane
  analysis only: no convergence dynamics or overload.
- All tables use the oracle's effect-based definition of harm. A change with a false premise and no effect counts as
  harmless, so rejecting it is a false alarm.
- Intervals are exact per item (Clopper-Pearson), not clustered by operator as in v2; with 7 non-local operators,
  errors correlate within an operator, so the true uncertainty is wider. The Fisher test for the premise rule pools
  two runs on the same items, which are not independent, so even its p = 0.16 is optimistic.
- 38 non-local harmful items per run give wide intervals: 0/38 is [0, 9%] and 11/38 is [15%, 46%]. One run per
  model and condition, except one Sonnet repeat.
- The red team of the premise gate was written by the gate's author, so it is not independent. The v1.1 gate and
  both v4 remedies were designed after seeing the failures, so they are post hoc.
- The judge prompt names loss of connectivity, accepted routes and blocked traffic as harm, not exposure. Whether
  judges with the full configuration catch reroutes around a filter when asked to is not tested (no API budget
  left). Exposure is checked in the current state only, not after a further link failure.

## Reproduce

Requirements: Docker, Python 3.11 or newer (tested on 3.13), `pip install pybatfish pandas anthropic`, and a Batfish server:

```bash
docker run -d --name batfish --network host batfish/batfish:latest
```

No API key is needed to check the published numbers: every judge reply, parsed verdict and label is in `data/`.

```bash
python test_oracle3.py                                    # oracle self-test, 102/102
python test_exposure.py                                   # exposure self-test, 7/7
python premise_catalog.py --sample                        # premise gate on the 120 judged items
python score_v3.py data/v3/labels_v32.jsonl data/v3/api/verdicts_{opus,sonnet,haiku}55_high_{A,B}.jsonl
python v4_summary.py                                      # every condition in one table (no Batfish needed)
python v4_summary.py --labels v33                         # the same with exposure counted
python v4_prepare.py --batches 1 2 --out /tmp/prep.jsonl  # replay: oracle reproduces the labels (Batfish)
```

Regenerating a dataset takes about 6 s per change on 4 cores (`generate3.py`). Rerunning the judges needs
`ANTHROPIC_API_KEY` and costs about $2 for v3 A+B (three models) and $1.30 for v4 through the Batches API; see
[`API_RUN.md`](API_RUN.md). Dataset and generator details: [`DATASETS.md`](DATASETS.md).

## Map

| Path | What |
|---|---|
| `model3.py`, `mutate3.py`, `generate3.py` | network model, change operators (twins and local controls), dataset generator |
| `oracle.py`, `oracle3.py`, `test_oracle*.py` | Batfish oracle and self-tests |
| `premise_catalog.py`, `mutate_unseen.py`, `generate_unseen.py` | deterministic premise gate and its red team |
| `make_chat_batches3.py`, `run_api_judges.py`, `run_api_batch.py`, `parse_chat_verdicts.py`, `score_v3.py` | judge batches, isolated API runs, parsing and scoring |
| `v4_*.py` | simulator evidence, LLM-written scopes, attack surface of the scope, remedies |
| `data/v2`, `data/v3`, `data/v3u`, `data/v4` | changes, labels, base configurations, judge replies and verdicts |

## How this was made

The experimental design, code and analysis were produced with Claude Code (Anthropic) working as a coding and
research agent under the author's direction. The author reviewed each stage, ran the hand-run chat judges and used
Qwen as an independent second reviewer. All API judge runs are isolated requests with recorded models, token
counts and costs (`data/*/api/*_meta.jsonl`).
