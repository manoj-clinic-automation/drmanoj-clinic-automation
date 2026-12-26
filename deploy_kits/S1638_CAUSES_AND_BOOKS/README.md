# S1638_CAUSES_AND_BOOKS — the parent, S781, 26-Dec-2026 (his "clubbed together maximum", 06:15)

Three of the parent's own files, one install, nothing on any screen of his changes except the Doctor card's words.

| file | from | to | what |
|---|---|---|---|
| `/root/finance/slip_lookup.py` | acd7b14d | see TO_PINS | **AF-50 / F-2365.** The day statement's skipped-number list counts a number as written only by a row of its own book: a row followed, on a later day before the day read, by numbers more than 50 above the book or below it belongs to another book. The day-before lookback is bounded the same way. Every day of the 26-Dec copy (81) reads byte-for-byte as before. The full book key (`slip.book_id`, `S774_D3B_SLIP_BOOK_KEY_PLAN.md`) is still needed before number 19378 comes round (about Feb–Mar 2027): today's unique index refuses a recycled number at save. |
| `/root/finance/job_marks.py` | 2127e2bf | see TO_PINS | A failed job's finding carries its cause: the log its cron line writes to, and its last two fault lines (backup tools on `SAY_CAUSE` only; digit runs of 5+ masked; 180 characters). Any other job: the Python error's kind only, never its words. |
| `/root/state_backup/code_bundle.py` | 6e583148 | see TO_PINS | **AF-51 / AF-3.** A third small sibling beside S758's two: `code_money_road.tar.gz` — `bank_sms.py`, `bank_standin.py`, `docterz_day.py`, `finance_money.py`, `finance_yesbank.py`, `accountant_upi_cash.py`, `finance_app.py`, taken from the night's bundle (the same bytes) with their own `MONEY_ROAD.md5`; ~250 KB, so the auditor's 10 MB channel reads it. Not the repository: `finance_yesbank.py` carries a real statement sample and `finance_app.py` 10-digit references, which the number gate rightly refuses. The owner-owned Drive slot was made by the connector on 26-Dec (id in the close report). A missing or refused slot is a WARNING line; the bundle never fails for it. |

No crontab change, no table, no new door.

**Walk:** `walk_s1638.py` (slips 9 · jobs 9 · road 7). Control: the live files go red (10/25). Mutant: `_other_book` always False → L04, L06, L08 red. S1624's walk on the new `job_marks.py` = live (58/59; its check 04 is red on the live file too).

**check:** `jobs` (now with causes) · slips — none new: the day statement itself; the slips-book check comes with D3b · road — none: a WARNING line in `code_bundle.log`; the auditor reads the sibling every Monday.

**Install:** `publish S1638` (Termius), or after the double-click of `PUBLISH_ALL.bat`:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1638_CAUSES_AND_BOOKS/install_S1638_CAUSES_AND_BOOKS.sh`
