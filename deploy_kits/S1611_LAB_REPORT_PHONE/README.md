# S1611_LAB_REPORT_PHONE (NK Pathology, session 770, 25-Dec-2026)

His 09:46 - 10:03 on mock-up v4 (https://claude.ai/artifact/DfBeAEeD6sdZTf2H783XFN): "save space ... single screen for Dr Bhawna's iPhone and my fold phone opened",
"add back and/or portal button", "make the info written clickable", "send relevant information to required staff", "Build" 10:03.
- `/root/finance/lab_day_report.py` ae04e381 (S1608) or 6b7e5735 (S1609, carried here) -> TO: `/finance/lab/check/report?d=` redrawn for the phone:
  Back and Portal, the day arrows, six tiles (to the day statement / Day check), Staff (slips, what is missing, Send), Not entered at reception (each Lab No.
  to its card, Enter now to `?din=kal`), Waiting (Labmate changes, reports at reception, old balance); two columns from 700 px wide (the Fold); his login
  and Dr Bhawna's (`W.may_desk`). The report's card on her Day check too. Send: `POST /finance/lab/check/report/send {d, k}` (a row key or `all`) queues
  each staff member's reminder in `lab_day_send` (Hindi) and puts reception's missed entries on reception's own list (`miss|<bill>|rec`, closes once entered).
  Report VERSION 3 (the missed entries carry their bill): yesterday's is made again when opened.
- `/root/finance/lab_staff_push.py` 561f9df8 -> TO: `day_report()` -- each queued reminder rung once (`dayrep|<id>`), within the push hours.
Undo: `bash /root/deploy/repo/deploy_kits/S1611_LAB_REPORT_PHONE/undo_s1611.sh`.
Proof: walk_s1611 77/77 (walk_s1609's 72 kept + N37-N41; N26 now expects Dr Bhawna to open the report), control (the S1608 files) 8 red, mut_s1611 12/12 red.
