# S1412_XRAY_NAME_GUARD (the parent, S723, 16-Dec-2026) -- an X-ray photo whose name is not the ID's patient (his 14:19, 'proceed' 14:22)
**Why.** The name and the clinic ID on a photo are typed by hand at the X-ray PC. A mistyped ID that was another X-ray patient's put the photo in THAT patient's record; the
right patient's X-ray then stood as missing on reception's list. Three photos of 14 and 15-Dec, ten older ones since September.
**What.** NEW `/root/finance/xray_name_guard.py`. `records.xray_plan`: a photo whose name is nothing like the ID's patient goes to the check folder; the name then decides where
it can (S788), else a person does on Check karein. `check_screens._s791_decide`: rule B no longer trusts the film's printed ID against a stranger's name.
**Put right by the install:** the photos of 14 and 15-Dec that are certain (the doctors' own Move, audited; the day and the shown name with them). The copy in Drive keeps its first name.
**By hand:** `--list` (nothing changed) . `--move --from D [--to D]` . `--back` (everything this tool moved, back).
**Off:** `touch /root/finance/_off/S1412` . on: `rm -f /root/finance/_off/S1412`
**Files.** `/root/finance/records.py` afeeef83 . `/root/finance/check_screens.py` c637d37f -> this kit's. clinic-finance restarted.
**The one line (VPS), with S1411 before it:**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1411_HOME_TICK_WORDS/install_S1411_HOME_TICK_WORDS.sh && bash /root/deploy/repo/deploy_kits/S1412_XRAY_NAME_GUARD/install_S1412_XRAY_NAME_GUARD.sh
