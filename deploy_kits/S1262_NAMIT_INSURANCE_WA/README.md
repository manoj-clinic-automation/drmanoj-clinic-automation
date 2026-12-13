# S1262_NAMIT_INSURANCE_WA — the scooty and bike insurance: a WhatsApp to Namit (Scan App S684, 13-Dec-2026)

His FINAL 19:43 12-Dec (mock-up HgW88RiUnNPrFeGxXU61VB: "scooty/bike: Renewals WhatsApps Namit on Variety Stationers' number 1 month +
7 days before"); his word 13:14 13-Dec when the pharmacy chat's door (S1261) was live.

`/root/assetapp/renewals_one.py` 500176b9 → a5bc512f: ONE block before `__main__` (rebuilt on the box from its own bytes by
`make_s1262.py`). New: `renewals_one.py --wa <assets.db>` (the hourly run) and `--wa-check <assets.db>` (reads only). `init` re-bound
to describe the switch `renewal_wa.on` on the Switches card ('Insurance WhatsApp to Namit', Machines, vehicles & repairs) — OFF.
- For the rm_vehicle rows `scooty` and `bike`: each open insurance row on the Renewals list (vehicle_rows 'ins'). Stage '1m' from one
  month before the expiry, '7d' inside the last 7 days; each once per expiry date (table renewal_wa); nothing once expired. Cars never.
- Sent through `/root/finance/reception_phone_queue.py` (Sanjeevni's S1261, pinned a37f3e6d): kind 'renewal', vendor 'Variety
  Stationers', caller 'renewals_one', to = Variety's phone on the Vendors page (read at run time, never printed). A refusal (hours,
  busy, off, no number) records nothing — the next hourly run tries again.
- Cron `23 9-20 * * *` (IST), skipped under ALL_OFF, flock'd, log `/root/assetapp/renewal_wa.log`; tag `# S1262_RENEWAL_WA`.

The message (Roman Hinglish): "Namaste Namit ji, / Dr Manoj Agarwal Clinic: hamari Scooty (Honda Aviator), gaadi no. …NNNN ka
insurance DD-MM-YYYY ko khatam ho raha hai — lagbhag 1 mahina baaki hai. / Kripya renewal karwa dein aur nayi policy bhej dein. / Dhanyavaad."
(7-day: "sirf N din baaki hain"; the day itself: "aaj aakhri din hai".)

Walk on the real app with the real door (made-up queue, made-up number): 11 green; the old file (the control) 11 red. Rehearsal 7/7
(dry · red at 4 · red at 5 · install · again · undo · reinstall; the cron table put back exactly on a red).
Undo: `bash /root/deploy/repo/deploy_kits/S1262_NAMIT_INSURANCE_WA/undo_s1262.sh`
