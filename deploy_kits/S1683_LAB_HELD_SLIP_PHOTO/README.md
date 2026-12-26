# S1683_LAB_HELD_SLIP_PHOTO — NK Pathology, session 798, 26-Dec-2026

**His report 20:56:** today's Lab No. 11 (Dr Mehta, a centre slip) was entered at reception with the slip number, a photo of the slip and the money as balance; when it was received the right Lab No. came up and the card was made, but the card asked for the slip — the photo taken was not there.

**Why.** Labmate had no bill of that slip yet, so reception's Save was written "on its way" (S1619 `lab_collect.centre_hold`, answer `{ok, held, go}` — no sample id). The slip photo's script on reception's page (S1482, `lab_slip.JS`) sent the photo only with a sample id: on any other answer it reloaded the page, and the photo was dropped without a word. When the sample came, its entry was given the Lab No. (S1679) — with no photo to show.

**What changes** — `/root/finance/lab_slip.py` a42b4ec1 → TO_PINS (NK's own file; no other chat's PLANNED line):
1. Reception's Save answered "on its way": the photo goes to that entry (`a:'add', cid:<held>`, S1567's own door, which already lets reception add a photo to an entry), then the page S1619 asked for (`go`). If the photo does not go, reception is told so. Once the sample comes (`lab_collect.link` sets its sample), the card shows **Slip ✓** (S1567's `of()`).
2. His Slip photos page (`/finance/lab/slip/photos`): a photo of an entry still on its way says **"On its way · Slip N"**, and once the sample has come, the patient and Lab No. — no longer "The entry was cancelled" (said of every collector's photo before). A cancelled entry still says so.

No table, no setting, no crontab line. Labmate is never written. Restarts clinic-finance.

**Lab No. 11 of 26-Dec itself:** the photo never reached the server; reception adds it with **Add slip** on its card.

**Proof (offline, made-up data, run at S798 in the device VM):**
- `walk_s1683` with node: WALK 10/10, CONTROL (was/lab_slip.py) red, MUTANTS 6/6 red.
- `walk_s1683` with node absent (as on the box): WALK 10/10 (H08, the page script, skipped), CONTROL red, MUTANTS 4/4 red.
- On the new file, each the same result as on the live file: walk_s1567 ONE 12/12 · walk_s1569 ONE 9/9 · walk_s1679 WALK 18/18 · walk_s1666 WALK 24/24 · walk_s1643 WALK 30/30. walk_s1482 WALK 12/13 on both files (its A1 card count, aged by later kits).

**Install:** after his publish, `publish S1683_LAB_HELD_SLIP_PHOTO` (Termius), or on the server:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1683_LAB_HELD_SLIP_PHOTO/install_S1683_LAB_HELD_SLIP_PHOTO.sh`
**Undo:** `bash deploy_kits/S1683_LAB_HELD_SLIP_PHOTO/undo_s1683.sh`
**check:** none — no new door or job; the card's Slip ✓ is read back from his login after the install.

## Rehearsal of the installer
Run at S798 21:1x IST on a box-shaped root in the device VM (node absent; the service, health and doors stubbed): DRY green, nothing written · install green, lab_slip.py at its TO pin · again: ALREADY INSTALLED · undo: back to a42b4ec1 · lab_door.py drifted: STOP at [2/5], nothing installed · lab_slip.py drifted: STOP at [2/5], nothing installed · forced red at [4/5]: put back to a42b4ec1. The lock released and the scratch folder removed every time. (The first install try stopped at [4/5] on the rehearsal's own door stub and put the file back -- a fault of the stub, fixed.)
