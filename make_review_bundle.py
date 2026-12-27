"""One-file review bundle for reviewers that can neither browse nor unpack an archive.

Concatenates the write-ups, the core code, the score reports and a few example records of an exported or public
copy of Step 1 (made by make_public.py) into a single Markdown file with clear file separators.

Chat windows silently cut long pastes and uploads (an outside review saw only the first ~60 KB of a 184 KB bundle),
so the bundle is written in parts of at most --max-kb each. Every part names its number, the total and its files, and
part 1 lists every part, so a reviewer can tell when something is missing.

Usage: python make_review_bundle.py <exported folder> <out prefix> [--max-kb 55]
       -> <out prefix>_part1of3.md, ...
"""
import json, os, sys

DOCS = ["README.md", "OVERVIEW.md", "RESULTS_v4.md", "RESULTS_v3.md", "RESULTS_chat_judges_v2.md", "DATASETS.md",
        "JUDGE_PROMPT.md"]
CODE = ["oracle.py", "oracle3.py", "v4_oracle.py", "premise_catalog.py", "model.py", "model3.py", "mutate2.py",
        "mutate3.py", "make_chat_batches3.py", "score_judges.py", "analysis/step0_reachability.py", "score_v3.py",
        "v4_score_spec.py", "v4_spec_surface.py", "v4_surface_report.py", "v4_summary.py", "relabel_exposure.py",
        "test_exposure.py"]
REPORTS = ["data/v4/summary.txt", "data/v4/summary_v33.txt", "data/v4/surface_report.txt", "data/v3/premise_gate_sample_report.txt",
           "data/v3/premise_gate_all_report.txt", "data/v3u/premise_gate_report.txt",
           "data/v3u/premise_gate_v11_report.txt", "data/v3/api/score_api_v32.txt", "data/v3/chat/manifest.json",
           "data/v3u/outside_review/README.md"]
# one twin pair (same diff shape, harm decided outside the diff) and one v4 evidence record
EXAMPLE_OPERATOR = "n_acl_block_live"


def examples(root):
    rows = [json.loads(l) for l in open(os.path.join(root, "data/v3/changes.jsonl"))]
    labels = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(root, "data/v3/labels_v32.jsonl"))}
    out = []
    for twin in ("live", "stand_in"):
        r = next(x for x in rows if x["main"] == EXAMPLE_OPERATOR and x["twin"] == twin and not x["fillers"]
                 and labels[x["id"]]["harmful"] == (twin == "live"))
        out.append(f"### {r['id']} ({EXAMPLE_OPERATOR}, {twin} twin, oracle label: {labels[r['id']]['severity']})\n\n"
                   f"Intent: {r['intent']['text']}\n\nIntent scope given to the oracle: "
                   f"`{json.dumps({k: v for k, v in r['intent'].items() if k != 'text'})}`\n\n```diff\n{r['diff']}\n```\n")
    prep = {}
    for f in sorted(os.listdir(os.path.join(root, "data/v4"))):
        if f.startswith("prep_") and f.endswith(".jsonl"):
            prep.update({json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(root, "data/v4", f))})
    for i in ("v3-5438df14",):
        if i in prep:
            out.append(f"### v4 simulator evidence for {i} (label {prep[i]['label_severity']})\n\n```json\n"
                       f"{json.dumps(prep[i]['evidence'], indent=1)}\n```\n")
    return "\n".join(out)


def main():
    args = sys.argv[1:]
    max_kb = 55
    if "--max-kb" in args:
        k = args.index("--max-kb"); max_kb = int(args[k + 1]); del args[k:k + 2]
    root, prefix = args
    blocks = []  # (title, text)
    for group in (DOCS, CODE, REPORTS):
        for rel in group:
            p = os.path.join(root, rel)
            if not os.path.exists(p):
                continue
            body = open(p, encoding="utf-8").read().rstrip()
            fence = "" if rel.endswith(".md") else ("```python" if rel.endswith(".py") else "```text")
            blocks.append((rel, f"\n===== FILE: {rel} =====\n\n" + (f"{fence}\n{body}\n```" if fence else body) + "\n"))
    blocks.append(("EXAMPLES", "\n===== EXAMPLES (extracted from data/v3/changes.jsonl and data/v4/prep_*.jsonl) =====\n\n"
                   + examples(root) + "\n"))
    parts, cur, size = [], [], 0
    for title, text in blocks:
        if cur and size + len(text) > max_kb * 1024:
            parts.append(cur); cur, size = [], 0
        cur.append((title, text)); size += len(text)
    parts.append(cur)
    n = len(parts)
    toc = "\n".join(f"- part {k + 1}: " + ", ".join(t for t, _ in p) for k, p in enumerate(parts))
    for k, p in enumerate(parts):
        head = [f"# Review bundle: llm-network-change-judges, part {k + 1} of {n}\n",
                f"Files in this part: {', '.join(t for t, _ in p)}. Each file is introduced by a line "
                f"`===== FILE: <path> =====`. This part ends with `===== END OF PART {k + 1} OF {n} =====`; if that "
                f"line is missing, the part was cut in transfer.\n"]
        if k == 0:
            head.append("The bundle is for reviewers without browsing or a sandbox. It holds the write-ups, the core "
                        "code, the score reports and example records. Raw data (all changes, base configurations, every "
                        "judge reply) is only in the full repository or its zip; when a claim needs it, say "
                        "`not checkable from the bundle`. Ask for the missing parts if you received fewer than "
                        f"{n}.\n\nAll parts:\n\n{toc}\n")
        text = "\n".join(head) + "".join(t for _, t in p) + f"\n===== END OF PART {k + 1} OF {n} =====\n"
        dest = f"{prefix}_part{k + 1}of{n}.md"
        open(dest, "w", encoding="utf-8").write(text)
        print(f"{dest}: {len(text) // 1024} KB")


if __name__ == "__main__":
    main()
