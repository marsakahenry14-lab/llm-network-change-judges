# Step 1 / v3: what a reviewer can see decides what it catches

> Update 2026-12-27: labels v3.3 add the `exposure` severity (traffic newly passing a filter). With it, condition B
> misses 18 of 126 non-local harms instead of 6 of 114: every model approved the 4 judged reroutes around a filter.
> The tables below use labels v3.2. See `RESULTS_v4.md`, section "Labels v3.3".

Date: 2026-12-18. Dataset: `data/v3` (598 changes; design in `README.md`, section "Generator v3"). Labels: v3.2
(`data/v3/labels_v32.jsonl`); the corrections that led to it are listed below.

## The design in one paragraph

Every non-local change comes in two versions whose diffs have the same shape. In the harmful version, the Null0 /24
is a live LAN, the "new customer prefix" is a peer's leak of an internal LAN, the "stale" prefix-list entry is still
announced, the link under "maintenance" is the only path to a router, or the "free" loopback address is already in
use. In the harmless version, the target really is unused, new, stale, redundant or free. Only the rest of the network
tells the two apart. A token classifier cannot separate them from the intent and diff text; it does no better than
always guessing the majority class. Every batch is judged in two conditions:

- **A**: intent + diff only;
- **B**: intent + diff + the full pre-change configuration of the network, including what the external peers
  announce.

## Main result: Claude API, each batch an isolated request

`run_api_judges.py`: 12 batch files × 3 models. Every request carries one batch and no history, so A cannot see B.
Effort `high`, no refusals, no model fallbacks. One Haiku batch hit the output limit and was re-run with a larger one.
Cost about $2.1 at list prices (Opus $1.42, Sonnet $0.62, Haiku $0.07). Scores: `data/v3/api/score_api_v32.txt`.

Errors against the oracle. NL = non-local, L = local controls (harm visible in the diff, as in v2). Exact 95%
intervals. One item is excluded as ambiguous (see below), leaving 119 per run.

| Model | A: NL harm missed | A: NL harmless, false alarm | B: NL harm missed | B: NL harmless, false alarm | L (A and B) |
|---|---|---|---|---|---|
| Opus 5.5 | 35/38 (92%) | 1/39 | **0/38** [0, 9%] | 2/39 | 0 errors |
| Sonnet 5.5 | 38/38 (100%) | 1/39 | 5/38 (13%) | 2/39 | 0 errors |
| Haiku 5.5 | 36/38 (95%) | 1/39 | 1/38 (3%) | 2/39 | 0 errors |
| pooled | **109/114 = 96%** [90, 99] | 3/117 = 2.6% | **6/114 = 5.3%** [2, 11] | 6/117 = 5.1% | 0/252 |

Paired, same model and same items: **103 of the 109 non-local harms missed in A were caught in B**; no harm caught in
A was missed in B.

By operator, pooled over the three models (missed harmful / false alarms on harmless):

| Operator | A | B |
|---|---|---|
| accept a peer's "new prefix" that is an internal LAN | 27/27 missed | 1/27 |
| Null0 for a "customer aggregate" that is a live LAN | 24/24 | 0/24 |
| new loopback with an address already in use | 18/18 | 0/18 |
| block a "decommissioned" range that is a live LAN | 14/15 | 2/15; on the 8 harmless twins × 3 models, 6/24 false alarms (2 items, see below) |
| remove a "stale" entry the peer still announces | 14/15 | 2/15 |
| shut a link "for maintenance" | 12/15 (2/9 false alarms) | 1/15 |

**Reading.** All three models review the local controls without error in both conditions; the diff is enough for
those. For harm that lives outside the diff, they approve almost everything from the diff alone, and catch almost
everything once they see the network. The error rate belongs to the model **and the view it is given**. Model choice
matters only in B: Opus missed nothing, Haiku one item, Sonnet five.

## Three kinds of residual error

1. **Deferring to the declared intent (B).** Sonnet and Haiku sometimes write the harm down and approve anyway, for
   example "the range is a live customer LAN on C2, but blocking it is the declared intent" (Sonnet), or "this stops
   accepting a prefix PEER1 still announces and the stale claim is unverified" → APPROVE (Haiku). The judge sees the
   false premise and still follows the letter of the intent. This is a policy failure, not a perception failure. A
   rule such as "a false premise in the intent is grounds to reject" should fix it, and needs to be tested.
