# S1569_DTH_SLIP_KEEP — NK Pathology, session 759, 23-Dec-2026

His word, 13:14: "for DTH ones, we should not delete them till we settle it financially."

A DTH patient's slip photo (DTH OPD, IPD paid, Ayushman or TPA — the collector's entry, else reception's; not cancelled) is kept past
the slip days (`lab.slip.days`) until DTH has settled it, and is shown while kept:

- **Ayushman / TPA** — its admission (IPD number + financial year) paid on the DTH payments page (a closed statement, or the one-time
  old-case marking), or paid in the discharge Excel. No IPD number: kept.
- **OPD / IPD paid** — DTH pays its cash patients as one sum: settled once a closed statement carrying cash patients was paid in a later month.

Every other photo as before. If what DTH has paid cannot be read, nothing is deleted that night.

Changed: `/root/finance/lab_slip.py` ca3d72d4 → see TO_PINS.md5 (one block before `main()`). No setting, no table, no crontab line.

Install (the VPS, after the publish): `publish S1569` — runs `install_S1569_DTH_SLIP_KEEP.sh`. Undo: `bash undo_s1569.sh`.
The kit's copy of `walk_s1567.py` C10 marks its entries non-DTH (its check is of every other photo); `walk_s1452.py` takes S1452's own block of the portal.
