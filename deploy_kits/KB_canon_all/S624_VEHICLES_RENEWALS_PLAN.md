# S624 — Vehicles R&M and Renewal done — the build plan (FINAL mock-up = the specification)

*Scan App, S624 (Opus 5.5), 06-Dec-2026 10:5x IST. His word "final" 10:52 IST on mock-up v2:
https://claude.ai/artifact/JufALunn6HpgBJJq5Jrqi7 (5 boards). The build follows the boards line by line.
Every file below is the Scan App's own (`/root/assetapp/`); no PLANNED line on another project's file is needed.*

## His rulings (06-Dec 10:23 – 10:52)

1. Five vehicles: Scooty (Honda Aviator …0028), Bike (TVS Star City …0997), Wagon R, VW Vento, Kia Carnival. "Nile" — nothing, removed.
2. Everything from **01-12-2026**; no back-fill.
3. **Scooty**: km ONLY from the tracker mail (his Gmail, read by an Apps Script in his account). Staff enter scooty petrol only — no scooty meter.
4. **Bike**: no tracker now — staff enter the **morning** meter reading, any time of the day; a day may be skipped. When a tracker is fitted, its km move to the tracker mail (a per-vehicle setting, no rebuild).
5. **Cars**: HE enters fuel, service and repairs; the odometer only at refuels, optional. Km = differences between noted odometers; none where skipped.
6. Staff phone screen: bike morning meter + scooty/bike petrol (+ slip scan). Roman Hinglish, installed **OFF**.
7. Each vehicle: RC, insurance, PUC certificate (scan + expiry from the Renewals list, Done ✓) and its battery (the Batteries page's record, read only).
8. Renewals: a plain **Done ✓** per row — renewed (new date pre-filled) / renewed, paper to come / not renewing — with the paper scanned, attached or picked; a scanned renewal paper offers "mark it done?" on the desk.
9. The morning renewal mail: a crisp table (status · what · expires · Open · Done ✓) with full links; no other words.

## Kits, in order (each claimed on the board before its folder is named; BUILD_NORM_v1 throughout)

| Kit | What | Files |
|---|---|---|
| V1 | Vehicles core: the five as vehicle machines (existing assets records where they exist), per-vehicle km source (meter / tracker / odometer-at-refuel); readings and vehicle fuel tables (rupees, optional odometer, optional slip — the genset's `rm_fuel` stays as it is); `/rm/vehicles` page and each vehicle's page (Papers · Battery · Running & fuel · Service & repairs); "Add for a car" (owner only); the five-side-by-side table. Repairs = ordinary R&M jobs with the vehicle as machine. | `rm.py` (read WHOLE first — drift 3), read-only reads of `batteries.py` and `renewals_one.py` |
| V2 | The staff phone screen, switch `rm.vehicles_staff_on` OFF; slip scan through `scanner_widget.js` read only (no change to it). | `rm.py` |
| V3 | Tracker door: a token door taking {device last 4, date, km} per day; the Apps Script lines for his account (his one paste at install). Watched: a day with no tracker mail is a quiet amber word. | `rm.py`; his Apps Script |
| V4 | Renewals Done: the Done box per row and `/renewals/done/<id>`; "paper to come" kept as a quiet line; the vehicle papers link (kind RC / insurance / PUC) to their renewal rows; the desk's "this looks like the X renewal" line from the reader. | `renewals_one.py` (read whole first), `sorting_desk.py` (one hook) |
| V5 | The renewal mail as a table: `api/due` also returns the html; the Janitor sends it as `htmlBody` (his one paste: one line in Renewal_Nag). The text version stays as the fallback. | `renewals_one.py`; Janitor (his account) |

## Found while reading (S624)

- `SCOOTY BIKE RECORD.xlsx` (Drive) has nothing for December; last saved 13-Nov. The sheet is no longer a source — staff use the phone screen (V2) once he switches it on.
- The tracker report's daily Summary carries `Device Name, Distance (Kms), …` per vehicle; device …0028 = the scooty.
- `renewals_one.py` is the Scan App's (START_HERE_624 named it the parent's — wrong; corrected at the close).
- The Janitor sends the renewal mail as plain text: `MailApp.sendEmail(NAG_TO, d.subject, d.text)`.

## His part, all of it

The publish per kit (`D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`) and one server line each; two pastes in his Google account (V3 the tracker script, V5 the Janitor line); the staff switch when he wants it on.
