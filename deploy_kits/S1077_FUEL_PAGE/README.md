# S1077_FUEL_PAGE — the diesel refill screen, as he asked

*Scan App session 597 · 02-Dec-2026. His words at 12:13 IST on `/rm/fuel`: "ONLY % NEEDED FOR TANK FUEL BEFORE AND AFTER, CHOOSE FILE - GIVE SCAN OPTION HERE IN ADDITION, USE ENGLISH FOR ME".*

## What changes
- **Tank:** two boxes, *Tank before the refill (%)* and *Tank after the refill (%)*. Both are needed, from 0 to 100. The quarter buttons are gone, and the genset page reads the tank in % too.
- **The slip:** *Choose a file* (photo or PDF) stays. A second button, **Save, then scan the slip**, saves the refill and then opens the scan app's own scanner. That is the same scanner the asset pages use, and it is not changed. The scan becomes that refill's slip, and the scanner returns to the screen with "Saved … Slip attached."
  - A slip is never replaced.
  - Only the owner, or the person who entered the refill, can add its slip.
- **Language:** the screen is in English for the owner and stays in Roman Hinglish for Shavez.

## File
`/root/assetapp/rm.py` 62da0552 (S1072) → see `TO_PINS.md5`.

## Proof
- `make_s1077.py` makes exact, counted edits.
- The walk runs on the real app: 18 checks, run twice.
- The control runs the walk on the live file; every check that should fail does.
- Five mutants were run. Four were caught, and the fifth turned out to be harmless: the switch already keeps reception out.
- The walks of S1059 and S1068 stay green.
- The live shape runs on a copy of the live database.
- The install was rehearsed on a made-up root.

## Undo
```
bash /tmp/s1077kit/undo_s1077.sh
```
