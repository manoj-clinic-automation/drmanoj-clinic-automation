# S1348_LAB_ALERTS — NK Pathology, session 708, 15-Dec-2026

His FINAL 05:21 on the canvas `CgpvQQ6Zwk4vbozw6ua4vq` (Dr Bhawna's alerts). Needs S1345 installed first.

| what | from | to |
|---|---|---|
| `/root/finance/lab_door.py` | bc784a18 (S1341) | one appended block that mounts `lab_alerts.py` (any fault: everything else as before) |
| `/root/finance/lab_alerts.py` | — | NEW. `/finance/lab/alerts` + `GET/POST /finance/lab/api/alerts` (her list; Seen) · `/finance/lab/offtime?e=` (the off-time DTH result: values from the DTH copy, read only, out of range red; OK / Change / Retest) · `/finance/lab/offtime/do?e=` (Sukhveer, Hindi: her answer + one tap) · `POST /finance/lab/api/offtime_review` · her tile's data gains `alerts` · his off-time rows carry her answer and `url` (a printed report now says keep the laptop open until she answers) · module `lab.alerts` live, list version 5 · `python3 lab_alerts.py push` |
| crontab | — | `# S1348_LAB_ALERTS_PUSH` every 2 minutes with `/root/wa/venv/bin/python3`; switch `/root/labdata/_off/PUSH_OFF`. Pushes through the parent's `/root/portal/ring_common.push_user` (read only): result to check → Dr Bhawna · Change / Retest → Sukhveer · laptop closed early → Sukhveer, Dr Bhawna, the owner. Each once, each with `url` = its own page. The first pass only marks what is there. |

Walk `walk_s1348` 21/21 (the old files 9/21): S1338's D1–D8 (D4/D5: amber on the new files) + A1–A13. Mutants m1–m6 each red. Earlier walks green on the new files (walk_s1338 is carried in walk_s1348; walk_s1345 is an S1348 edition: version ≥ 4). Writes only `lab_offtime_review` and `lab_push_sent` in lab.db (+ Seen on `lab_alert`). The DTH copy is opened read only. Labmate is never written. Undo: `undo_s1348.sh`.
