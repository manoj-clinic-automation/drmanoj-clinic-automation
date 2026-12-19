# S1486_SCOOTY_BIKE_CARD — the parent, S738, 19-Dec-2026 (his 'Build' 10:29 IST)

**What changes on the screens.** The staff petrol page `https://followup.dr-manoj.in/scanapp/rm/vehicles/log`, the same for Shivani, Alisha, the reception login and Shavez: "Scooty aur Bike"; the bike's morning meter alone with its own Save (saved = the reading and the time in a green box, 'Badlein' the same day); petrol by taps — Scooty / Bike, Nahi bhara / Haan, bhara, Aaj / Kal, Rs 100 / 200 / 300 / Aur — and one tap for "Aaj dono mein petrol nahi bhara". 'late' becomes a green tick with the time. On Shivani's and Shavez's homes the two petrol lines open this card and say what was answered; the line "Petrol bhara ya nahi? Card par Haan / Nahi" is gone. Specification: `https://claude.ai/artifact/LD83Pc1qfG2kyczabUNGMk`.

**Files.** `/root/assetapp/rm.py` 5e1a4714 -> TO (the Scan App's; S1124's and S1153's page and template are replaced, not layered) · `/root/finance/reception_home.py` e37fb917 -> TO · `/root/finance/shavez_home.py` f22d29a7 -> TO. TO = `TO_PINS.md5`. `morning_entry.py` is not touched: 'nahi' goes through its own door.

**Data, once.** The bike's meter reading of 08-12-2026 is voided (the row kept, one `rm_audit` line). `--undo` brings the files back, not the reading.

**Install.** Phone or PC, in Termius: `publish S1486`. After a double-click of `PUBLISH_ALL.bat`: `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1486_SCOOTY_BIKE_CARD/install_S1486_SCOOTY_BIKE_CARD.sh`. Undo: the same line with ` --undo`.

**Proof.** `walk_s1486.py` 25/25 on the real app with a made-up database, the old file 21 red; server mutants red (one of them equivalent); the page and both homes in a browser 31/31 (widths 320, 360, 390, 690); `rehearse_s1486.sh`.
