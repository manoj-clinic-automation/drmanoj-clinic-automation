# S638 — MORNING ENTRIES · VEHICLES TILE · BHATI'S MONTH TABLE — the build plan (the parent, 06-Dec-2026, FINAL on his word)

**The specification is mock-up v6 FINAL** — https://claude.ai/artifact/BwfE3KEc7habmmnAYYwkZ3 (copy: `03_WORKING_PAPERS\S638\S638_MOCKUP_v6.html`, md5 67313d8f). His words 17:54 – 19:03 IST (D1296): staff keep missing the morning entries — the Docterz register, the X-ray film count, genset, scooty and bike fuel and service / repair papers; "done and flagged appropriately, I get informed automatically"; the Vehicles tile with it; Bhati's table this session; then "do not build anything right now, first the final mock-ups"; v6 accepted ("Okay"), the build in a fresh chat. **Nothing was built or placed at S638.** Kits taken at v3422: **S1143_PHYSIO_MONTH · S1144_VEHICLES_TILE · S1145_MORNING_ENTRIES** (kit_next 1146).

Measured on the 06-Dec copy (why): the film count was saved on 4 of 30 November days and 3 of 1 – 5 December (1 and 5 Dec missing); the register entry came on all of 1 – 5 December by 08:22.

## 1 · S1145_MORNING_ENTRIES — the staff's "Subah ki entry" (Roman Hinglish) + his 11:30 message (English)

**Lines (10), each person sees only their own:**

