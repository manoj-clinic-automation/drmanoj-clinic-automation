# S1601_LAB_NOBOOKING_DONE (NK Pathology, session 766, 24-Dec-2026)

His 17:49: Labmate does not keep the 'Not In Use' tick (WIDAL TEST G08S01T83: ticked, gone on reopening; "Can't delete test - This test is used in patient
report!"). His 17:51: "Why not use a work around - modify it?". Decided: 'Booking Allowed' to No (TEST.Booking) -- staff can no longer book the code and old
reports stay as they are; never a rename, since a test's name prints on its old reports. His 17:54: "It's working, saved and not booking this now".

`/root/finance/lab_labmate.py` e1e5c2aa (S1598) -> TO: a code to delete whose Labmate TEST.Booking is No (no / n / false / 0; empty = bookable) is done,
as a 'not in use' one is: it leaves Step 2, the message, the Excel and 'Why these codes'; still gone for our own list and the swaps. The page and the
message ask for 'Booking Allowed' No (and the page says never rename).

Install: `publish S1601`. Undo: `bash /root/deploy/repo/deploy_kits/S1601_LAB_NOBOOKING_DONE/undo_s1601.sh`.
Proof: walk_s1601 47/47 (S1598's 46 kept; S1590's message check now on the new words; N11), control (S1598's files) 2 red, mut_s1601 27/27 red; installer
rehearsed dry / red at 4 / red at 5 / install / again / undo / drift on a made-up root.
