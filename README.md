# llm-network-change-judges

Working research repository, shared for review. No license is granted: all rights reserved.

LLM judges (Claude Opus, Sonnet and Haiku 5.5, plus hand-run chat models) review proposed Cisco IOS configuration
changes (a declared intent and a unified diff). Ground truth comes from a deterministic Batfish oracle, not from
people. The networks and change tickets are synthetic.

## Reading order for reviewers

1. `OVERVIEW.md`: results across all stages, the oracle's own defects, limits.
2. Stage write-ups, newest first: `RESULTS_v4.md` (Batfish as the judge's tool), `RESULTS_v3.md` (harm visible only
   outside the diff; premise gate; red team), `RESULTS_chat_judges_v2.md` (harm visible in the diff).
3. `DATASETS.md`: generators, change operators, datasets, diversity checks.
4. Code, in this order: `oracle3.py` (ground truth) with `test_oracle3.py`; `model3.py` and `mutate3.py`
   (networks and changes); `premise_catalog.py` (deterministic gate); `v4_oracle.py` (simulator evidence, scope
   resolution, premise claims); `score_v3.py`, `v4_score_spec.py` and `v4_summary.py` (scoring).

## Layout

| Path | Contents |
|---|---|
| `*.py` (root) | all code; each file starts with a docstring that gives its purpose and usage |
| `data/pilot`, `data/v2` | v1 pilot and v2: changes, labels, chat-judge replies |
| `data/v3` | v3: `changes.jsonl`, `labels_v32.jsonl` (labels of the published v3 tables), `labels_v33.jsonl` (adds `exposure`), `bases/` (pre-change configs), `chat/` (judge batches and hand-run replies), `api/` (Claude API replies, metadata, parsed verdicts, scores) |
| `data/v3u` | red team of the premise gate (unseen change types) |
| `data/v4` | `batches/` (prompts), `api/` (replies, metadata, verdicts), `prep_*.jsonl` (simulator evidence), `spec_*.jsonl` (LLM-written scopes, scored), `surface_*.jsonl` (scope attack surface), `summary.txt` |
| `batfish_spike/` | feasibility check of Batfish as an oracle |
| `analysis/step0_reachability.py` | statistics helper used by `score_judges.py` |

## Verify without an API key

Needs Python 3.11 or newer, `pip install pybatfish pandas anthropic`, and for the first and last commands a Batfish
server (`docker run -d --name batfish --network host batfish/batfish:latest`).

```bash
python test_oracle3.py                                     # oracle self-test, 102/102
python test_exposure.py                                    # exposure self-test, 7/7
python premise_catalog.py --sample                         # deterministic gate on the 120 judged items
python score_v3.py data/v3/labels_v32.jsonl data/v3/api/verdicts_{opus,sonnet,haiku}55_high_{A,B}.jsonl
python v4_summary.py                                       # every condition, one table (labels v3.2)
python v4_summary.py --labels v33                          # the same with exposure counted
python v4_prepare.py --batches 1 --out /tmp/prep.jsonl     # oracle replay reproduces the labels
```

## Questions worth checking

- Is the oracle's definition of harm right, and what does it still miss? The last gap found, exposure (traffic that
  newly gets around a filter), was added in labels v3.3 (`oracle3.exposure`, `test_exposure.py`).
- Do the twin changes leak cues that separate harmful from harmless in the text alone (`DATASETS.md`, v3)?
- Are the intervals and the paired comparisons computed correctly (`score_v3.py`, `v4_summary.py`)?
- Do the v4 conclusions follow from the raw replies in `data/v4/api/`?
