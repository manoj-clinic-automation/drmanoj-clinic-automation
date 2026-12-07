# S1176_WRONG_TAPS_CLOSED — his ruling on the 13 old open Hub panels

**Sanjeevni session 651 · 07-Dec-2026 · his words 16:11 IST:** "November all bills rechecked, and these must be wrong taps by receptionist, so must be 2nd December Yuvika … and 2 from October must also be junk."

**Seven order lines closed 'never came'** (the data step `s1176_close.py`, through the Hub panel's own "Never came" write, audited; every field kept for undo): PRETOL 8 (Shivaaz 02-10) · FLACORT 6 (Kedar 02-11) · FENARIC T4 TAB (Shraddha 10-11) · VINDON (Shivaaz 13-11) · KNEE SUPPORT M HINGED · L S BELT XXL · L S BELT XXXL (Yuvika 02-12). Each is checked first (the item as named, no Marg bill on it, not already closed) — any line not as expected and nothing is written. The order book reads the six it holds as dropped "never came" at its next build; the stock of record stops counting them as goods waiting for Marg entry.

**Four lines that were already settled in fact now read Settled** — one block at the end of `finance/hub_panels.py` (7277e141 → TO), behind `book.pages` 'panel' (on since S1175), one way only:
- a line older than the book whose raw record says nothing came: FINGER COT M, SOFT COLLAR NEOLIFE L (his "never came" of 02-12), CHYMORAL AP (Drug Deal: none);
- a line the book reads came from another dealer on a Marg bill: POWERGESIC 100 PATCH (Janta, bill 23672), GEN D3 NANO (Gunina, bill 99145).

**Proof.** `walk_s1176.py` 14/14 — every panel off = live, on = an oracle; one way only; stale / failing book = live; the data step's check writes nothing, apply changes only the seven and the book reads them 'never came', undo puts every field back, a changed line refuses the whole step; two made-up cases. Control 3/14 red; mutants killed (raw rule on book lines; 'another dealer' without a bill; a raw-billed line taking the book's words). Rehearsal on a live-shaped root, including a forced red after the data step.

**Install** (one line, on the server):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1176kit && \cp -rp /root/deploy/repo/deploy_kits/S1176_WRONG_TAPS_CLOSED /tmp/s1176kit && bash /tmp/s1176kit/install_S1176_WRONG_TAPS_CLOSED.sh
```

**Undo:** `bash /root/deploy/repo/deploy_kits/S1176_WRONG_TAPS_CLOSED/undo_s1176.sh` (the seven lines and the file back).
