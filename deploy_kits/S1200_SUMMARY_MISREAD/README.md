# S1200_SUMMARY_MISREAD — Sanjeevni S656, 08-Dec-2026 — his 20:54 on the November purchase check

**What he saw:** "Mannat Pharma · summary ₹25,680 · Marg ₹25,704 · ₹24 short" — three bills "summary ₹3,520, Marg ₹3,528". The paper says ₹3,528 on all three; the reader took 8 for 0 three times (B-0395). The paper's own printed total of bills is ₹25,704 = Marg. The dealer had been asked twice on WhatsApp for a corrected summary.

**What changes:**
1. A dealer summary whose read bill lines **do not add up to the paper's own printed total**, while that printed total (less the credits read) **equals Marg**, and every difference found is a line amount → the lines were misread: the dealer **agrees**, nothing holds the month's payment, no further WhatsApp to the dealer; the line says "the paper's own total = Marg; the reader's line amounts add to X — N lines misread". Anything else (a bill missing on either side, a credit, a printed total that differs from Marg too, no printed total read) is judged exactly as before.
2. The **"Differs — yours"** box at the top of the purchase check opens the **summary paper in place**, folded ("Show the summary paper ▾"): the scan beside the lines as read and Marg's bills — the same panel row 7 opens.

**Files:** `finance/scan_register.py` 2cc89def → TO: ONE block appended at the end (nothing above changed; read only — the block writes nothing). Setting `summary.misread_rule` = 1 (0 = as before). Reads `purchase_app.py` df991880 (S1189). clinic-finance restarted.

**Proof (VM, 08-Dec copy + made-up summaries):** walk 13/13 — the old file vs the new one off (to the row, snapshot to the byte) and on (every change a misread summary by the walk's own reading); five made-up summaries: two lines read ₹8 less with the printed total = Marg (agrees, names "2 lines misread"); the dealer's figure truly different (differs); a misread line with a printed total ≠ Marg (differs); printed total = Marg but a bill missing from the lines (differs); no printed total (differs); the paper in place for each of the four that differ; rule off = the old file to the byte. Control 4 of 4 mutants red. The server's [3/6] runs the same on copies of the live data and stops if more than 5 dealers would change; [5/6] names each dealer now agreeing by the paper's total.

**Board:** the System Board's `_numbers` document is at its size cap — S1200 taken by moving `kit_next` only (1200 → 1201 at v3674); its claim line could not be written (an F at the close; the trim is the parent's, on his word).

Undo: `bash /root/deploy/repo/deploy_kits/S1200_SUMMARY_MISREAD/undo_s1200.sh`
