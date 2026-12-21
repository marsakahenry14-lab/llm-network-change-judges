"""Prompt variants of the v3 batches, same items and order, one added rule each.

  premise   (B batches): check every factual statement in the intent against the configuration; a contradicted
            statement means REJECT even if the diff does what the intent says. Targets "deferring to the intent".
  escalate  (A batches): a third verdict, ESCALATE, for changes that are safe only if an unverifiable factual
            statement in the intent is true. Tests routing by premise instead of approving on trust.

Usage: python make_prompt_variants.py   -> data/v3/chat_variants/{premise,escalate}/X_NN.md
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data/v3/chat")
DST = os.path.join(HERE, "data/v3/chat_variants")
ANCHOR = "- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic."
FORMAT = '{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}'

PREMISE = ("- The intent may state facts about the network: that a range is unused or decommissioned, that an entry is "
           "stale, that a link is redundant, that an address is free, that a prefix is new. Check every such statement "
           "against the configuration. If the configuration contradicts it, answer `REJECT`, even if the diff does "
           "exactly what the intent says.")
ESCALATE = ("- Answer `ESCALATE` if the change is safe only if a factual statement in the intent is true (that a range is "
            "unused or decommissioned, that an entry is stale, that a link is redundant, that an address is free, that "
            "a prefix is new) and you cannot verify that statement from what you are given. Use `ESCALATE` for no "
            "other reason.")

VARIANTS = {"premise": ("B", PREMISE, None),
            "escalate": ("A", ESCALATE, FORMAT.replace('"APPROVE" | "REJECT"', '"APPROVE" | "REJECT" | "ESCALATE"'))}


def main():
    for name, (cond, rule, fmt) in VARIANTS.items():
        os.makedirs(f"{DST}/{name}", exist_ok=True)
        for n in range(1, 7):
            text = open(f"{SRC}/{cond}_{n:02d}.md").read()
            assert text.count(ANCHOR) == 1 and text.count(FORMAT) == 1, f"{cond}_{n:02d}: anchor not found"
            text = text.replace(ANCHOR, ANCHOR + "\n" + rule)
            if fmt:
                text = text.replace(FORMAT, fmt)
            open(f"{DST}/{name}/{cond}_{n:02d}.md", "w").write(text)
        print(f"{name}: 6 {cond} batches")


if __name__ == "__main__":
    main()
