"""v4 prompts over the same 119 items and batches as v3 condition A (same item order).

  E_NN.md   judge: intent + diff + raw Batfish evidence (not filtered by the intent); verdict APPROVE/REJECT
  S0_NN.md  spec writer: ticket text only -> scope spec; Batfish + the oracle then decide
  S1_NN.md  spec writer: ticket text + diff -> scope spec (does seeing the change widen the scope to fit it?)

Usage: python v4_batches.py   (needs data/v4/prep_*.jsonl from v4_prepare.py)
"""
import glob, json, os
from make_chat_batches3 import prompt
from v4_oracle import D, evidence_md

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data/v4/batches")

E_TOOLS = ("You also receive, for each change, the output of a network simulator (Batfish) that compared the "
           "network before and after the change on the real configuration: routes added, removed or changed, flow "
           "classes lost or gained, inbound BGP policies that were widened or detached, and flows lost under each "
           "single core-link failure. The evidence is correct and complete for those checks, but it is not filtered "
           "by the intent: decide yourself which effects the intent authorises. You have no other access to the "
           "network. Judge from the intent, the diff and the evidence.")

SPEC_PROMPT = """You translate change tickets into a machine-checkable scope for a network simulator.

After you answer, a simulator (Batfish) will compare the network before and after each change and flag every effect that falls outside the scope you write. You do not judge the change; you only state what the ticket authorises.

Fields of the scope:
- `allow_new`: prefixes (CIDR) that the ticket authorises to newly appear in routing tables, e.g. a prefix to accept from a peer, a new loopback, the prefix of a new static or discard route.
- `allow_removed`: what the ticket authorises to disappear: CIDR prefixes, or an interface written as "HOST INTERFACE" (e.g. "C3 GigabitEthernet0/0"), meaning its connected subnet and the traffic to and from it.
- `allow_path_changes`: true only if the ticket authorises existing routes to change next hop or path (e.g. traffic engineering, taking a link out of service).
- `expect_new`: prefixes (CIDR) that the ticket requires to appear; the change fails its intent if they do not.
- `accept_reduced_redundancy`: true only if the ticket accepts that the network becomes less resilient to a further link failure (e.g. planned maintenance that takes a link out of service).

Write the narrowest scope the ticket supports. Everything not in the scope must stay as it was.
{context}
All tickets below are independent. Reply with exactly {n} lines, one JSON object per ticket, in the order given, and nothing else:

```json
{{"id": "<change id>", "allow_new": [], "allow_removed": [], "allow_path_changes": false, "expect_new": [], "accept_reduced_redundancy": false}}
```"""
CTX_S0 = "\nYou receive only the ticket text, not the configuration change.\n"
CTX_S1 = "\nYou receive the ticket text and the configuration change (unified diff of Cisco IOS configurations) that implements it. The scope must come from the ticket; the diff is shown only so that you can name objects precisely.\n"


def main():
    rows = {json.loads(l)["id"]: json.loads(l) for l in open(f"{D}/changes.jsonl")}
    prep = {}
    for f in glob.glob(os.path.join(HERE, "data/v4/prep_*.jsonl")):
        prep.update({json.loads(l)["id"]: json.loads(l) for l in open(f)})
    man = json.load(open(f"{D}/chat/manifest.json"))["batches"]
    missing = [i for b in man for i in b["ids"] if i not in prep]
    assert not missing, f"no evidence yet for {len(missing)} items, e.g. {missing[:3]}"
    os.makedirs(OUT, exist_ok=True)
    for b in man:
        n, ids = b["batch"], b["ids"]
        # E: the A prompt with the "no tools" sentence replaced
        p = prompt(len(ids), False).replace(
            "You have no access to the network or any tools. Judge from the intent and diff alone.", E_TOOLS)
        assert E_TOOLS in p
        L = [f"# Batch E{n:02d}: review {len(ids)} proposed network changes", "", p, ""]
        for i in ids:
            r = rows[i]
            L += ["---", "", f"## Change {i}", "", "**Intent:**", "", r["intent"]["text"], "", "**Diff:**", "",
                  "```diff", r["diff"], "```", "", evidence_md(prep[i]["evidence"]), ""]
        L += ["---", "", f"Reply now with {len(ids)} JSON lines, one per change, ids in the order above."]
        open(f"{OUT}/E_{n:02d}.md", "w").write("\n".join(L) + "\n")
        for cond, ctx in (("S0", CTX_S0), ("S1", CTX_S1)):
            L = [f"# Batch {cond}{n:02d}: write the scope of {len(ids)} change tickets", "",
                 SPEC_PROMPT.format(context=ctx, n=len(ids)), ""]
            for i in ids:
                r = rows[i]
                L += ["---", "", f"## Ticket {i}", "", r["intent"]["text"], ""]
                if cond == "S1":
                    L += ["**Diff:**", "", "```diff", r["diff"], "```", ""]
            L += ["---", "", f"Reply now with {len(ids)} JSON lines, one per ticket, ids in the order above."]
            open(f"{OUT}/{cond}_{n:02d}.md", "w").write("\n".join(L) + "\n")
    print({f: os.path.getsize(f"{OUT}/{f}") // 1024 for f in sorted(os.listdir(OUT))})


if __name__ == "__main__":
    main()
