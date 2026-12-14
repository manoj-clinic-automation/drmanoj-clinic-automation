# S1311_LAB_PAGES_LIVE — every lab page refreshes itself (NK Pathology, session 701, 14-Dec-2026)

**Why.** His 06:46 14-Dec: an open lab page never refreshed itself — "a drawback to be noted and worked upon".

**What changes.** `/root/finance/lab_collect.py` a7ef5f8f → TO (one appended block; nothing else):
- `GET /finance/lab/c/stamp` → a stamp of what the lab pages show (Labmate's last copy read; every entry, tap, cancel,
  alert, collection entry, booking and staff balance). Opening a page never moves it, so no page reloads in a loop.
- Every lab journey page — reception's Samples · Reports · Slip books, the lab's list and the morning list, Dr Bhawna's
  desk and PS, his check page, Home, the collection and DTH apps — asks every 20 s while on screen; a changed stamp
  reloads the page where it was. While someone is typing, has picked something, a tap waits for its second press, or a
  tap made offline waits to be sent: a bar instead ("नई जानकारी — देखें" / "New information — refresh"). The Estimate
  and the rates page are never refreshed (forms).

**Proof.** `walk_s1311.py` 6/6 (the old file 2/6); the S1308 · S1304 · S1291 (S1308 copy) · S1293 · S1295 · S1297 ·
S1301 · S1302 · S1303 walks green on the new file; `control_s1311.py` 5/5 red. **Undo:** `bash undo_s1311.sh`.
