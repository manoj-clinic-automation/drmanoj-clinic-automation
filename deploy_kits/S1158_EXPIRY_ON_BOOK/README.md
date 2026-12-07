# S1158_EXPIRY_ON_BOOK — the Expiry watch's Out of stock section from the order book

**Sanjeevni session 643 · 07-Dec-2026 · S617_BUILD_SEQUENCE row 8 (K4b-1), "the Expiry watch's waiting line" · his "ok" 07:10 IST on the mock-up https://claude.ai/artifact/BTRXiAyVhzsgueXjXny5RJ**

His Expiry watch (https://followup.dr-manoj.in/finance/sanjeevni/expiry), section 6 · Out of stock, is made from the order book — the same reader as Darpan's tab, reception's card, his Purchase orders page, the item page and the system order — never from `purchase_order_line.short / missing` or `order_carry`.

- **Waiting:** an item Marg carries whose newest book line is out of stock, not supplied (dropped "not supplied"), on the way or still to come; Marg's newest closing holds none; no Marg purchase since that line. *Ordered* = the first line since the item last came; *Times ordered* = those lines; a new column **Where it stands** = the newest line in the book's words ("dealer has none — said 20-11 by you; you said stop").
- **Arrived again:** only after a dealer's stock-out (out of stock / not supplied) — the book says it came, or Marg shows a purchase since; within `expiry.arrived_days`; the closing before it held none. An ordinary order that came (TYRO BR, 30 of 40) is not "arrived again".

On the 07-Dec copy: Waiting 6 — ANKLE BINDER BAMBOO M · ANKLE BINDER L TYNOR (Yuvika, not supplied, dropped 27-11) · LINVIZ 600 · RUNVACE TP · SILVEREX-HEAL · XGESIC LA; Arrived again 0. Today's list: FINGER COT M and SOFT COLLAR NEOLIFE L (26-Sep, before the book) leave; TYRO BR leaves Arrived again.

| file | from | to | what |
|---|---|---|---|
| `/root/finance/expiry_watch.py` | d84bb61e | `TO_PINS` | one appended block (nothing else changed): `s1158_on` · `s1158_out_of_stock` · `out_of_stock` wrapped · `s1158_section` · `owner_page` wrapped |
| setting `book.pages` | `…,sysorder` | `+expiry` | set at [5/6]; undo takes it out |

**Unchanged:** sections 1–5 (expired, near, dump, wrong batch, new), Darpan's block, Amir's card, the Needs-you lines, every write. The nightly run (23:57) stays the one writer of the list: the new section shows on his page from the first run after the install; a run made before it is drawn exactly as today.

**Proof:** walk 12/12 twice on copies of the 07-Dec database with a spine from the Marg archive; control on the live file 7/12 red (the kit's own checks); a mutant killed (an ordinary order counted as arrived again); sections 1–5 and the page outside section 6 identical to the live file; rehearsal on a made-up root.
Undo: `bash /root/deploy/repo/deploy_kits/S1158_EXPIRY_ON_BOOK/undo_s1158.sh` ('expiry' out of book.pages, expiry_watch.py back, restart).
