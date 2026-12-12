# S1236_PROC_SAAMAAN_DESK — the procedure's saamaan filled the same day, from the slips desk (Scan App S677, 12-Dec-2026)

**His word:** 17:51 IST 12-Dec ("consumption items … available to Shavez as soon as he makes the slip, and to me"), 17:53 (the slips
desk), 17:57 (the same panel; the stock; reorder; WhatsApp to Yuvika), **17:59 "Proc plan final, proceed"**.

## What he and Shavez see
- **The slips desk** — https://followup.dr-manoj.in/finance/slips/desk : each X-ray/Proc slip of the day that carries a procedure gets
  **Saamaan** (amber) — or **Saamaan ✓** (green) once filled; the strip under the top says **Saamaan baaki N**. The tap opens the same
  panel as *Kal ke procedures* on THAT slip alone (the procedure's kit filled as last time, the drape tick, gloves by his allowance,
  *+ Saamaan jodein*), one Save, then back to the desk. Fill after the procedure is done; the tap stays until it is filled.
- **Kal ke procedures** stays the next morning's catch-up (only what was not filled on the desk).
- **His Procedure room page** — **Fill now** above *Start here*: today's slips still to fill (each a link to that slip alone) and the
  earlier days. The stock moves with every Save (his last count + bought − used), as before.
- Shavez: as *Kal ke procedures* — on while its staff switch is on (it is, since 25-Oct).
- **Next (kit after this):** the reorder message to Yuvika — a ready order on his page when anything falls under its level, *Send
  from the reception phone* or *Copy*, on his tap (waits for Sanjeevni to add the kind 'procroom' to its door).

## How
`/root/assetapp/procroom.py` 4a45254d → ONE appended block (`block_s1236.py`, `make_s1236.py`): `_day_arg` takes today; `morning_page`
`?slip=` shows one slip (its ref the only one the Save writes) and `?back=` (a path on this site only); `morning_save` returns there;
`GET /procroom/morning/api/day` (read only; the owner, a manager while the screen is on for the staff); `GET /procroom/desk.js`;
`s1236_fillnow` on his page. THE PARENT'S `/root/finance/parchi_desk.py` fe370119 → ONE line (`make_s1236_desk.py`): the desk page
includes `/scanapp/procroom/desk.js` (board line planned_S677_desk). No table, no data step.

## Proof
`walk_s1236_app.py` 15/0 twice (16/0 with `--js`: the desk's script under node on a stub desk); the control on the live file 11 red;
mutants (the other slips shown · any 'back' followed · the staff gate dropped) each red; S1133, S1137, S1138, S1229's own walks the same
today and with the new file; `rehearse_s1236.sh` on a made-up root.

## Install (one server line)
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1236kit && \cp -rp /root/deploy/repo/deploy_kits/S1236_PROC_SAAMAAN_DESK /tmp/s1236kit && bash /tmp/s1236kit/install_S1236_PROC_SAAMAAN_DESK.sh
```
## Undo
```
bash /tmp/s1236kit/undo_s1236.sh
```
