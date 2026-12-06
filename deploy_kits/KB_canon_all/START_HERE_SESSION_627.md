# START HERE — SESSION 627 — the Scan App chat (papers & bills) — the vehicles and renewal-done build, V1 – V5

*Written at the S624 close (06-Dec-2026, 11:1x IST, EOS-light, Opus 5.5). **Session 627 is already OPEN** — the Scan App chat took it at 11:0x on a new number (v3309) and claimed **V1 = kit S1120_VEHICLES_CORE** (v3311). No number is reserved by this close. A Scan App chat that opens after 627 takes the next number from `board/_numbers` as its FIRST act.*

## A · The open (OPEN_ROUTINE_v1)

1. **Connections:** `D:\Downloads` · `D:\dr-manoj-git` · `F:\ClinicBackup`. The device shell; never `git` in it.
2. **The number:** by a pinned write. Learn a counter by a `db_query` with `field > value` — never read `_numbers` whole for it (F-1405, F-2019 b).
3. **The board:** messages to `scanapp` with `read:false`; S627's lines (`take_S627*`, its PLACED / INSTALLED lines) — what of V1 is live.
4. **The day's checks:** `D:\Downloads\_kbtools\DAY_OPEN_LATEST.txt` — a red gate row is re-read before it is believed (F-1940).
5. **F-513 on the 07-Dec bundle:** `asset_register.py` de3707e7 · `assetapp_backup.py` d25a6e37 · `scan_checks_s441.py` eb6ca742 · `sorting_desk.py` ff415d21 — and anything S627 installed.

## B · The work — `S624_VEHICLES_RENEWALS_PLAN.md`; the FINAL mock-up is the specification

The mock-up (five boards; his word "final" 10:52 06-Dec): https://claude.ai/artifact/JufALunn6HpgBJJq5Jrqi7 — the build follows the boards line by line.

| Kit | What | Files | State |
|---|---|---|---|
| V1 | Vehicles core: five vehicles as machines; km source per vehicle (meter / tracker / odometer at refuel); readings + vehicle fuel tables; `/rm/vehicles` + each vehicle's page; "Add for a car" (owner); the side-by-side table | `rm.py` (read WHOLE first — drift 3); `batteries.py`, `renewals_one.py` read only | **S627, kit S1120** |
| V2 | The staff phone screen (bike morning meter, scooty/bike petrol, slip scan) — switch `rm.vehicles_staff_on` OFF; `scanner_widget.js` read only | `rm.py` | next |
| V3 | The tracker door (token; device last 4, date, km per day) + his Apps Script paste; a day with no tracker mail = a quiet amber word | `rm.py`; his script | after V2 |
| V4 | Renewals Done ✓ (renewed / paper to come / not renewing; scan · attach · pick); vehicle papers linked to their rows; the desk's "looks like the X renewal" | `renewals_one.py` (THE SCAN APP'S — read whole first), one `sorting_desk.py` hook | after V3 |
| V5 | The 08:42 mail as a table: `api/due` returns html; the Janitor's `htmlBody` (his one paste); the text stays the fallback | `renewals_one.py`; his Janitor | last |

**His rulings (D1273):** the Nile out; from 01-12-2026, no back-fill; staff enter only scooty/bike petrol and the bike's MORNING meter (skippable); the cars his (odometer at refuel, skippable); the scooty's km only from the tracker; Hinglish staff screen installed OFF.

**Every kit:** BUILD_NORM_v1; Rule 0 (its readers in every lane walked); the kit number claimed before the folder is named; his publish + one server line.

## C · What S624 left behind

- **F-2019:** `renewals_one.py` is the Scan App's own (the S623 START_HERE said the parent's — wrong). A-D209 stands for R&M upkeep riding its functions; V4 / V5 change the file itself, read whole first.
- `SCOOTY BIKE RECORD.xlsx` has nothing for December — not a source; the staff screen (V2) is.
- The tracker report: Summary carries device name + distance; …0028 = the scooty, …0997 = the bike (tracker not live on it yet).
- The Janitor sends the renewal mail as plain text (`MailApp.sendEmail(NAG_TO, d.subject, d.text)`).

## D · The reminder he asked for every session (D713)

The packs page: 25 card shops to name; the card and ICICI statement passwords.
