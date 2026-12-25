# S1609_LAB_REPORT_WAY (NK Pathology, session 770, 25-Dec-2026)

His 09:29 ("how to go to this page through the portal buttons I have"), 09:31 (/finance/lab/b/check: "Slips section not seen"), 09:34 "Build".
`/root/finance/lab_day_report.py` ae04e381 (S1608) -> TO: his NK Pathology page (`/finance/lab/me`, endpoint s1458_me) gains "Yesterday's working" beside
"Day check"; the Day check it opens (`/finance/lab/b/check`, s1446_check) carries the report's card for his login only -- the day picked when it is a past
day, else yesterday; Dr Bhawna's page as before. A kept report missing a part is drawn without that part. Nothing else changes.
Undo: `bash /root/deploy/repo/deploy_kits/S1609_LAB_REPORT_WAY/undo_s1609.sh`.
Proof: walk_s1609 72/72 (walk_s1608's 70 kept + N35-N36), control (the old file) 2 red, mut_s1609 7/7 red; installer rehearsed on a made-up root.