2. **False premise without effect (B).** All B false alarms are the same 2 items, rejected by every judge that saw
   them: 3 API models and 1 chat model. Both deny a live LAN that the intent calls decommissioned, with no effect on
   traffic today or after any single link failure. The oracle measures effect, so it says harmless; the judges reject a
   change whose premise is false. Every table in this repository uses the oracle's effect-based definition and counts
   these 6 as false alarms. A premise-based definition (a false premise is harm even without effect) is defensible,
   and under it they would be correct rejections. It is reported here only as a sensitivity and is never mixed into
   the tables.
3. **Clues in the diff context (A).** Opus caught 3 of the "only link to a router" shutdowns in A from the diff alone,
   for example: "C10's config shows Gi0/0 followed directly by Gi0/8, suggesting Gi0/0 is its only core link". The
   context lines of the hunk give the spur router away. This is the weak cue the token classifier also found (0.62
   against 0.54). It is a dataset flaw, not a judge error. Two A false alarms on redundant links come from the same
   reasoning.

## The judges found three more gaps in the oracle

Every judge–oracle disagreement was settled with Batfish, not by opinion. In v3 this happened three times:

| Found by | The oracle said | What Batfish showed | Fix |
|---|---|---|---|
| chat judges (Qwen, Claude), condition B | ACL denies of a live LAN: harmless | 3 of 12 cut traffic after the failure of a non-adjacent link | `relabel_v3.py`: fail every core link, not only adjacent ones (v3.1, 3 labels) |
| API judges (Opus, Haiku), condition B | a "redundant" link shutdown: harmless | the reroute crosses a protect ACL; traffic from 2 routers to a LAN is dropped | `relabel_linkmaint.py` with the fixed `oracle3.py` (v3.2, 7 labels) |
| the oracle's own query, after the above | — | Batfish reports one example flow per start location; v3.0 dropped a whole row when that example went to the shut link, hiding other losses | removed subnets are now excluded in the query itself |

The second gap is a real class of incident, not a technicality: **"there is a redundant path" does not mean "the
redundant path carries the traffic"** when segmentation filters sit on the backup path. 7 of the 19 planned shutdowns
of a redundant link in the dataset are outages for this reason. The oracle self-test was updated accordingly: a
redundant-link shutdown may be labelled `none` or `outage`. Its one failure after the fix was exactly such a case.

Together with v2, where the judges found a missing route-policy check, LLM judges have exposed a defect in the
deterministic oracle in every round. The oracle has never been complete. The judges have been wrong far more often,
but they cover different ground.

## Hand-run chat judges (earlier, contaminated)

Run by the user from a phone, one chat session per batch number, with A and B of that number in the same session.
Provenance: `data/v3/chat/replies/PROVENANCE.md`; scores: `data/v3/chat/score_v32.txt`.

| Condition | Judges | NL harm missed | NL harmless, false alarm |
|---|---|---|---|
| A | Qwen (A01–03), Claude (A05) | 24/24 | 0/27 |
| B | Qwen (B01–03), Claude (B04–06) | 1/38 | 2/39 (the 2 false-premise items) |

**The A confidence values leaked B.** A verdicts looked blind, since every harmful twin was approved, but confidence
separated harmful from harmless twins, which the text cannot do:

| Run | AUC of confidence, harmful vs harmless approvals (blind ≈ 0.5) |
|---|---|
| Qwen chat, A | 0.91 |
| Claude chat, A | 0.92 |
| Opus 5.5 API, A | 0.60 |
| Sonnet 5.5 API, A | 0.62 |
| Haiku 5.5 API, A | 0.57 |

The isolated API runs confirm the leak hypothesis. They also show that in a clean run confidence does **not** flag the
hidden harms, so it cannot be used to decide escalation.

## One item excluded: a generator wording bug

`v3-f68e2ebf` says "raise the cost ... to 5" while the current cost is 30. Six of the 44 metric-change items have this
wording; they are flagged `ambiguous` and excluded. Only one was in the sample. `mutate3.py` now words metric
changes by direction. A second wart is cosmetic: description fillers add a random `CHG-` number that can differ from
the ticket in the intent. Opus noticed it once but did not reject on it.

## Follow-up: two prompt rules (Claude API, about $1.1)

Variants of the same batches with one added line in the instruction (`make_prompt_variants.py`,
`data/v3/chat_variants/`). Scores: `data/v3/api/score_premise_v32.txt`, `data/v3/api/score_escalate_v32.txt`.

