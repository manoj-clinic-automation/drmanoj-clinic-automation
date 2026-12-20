# S1499_RECORDS_FOLD (the parent, S743, 20-Dec-2026) -- clean-up step p8: the patient record page and Check karein, every function written once
**What he notices: nothing.** `/root/finance/records.py` 577ef2f5 -> the pin in TO_PINS.md5 (4,892 lines -> 4,726). Eleven functions had been re-written 24 times by
nine kits (S752 to S1359); each is now written once, each kit's rule under its own mark, in the order the kits ran:
`check_items` (6), `_floor_items` (6), `_old_item_html` (6), `xray_actions` (3), `xray_items`, `wa_items`, `_patient_html`, `_s1025_stuck_items`, `_s1042_real`,
`s1042_photos`, `s1042_detail` (2 each). `BLOOD_WAIT_DAYS` is set once (0).
**Step 0 (which object is really used):** no route, list, default or other module holds an older one; check_screens.py asks every one by name when it is called.
**Both `s1042_photos` were live:** the first stands as `_s1042_photos_all`, the name S1049 gave it. **`_floor_items` asks who is signed in once**, not five times.
**Gone with the layers:** the saved names `_s1023_..._before` and the like. The old walks S1028, S1031 and S1042 ask for them by name and stop there; every other
old walk (S1023, S1025, S1032, S1035, S1049, S1071, S1359, S1412, S1462) reads the same on the old file and the new.
**Not changed:** the pages, the words, the doors, the tables, the crontab.
**Proof:** walk_s1499.py -- the old file and the new, each alone on its own copy of the database with the same made-up patients added: 1,056 cases (twelve moments of eighty
days, 28 made-up faults and switches, six logins, the patient pages, the filing run, sixteen answers and every table after each), all equal. 46 mutants, 45 red; the
46th (the chip on the fallback page) changes nothing, as that page has no chips.
**The one line (phone or PC):** `publish S1499`. After the double-click of PUBLISH_ALL.bat instead:

    cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1499_RECORDS_FOLD/install_S1499_RECORDS_FOLD.sh

**Undo:** `bash /root/deploy/repo/deploy_kits/S1499_RECORDS_FOLD/install_S1499_RECORDS_FOLD.sh --undo`
