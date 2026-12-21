"""Run judge / spec-writer batch files through the Message Batches API (half price, asynchronous).

One isolated request per batch file, as in run_api_judges.py; the outputs have the same names and format
(<out>/<tag>_<COND>_<NN>.txt and <tag>_meta.jsonl), so the parsers and scorers are unchanged. The Batches API does
not take the server-side refusal fallback, so a refusal stays a refusal (recorded in the metadata).

Credentials: the SDK reads ANTHROPIC_API_KEY (or an `ant auth login` profile). Nothing here prints the key.

Usage:
  python run_api_batch.py --plan claude-opus-5-5:E,S1 claude-sonnet-5-5:E,S0,S1 --dry-run   # cost estimate only
  python run_api_batch.py --plan claude-haiku-5-5:E,S0,S1 --src data/v4/batches --out data/v4/api
  python run_api_batch.py --resume msgbatch_... --out data/v4/api                           # collect results
"""
import argparse, json, os, time
import anthropic
from run_api_judges import short

HERE = os.path.dirname(os.path.abspath(__file__))
# $ per million tokens (input, output), standard rates from the claude-api reference (cached 2026-11-03);
# the Batches API bills half of these.
PRICE = {"claude-opus-5-5": (4.0, 20.0), "claude-sonnet-5-5": (2.0, 10.0), "claude-haiku-5-5": (0.10, 0.50)}
# Output tokens per request seen in the v3 runs at effort high (judging 20 items); used only for the estimate.
OUT_GUESS = {"claude-opus-5-5": 4500, "claude-sonnet-5-5": 6000, "claude-haiku-5-5": 9000}


def requests_for(a):
    reqs = []
    for entry in a.plan:
        model, conds = entry.split(":")
        for cond in conds.split(","):
            for n in a.batches:
                path = os.path.join(HERE, a.src, f"{cond}_{n:02d}.md")
                tag = f"{short(model)}_{a.effort}"
                reqs.append({"custom_id": f"{tag}__{cond}_{n:02d}", "model": model, "tag": tag, "path": path})
    return reqs


def collect(client, batch_id, out_dir, info):
    log_handles = {}
    for res in client.messages.batches.results(batch_id):
        tag, name = res.custom_id.split("__")
        meta = {"file": name + ".md", "batch_api": True, "batch_id": batch_id, "result": res.result.type,
                "requested_model": info.get(res.custom_id, {}).get("model"), "effort": info.get(res.custom_id, {}).get("effort")}
        if res.result.type == "succeeded":
            msg = res.result.message
            reply = "".join(b.text for b in msg.content if b.type == "text")
            open(os.path.join(out_dir, f"{tag}_{name}.txt"), "w").write(reply)
            meta.update(served_model=msg.model, stop_reason=msg.stop_reason,
                        input_tokens=msg.usage.input_tokens, output_tokens=msg.usage.output_tokens)
            if msg.stop_reason == "refusal" and getattr(msg, "stop_details", None):
                meta["refusal_category"] = getattr(msg.stop_details, "category", None)
        else:
            err = getattr(res.result, "error", None)
            meta["error"] = str(getattr(err, "error", err))[:300] if err else None
        if tag not in log_handles:
            log_handles[tag] = open(os.path.join(out_dir, f"{tag}_meta.jsonl"), "a")
        log_handles[tag].write(json.dumps(meta) + "\n")
        print(f"{res.custom_id}: {res.result.type}" + (f", {meta.get('stop_reason')}, {meta.get('input_tokens')} in / "
                                                       f"{meta.get('output_tokens')} out" if res.result.type == "succeeded" else
                                                       f", {meta.get('error')}"), flush=True)


def cost(meta_rows):
    usd = 0.0
    for m in meta_rows:
        if m.get("input_tokens") is None:
            continue
        pi, po = PRICE[m["requested_model"]]
        usd += (m["input_tokens"] * pi + m["output_tokens"] * po) / 1e6 / (2 if m.get("batch_api") else 1)
    return usd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", nargs="+", default=[], help="model:COND,COND ...")
    ap.add_argument("--src", default="data/v4/batches")
    ap.add_argument("--out", default="data/v4/api")
    ap.add_argument("--batches", nargs="+", type=int, default=[1, 2, 3, 4, 5, 6])
    ap.add_argument("--effort", default="high")
    ap.add_argument("--max-tokens", type=int, default=32000)
    ap.add_argument("--resume", default="", help="batch id to poll and collect")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    out_dir = os.path.join(HERE, a.out)
    os.makedirs(out_dir, exist_ok=True)
    reqs = requests_for(a) if a.plan else []
    if a.dry_run:
        total = 0.0
        for r in reqs:
            tin = os.path.getsize(r["path"]) / 3.6  # rough chars-per-token for config text
            pi, po = PRICE[r["model"]]
            usd = (tin * pi + OUT_GUESS[r["model"]] * po) / 1e6 / 2
            total += usd
            print(f"{r['custom_id']}: ~{tin / 1000:.1f}k in, ~${usd:.3f}")
        print(f"{len(reqs)} requests, estimated ${total:.2f} at batch prices (output guessed from v3 runs)")
        return
    client = anthropic.Anthropic()
    info_path = os.path.join(out_dir, "batch_requests.jsonl")
    if not a.resume:
        todo = [r for r in reqs if not os.path.exists(os.path.join(out_dir, f"{r['custom_id'].replace('__', '_')}.txt"))]
        from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
        from anthropic.types.messages.batch_create_params import Request
        batch = client.messages.batches.create(requests=[
            Request(custom_id=r["custom_id"], params=MessageCreateParamsNonStreaming(
                model=r["model"], max_tokens=a.max_tokens, output_config={"effort": a.effort},
                messages=[{"role": "user", "content": open(r["path"]).read()}])) for r in todo])
        with open(info_path, "a") as f:
            for r in todo:
                f.write(json.dumps({"batch_id": batch.id, "custom_id": r["custom_id"], "model": r["model"], "effort": a.effort}) + "\n")
        print(f"submitted {batch.id} with {len(todo)} requests", flush=True)
        a.resume = batch.id
    info = {}
    if os.path.exists(info_path):
        info = {json.loads(l)["custom_id"]: json.loads(l) for l in open(info_path) if json.loads(l)["batch_id"] == a.resume}
    while True:
        b = client.messages.batches.retrieve(a.resume)
        if b.processing_status == "ended":
            break
        print(f"{a.resume}: {b.processing_status}, processing {b.request_counts.processing}", flush=True)
        time.sleep(30)
    collect(client, a.resume, out_dir, info)
    metas = [json.loads(l) for f in os.listdir(out_dir) if f.endswith("_meta.jsonl") for l in open(os.path.join(out_dir, f))]
    print(f"spent so far in {a.out}: ${cost(metas):.2f}")


if __name__ == "__main__":
    main()