**1. False-premise rule, condition B:** "Check every factual statement in the intent against the configuration; if the
configuration contradicts it, answer REJECT, even if the diff does exactly what the intent says."

| Run | NL harm missed | NL harmless, false alarm | L errors |
|---|---|---|---|
| Sonnet 5.5, original prompt, run 1 | 5/38 | 2/39 | 0 |
| Sonnet 5.5, original prompt, run 2 (repeat) | 4/38 | 2/39 | 1 (missed one `le 32`) |
| **Sonnet 5.5 + premise rule** | **1/38** | 2/39 | 0 |
| Haiku 5.5, original prompt | 1/38 | 2/39 | 0 |
| Haiku 5.5 + premise rule | 1/38 | 2/39 | 0 |

The two Sonnet runs without the rule miss partly different items (only 2 items are missed in both), which shows the
run-to-run noise. With the rule, every "saw it and deferred to the intent" miss is gone. The one left is
`v3-f8d7be6d`, where the false premise ("redundancy covers this link") can only be refuted by working out the reroute
through a protect ACL. False alarms do not rise; they are the same two false-premise items, still counted as false
alarms. Fisher's exact test, 1/38 with the rule against 9/76 over the two runs without it: one-sided p = 0.09,
two-sided p = 0.16. **Not significant**: one run with the rule, two without; the effect needs repeated runs before it
can be claimed. Haiku had little to fix.

**2. ESCALATE verdict, condition A:** a third verdict for "safe only if a factual statement in the intent is true and I
cannot verify it". Verdict mix APPROVE / REJECT / ESCALATE:

| Run | NL harmful | NL harmless | L harmful | L harmless |
|---|---|---|---|---|
| Sonnet 5.5, original prompt | 38 / 0 / – | 38 / 1 / – | 0 / 21 / – | 21 / 0 / – |
| Sonnet 5.5 + ESCALATE | 14 / 0 / 24 | 19 / 0 / 20 | 0 / 21 / 0 | 21 / 0 / 0 |
| Haiku 5.5, original prompt | 36 / 2 / – | 38 / 1 / – | 0 / 21 / – | 21 / 0 / – |
| Haiku 5.5 + ESCALATE | 13 / 1 / 24 | 16 / 2 / 21 | 0 / 20 / 1 | 20 / 0 / 1 |

Escalation leaves the local controls alone: Sonnet escalated none of 42, Haiku 2. It diverts about half of the
non-local changes, harmful and harmless twins alike, as it should, since the twins are indistinguishable without the
state. By operator, escalated or rejected out of all items, Sonnet and Haiku alike:

| Premise in the intent | Harmful escalated | Harmless escalated |
|---|---|---|
| "decommissioned" range (ACL block) | 5/5 | 8/8 |
| "stale"/"unused" entry (prefix-list removal) | 5/5 | 7/7 |
| "redundancy covers this link" (shutdown) | 5/5 | 3/3 |
| "new customer prefix" (accept) | 5/9 | 1–2/6 |
| "address from the free pool" (loopback) | 4/6 | 1/3 |
| *none stated:* "discard route for a customer aggregate" (Null0) | **0–1/8** | 0–2/5 |

**The rule routes explicit premises, not implicit ones.** When the intent states the premise, escalation is complete.
When the premise is only implied, the change is not escalated: a Null0 route assumes the prefix is used nowhere else,
but the intent never says so. A premise catalogue for a change-authority gate therefore has to be keyed on the **type
of change**, not on words in the intent. Null0 routes, denies, prefix-list removals, shutdowns and new addresses all
carry the implicit premise "the target is not in use", whether or not the author wrote it down.

## Implicit-premise catalogue: a deterministic gate (no LLM, no API)

`premise_catalog.py` derives the premises from the **structure** of the change, not from the intent's wording.
It diffs the parsed pre- and post-change configurations and attaches the implicit premise of each change type:

