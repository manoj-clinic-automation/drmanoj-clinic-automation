# S1010_SYSORDER_FIRST — kit S1010 · 30-Nov-2026 · Sanjeevni session 567 · D1155 (b) · F-1824 · F-1825

**What it does.** The owner's mock-up v2 (`https://claude.ai/artifact/4uZBGtGtmWGSokxCptE2kk`, the v2 row; his "OK" 13:18 30-Nov):

- **Darpan's "आज का ऑर्डर" (F-1824).** The system's medicine order of the day is drawn **first** on the tab — a card with
  *"ऑर्डर शीट प्रिंट"*, every dealer open, a second *"सिस्टम सूची पक्की करो"* at the end of the list. On a wide screen (900 px or more,
  his PC) the lines are **one table** (medicine · packing · shelf · days · order − / + · ✕, the "ज़रूरी नहीं" lines with a tick).
  The Marg sheet's part (its header, the old-medicine decisions, wrong bills, its own पक्की, its cards) sits in **one fold below**,
  *open whenever it holds work* (a sheet not yet final, decisions waiting, a wrong bill; a jump link at the top says so; a fold he closes stays closed until new work comes) — until the switch (K-C) reception still
  orders from the Marg sheet, so nothing of it is hidden while it needs him. With no system order the tab is exactly as before.
  Cause found live (30-Nov 12:2x, counts only): the list WAS in his payload (14 dealers, 38 lines) but drawn under the 23-11 Marg
  list, three old decisions and a "list final" line.
- **The order sheet.** `GET /finance/darpan/kal/order/sheet` (staff and the owner, read only, Hindi) and `GET /finance/porders/today/sheet`
  (the owner, English): A4, one block per dealer — a tick box and a *बदलें / Change to* column per line, the optional lines to tick,
  rows to write a new medicine in, *checked by / entered on the screen*. The paper is for checking; the changes go in on the screen;
  it never goes to reception. A final list prints with *"यह पक्की सूची है"*.
- **His Purchase orders page.** The system order's section shows **every line in one table** (a dealer row above its lines) with
  filters — All · Changed · Low shelf (3 days or less) · Old · Optional — and a find box; *Print order sheet* beside *Make final*
  (and under the folded final list). The side column, the doors, the pushes: unchanged.
- **F-1825.** An optional line nobody ticked now says *optional · not ticked* (his) / *ज़रूरी नहीं* (Darpan's); it read *optional · ticked*.
  The ticked count (0 on 30-Nov) was right.

**Files** (FROM → TO in `TO_PINS.md5`): `/root/finance/order_today.py` b371d633 · `/root/finance/darpan_kal.py` da03bbac (an appended
block: the sheet door) · `/root/finance/darpan_kal.html` 995c4261. All three are S1005's TOs (installed 30-Nov 07:11). Read only,
pinned: `order_rules.py` 280c79d9 · `order_d1053.py` 9d65cf0a · `order_sheet.py` c2d599d3 · `order_flow.py` f81e9f11 · `porders.py` 13552087. No table, no
setting, no crontab line. Built by `make_s1010.py` from `blocks/` on the FROM bytes (exact, counted anchors).

**The proof.** `walk_s1010.py` on a copy of the 30-Nov database (the 25-Nov spine), the day's list made by `prepare_day` as S1005's walk,
twice; the control on the FROM files red; without node the drawn-page checks S16–S20, S22 and S23 are skipped and the static checks decide (the
installer's minimum 15 counts the skips). S1005's own walk on the TO files: every check but W40 (the old hook's place — moved by design).
`rehearse_s1010.sh` on a made-up root.

**Install:** the one server line (`DRY=1` first runs every gate, the walk and the control on copies):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1010kit && \cp -rp /root/deploy/repo/deploy_kits/S1010_SYSORDER_FIRST /tmp/s1010kit && bash /tmp/s1010kit/install_S1010_SYSORDER_FIRST.sh`
**Undo:** `bash undo_s1010.sh` (the three files back) — or `sysorder.on = 0` (the system order not drawn at all).
