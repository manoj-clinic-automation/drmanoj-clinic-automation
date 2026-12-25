# S1619_LAB_CENTRE_NO_LABNO (NK Pathology, session 771, 25-Dec-2026)

His 16:14: "Portal flow required for Shavez to view this report" and "Shivani sitting at the Anju Agarwal added a sample ... it was allotted
lab number 5, and when another patient was tried to be booked at that number, it was refused. The collectors will only add their details of
sample, the pick and the booking slip number; the lab number is assigned when the sample is entered here by reception."
Cause (read from his login, 25-Dec): sample 56, Dr Anju slip 8022, was saved at 13:54 by Shivani on RECEPTION's form (her collector page
shows 0 samples); that form's Lab No. box is filled with 'last + 1', so the sample took Lab No. 5 before it reached NK.
- `/root/finance/lab_collect.py` 1a309ff6 -> TO: a slip of a centre's book (Dr Bhatia, Dr Mehta, Dr Anju, Dr Renuka) saved on reception's
  form for today with no arrival tap, no home booking and no Labmate bill of that slip yet is written as the centre's entry 'on its way'
  (raaste mein) -- NO Lab No.; the page says so. Reception gives the Lab No. when it arrives ('aa gaye -> Lab No.'); Labmate's bill of the
  slip links it as before. Saved again before it arrives: refused, the tap named. Lab counter, DTH, home bookings, yesterday's entries and
  a slip Labmate has already billed: as before.
- `/root/finance/shavez_home.py` 283fd8eb -> TO (THE PARENT'S; PLANNED planned_S771_shavez_home): 'Kal ka report' in his NK Pathology box
  -> https://followup.dr-manoj.in/finance/lab/check/report (opened to his login by S1617).
`book_since_s1617.py`: S1617's own, carried for walk N50 only (this installer does not run it).
Undo: `bash /root/deploy/repo/deploy_kits/S1619_LAB_CENTRE_NO_LABNO/undo_s1619.sh`.
Proof: walk_s1619 on the box (walk_s1617's 86 kept + N51-N55), control (the old files) red, mut_s1619 6/6; unit run 12/12 offline, control
red, 4/5 lab_collect mutants red offline (M5 by N51 on the box); installer rehearsed on a made-up root.
