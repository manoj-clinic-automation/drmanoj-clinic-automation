# START HERE — SESSION 713 — the Scan App chat (RESERVED at the S711 close, 15-Dec-2026, afternoon)

*Written by the Scan App chat's S711 close (Opus 5.5, full EOS). The entry point of **the Scan App chat**. Custom instructions: `COMMON_START_HERE_PROMPT_v1_1`; the open `OPEN_ROUTINE_v1_2.md`; the close `CLOSE_ROUTINE_v1.md`; every kit `BUILD_NORM_v1.md`.*

## 0 · The open

1. **713 is RESERVED** — take it on `board/_numbers` as the first act (a short merge key).
2. A write that moves a counter is pinned only to a version that came back from a READ (the document is ~270 KB; a refused key-only merge gives the current version).
3. Connections · the day page · the canon gate · the last publish landed.
4. **Pins — DECLARED-PENDING to the 16-Dec bundle:** `/root/assetapp/stationery.py` **7087e5ff** · `/root/assetapp/procroom.py` **00a87376** · `/root/finance/xray_order.py` **c45b88b2** (NEW) · `/root/finance/xray_film.py` **79d202b1** (the parent's file, PLANNED line). And from S700: portal_bar 7d622677 · reader_watch f4cca46c.
5. **S1364 is PLACED but NOT INSTALLED** (`deploy_kits/S1364_STATIONERY_ENVELOPES`, stationery.py 7087e5ff → 826eb68b). Read `/scanapp/stationery/api/envelopes` from his login: 404 = still not installed → hand him its line again (it builds on 7087e5ff; if the live file moved, rebuild first).

## 1 · The state (all from his login, 15-Dec)

- **Stationery:** the new page ON (`stationery.page_on`); Shavez's orders ON (`stationery.order_on`); the laptop issue screen `/scanapp/stationery/diya`; orders `/scanapp/stationery/order/<id>`; console door `/scanapp/stationery/api/console`. Physio slip read from Bhati's register.
- **Procedure room:** ON (`procroom.new_on`) — `/scanapp/procroom` (his) and `/scanapp/procroom/stock` (Shavez); defaults `/scanapp/procroom/defaults` — **0 of 32 procedures set** (his job, once); console door `/scanapp/procroom/api/console` (stock nil: Gauze than, Betadine lotion, Betadine scrub, Savlon).
- **X-ray:** S1365 live, OFF (`xray.auto_order` absent; its card row comes with S1364). His X-rays page shows the settings card and the envelope lines (empty until S1364). Awdhesh's number not on the X-ray Contacts list — **ask him once** (his phone contacts hold "Avdesh" ending 9278; entering it needs his yes).
- **Envelopes (F-2195):** the shelf counts look swapped between sizes; S1364 takes use from the X-ray records (one per patient: small 118, large 29 in 30 days).
- His console: the parent places the stationery / procedure room / X-ray lines from the three console doors (messages/scanapp_S711_parent_console + this close's message).

## 2 · What to do (in this order)

1. S1364 installed (above); then, on his word, switch on "Automatic X-ray film orders"; Awdhesh's number (his yes).
2. **His 15:58 ask (stationery page):** the "This month's issues" section (void, struck through) is buried down the page — **put the Issue button(s) on top of the page, and every section collapsed, expandable**. A screen change: a short mock-up first (on WqiLTYFAqp3btu5QHHM8Xg), then the kit. `stationery.py` has 7 blocks since its whole read — read whole first.
3. Anything he reports on the procedure room / X-ray flows; F-2106 · F-1956 · F-2011.

## 3 · Before any kit

- Read the file whole when it has five or more blocks since its whole read (stationery 7, licences 9, rm 9, renewals_one 5).
- The offline app for walks: the newest bundle's `root/assetapp` + `root/shared`; the finance X-ray walk mounts `xray_film` + `xray_place` on a small Flask app (walk_s1365.py shows how).
- Name the publish only after the kit is placed and read back (F-2192). A device-shell call ends at 180 s.
- Never `git` in the device shell.
