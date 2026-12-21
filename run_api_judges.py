"""Run the v3 judge batches through the Claude API, one isolated request per batch.

Each batch file (data/v3/chat/A_NN.md or B_NN.md) is sent unchanged as the only user message of a fresh request,
so no batch can see another (the contamination of the hand-run chat sessions cannot happen here).
Raw replies and per-request metadata (served model, stop reason, usage) are written next to each other; verdicts
are then extracted with parse_chat_verdicts.py and scored with score_v3.py.

Credentials: the SDK reads ANTHROPIC_API_KEY (or an `ant auth login` profile). Nothing here prints the key.

Usage:
  python run_api_judges.py --model claude-opus-5-5 --cond A --dry-run     # sizes only, no request
  python run_api_judges.py --model claude-opus-5-5 --cond A B             # all 12 batches
  python run_api_judges.py --model claude-haiku-5-5 --cond A --batches 1 2
  python run_api_judges.py --src data/v4/batches --out data/v4/api --cond E S0 S1 --model claude-haiku-5-5   # v4
"""
import argparse, json, os, time
import anthropic

HERE = os.path.dirname(os.path.abspath(__file__))
CHAT = os.path.join(HERE, "data/v3/chat")
OUT = os.path.join(HERE, "data/v3/api")
# Server-side refusal fallback ("default" routing) where the model supports it. A fallback would change which model
# judged, so the served model is recorded and the scorer can drop fallback-served batches.
FALLBACK_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5", "claude-fable-5-2"}


def short(model):
    return model.replace("claude-", "").replace("-", "")


def run_one(client, model, effort, path, max_tokens=16000):
    text = open(path).read()
    kwargs = dict(model=model, max_tokens=max_tokens, output_config={"effort": effort},
                  messages=[{"role": "user", "content": text}])
    if model in FALLBACK_MODELS:
        kwargs.update(betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        api = client.beta.messages
    else:
        api = client.messages
    if max_tokens > 16000:  # large outputs: stream to avoid HTTP timeouts
        with api.stream(**kwargs) as stream:
            resp = stream.get_final_message()
    else:
        resp = api.create(**kwargs)
    reply = "".join(b.text for b in resp.content if b.type == "text")
    iters = getattr(resp.usage, "iterations", None) or []
    meta = {
        "file": os.path.basename(path), "requested_model": model, "served_model": resp.model, "effort": effort,
        "stop_reason": resp.stop_reason,
        "fallback_ran": any(getattr(e, "type", "") == "fallback_message" for e in iters),
        "input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens,
    }
    if resp.stop_reason == "refusal" and getattr(resp, "stop_details", None):
        meta["refusal_category"] = getattr(resp.stop_details, "category", None)
    return reply, meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--cond", nargs="+", default=["A", "B"], help="A B (v3) or E S0 S1 (v4, with --src data/v4/batches)")
    ap.add_argument("--src", default="", help="batch directory (default: data/v3/chat or the --variant directory)")
    ap.add_argument("--out", default=OUT, help="output directory for replies and metadata")
    ap.add_argument("--batches", nargs="+", type=int, default=[1, 2, 3, 4, 5, 6])
    ap.add_argument("--max-tokens", type=int, default=16000)
    ap.add_argument("--variant", default="", help="prompt variant under data/v3/chat_variants/ (empty: original batches)")
    ap.add_argument("--rep", default="", help="suffix for a repeat run of the same configuration, e.g. r2")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src = (os.path.join(HERE, a.src) if a.src else
           os.path.join(HERE, "data/v3/chat_variants", a.variant) if a.variant else CHAT)
    files = [os.path.join(src, f"{c}_{n:02d}.md") for c in a.cond for n in a.batches]
    if a.dry_run:
        for f in files:
            print(f"{os.path.basename(f)}: {os.path.getsize(f) // 1024} KB")
        print(f"{len(files)} requests, {sum(os.path.getsize(f) for f in files) // 1024} KB of prompt in total")
        return
    client = anthropic.Anthropic()
    tag = f"{short(a.model)}_{a.effort}" + (f"-{a.variant}" if a.variant else "") + (f"-{a.rep}" if a.rep else "")
    out_dir = os.path.join(HERE, a.out)
    os.makedirs(out_dir, exist_ok=True)
    log = open(os.path.join(out_dir, f"{tag}_meta.jsonl"), "a")
    for f in files:
        name = os.path.basename(f)[:-3]
        dest = os.path.join(out_dir, f"{tag}_{name}.txt")
        if os.path.exists(dest):
            print(f"skip {name} (already done)")
            continue
        t0 = time.time()
        try:
            reply, meta = run_one(client, a.model, a.effort, f, a.max_tokens)
        except anthropic.RateLimitError as e:
            print(f"{name}: rate limited, stopping; re-run to continue ({e})")
            break
        except anthropic.APIStatusError as e:
            print(f"{name}: API error {e.status_code}: {e.message}")
            continue
        except anthropic.APIConnectionError as e:
            print(f"{name}: connection error: {e}")
            continue
        open(dest, "w").write(reply)
        meta["seconds"] = round(time.time() - t0, 1)
        meta["max_tokens"] = a.max_tokens
        log.write(json.dumps(meta) + "\n"); log.flush()
        print(f"{name}: {meta['stop_reason']}, served by {meta['served_model']}, "
              f"{meta['input_tokens']} in / {meta['output_tokens']} out, {meta['seconds']} s", flush=True)


if __name__ == "__main__":
    main()
