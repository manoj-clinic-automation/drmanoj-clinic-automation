# S1604_LAB_MISSED_ENTRY (NK Pathology, session 770, 25-Dec-2026)

His 06:18 / 06:27 ("build"): install A of two. Found at the S770 open: on 24-Dec two lab-counter patients and three DTH ones had a Labmate bill and no
reception entry, and his check said nothing; a DTH staff sample (IPD ...6185, 15:09) read "no Labmate bill after 3 h" though Labmate had it as Lab No. 10.

- `/root/finance/lab_collect.py` 66256b5c -> TO: `bill_links` -- an open centre / DTH staff entry whose slip or IPD finds two bills of the days leaves out
  the one another entry already claims before the exactly-one rule; so a second sample of one IPD on a day joins its own bill.
- `/root/finance/lab_journey.py` ed9f2d73 -> TO: `missed_entry(c, bill, day)` -- one source: a Labmate bill no reception entry claims reads
  "Not entered at reception" (+ "taken by <staff> · hh:mm (<kind>)" when a staff entry is joined to it); never a TEST patient (name TEST or doctor TEST);
  today's bill only 30 minutes after Labmate's entry. His check (`/finance/lab/check`): such a row stays amber (it was turned grey "Labmate").
- `/root/finance/lab_journey_web.py` 286ae6c5 -> TO: the day statement marks the row "NOT ENTERED AT RECEPTION" and its side box counts them with their cash + UPI.
- `/root/finance/lab_card.py` f74a08e9 -> TO: the patient card (`/finance/lab/b/patient`) carries the same words, an amber tag, for everyone who opens it.

Labmate is never written. Nothing new is stored. Install: `publish S1604`. Undo: `bash /root/deploy/repo/deploy_kits/S1604_LAB_MISSED_ENTRY/undo_s1604.sh`.
Proof: walk_s1604 60/60 (walk_s1602's 54 kept + N19-N24), control (the old files) 5 red, mut_s1604 13/13 red; installer rehearsed on a made-up root.
