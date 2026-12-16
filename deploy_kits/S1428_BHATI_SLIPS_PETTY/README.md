# S1428_BHATI_SLIPS_PETTY (the parent, S727, 16-Dec-2026) -- Bhati's slip numbers, his petty book's month and missed entries, two days put right
The owner: 20:28 (the double entries of 25-Oct, 7-Dec; "he should be able to see the month at least"; a backdated entry), 20:31 (the next slip number filled in,
as on the slips desk), 20:38 (the slip sheet compact for the phone; the other two mock-ups okay; "remove the older entries of October and December"). Canvas 25ea7e56.
**1 · Slip sheet** (physio_book.py): one short row a slip, date, rows and Save on one phone screen; the next numbers filled in from the book in use; change the first and
the rest follow; blank where a day between still waits for its slips (F-1925 stands); a row with no patient is not saved; a saved slip is one line, its tap opens the corrections.
**2 · Petty book** (petty_book.py): Bhati's whole month, two months back by a tap; "Kis din?" on every entry, back to the 1st of last month, marked "baad mein likha"; he
cancels what he typed today; "Galat hai" on an older one goes to the doctors' page: Cancel it / Keep it (new table petty_wrong).
**3 · owner_console.py, bhawna_home.py:** one line each: the petty book's last entry is the last one TYPED.
**4 · Two days in finance.db** (correct_s1428.py): 25-Oct's reception sheet (Saturday the 24th's typed again under Sunday; no visit, no slip that day) taken away;
07-Dec physiotherapy cash 2,450 -> 1,450. Only if every figure is still the one read on 16-Dec. Old figures in audit_log.
**Not touched:** 08-Dec's two home visits of one patient (only Bhati knows which is right; he removes it himself); Shavez's 4,000 twice on 08-Nov and 29-Nov (the owner 20:39: paid twice).
**Proof:** walk_s1428.py 27/27 with the old files as controls; 15 of 15 mutants red; rehearsed with Python 3.9.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1428_BHATI_SLIPS_PETTY/install_S1428_BHATI_SLIPS_PETTY.sh
