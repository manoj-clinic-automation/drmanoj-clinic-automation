# S1179_SHORT_REORDER — a short supply is re-ordered by the system, with the engine's quantity, only if needed

**Sanjeevni session 652 · 07-Dec-2026 · S651_SHORT_SUPPLY_PLAN kit B (simplified) · mock-up https://claude.ai/artifact/DB84UMMEmw6pv5vgUDJVZs FINAL · his "Mockup okay to build" 17:09 IST, "start" 18:07 IST.**

**What it does** (behind the `book.pages` word **`short`**, from `short.since` = the install day − 2), as he settled it 18:29–18:35 IST — "keep this flow as simple as possible":
- A medicine that came **short on a Marg bill** (the order book's lines, never the scan's reading) waits for the dealer's window. When the window is over, the **order engine decides** (`order_rules.plan` for that dealer — stock now, sale pace, the dealer's usual lot and cover cap): if it lists the medicine, **that quantity is raised at once** — one `order_s778_again` row (kind `short`, by `system:short`, audited) on that dealer's card the same day, whatever its order day, and on **Darpan's print as a PURANA row** ("03-12 ko 6 nag kam aaye") with its Order box. The staff change or remove it as any card line. Not listed by the engine: not needed, nothing.
- The dealer has none, or is short again: nothing automatic — left to him and Darpan (Dobara, the move to another dealer).
- Never re-ordered: a line re-ordered since (any dealer), one already on a card, one under "Ab nahi milta" / "Stop it everywhere", one whose arrival is not yet all in Marg, one whose window ended before `short.since`.
- **His Purchase orders page, For your information** — one line per re-order: "DYNAPAR QPS PLUS — 6 short from BASS PHARMA (bill 19995 03-12); 10 re-ordered 07-12."

**Files** (Sanjeevni's own): NEW `finance/order_short.py` (the one reader `plan()`, the writer `run()`) · `finance/order_flow_due.py` 3f065657 → TO (its 5-minute pass, 07:00–22:00, runs `order_short.run` after its rows) · `finance/owner_book.py` 64b8c6bc → TO (the line) · `finance/order_sheet_pdf.py` 924b1e59 → TO (the PURANA row). One block each. Word off, a stale book or any fault: nothing written, every page as before.

**Found on the way (not changed here):** `order_flow._other_dealer` reads a `supplier` column that `purchase_line` does not have, so it always answers None — his page's "other dealer" hint never shows.

**Proof.** `walk_s1179.py` 10/10 on the 07-Dec copy: today with the word off = the live files (his page, the print rows, the duty rows; nothing written); tomorrow (the book rebuilt for tomorrow 01:00, plus a made-up short line on a medicine the engine wants) against an oracle — the short lines found by SQL on the book's tables, the engine's own quantity for each: written exactly the lines the engine wants with its quantity (Bass DYNAPAR QPS PLUS 10, Kedar TYRO BR 40, made-up 60), the two it does not want (Gunina OLMETIME H 20, Shivaaz CALFLIP CQ) left; a second pass writes nothing; his page names each, the print marks each PURANA; the duty rows unchanged; a fault writes nothing; a held medicine is not written; no window before `short.since`. Control on the live files 4/10 red. Mutants killed: no start date (Z2, Z10), the shortfall in place of the engine's quantity (Z2); the kit's own hold check is equivalent (the engine already leaves a held medicine out). Rehearsal 13/13 on a live-shaped root. On today's live shape the first pass writes nothing; Darpan's 07-12 orders already re-ordered TYRO BR.

**Install** (one line, on the server; keeps running if the window closes):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1179kit && \cp -rp /root/deploy/repo/deploy_kits/S1179_SHORT_REORDER /tmp/s1179kit && : > /root/deploy/S1179_install.log && (setsid nohup bash /tmp/s1179kit/install_S1179_SHORT_REORDER.sh > /root/deploy/S1179_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1179_install.log)
```
[5/6] prints what the first pass would write now, then sets `short` and `short.since`. Undo: `bash /root/deploy/repo/deploy_kits/S1179_SHORT_REORDER/undo_s1179.sh` (the word and date out, the system's open re-order rows cleared, the files back).
