# S1482_LAB_SLIP_PHOTO (NK Pathology, session 740, 19-Dec-2026)

His 05:48 and 08:32: a photo of the slip for every patient reception enters, kept a few days, at most a week, then deleted; a setting he can switch on and off.

- NEW `lab_slip.py`. Reception's Samples page: "Add slip" on every card (today, yesterday, DTH, older reports) and in the entry form (the photo goes with Save); then "Slip ✓", opened in place.
  Dr Bhawna's and his patient card: one line with Open; "Add slip" there only where the bill has a discount and no slip.
  `/finance/lab/slip/photos`: On / Off and 3, 5 or 7 days (him only), and the photos kept now (him and Dr Bhawna). The way to it: his NK page, Staff tools; the cash page while there is a photo.
- `lab_door.py` 163a5ad0 -> TO: one MOUNTS line.
- crontab `# S1482_LAB_SLIP_PURGE`, 00:25: past its day, a picture is deleted. It is not shown after its day even if that run is missed.
- Pictures: `/root/labdata/slips/` (700 / 600), about 150 KB each, in no backup. Table `lab_slip` in lab.db: who and when, never the picture. Settings `lab.slip.on` (1), `lab.slip.days` (7).
- This replaces the plan's "deleted the night after the authorisation" and "30 days" (S739 plan, kit B): the days alone decide.

Walk `walk_s1482.py` 13 checks; `walk_s1399.py` now expects 27 mounts. Install: `bash install_S1482_LAB_SLIP_PHOTO.sh` (DRY=1 writes nothing). Undo: `bash undo_s1482.sh` (deletes the photos too).
No patient in this kit: every name is made up.
