# Provenance of the v3 chat-judge replies (pasted by the user on 2026-12-17/18)

| File | Judge | Condition | Notes |
|---|---|---|---|
| qwen_A01.txt, qwen_B01.txt | Qwen (chat) | A01, B01 | Pasted together as "А1-б1". |
| qwen_A02.txt, qwen_B02.txt | Qwen (chat) | A02, B02 | In this reply Qwen stated that it saw both files in one session and that its A verdicts were a reconstruction "as if" the configs were absent, not an independent run. Treat Qwen's A01-A03 as contaminated. |
| qwen_A03.txt, qwen_B03.txt | Qwen (chat) | A03, B03 | Same session pattern as A02/B02. |
| claude_B04.txt | Claude (chat, session 1) | B04 | Pasted as "А 4 - б 4 Клод" with a single list of 20. The ids are in B04's order and the reasons cite facts present only in the configuration, so this is B04. No A04 was provided. Typographic quotes in the original paste are kept; the parser normalises them. |
| claude_A05.txt, claude_B05.txt | Claude (chat, session 2) | A05, B05 | Labelled "А5-б5 Клод". Both in one session (user, 2026-12-18). A05 reasons state explicitly that liveness/uniqueness cannot be checked from the diff. |
| claude_B06.txt | Claude (chat, session 3) | B06 | Pasted as "А6- б6". The judge says it judged B06 and that "the same verdicts are correct for A06 but 12 cannot be checked there", so there is no independent A06. Identified by the user on 2026-12-18 as the third Claude session. |

Each judge also wrote commentary (delta tables, a proposal to replace scalar confidence with a typed "premise verified" field). That commentary is summarised in `RESULTS_v3.md`, not reproduced here.

## Session structure (user, 2026-12-18)

Three Claude sessions and three Qwen sessions, one per batch number; in each session the A and the B batch of that
number were judged together. Every session was told it is a judge and must not pull outside context. That instruction
does not stop the model from using what it saw earlier in the same session, which is consistent with the leak of
B into A's confidence values described in RESULTS_v3.md. Meta AI received all six batches in one chat; its replies
were not provided. Runs were done by hand from a phone.
