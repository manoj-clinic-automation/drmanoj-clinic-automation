# S1043_BILLS_DONE_LINE — the month's bill check, said to everyone (01-Dec-2026, Sanjeevni session 585)

**The owner (14:05 IST):** "yes, add it for everyone to see — Darpan, Alisha, myself" — after Shivani sent November's milan to Darpan at
13:09 her two S1041 lines closed (as built) and nothing said it was done.

## What changes (five files; three are the parent's — PLANNED on the board, told at the close)
* `finance/purchase_statement.py` (S1041's a241eb87 → TO) — the door /finance/porders/bws/api/line answers, besides S1041's lines:
  reception (Alisha, Shivani): once sent, ONE green line "✓ November ke bill: milan poora — Shivani ne 01-12 13:09 par Darpan ji ko bheja
  (k bill alag) · Darpan ji ka dekhna baaki", then "… Darpan ji ne dekh liya (time)"; Darpan: an open line "November ke bill: reception ka
  milan dekhiye — …" until he says Dekh liya, then green "✓ … aapne … dekh liya". Green lines show through the 10th of the next month;
  Darpan's open line stays until he has seen it. `s1043_owner()` gives the owner's console line (English, amber while open, green when done).
* `finance/aaj_kaam.html` e82f23d2 (parent's) — one line in the page script: a door may list fields in `green`; such a line is drawn green,
  with no button, and is not counted as work.
* `finance/aaj_duties.json` 67684e6c (parent's) — `reception.bws_status` and `darpan.bws_check` (fetch, the statement's door).
* `finance/aaj_seed.py` ca742adf (parent's) — the two lines placed: reception's under the milan line; Darpan's after his order review.
* `finance/owner_console.py` f7e1bd83 (parent's) — one line at the head of the Sanjeevni section's pages (the next console build shows it).

## Proof
walk_s1043.py 14/14 on the 01-Dec copy (control: the live files, red); rehearsal 9/9. Cold review SAFE; its two SHOULDs built in (the sender's name as stored; bills counted once each).