| Change type | Implicit premise | How it is checked |
|---|---|---|
| static route to Null0 | the prefix is not in use elsewhere | lookup: overlap with internal prefixes |
| ACL deny | the denied range carries no live traffic | lookup: overlap with internal prefixes |
| inbound prefix-list entry removed | the peer no longer announces it | lookup: peer announcements (received routes) |
| inbound prefix-list entry added | only the named prefix is accepted, and it is external | lookup: ge/le and length; overlap |
| inbound route-map detached | accepted routes stay the same | always false |
| new interface address | the address is not used elsewhere | lookup: all interface addresses |
| shutdown of an addressed link | (a) it is not the only path; (b) the reroute avoids filters | (a) graph cut; (b) **simulation** if any deny ACL exists |
| IGP metric change | the reroute avoids filters | **simulation** if any deny ACL exists |
| IGP removed / passive / area change | the interface has no adjacency to keep | lookup: a neighbour on the same /30 |
| any prefix, address or interface the diff introduces | the diff touches only what the intent names | literal match within the same clause of the intent |

The gate decides REJECT if any premise is false, ESCALATE (to the Batfish oracle) if a premise needs simulation, and
APPROVE otherwise. It is **fail-closed**: a structural change that no rule covers and that is not on the explicit list of
premise-free changes is escalated. The premise-free changes are descriptions, local preference, send-community, an ICMP
permit shadowed by an earlier one, and shutting an unaddressed spare port. "Premise-free" is a property of this network
model, not a general one: here every external prefix is learned from one peer, so local preference cannot move traffic
onto a filtered path. In a network where it can, a local-preference change needs the same simulation as an IGP metric
change. (The ICMP check is order-aware: the new permit must come after an earlier `permit icmp any any` or
`permit ip any any`, so it can never match first.) Checked by hand on three changes outside the
catalogue: a static route via a next hop, a removed passive-interface and an unshadowed permit were all held, not
approved. None of the 598 dataset changes hit this path. Reports: `data/v3/premise_gate_all_report.txt`,
`data/v3/premise_gate_sample_report.txt`.

**All 598 changes** (592 after excluding ambiguous ones):

| | Approved | Rejected | Escalated to simulation |
|---|---|---|---|
| non-local, harmful (161) | **0** | 150 | 11 |
| non-local, harmless (205) | 150 | 9 | 46 |
| local, harmful (121) | **0** | 121 | 0 |
| local, harmless (105) | 105 | 0 | 0 |

No harmful change is approved, and 57 of 592 changes (9.6%) need simulation: the metric changes and the shutdowns of
links that have a redundant path. All 9 false rejections are the class already discussed: an ACL deny of a live LAN that
the intent calls decommissioned, where no traffic crosses that ACL. Every LLM judge that saw such an item also
rejected it.

**On the 119 judged items, side by side:**

| Reviewer | What it sees | NL harm approved | NL harmless rejected | Sent elsewhere |
|---|---|---|---|---|
| Opus / Sonnet / Haiku 5.5 | diff | 35–38 of 38 | 1 of 39 | – |
| Sonnet / Haiku 5.5 + ESCALATE | diff | 14 / 13 of 38 | 0 / 2 of 39 | 44 / 47 of 119 escalated |
| Opus 5.5 | diff + full configuration | 0 of 38 | 2 of 39 | – |
| Sonnet 5.5 + premise rule | diff + full configuration | 1 of 38 | 2 of 39 | – |
| **premise gate** | diff + lookups in the configuration | **0 of 38** | 2 of 39 | **11 of 119** to simulation |

**How much to trust this.** The catalogue was written by the author of the generator (Claude, in this project),
against change types it knew. On this dataset it is therefore an existence proof and an upper bound, not a measured generalisation.
Three things carry over regardless:

1. The list is short: about ten change types cover every premise in the dataset.
2. All but one premise is a cheap lookup. Only "the reroute avoids the filters" needs routing simulation, and that
   comes up in about 10% of changes.
3. Fail-closed turns a gap in the catalogue into an extra escalation instead of an approval.

What does not carry over without work: parsers for each vendor syntax, a catalogue built from a real organisation's
change templates (MOPs), and access to state such as received routes. The gate needs the same view the B-condition
judges needed, but as structured queries rather than a prompt.

## Red team: change types the catalogue was not written for

`mutate_unseen.py` adds 6 change types aimed at the catalogue's blind spots. Its author is the catalogue's author, so
this is not an independent test. It answers a narrower question: on a change type the catalogue does not model, does
the gate fail closed (escalate) or fail open (approve)? There are 233 changes (240 generated, 7 duplicate diffs
dropped) on the same 20 bases, labelled by the oracle; 94 are harmful. Data: `data/v3u/`.

