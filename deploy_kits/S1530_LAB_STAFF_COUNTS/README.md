# S1530_LAB_STAFF_COUNTS (NK Pathology, session 750, 21-Dec-2026; his 14:19)

"Sandeep and Surinder keep daily counts for the initial period." Sandeep and Surendra keep the morning list and discharge
(his 11:38: "keep them as such but monitor them"). His NK page (`/finance/lab/me`) gains one read-only card: for each of
them, day by day for the last 7 days, the taps on the morning list and the discharges stamped under that login, with the
7-day total. Taps of the corrections page and cancelled discharges are not counted.

One file: `/root/finance/lab_owner.py` 72df006f -> TO_PINS. No table, cron line or grant. The finance setting
`lab.watch.logins` (optional; default sandeep,surendra) names whom the card shows; `-` hides it when the period is over.
Proof: walk_s1530 (the real mount on made-up data; the old file is its control, red; 3 mutants red), the five earlier walks
of his page, watch_look (the card on a copy of the live lab.db, totals only).
Install: `publish S1530`. Undo: `bash undo_s1530.sh`. Every name and number in this kit is made up.