| line | green when (the line's own reader, read only) | card | due · then |
|---|---|---|---|
| Docterz reports (kal raat) | yesterday's consultation + follow-up exports on the server — `aaj_kaam._exports_confirmed` / `reception.night_exports` rule (`docterz_export`) | Shivani | 09:00 reception · 10:00 Shavez. **No line on Monday** (no export on Sunday) |
| Register → Docterz daily collection (kal ka) | `clinic_register_day` row for yesterday | Shivani | 09:30 · 10:30 Shavez |
| X-ray film count (8×10, 11×14 — no "bache") | today's count saved (`xf_save` / `xf_count`, both sizes); a late count = that morning's opening (his 06-Dec rule) | Shivani | 09:30 · 10:30 Shavez |
| X-ray photos — kal ke folder mein | every X-ray slip of yesterday has its photo (the `alisha.xray_photo` duty's own reader) | Shivani | 11:00 · Shavez |
| Blood report baaki | every report due by this morning is in, or marked on Report baaki (his 24-Sep rule: before 17:00 due same day, after 17:00 next morning); **no "nahi" tap** | Shivani | 11:00 · Shavez |
| Scooty — kal petrol? | a petrol entry for yesterday (`assets.db rm_vfuel`, READ ONLY) or "Kal kuch nahi hua" | **both** | 09:30 alert to both |
| Bike — kal petrol? aaj ka meter | petrol for yesterday or "nahi"; today's meter (`rm_vreading`) or "skip" | **both** | 09:30 alert to both |
| Genset — kal diesel bhara? (LAST line) | a refill for yesterday (S1072 diesel log, READ ONLY) or "nahi" | **both** | 09:30 alert to both |
| Service / repair — genset, scooty, bike | a paper scanned on the repair lane for yesterday, or "nahi" | Shavez | 11:00 |
| Kal ke procedures — kit bhariye | the `shavez.procroom_morning` duty's own reader | Shavez | 11:00 |

- A shared line (scooty, bike, genset) closes for both when either answers. One tap each card: Shivani **"Kal diesel, petrol — kuch nahi hua"** (scooty, bike, genset); Shavez **"Kal diesel, petrol, service — kuch nahi hua"**. Each line also keeps its own "Kal kuch nahi hua".
- "Haan / Bhariye" opens the screen that already exists: the vehicle petrol + meter screen (S1124, `/scanapp/rm/vehicles/log`), the genset diesel screen (S1072), the scan app for a repair paper, Kal ke procedures, Report baaki, the film count page, the register.
- **Absent (read from the morning punch at the due time):** Shivani's lines → Shavez; both absent → Alisha and the owner. A staff phone that no longer takes alerts (portal push state) → its lines to the stand-in at once, and named in his message.
- A missed line stays on the card with its date until done. No card on a clinic holiday. A line that comes back after it was done says why in one line.
- **Not a gate:** the staff home's blue tile carries two lines — "Subah ki entry · N baaki" and "Aaj ka kaam · N baaki" — either opens at any time. Inside Aaj ka kaam the person's morning lines are the top of "Sabse pehle"; the old lines doing the same job come off (his 14-Oct rule): `reception.xray_film_count`, `shavez.xray_film_count`, `alisha.counter_sheet`, `rec.docterz_morning`, `alisha.xray_photo`, `alisha.check_blood`, `shavez.procroom_morning` — through his panel's per-line switch (`aaj_cfg`), not by deleting them.
- **Alerts:** the portal's Web Push (`ring_common.push_user`, as `register_push.py`), ntfy fallback; once per line per stage.
- **His 11:30 message (English):** "Morning entries <Day dd-Mon> — N of M ✓" + what was entered (film counts, petrol rupees, diesel litres / Rs / tank before → after, meter), by whom, when; missing lines named with the person; a person missing the same line 3 days running first. Tapping opens the 7-day strip on his console (✓ · late · ✗ · — per line; a cell opens the day).
- **Store:** NEW `/root/finance/morning_entry.py` (the parent's) — the one writer of NEW table `morning_answer` (day, line, answer, by, at); every other figure read from its own table; `/root/assetapp/assets.db` opened read-only (`mode=ro`). Cron for the alerts + 11:30 (as `register_push` / `owner_notice`).
- **The Scan App's files (a PLANNED line on `board/_numbers` first; tell the Scan App chat):** `rm.py` — the genset diesel screen opened to **reception** too (his word 18:10; today owner + manager while `rm.diesel_on`), and the vehicle petrol / meter screen opened to reception (scooty and bike on both cards, his word 18:57); switch ON `rm.vehicles_staff_on` and `rm.diesel_on` (his Vehicles page buttons, or the install's data step).
- **Not wanted (he skipped them at 18:2x):** a false-"nahi" cross-check with the petty book / bank SMS; a film check in his message; a genset hour meter; a vehicle mileage check. Not to be added unasked.

## 2 · S1144_VEHICLES_TILE — his portal

A tile **Vehicles** in his **Assets & papers** folder (his login only — mask for every other login), opening `https://followup.dr-manoj.in/scanapp/rm/vehicles` (live since S1120, the Scan App's page). Its small line: this morning's vehicle entries (from S1145's reader) and the papers due. Files: `/root/portal/portal.py` (TILES + `_TILE_GROUP`) and `tile_grants.json` — the parent's. Board message `scanapp_S639_1` read and answered here.

## 3 · S1143_PHYSIO_MONTH — Bhati's own month table (F-2037)

A fourth tab **Mahina** on `/finance/physio/book` beside Clinic · Home visit · Baaki din (`/finance/physio/book/month?ym=YYYY-MM`). Every day of the month up to today from the floor: his clinic slips (count · Rs), reception's figure (`clinic_physio_day`, read only), the verdict from `s1066_status` / `s1066_words` (one reader — Mil gaya · Baaki · Farak Rs · Cash / UPI alag · Date dekhiye · Ravivaar — Monday ke saath), and — for a home-visit keeper or a doctor only — home visits and home money received that day. Red rows = baaki / differs / split / shut. A day opens its sheet. Month ‹ › from the floor's month. Chhooti slip numbers (inside a day) below. Same gate as the book; writes nothing; no table. **A draft block exists, NOT walked, NOT reviewed:** `03_WORKING_PAPERS\S638\drafts\blk_s1143_DRAFT_not_walked.py` (appended on S1135's TO 7a4b7280; py_compile only) — rebuild from the live bytes after the 07-Dec bundle confirms 7a4b7280 (F-472).

## 4 · Told

- **TO SANJEEVNI (F-2040):** reception's "Mahine ke bill" lines for November keep coming back — `purchase_statement.py` sets `back_by='server'` ("list badli") when the month's list changes after reception and Darpan finished, and shows the whole 78-bill month again. Wanted: name the bill(s) that changed and ask reception for those only.
- **TO THE SCAN APP:** the `rm.py` reception doors and the two switches above, with a PLANNED line before the parent touches them (or the Scan App builds them).

*S638 · the parent · 06-Dec-2026 19:1x IST · nothing built · the next parent chat (640, reserved) builds S1143 → S1144 → S1145 from this paper and mock-up v6.*
