# START HERE — SESSION 671 — the Scan App chat (RESERVED at the S642 close, 10-Dec-2026, 06:4x IST)

*Written by the Scan App chat's S642 close (Opus 5.5, full EOS). The entry point of **the Scan App chat**. The project's custom instructions are `COMMON_START_HERE_PROMPT_v1_1`; the open is `OPEN_ROUTINE_v1.md`; the close `CLOSE_ROUTINE_v1.md`; every kit `BUILD_NORM_v1.md`.*

## 0 · The open

1. **671 is RESERVED** — take it on `board/_numbers` as the first act (a short merge key).
2. **Before ANY counter take: a `!=` probe on the value expected** (an empty answer = unmoved; F-2043). A probe that matches returns the whole document — expect it when other chats have been busy; a refused write tells the current version (cheap).
3. Connections · the day page (`day_open.py --read`) · the canon gate · the last publish landed.
4. **Pins:** `/root/assetapp/rm.py` **e4c73330** (S1153, CONFIRMED by the 10-Dec bundle) — any newer bundle must still show it unless another kit moved it.
5. **Ask nothing technical.** His open items: `OWNER_TODO_LIVE` ⭐0 (the Scan App).

## 1 · The work — his words of 10-Dec 06:34, in this order

1. **F-2101 / A-D271 — R&M on the machine's own page, one setup for all.** His scooty repair entered by him on 09-Dec is "buried deep" and does not show at the top of the scooty's page; the 1-month reminder he set on it does not show there either. Wanted: **every** R&M job and its repeat reminder shows at the top of its machine's own page — the same setup for every R&M component (the five vehicles, the genset, every machine with an asset record). FIRST read live (his login, read only): the job (`rm_job` with `asset_id` = the scooty's machine record, `repeat_months`), its `rm_renewal` link and the Renewals row it made (S1068's `sync_safe`), and what the vehicle page (`page_vehicle`, `VONE_TPL`) and the asset page read today. Then a mock-up of the top block (open jobs · last service / repair · next due from the reminder) for one vehicle and one machine — his screen, his word before the build. `rm.py` drift 2 (read whole at S642).
2. **The Stationery page (his words):** the list of items needs updating; **opening and current stock** to be added; Sukhveer counts the stationery **monthly** — he gets a monthly task to enter the count, alongside his other monthly tasks. Read the Stationery page (`stationery.py`, the Scan App's) and how Sukhveer's monthly tasks are made today (the parent's monthly-jobs / `aaj_kaam` seeds — the parent's files: a PLANNED line and the parent told, or the parent builds the task). Mock-up first (his page; Sukhveer's screen in Roman Hinglish).
3. Then the backlog in Runbook §2C: F-1956 · F-2011; whatever he asks.

## 2 · What S642 left (live)

- **Reception's doors (S1150):** `/rm/fuel` (genset diesel) and `/rm/vehicles/log` (bike meter, scooty / bike petrol) admit role reception while `rm.diesel_on` / `rm.vehicles_staff_on` are ON (both ON). Every portal staff login is role reception here; the shared `reception` login is recorded as its picker's name ("Shivani (Reception)", S441's `clinic_who`). Nothing else of R&M opens to reception. The six endpoints are re-registered in `init` (`S1150_DOORS`, `_s1150_door`).
- **His table (S1151):** `s1151_model(db, ym)` → the rows at the top of `/rm/vehicles` (owner only), `S1151_TPL`, placed through `VEH_TPL`'s anchor `{% if not rows %}<div class="note amber">The vehicles are not set up yet`.
- **Aaj / Kal (S1153):** `page_staff` re-bound (`_page_staff_s1124` kept); petrol `day` = yesterday when `kab=kal`; the meter today's; `?kab=kal` preselects; the parent's morning card may link it (messages/scanapp_S642_2).
- Kit folders `deploy_kits/S1150_RECEPTION_FUEL_DOORS/`, `S1151_FUEL_DAY_TABLE/`, `S1153_PETROL_AAJ_KAL/` — walks, live shapes, installers, undos, 3-part rehearsals. Mock-ups: https://claude.ai/artifact/FoSxh5mQJrAT9bbgzzJvTy (Main = the table, Petrol = Aaj / Kal, both FINAL).
- **Walks changed by design since S1150:** S1077's P1 and S1124's O2 / X1 go red on today's file (reception may now open those screens) — a later kit's installer expects them so.

## 3 · Carried

F-1956 · F-2011 · F-2045 (the parent's) · the S1150 number clash — the parent renumbers its S1150_MORNING_TILE (claims.s642_kit_clash) · his items in `OWNER_TODO_LIVE` (the Scan App ⭐0).

## 4 · Never (this work)

- build an R&M top block or a Stationery change before his look at the mock-up; read the job and its reminder live before saying where they are (F-1171);
- take a counter without reading it first (F-2043); carry a mock-up's wording other than line by line (F-2100);
- replace another kit's walked bytes — re-bind or add beside (F-2038); name a kit folder before its number is taken (F-2026);
- give reception any R&M door but the two screens (D1353); put the stationery task on Sukhveer's list without the parent's files PLANNED and the parent told.