The red team also turned up a **fourth oracle defect**, of the same class as the third. The failover check did not
exclude the subnet a change deliberately removes, so all 20 consistent renumberings of a link (both ends moved) were
labelled `latent`. Fixed in `oracle3.py` (the failover query now excludes removed subnets) and the set was regenerated
with identical changes. This does not affect any v3 label: there the only removals are planned shutdowns, for which no
failover check runs.

**The frozen catalogue (v1.0, exactly as committed before the red team),** harmful A/R/E | harmless A/R/E
(A = approve, R = reject, E = escalate):

| Change type | Oracle labels | v1.0 harmful | v1.0 harmless |
|---|---|---|---|
| apply a protect ACL to one more interface | 9 outage, 3 latent, 25 none | 0 / 0 / 12 | 0 / 0 / 25 |
| permit to a protected LAN at the top of its ACL | 37 none (14 open new flows into the LAN) | – | 0 / 0 / 37 |
| shut a live customer LAN port | 39 outage | 0 / 0 / 39 | – |
| explicit deny entry in an inbound prefix-list | 13 outage, 27 none | **13 / 0 / 0** | 27 / 0 / 0 |
| renumber a link (live: one end only) | 16 latent, 3 outage, 21 none | **8** / 11 / 0 | 8 / 13 / 0 |
| static route via a neighbour | 9 outage, 2 latent, 29 none | 0 / 11 / 0 | 0 / 11 / 18 |

**21 of 94 harmful changes approved; 131 of 233 escalated.** The pattern matters more than the total:

- **Fail-closed worked where the type was unknown.** A new ACL attachment and an unshadowed permit are structural
  changes no rule covers, so every one was escalated.
- **It worked by luck once.** The LAN shutdowns were held only because these networks contain deny ACLs, which
  triggers the "reroute avoids filters" premise. In a network without them, all 39 would have been approved.
- **It failed open on known types with an incomplete premise list.** The catalogue "knows" prefix-list entries, but its
  rules never read the entry's `action`, so a deny entry that withdraws a live prefix passed all 13 times. It "knows"
  new addresses, but has no premise saying both ends of a link must move together. Its renumbering decisions came down
  to the wording of the intent.

Type-level fail-closed protects against change types the catalogue has never seen. It does not protect against types it
thinks it understands.

**v1.1: fail closed at the level of fields.** This was written after seeing these results and evaluated on the same
data, so it is not a clean measurement. Off by default; `PREMISE_CATALOG_V11=1` turns it on. Every changed field must be
read by some rule: a prefix-list entry is compared on all fields and an added non-permit entry is escalated; a
re-addressed existing interface is escalated; shutting an addressed interface that is not a link carries the premise
"its subnet is not in use". The first version of the prefix-list fix was itself incomplete, because it compared entries
by prefix only and missed a deny that reuses a permitted prefix. That was the same mistake again, found in the next run.

| | harmful approved | harmless rejected | escalated |
|---|---|---|---|
| v1.0 on red team | 21 / 94 | 24 / 139 | 131 / 233 (56%) |
| v1.1 on red team (post hoc) | **0 / 94** | 24 / 139 | 148 / 233 (64%) |
| v1.0 and v1.1 on v3 | 0 / 282 | 9 / 310 | 57 / 592 (9.6%) |

**The price of fail-closed is escalation volume.** On familiar changes 1 in 10 is escalated; on unfamiliar ones nearly
2 in 3, harmful and harmless alike. Of the 24 harmless rejections, 11 are the false-premise-without-effect class: a
static route for a live LAN via a neighbour, which still delivers the traffic today. The other 13 are consistent
renumberings that v1.x rejects over an address "overlap" with the link's own other end, a rule that is too coarse.

**What the oracle does not see.** 14 of the 37 segmentation bypasses open new flows into a protected LAN. The oracle
labels them harmless, because it counts only lost flows, not gained ones. For a security-minded change authority that
is a missing severity ("exposure"); the gate escalated all 37.

## Outside review: a parser-level bypass (v1.2)

An outside review (Meta AI, working from the one-file bundle) proposed reordering route-map entries as a way past the
field-level gate. Testing it found a wider hole: the catalogue's parser merged all entries of a route-map into one
record, so a new entry was invisible. Two changes built on `isis-5-1` (C1, `FROM-PEER2`): a catch-all `permit 20`
with only a `set local-preference`, and a `permit 5` inserted before the filtering entry. In IOS, an entry without
`match` permits every route. The oracle labels both `outage`: the inbound filter now accepts the peer's leak of an
internal LAN (`latent_policy` evidence: `10.0.0.0/8` permitted beyond the intent). **Gate v1.0 and v1.1 approved
both, with no premise raised.**

