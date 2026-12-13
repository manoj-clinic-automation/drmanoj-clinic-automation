# START HERE — SESSION 696 — the Scan App chat (RESERVED at the S689 close, 13-Dec-2026, night)

*Written by the Scan App chat's S689 close (Opus 5.5, full EOS). The entry point of **the Scan App chat**. Custom instructions: `COMMON_START_HERE_PROMPT_v1_1`; the open `OPEN_ROUTINE_v1_1.md`; the close `CLOSE_ROUTINE_v1.md`; every kit `BUILD_NORM_v1.md`.*

## 0 · The open

1. **696 is RESERVED** — take it on `board/_numbers` as the first act (a short merge key).
2. **A write that moves a counter is pinned only to a version that came back from a READ of `board/_numbers`** (F-2125, F-2134). The document is large (~250 KB): read it once, then probe with `db_query` filters that return nothing when unchanged.
3. Connections · the day page (`day_open.py --read` only when the page is not today's; re-run after a publish) · the canon gate (re-read each FAILED line: F-1940) · the last publish landed.
4. **Pins — DECLARED-PENDING to the 14-Dec bundle:** `/root/assetapp/licences.py` 64df54b8 · `due_door.py` d00f29cf (new) · `licence_wa.py` 161e0c23 (new; cron `# S1279_LICENCE_WA`); carried: `staff_jobs.py` 62747d09 · `scanapp_home.py` 5351b445 · `stationery.py` 53aaeb25 · `renewals_one.py` a5bc512f (+ cron `# S1262_RENEWAL_WA`). Confirm each against the bundle.
5. Messages: `messages/scanapp_S677_parent` (licence alerts on his morning list) still open.

## 1 · The state

- **The licences page** (`/scanapp/licences`): Papers to upload (5: two fire bills, two indemnity, Nagar Nigam's own row now carries receipts), No paper kept so, follow-up lines; **paper sets** on both CMO registrations (clinic 17 lines, NK 26 — all with files but the five signed affidavits and NK's fire bill, which exist only on paper); GST row 52.
- **Reminders (S1279, `lic_plan`):** fire refills (rows 6, 51) 'fire' 30 days; Nagar Nigam (row 27) 'weekly', due 30-06-2027, from 01-05; PI Dr Bhawna (8) → Namit 1m + 7d; PI Dr Manoj (7) → Rajesh (HICL) 1m, his number added by him. Switch `renewal_wa.on` (ON) — on the card as 'Insurance WhatsApp to the agents' (S1292). `python3 -B /root/assetapp/licence_wa.py --check /root/assetapp/assets.db` reads who gets what (no sending).
- **Nagar Nigam (S1285 + S1287, row 27):** three properties — …417N and …418R paid 2026–27 on 10-12-2026; …393N (Veena Agarwal) last paid 2025–26, **2026–27 overdue** (shown red). The year due is 2027–28 (by 30-06-2027); the row moves on by itself when every property has paid it and no earlier year is owed. The portal button goes to `https://ptms-citizen.nagarnigambareilly.com/` (named on his bill; the built-in pane refused its certificate on 13-Dec).
- **The reader:** the box's pypdf is old (words run together); `parse_receipt` (S1287) reads both layouts. A scanned receipt gives only what its text layer holds; he types the rest.
- **Due door (S1270):** `due_door.py --json` is read by the parent's console 'Due soon'.

## 2 · What to do (in this order)

1. Anything he reports on the licences or Nagar Nigam pages.
2. When he pays the third property's 2026–27: he adds the receipt himself (or sends it — add it through the page with his Chrome, read back byte-equal).
3. The reception-phone messages mock-up (`FNkGRC9TtmVZ4dXPNzaL1Q`) when he says final; licence alerts on his morning list (the parent's answer); Yuvika's challan matched against the kept order.
4. F-2106 · F-1956 · F-2011; F-2143 is his (the CMO password in a Word file).

## 3 · Before any kit

- **`licences.py` eight appended blocks since its whole read (S1229 · S1246 · S1265 · S1273 · S1279 · S1285 · S1287 · S1292) — read whole and consolidate before the next licences kit.** `stationery.py` five, `renewals_one.py` five, `rm.py` nine: read whole / consolidate first.
- The offline app for walks: the newest bundle's `root/assetapp` + `root/shared` with the pending files laid over it from their kits (each by md5); `finance/reception_phone_queue.py` from `deploy_kits/S1261_RECEPTION_PHONE_LOCAL_DOOR/to/`; Flask in the device VM.
- **A document reader is tested on the box's own library version** (F-2154): pypdf on the box is old; test old and new.
- Never `git` in the device shell (F-2153).
- His mock-ups: short, details folded. Every new switch on the Switches card (D1380).
