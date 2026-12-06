# START HERE — SESSION 631 — the Scan App chat (RESERVED at the S629 close, 06-Dec-2026, 12:5x IST)

*Written by the Scan App chat's S629 close (Opus 5.5, full EOS). The entry point of **the Scan App chat** — the parent's and Sanjeevni's chats have their own. The project's custom instructions are `COMMON_START_HERE_PROMPT_v1_1`; the open is `OPEN_ROUTINE_v1.md`; the close `CLOSE_ROUTINE_v1.md`; every kit `BUILD_NORM_v1.md`.*

## 0 · The open

1. **631 is RESERVED** — take it on `board/_numbers` as the first act (a short field; the document is at its cap — keep every line short). Learn a counter by a `where` query (`kit_next > N`), never by reading the document whole (F-1405).
2. Connections · `day_open.py --read` once a day · the canon gate · the last publish landed.
3. **The proofs first (the 07-Dec bundle):** F-513 — `/root/assetapp/rm.py` **e3e22ff5** (S1126; through S1120 5ef7de8b, S1124 4157922c), `asset_register.py` de3707e7, `state_backup/assetapp_backup.py` d25a6e37, `scan_checks_s441.py` eb6ca742, `sorting_desk.py` ff415d21. **The tracker script's first own run (07-Dec 13:00–14:00 IST):** the setting `rm.tracker_last` on a database copy, or the scooty's page read live (`https://followup.dr-manoj.in/scanapp/rm/vehicles/scooty` — 06-Dec's km should appear after the 07-Dec mail).
4. Remove the VM scratch `$HOME/s629` (S629's; nothing in it is needed — the kits are in `deploy_kits\`).

## 1 · The work — V4, then V5, of `S624_VEHICLES_RENEWALS_PLAN.md` (the FINAL mock-up v2 is the specification: https://claude.ai/artifact/JufALunn6HpgBJJq5Jrqi7)

**V4 — Renewals Done ✓.** Each renewal row gets a Done ✓: *renewed* (the new expiry pre-filled from the every-months), *paper to come*, *not renewing*; the paper scanned · attached · picked; the vehicle papers linked to their rows; the sorting desk's "looks like the X renewal" hint. **`renewals_one.py` is THIS project's file (F-2019) and has never been read whole by this chat — read it WHOLE first** (the newest bundle's bytes; pin a0b155f1 at S624). One hook in `sorting_desk.py` (drift 5 — read whole before touching). A Renewals item is closed only by a person's Done ✓ (A-D209, D1273). Rule 0: the readers of `renewal_item` in every lane named and walked (the vehicle pages S1120 read it by words + kind; `rm.py` R&M upkeep rides `renewals_one`'s own `add_item` / `renew_item`; the parent's health page reads its file; the Janitor's `api/due`).

**V5 — the 08:42 mail as a table.** `api/due` also returns `html` (status · what · expires · Open · Done ✓, full links); the Janitor sends it as `htmlBody` (`Renewal_Nag.gs`: `MailApp.sendEmail(NAG_TO, d.subject, d.text)` → one more argument). **The Janitor is edited by Claude in the built-in browser** (S629's way: he signs in, the editor's Monaco model set, saved, read back by every file's length; the project runs the LEGACY runtime — ES5 only). The text stays the fallback.

## 2 · What S629 left (live)

- **`/rm/vehicles`** (S1120): five machine records in category **Other** (never Vehicle — `batteries.auto_places`); papers read from `renewal_item`; battery via `batteries.place_view`; repairs = R&M jobs (trade machine, place Vehicle). Live: last fours found 2 (the scooty ..0028 among them); papers PUC none, RC only the Vento, the Wagon R none; the Vento no battery — his entries (⭐0 item 2).
- **`/rm/vehicles/log`** (S1124): OFF (`rm.vehicles_staff_on` absent). One button on his Vehicles page.
- **POST `/rm/vehicles/api/tracker`** (S1126): token = renewals_one's (`X-Finance-Renewals`); `tracker_dev` or the vehicle's own last four; only a tracker vehicle saved; the bike's tracker counted "not tracked". `Tracker_Feed.gs` in his Janitor (`trackerFeed` daily 13:00–14:00, `trackerPreview`, `setupTrackerTrigger` — not run; the trigger made on the Triggers page). The report mail: subject "find me report", `Summary.csv` (Device Name, Distance (Kms), Start Time); not every day.
- **Drift:** `rm.py` 3 since S629's whole read (S1120, S1124, S1126); `asset_register.py` 3 since S597's; `sorting_desk.py` 5; `claude_reader.py` 6; `clinic_papers.py` 6; `scan_checks_s441.py` 2.

## 3 · Carried

F-1956 (R&M "Paid?" vs the desk's payment mark) · F-2011 (a reader's "unreadable" line) · his items on the board and in `OWNER_TODO_LIVE` (the Scan App ⭐0). The board document is at its cap — the parent trims (F-2022); keep lines under ~120 characters.

## 4 · Never (this work)

- change `renewals_one.py` before reading it whole; close a Renewals item but by a person's Done ✓;
- give staff a door to a car's fuel or odometer; put a reading before 01-12-2026 on a vehicle; switch the staff screen on;
- send more than a device's last four out of his Google account; print or store the renewals token anywhere but its Script Property and the box's file;
- put a registration number, a phone or a token into the repository (F-185) — walks use made-up endings and `PUT-THE-TOKEN-HERE`;
- run a rehearsal in the background — split it into parts that each fit one shell call (F-2023).
