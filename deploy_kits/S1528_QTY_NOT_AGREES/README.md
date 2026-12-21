# S1528_QTY_NOT_AGREES — a different quantity is never "Agrees" (F-2339)

Sanjeevni session 749 · 21-Dec-2026 · his "do if it aligns with v2 plan" (09:35 IST). F-2339 (S718): on the Purchase bills page a line
said "Agrees" where the scan's quantity differed from Marg's but the money proved Marg (CROCAL 20 / 25).

**Now** such a line reads "Scan unclear: it reads quantity 20, Marg has 25; the line's money agrees with Marg, so Marg is probably right.
Look at the paper." — the S1439 doubt, for a look at the paper, never a fault of Marg's (Amir: "Scan saaf nahi padha, bill dekh kar
milaiye"). Both cases: the money the same to the rupee, and the old "N more in Marg at no cost" within 2 per cent. Every other verdict
unchanged. `bill_lines.py` is a reader (writes nothing) and outside plan V2's files.

**Not in it:** F-2339's second half, the bill's MRP against Marg's — it would read the item list plan V2 is rebuilding; after V2.

**Proof:** walk 9/9 (the verdicts on made-up lines; the Purchase bills page's own reader over the last three months, old beside new: every
other difference the same — on the box this runs on the live scans); the old file 5 red; mutants 4/4; Python 3.9; rehearsal dry · red at
4 and 5 · install · again · undo · drift.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1528_QTY_NOT_AGREES/undo_s1528.sh`
