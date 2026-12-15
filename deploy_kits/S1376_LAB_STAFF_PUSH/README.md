# S1376_LAB_STAFF_PUSH — NK Pathology, session 709, 15-Dec-2026

His word 17:16: "Notification currently for the urgent samples and for the home collections needed" — plus the parent's `parent_S715_nk_alerts` item 3 (the home said 2 baaki, the pending page 17).

| what | from | to |
|---|---|---|
| `/root/finance/lab_staff_push.py` | — | NEW. A home collection allotted (not yet seen) → that collector: "होम कलेक्शन आपको दिया गया" · day, time, name → `/finance/lab/c`; re-allotted → the new person too. An urgent sample of today not yet printed → `lab.urgent.logins` (default sukhveer,ranjit): "अर्जेंट सैंपल आया" · lab no., name, kind, time → `/finance/lab/pending`; and Dr Bhawna (`lab.desk.logins`) in English, "Urgent sample in" → her desk (his word 17:34). The DTH off-time alerts (S1348) stay at any hour, to Sukhveer and Dr Bhawna. Once each; 07:00–21:59 (`lab.push.hours`); after hours only if still open; first run marks only; no mobile number. Table `lab_staff_sent`. Switches `_off/PUSH_OFF`, `_off/STAFF_PUSH_OFF`. |
| `/root/finance/lab_staff_fast.py` | 42660f66 (S1368) | 9e28a85a — `counts.to_ok` + `to_ok_url`: printed reports waiting for the lab's OK tap, by the pending page's own rule (yesterday + today; not OK'd, not handed, not over). Every S1338 key unchanged. |
| crontab | — | `# S1376_LAB_STAFF_PUSH` every 2 minutes, `/root/wa/venv` |

Why the two numbers differed: the home counts samples whose report is **not printed** (up to 30 carried days); the pending page lists everything **not yet OK'd by the lab** (yesterday + today), printed or not. The home can now show both: "N to print · M to OK".

Walk `walk_s1376` 7/7 (the old files 0/7); mutants n1–n5 each red; every earlier lab walk green on the new files (`walk_s1348` and `walk_s1368` in S1376 editions: the counts may carry `to_ok`). Labmate is never written. Undo: `undo_s1376.sh`.

Runs after S1377 too (lab_door 1b7fa719 or 35489ace); the server line is in S1377_LAB_BUTTON_QUOTES/README.md.
