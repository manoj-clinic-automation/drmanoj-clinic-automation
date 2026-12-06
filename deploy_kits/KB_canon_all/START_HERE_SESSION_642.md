# START HERE — SESSION 642 — the Scan App chat (RESERVED at the S639 close, 06-Dec-2026, 20:0x IST)

*Written by the Scan App chat's S639 close (Opus 5.5, full EOS). The entry point of **the Scan App chat**. The project's custom instructions are `COMMON_START_HERE_PROMPT_v1_1`; the open is `OPEN_ROUTINE_v1.md`; the close `CLOSE_ROUTINE_v1.md`; every kit `BUILD_NORM_v1.md`.*

## 0 · The open

1. **642 is RESERVED** — take it on `board/_numbers` as the first act (a short merge key).
2. **Before ANY counter take (kit, D, F, A-D): read the counter itself** — a `db_query` on `board` with `kit_next != <expected>` AND `seeded_by` (an empty answer = unmoved); never a version carried from an earlier write (F-2043: S639's S1143 take overwrote S638's). Take a kit number BEFORE naming its folder (F-2026).
3. Connections · `day_open.py` (write its output under the session home, never `/tmp` — another session's file can sit there) · the canon gate · the last publish landed.
4. **The proofs (the 07-Dec bundle):** F-513 — `/root/assetapp/renewals_one.py` **500176b9** (S1147, on a20dbd53 S1143, on f4ef5c61 S1142, on 0fd49a34 S1141); `rm.py` **35373600** (S1142); `sorting_desk.py` fda55ebe; `procroom.py` 4a45254d; `asset_register.py` de3707e7; `state_backup/assetapp_backup.py` d25a6e37; `scan_checks_s441.py` eb6ca742. Tables `renewal_fix`, `renewal_desk_no`, `proc_photo_part`, `proc_photo_reread` in the nightly database copy (device VM only, D656).
5. **The first table mail:** the 08:42 renewals mail of 07-Dec should arrive as a table (S1141; the Janitor's `Renewal_Nag.gs` v6). If it came as text: the Janitor's Executions log in his signed-in built-in browser before anything else.
6. **Ask nothing technical.** His open items: `OWNER_TODO_LIVE` ⭐0 (the Scan App) — the Vento's RC and insurance dates (Save the date), the cars' papers.

## 1 · The work — in this order

1. **Reception's doors (messages/parent_S638_2, his words 18:10 / 18:57 06-Dec):** the genset diesel screen (S1072, `/rm/fuel` — `rm.diesel_on`) and the scooty / bike petrol + bike meter screen (S1124 — `rm.vehicles_staff_on`) opened to the RECEPTION login too, and both switches ON. `rm.py` **drift 5** — read it WHOLE first (S1120's read at S629; then S1124, S1126, S1131, S1142). These are staff screens already built (Roman Hinglish); opening them to reception is his word — no new mock-up unless a screen changes; the reception login is shared (the who-cookie: S630's W15). Tell the parent at the close (its S1145 morning-entry cards read `rm_vfuel` / `rm_vreading` / diesel read-only).
2. Then the backlog in Runbook §2C: F-1956 · F-2011; whatever he asks.

## 2 · What S639 left (live)

- **Add the paper** (S1142): `renewals_one.keep_paper(db, id, valid_till, how, file, bill, who)` — `fix_expiry` (the row's date in place + `renewal_fix` + `renewal_nag` cleared) then S1130's `add_paper`; `KEEP_HOW` scan · file · pick · date (S1147). `_s1130_row` / `_s1130_come` / `_keep_form` / `section_top` are RE-BOUND at module level (`_s1142_row_was`, `_s1142_come_was`, `_s1147_form_was`, `_s1143_top_was`) — the older bytes untouched, `init()` registers after the blocks. Doors: POST `/renewals/one/keep/<id>`, GET `/renewals/one/keep/<id>/scan?back=`, POST `/renewals/one/vrow/<vkey>`; `_safe_back` keeps `back` inside the app.
- **The vehicle page** (`rm.py` R1): `{% set c1142 = s1142_vcell(p, v) if s1142_vcell is defined else '' %}` — the old cell (Done ✓ / Renewals ›) is the fallback; `s1142_vrow`, `s1142_vfoot` (style + the `s1130bills` pick list). S1131's walk V1 reads the cell's ending `Done ✓</a></td></tr>` and the note's words — kept.
- **Add it here:** `add_vehicle_row(db, vkey, kind, valid_till, remind)` — what = `<rm_vehicle.name> <RC | Insurance | PUC certificate>`, group Vehicle, `VPAPER` every (180 / 12 / 12), refused when `vehicle_rows` already finds one.
- Kit folders `deploy_kits/S1142_ADD_THE_PAPER/`, `S1143_RENEWALS_VEHICLES_LINK/`, `S1147_SAVE_THE_DATE/` — each with its walk (made-up rows 2031), live shape, installer (other kits' walks equal today vs with the kit; the table by `--ensure` before the restart), undo, 3-part rehearsal; the scratch tool that generated S1143's / S1147's installers from the kit before is in `03_WORKING_PAPERS\S639\`.
- The mock-up canvas (v2): https://claude.ai/artifact/Hz1qWfDE6WDdjhTwH9ThB6.

## 3 · Carried

F-1956 · F-2011 · F-2045 (the parent's: Darpan's monthly vehicle dates vs the Renewals rows — messages/scanapp_S639_2) · his items on the board and in `OWNER_TODO_LIVE` (the Scan App ⭐0).

## 4 · Never (this work)

- take a counter without reading it first (F-2043); close a renewal row without his tap (A-D234); change a row's date but by his own Save, kept as a correction (A-D243);
- name a row from one shared word or the clinic's own words (A-D240); guess a renewal from an unread paper (A-D226); show a Personal or Vehicle row to Shavez (S737);
- replace another kit's walked bytes — re-bind or add beside (F-2038); change the renewals mail's subject (S890's walk reads it); run a rehearsal in the background (F-2023).
