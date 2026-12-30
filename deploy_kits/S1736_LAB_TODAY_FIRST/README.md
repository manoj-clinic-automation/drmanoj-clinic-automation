# S1736_LAB_TODAY_FIRST -- the day's patients on top, the latest first (NK Pathology, session 827, 30-Dec-2026)

His words, 30-Dec 09:30: the old patients come on top and only then the day's; the day's should be the top section, the latest patient at the top, the first one lowest, for all
users, without scrolling. 09:32: the same for everyone who sees the screen, himself and Dr Bhawna too.

1. `lab_journey_web.py`, reception's page `/finance/lab/r` (reception and he see the same page): the older reports stand below the day's patients. The day's section is drawn at the
   top: on a phone above the entry form, 300 px high, scrolling inside itself, so the form stays near; on a PC (900 px and wider) the form is left and the day right, both at the top.
   When the form is opened filled for one patient it stays above on a phone. Yesterday's page and the DTH tab the same way. The text of the page keeps the order the other modules
   look for (coming, on the way, urine later stand before the day's section as before).
2. The same file, Reports `/finance/lab/r/reports`: today's reports to give, the latest first. The older ones were below already.
3. `lab_bhawna_pages.py`, Dr Bhawna's day page `/finance/lab/b` (reception's page is closed to her login; this is her screen of it): the latest first, whatever its stage. A critical one,
   or an urgent one still in the lab, stands above. Her "At reception": today's latest first.

Left as they are: the lab staff's work list and the desk (by urgency), the older lists (oldest first, his 16-Dec). Who may see a page is unchanged. Labmate is never written.

Pins FROM: lab_journey_web.py:3d36bd33 lab_bhawna_pages.py:5b5b3fbf. TO: TO_PINS.md5. No duty added or moved: no DUTY_MAP line.

Proof: `walk_s1736.py` 14/14, control (the live files) red, 8 mutants red. Undo: `bash undo_s1736.sh`. No database and no crontab change.

check: crawl -- the page's doors are signed-in pages.
