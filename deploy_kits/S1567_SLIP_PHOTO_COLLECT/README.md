# S1567_SLIP_PHOTO_COLLECT (NK Pathology, session 759, 23-Dec-2026; his 12:09: "when they do DTH entries, then I want them to click photos of slips ... as reception and collectors too")

* **स्लिप की फोटो** above "सैंपल लिया — Save" on the DTH lab's entry (`/finance/lab/dth`) and the centre entry, and above each home collection's "सैंपल लिया" (`/finance/lab/c`). The photo goes with the Save.
* A Save without a photo is asked once ("no photo — take it, or Save again"); the second tap saves without it. A server warning (the same IPD twice) is still asked as before.
* The photo belongs to the collector's entry. When that sample reaches NK, reception's card and Dr Bhawna's show it as their own slip. Kept and deleted as every slip (Slip photos page: the switch and the days). A collector adds the photo of his own entry only and sees no one's.

Changed: `lab_slip.py` (one block before `main()`; the table lab_slip gets a column collect_id). `lab_collect.py` is not changed. No crontab line, no setting.
Install: `publish S1567`. Undo: `bash undo_s1567.sh`. Every name, number and photo in the walks is made up.
