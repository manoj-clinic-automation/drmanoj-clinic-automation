# S1608_LAB_SUGAR_SLIPS (NK Pathology, session 770, 25-Dec-2026)

His 08:10 ("Slip photos not taken at top - at reception, collectors and DTH?"), 08:14 ("I only need to set critical value for sugar - 300 mg/dl"), 08:16 "Proceed".
- `/root/finance/lab_critical.py` 1843c2c3 -> TO: the sugar critical high 300 mg/dl (CRIT_DEFAULT's GLUCOSE|SUGAR rule; low 50 kept), for bills made from
  the first sweep after the install (lab_critical_meta 'sugar300_from'); older bills keep 400, so the last 30 days are not judged again. The setting
  lab.critical.rules is not used (it would replace every limit and the platelet / TLC scales).
- `/root/finance/lab_day_report.py` 8c8834c0 -> TO: the report's first lines -- slip photos not taken: reception's entries with a booking slip (lab, centre,
  DTH OPD) by Lab No.; every collector's and DTH staff's entry, by staff. A photo since gone by its days still counts. Yesterday's report made before
  this kit is made again when he looks (VERSION 2).
Labmate is never written. Undo: `bash /root/deploy/repo/deploy_kits/S1608_LAB_SUGAR_SLIPS/undo_s1608.sh`.
Proof: walk_s1608 70/70 (walk_s1605's 66 kept + N31-N34), control (the old files) 4 red, mut_s1608 11/11 red; installer rehearsed on a made-up root.
