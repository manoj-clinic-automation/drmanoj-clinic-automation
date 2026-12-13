# S1259_STATIONERY_LAB_ZERO_DEC_SETS — the Lab shelf afresh at 0; December's sets recorded as issued (Scan App session 684, 13-Dec-2026)

His word 12:13 IST: after the opening stock (13-12), the Lab's regular stationery to become zero so it is issued afresh; the monthly sets
ask to issue December, but December's were issued by hand and are running.

DATA ONLY in `/root/assetapp/assets.db` — no code file, no restart. `step_s1259.py`:
- **Lab shelf:** every earlier shelf count (place `lab`) set aside as `lab_pre_s1259` — kept, not deleted; one count of **0** per Lab
  shelf item, now. 'Used last month' starts again from the next count (without the set-aside it would show the old stock as used).
- **December's sets:** Reception, Sanjeevni and the X-ray room (the sets that have items; DTH has none) recorded as issued with
  `moves '[]'` — no stock moved, because his 13-12 opening stock already counts what left the shelf. The owner can still Void it.
- A marker in `settings` (`stationery.s1259`) holds exactly what was written; a second run says ALREADY.

Walk on the real app (scratch copy, made-up rows): 12 green; no step (the control) 5 red; the sets issued the ordinary way (m1) red on
'no stock moved'; a 0 count without the set-aside (m2) red on 'used last month'. assets.db is backed up before the step.
Undo: `bash /root/deploy/repo/deploy_kits/S1259_STATIONERY_LAB_ZERO_DEC_SETS/undo_s1259.sh`
