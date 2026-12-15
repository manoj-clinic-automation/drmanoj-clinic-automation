# START HERE — SESSION 711 — the Scan App chat (RESERVED at the S700 close, 15-Dec-2026, morning)

*Written by the Scan App chat's S700 close (Opus 5.5, full EOS). The entry point of **the Scan App chat**. Custom instructions: `COMMON_START_HERE_PROMPT_v1_1`; the open `OPEN_ROUTINE_v1_2.md`; the close `CLOSE_ROUTINE_v1.md`; every kit `BUILD_NORM_v1.md`.*

## 0 · The open

1. **711 is RESERVED** — take it on `board/_numbers` as the first act (a short merge key).
2. **A write that moves a counter is pinned only to a version that came back from a READ of `board/_numbers`.** The document is large (~260 KB): probe a counter with a `>` filter on `board` (it returns the document only when the counter moved; a `!=` filter returns every board document — S700); a refused key-only merge gives the current version.
3. Connections · the day page (`day_open.py --read` only when the page is not today's; re-run after a publish) · the canon gate (re-read each FAILED line: F-1940) · the last publish landed.
4. **Pins — DECLARED-PENDING to the 16-Dec bundle:** `/root/assetapp/portal_bar.py` **7d622677** · `/root/assetapp/reader_watch.py` **f4cca46c** (S1347, installed 05:26 15-Dec). Confirmed by the 15-Dec bundle: scanapp_home 609b488f · switches de3b978b · licences 399d505e · due_door d00f29cf · licence_wa 161e0c23 · staff_jobs 62747d09 · stationery 53aaeb25 · renewals_one a5bc512f.
5. Messages: `messages/scanapp_S677_parent` (licence alerts on his morning list) still open.

## 1 · The state

- **The Portal home bar** (S1324 → S1347): every Scan App page, for the logins in the setting `portal_bar.who` = bhawna, shivani, alisha, shavez, sukhveer, ranjit, sandeep, surendra, vikky (absent = the same nine; empty = nobody); never for Dr Manoj. Staff come from the portal as synthetic reception logins, read by name. The parent's staff homes link here (Shivani scans at `/scanapp/intake`). Not yet seen on a staff login (the browser holds his).
- **'What went out'** (S1325): his Switches card's foot — the reception phone's outbox (Sanjeevni's supplier_msg, read only) for kinds renewal / stationery / procroom, 30 days. Empty at S700; the first row 19-12 (Namit, scooty insurance).
- **Notices open their page** (S1347): reader_watch's push carries `data.url` = `/scanapp/admin#claude-reads`; ntfy `Click` the same.
- **Yuvika:** no order kept for December; her only December challan B-0402 (04-12) came before any order. Her next challan is matched on the Procedure room page when scanned.
- **The cold kit** `COLD_KIT_S700open_2026-12-14.zip` — next due 21-12.
- The licences page, Nagar Nigam (all three paid 2026–27), paper sets, reminders, due door: as `START_HERE_SESSION_700` §1.

## 2 · What to do (in this order)

1. The 16-Dec bundle: confirm portal_bar 7d622677 · reader_watch f4cca46c.
2. When the browser holds a staff login (the parent's chats use shivani): read `/scanapp/intake` for ONE `#s1324bar`; if not, read portal_bar's `_who()` against `_sso_user` first.
3. Anything he reports; licence alerts on his morning list (the parent's answer).
4. F-2106 · F-1956 · F-2011; F-2143 is his.

## 3 · Before any kit

- **`licences.py` nine appended blocks since its whole read — read whole and consolidate before the next licences kit.** `stationery.py` five, `renewals_one.py` five, `rm.py` nine: read whole / consolidate first. `scanapp_home.py` six mount blocks (mounts only).
- The offline app for walks: the newest bundle's `root/assetapp` + `root/shared` (Flask installed in the device VM with `pip install --quiet flask`).
- **Name the publish only after the kit is placed and read back (F-2192).**
- A device-shell call ends at 180 s: run a rehearsal in parts (2i · 2a · 2u · 2r · 2x share `REH_DIR`).
- Never `git` in the device shell.
