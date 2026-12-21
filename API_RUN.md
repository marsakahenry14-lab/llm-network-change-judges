# Running the v3 judges through the Claude API

Replaces the hand-run chat sessions (see `RESULTS_v3.md`, section on contamination). Each of the 12 batch files is
sent as its own request with no shared history, so the A condition cannot see the B condition.

## Prerequisite (the user does this once)

1. Create an API key in the Claude Console: console.anthropic.com → API Keys → Create Key. Check the balance
   under Billing.
2. In the Claude Code app, open the environment menu in the session's title bar, choose the environment this repository
   runs in ("Remote server"), Edit, and add the environment variable `ANTHROPIC_API_KEY` with the key as its value.
   Network secrets cannot hold a Claude API key. An environment variable can be read by commands in every session on
   that environment, which here is the user's personal one.
3. Start a **new** session on this repository and branch: running sessions do not pick up new variables.

## Steps for the session that runs it

All commands from `experiments/step1/`.

```bash
pip install -q anthropic
```

Smoke test, one batch on the cheapest model:

```bash
python run_api_judges.py --model claude-haiku-5-5 --cond A --batches 1
```

Full runs (each skips batches already done, so it can be re-run after an interruption):

```bash
python run_api_judges.py --model claude-opus-5-5 --cond A B
```

```bash
python run_api_judges.py --model claude-sonnet-5-5 --cond A B
```

```bash
python run_api_judges.py --model claude-haiku-5-5 --cond A B
```

Parse and score (judge names must end in `_A` or `_B`):

```bash
for t in opus55_high sonnet55_high haiku55_high; do for c in A B; do
  ls data/v3/api/${t}_${c}_*.txt >/dev/null 2>&1 || continue
  python parse_chat_verdicts.py --manifest data/v3/chat/manifest.json ${t/_/}_$c data/v3/api/${t}_${c}_*.txt > data/v3/api/verdicts_${t}_$c.jsonl
done; done
python score_v3.py data/v3/labels_v31.jsonl data/v3/api/verdicts_*.jsonl
```

Then check, for each model's A run, the twin-confidence asymmetry described in `RESULTS_v3.md`. In a clean blind run,
harmful and harmless twins should get similar confidence, so the AUC should be near 0.5. Check
`data/v3/api/*_meta.jsonl` for `fallback_ran` or `stop_reason: refusal`, and drop any such batch from the comparison:
it was judged by a different model.

## Cost (estimate from the price table of 2026-11; check the Console)

About 55k input tokens per model for all 12 batches. Output is 20 short JSON lines per batch plus thinking at
effort `high`, at most about 10k tokens per batch. Opus 5.5 ($4 / $20 per MTok): roughly $1–3 per full run.
Sonnet 5.5 ($2 / $10): under about $1.5. Haiku 5.5 ($0.10 / $0.50): a few cents.

## v4 (Batfish as the judge's tool)

Prompts are in `data/v4/batches/` (E = diff + raw Batfish evidence; S0 / S1 = scope writer without / with the diff).
They go through the Message Batches API (half price); outputs land in `data/v4/api/` in the v3 format.

```bash
python run_api_batch.py --plan claude-haiku-5-5:E,S0,S1 claude-sonnet-5-5:E,S0,S1 claude-opus-5-5:E,S1 --dry-run
python run_api_batch.py --plan claude-haiku-5-5:E,S0,S1
python parse_chat_verdicts.py --manifest data/v3/chat/manifest.json haiku55_high_E data/v4/api/haiku55_high_E_*.txt > data/v4/api/verdicts_haiku55_high_E.jsonl
python v4_score_spec.py haiku55_high data/v4/api/haiku55_high_S0_*.txt     # needs Batfish on localhost
python v4_score_spec.py haiku55_high data/v4/api/haiku55_high_S1_*.txt
python v4_summary.py
```
