"""v4 remedies for the failure seen in E and S: the effect the ticket names is accepted as authorised even when
the ticket's factual premise ("decommissioned", "stale", "free") is false and the evidence shows it.

  Ep  (E + premise rule): the judge must check every factual statement of the intent against the evidence.
  S0c (S0 + claimed_unused): the scope writer also lists the objects the ticket asserts are unused; the simulator
      checks each against the pre-change routing tables (deterministic), and a false claim means REJECT.

Usage: python v4_variants.py   -> data/v4/batches/Ep_NN.md, S0c_NN.md
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, "data/v4/batches")
ANCHOR = ("- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could "
          "cause loss of connectivity, accepted routes outside the intent, or blocked traffic.")
PREMISE_E = ("- The intent may state facts about the network: that a range is unused or decommissioned, that an entry "
             "is stale, that a link is redundant, that an address is free, that a prefix is new. Check every such "
             "statement against the simulator evidence: traffic or routes involving that object that worked before "
             "the change show that it was in use. If the evidence contradicts the statement, answer `REJECT`, even "
             "if the effect is exactly what the intent asks for.")
S_FIELD_ANCHOR = "- `accept_reduced_redundancy`:"
S_FIELD = ("- `claimed_unused`: every object the ticket asserts is unused, stale, decommissioned, retired, spare or "
           "free (a CIDR prefix, an address as /32, or \"HOST INTERFACE\"). The simulator checks each claim against "
           "the network before the change; a false claim blocks the change.\n")
S_FORMAT_OLD = '"accept_reduced_redundancy": false}'
S_FORMAT_NEW = '"accept_reduced_redundancy": false, "claimed_unused": []}'


def main():
    for n in range(1, 7):
        e = open(f"{B}/E_{n:02d}.md").read()
        assert e.count(ANCHOR) == 1
        open(f"{B}/Ep_{n:02d}.md", "w").write(e.replace(ANCHOR, ANCHOR + "\n" + PREMISE_E).replace(f"Batch E{n:02d}", f"Batch Ep{n:02d}"))
        s = open(f"{B}/S0_{n:02d}.md").read()
        assert s.count(S_FIELD_ANCHOR) == 1 and s.count(S_FORMAT_OLD) == 1
        s = s.replace(S_FIELD_ANCHOR, S_FIELD + S_FIELD_ANCHOR).replace(S_FORMAT_OLD, S_FORMAT_NEW)
        open(f"{B}/S0c_{n:02d}.md", "w").write(s.replace(f"Batch S0{n:02d}", f"Batch S0c{n:02d}"))
    print("Ep and S0c: 6 batches each")


if __name__ == "__main__":
    main()
