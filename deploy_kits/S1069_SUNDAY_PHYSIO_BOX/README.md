# S1069_SUNDAY_PHYSIO_BOX — kit S1069 (the parent's session 598, 02-Dec-2026)

K2 of `S593_PHYSIO_PLAN_FINAL` (D1220). The owner, 08:07–08:24 IST 02-Dec (mock-up board 7): Sunday is a physio day; its collection
and slips stay on Sunday — reception writes it on Monday's register, under Sunday's date.

**What changes** — `/root/finance/clinic_register.py` 7a3a0eb7 → TO_PINS (one appended block):

- Reception's register for a day D shows, on top, one box per physio day just before D that has no register of its own: a Sunday,
  or a holiday (no Docterz lines) on which Bhati wrote slips. The walk goes back from D-1 at most 3 days, stops at a day with a
  register, at an open working day not yet entered, and at the setting's day.
- The box saves Cash / UPI to `clinic_physio_day` under that day's own date (insert, or the box's own row corrected; audited).
  Neither day's register row is touched. Bhati's slips of that day are shown beside it ("mil gaya ✓" / "farak hai").
- The drawer is unchanged in practice: the box day's physio cash reaches the counter with D's money, so D's expected cash (and
  clinic_money's hand-over) count it — as when reception wrote it into D's own figure.
- [5/6] lays `physio_book.sunday_alone_from` = the coming Sunday (IST) if absent. From that Sunday on, Sunday is its own day on the
  register and on Bhati's page (S1066 reads the same setting). Older days stay as written.

**Proof** — walk 15/15 on the 02-Dec copy (control red at W01 on the live file), 5 mutants killed, rehearsal 11/11 on a made-up root;
cold review SAFE TO INSTALL (no MUST; SHOULDs built in: an open Sunday not yet entered is its own page; one upsert; a date guard;
the box says its cash counts in today's drawer).
**Undo** — `bash undo_s1069.sh` (the file back; the setting removed only if S1069 laid it; box rows stay under their own dates — after an
undo, a day whose drawer was counted with a box day's cash will read that cash as a difference).
**For the owner** — each Sunday's physio is its own row on the physio money page, so it takes its own "Received" tap there.
