# S1072_RM_DIESEL — K3 of the Repair & Maintenance build: the genset diesel log

*Scan App session 597 · 02-Dec-2026 · D1217, D1219 · the specification is mock-up v2 FINAL, screen "Diesel", with S595_RM_FINAL_PLAN §1.5. Narrowed by his word at 10:51 IST: "leave diesel to me and shavez for now", so there is no reception door.*

## What it does
- **The refill screen** — `https://followup.dr-manoj.in/scanapp/rm/fuel`. It is phone-sized and in Roman Hinglish. It asks: Kab bhara · Kitna litre · Kitne rupaye · tank **pehle → baad** (Khali ¼ ½ ¾ Full, or a %) · Kahan se · the fuel slip (optional; "no slip" is kept). Then Save, and it shows the "Pichhla: …" line.
  - The owner may always use it.
  - Shavez may use it only while the switch "Genset diesel for Shavez" is ON. It is **installed OFF**.
  - A reception login is refused it.
- **The genset's machine page** gets two folds:
  - **Service & repairs** — the machine's R&M jobs and its upkeep due.
  - **Fuel — by month** — refills · litres · rupees · Rs/L · tank before → after · slips. Below that, every refill with its slip, who entered it, and the owner's void (the refill is kept, but out of every total).
- **Diesel is fuel, never a repair.** It has its own table (`rm_fuel`). The R&M page and his view each show their own "Genset diesel" tile. The repairs total does not move when a refill is saved.
- **The switch card** (the scan app's front page) gains "Genset diesel for Shavez". The card now also shows the real state of "Repair & maintenance for Shavez" — S1059's card always offered ON (a fault, fixed here).
- **The data step** sets the genset (`rm.genset_asset`) from the first entries' record (RM-0001's machine). It runs once and never overwrites.

## Files
| file | FROM | TO | change |
|---|---|---|---|
| `/root/assetapp/rm.py` | 0ec209e5 (S1068) | see `TO_PINS.md5` | the table, the screen, the slip, the void, the folds, the tiles, `--genset` |
| `/root/assetapp/asset_machine.py` | 7dbd5e0c | 〃 | one hook at the foot of `sections()` |
| `/root/assetapp/sorting_desk.py` | 22c8c3d0 (S1059) | 〃 | the switch, and both switches' states |

## Proof (BUILD_NORM_v1)
- `make_s1072.py` makes exact, counted edits on the FROM bytes. It is re-run on the box at step [2/6].
- `walk_s1072_app.py` runs the real app on made-up rows. The control runs the same walk on the live files: the checks that must go red do, and the ones that must stay green do.
- Mutants were run against the walk.
- The walks of S1059 and S1068 stay green on the new files.
- `live_s1072.py` runs on a copy of the live database and reports counts only.
- `rehearse_s1072.sh` rehearses the install on a made-up root.

## Undo
```
bash /tmp/s1072kit/undo_s1072.sh
```
The undo puts the three files back from `.bak_S1072_<old pin>`, sets Shavez's switch OFF and restarts the app. The refills stay, as history.