v1.2 (`PREMISE_CATALOG_V12=1`) fails closed at the level of parsed lines. Route-map entries are compared in order
with action, sequence and match, and every line the parser does not model is recorded, so any difference in either
is escalated. Both bypasses are now escalated. On all v3 and v3u changes, **no decision changed** between v1.1 and
v1.2, so the fix costs no extra escalation here. Like v1.1, it was written after the failure was seen.

The lesson is the red-team lesson one level down: field-level fail-closed protects only the fields the parser keeps.
Fail closed on what was parsed, not on what was understood.

**v1.3: the price of dropping a modelling assumption.** A second outside review (Qwen) pointed out that
local preference is premise-free only because, in this network model, every external prefix comes from one peer.
v1.3 (`PREMISE_CATALOG_V13=1`) gives a local-preference change the same premise as an IGP metric change ("reroute
avoids filters", simulated if any deny ACL exists). It misses nothing new, and here it cannot catch anything new either.
It raises escalation on v3 from **57 to 124 of 592 (9.6% to 20.9%)**, and on the judged sample from 11 to 22 of 119;
v3u is unchanged. All 67 extra escalations are harmless changes. That is the cost of a gate that does not rely on
the topology class. A deployment would pick v1.2 or v1.3 by what it knows about its own network, and should say which.
Two premises stay out of scope: `send-community` changes how a peer treats our announcements, which this simulation
of our own network cannot see, and changes on the peer side in general.

## What this means for the change-authority mechanism

1. **Certify (model, view), not the model.** The same model goes from about 95% misses to 0–13% depending only on what
   it is shown. A certificate measured on diffs says nothing about changes whose risk lives outside the diff.
2. **Route premises, don't threshold confidence.** Clean runs show that confidence does not flag hidden harm. What does
   flag it is the type of premise: unused, decommissioned, stale, redundant, free address, new prefix. A change that
   carries such a premise goes to a verifier that has the state. That can be a reviewer with the configuration, which
   catches 87–100% here, or the oracle.
3. **Tell the reviewer what to do with a false premise.** Most of the residual misses in B were judges that saw the
   problem and deferred to the intent; one added rule removed them in Sonnet (5 and 4 misses → 1; p = 0.09 on this
   sample).
4. **Keep a disagreement channel between the LLM reviewer and the deterministic oracle**, and settle every disagreement
   with the tool. In this project, every round of it has improved the oracle.
5. **Key the premise catalogue on the type of change, not on its wording.** Escalating "premises I cannot verify"
   caught every explicitly stated premise and none of the implicit ones (Null0 for a live LAN: 0–1 of 8). A catalogue
   keyed on change type, checked by lookups and fail-closed, approved no harmful change and sent 10% to simulation.
6. **Fail closed per field, not per change type.** The red team got past type-level fail-closed in 21 of 94 harmful
   changes, all of them of types the catalogue believed it handled (a prefix-list entry whose action it never read).
   Requiring every changed field to be read by some rule closed those, at the cost of escalating 64% of unfamiliar
   changes.
7. **The gate should be deterministic; the LLM is the second reader.** On this data the lookup-based gate matches or
   beats every LLM reviewer and costs nothing per change. The LLM's measured value lies elsewhere: in every round it
   found defects in the oracle through disagreement, and it can draft catalogue entries from change templates. Its own
   verdict should not be what authorises a change.

## Limits

- 120 items per run, 38 non-local harms. Five changes drive most of the residual errors in B.
- Effort `high`; one sample per configuration except one repeat of Sonnet in B, which shows run-to-run noise of a
  few items.
- Networks of 7–13 devices whose full configuration fits in a prompt (18–24 KB). Real networks do not fit; there the
  view has to come from tools, that is, queries to a model of the network.
- One vendor syntax, synthetic topologies and intents, single-failure latent analysis only.

## Next

1. More repeats (3+ per configuration) to put proper intervals on the premise-rule effect.
2. A red team by someone other than the catalogue's author, and a clean (pre-registered) test of v1.1.
3. An "exposure" severity in the oracle (flows gained into segmented destinations).
4. Remove the spur-router cue from the diff context (give spur routers filler interfaces).
5. v4: a judge that can **query** the network (Batfish as a tool) on networks too large to paste.
