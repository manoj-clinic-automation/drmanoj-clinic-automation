# S1739_LAB_ENTRY_BOX_FIRST -- the entry box on top, the day's patients right below it (NK Pathology, session 827, 30-Dec-2026)

His words, 30-Dec 10:59, after S1736 (which drew the day's patients above the entry form on a phone): today's patient should be below the entry box; at the top, the entry box.

`lab_journey_web.py`, reception's page `/finance/lab/r`, the same for every login that opens it: the entry box is drawn first, then the day's patients (the latest first), then
the rest in its old order (missed entries, on the way, older reports). On a phone one under the other, the day's list up to 60 % of the screen high, scrolling inside itself.
On a PC (900 px and wider) the entry box left and the day right, both at the top, as S1736 had it. Yesterday's page, the DTH tab and a form opened filled for one patient the
same way. Only the drawing changes; the page's text keeps the order the other modules look for. Needs S1736.

Pin FROM: lab_journey_web.py:b3db00e6. TO: TO_PINS.md5. No duty added or moved: no DUTY_MAP line. Labmate is never written.

Proof: `walk_s1739.py`, control (the live file) red, 5 mutants red: the installer runs them. Undo: `bash undo_s1739.sh`. No database and no crontab change.

check: crawl -- the page's doors are signed-in pages.
