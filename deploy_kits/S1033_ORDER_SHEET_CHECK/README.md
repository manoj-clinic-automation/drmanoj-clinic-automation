# S1033_ORDER_SHEET_CHECK — Darpan's Marg sheet checked against the record; the extra order after an OK; your came-by table

**Kit S1033 · 01-Dec-2026 · Sanjeevni session 585 · D1193 · D1197 (K-B2 of S581_KB_BUILD_PLAN §3 items 4 and 6) · built by Opus 5.5**
Approved screen: mock-up v7 `https://claude.ai/artifact/UN4zBVsWb9SajUHLL2isHm` (his "ok" 06:16 IST, 01-Dec) — screens B1, B2, C and "Your PC".

## What it does

S1027 left two roads: no Marg sheet of today → Darpan works the system's list and his OK sends it; a Marg sheet of today → reception
orders the sheet's cards once Darpan makes it final (D1053). This kit adds:

* **(a) Screen B — Darpan's Marg sheet, checked before his OK** (a sheet taken before the day's first OK):
  * *Aapki sheet — N line check karein*:
    * a line of his that the stock of record says is well covered — *Stock 3:0 (~60 din ka), check karo* (the record's expected stock;
      the engine's own rate; over `s1033.cover_days`, 45) — **✓ Theek hai** (logged, never a count) · **Gina: ___ Likho** (his count through
      the count door, `stock_watch.darpan_point` — the record follows) · **✕ Hatao** (two taps; the line leaves the order);
    * a dealer not due today (only a dealer with its own rule row; never braces; a line that would not last to the dealer's next day +
      lead + safety is never asked — it goes today) — **Aaj hi bhejo** · **Friday ko** (the lines wait off reception's cards until that day).
  * *System ki N aur dawa — reorder chahiye*: today's needed system lines not on his sheet (and not on any card, not held), nothing ticked.
  * **✓ OK — 39 + 2 tick wali = 41 dawa** (two taps) = D1053's own final. At the final: the ticked extras go onto their dealers' cards
    (S778's add-in door, kind `s1033`); every unticked one is recorded; today's system list closes itself. Pehle ye faisle stays on top and
    shuts the OK as before. Unanswered checks never hold the OK — his sheet goes as he made it.
* **(b) Screen C — the extra order**: a Marg sheet taken after the day's first OK (his OK on the system list, or the final of the first
  sheet). Its lines wait off reception's cards; only medicines not already ordered today / not on today's order are shown, ticked;
  **✓ OK — ye N dawa bhi bhejo** sends them (on the Marg road through D1053's final, on the system road by its own door). A medicine
  already ordered today is marked ordered with that order; one already on today's order is taken off — never twice.
* **(c) Your Purchase orders page**, under the system order: *Today's order — how it came together*: the counts, the match bar (each sheet
  day, braces not scored, month-edge days marked and not scored), the came-by table (Darpan / Darpan only / System N / record said … /
  System ticked / System left out / Extra order) with its status, your ticks on the review lines, the held "Out of stock" items with
  **Release** (two taps; an asked hold opens by itself after `s1033.hold_days`, 30), and **✕ Close today's system list** (two taps; a day
  nobody uses it; "Open it again" while nothing went from it).
* **(d) F-1889**: your "Who decides the order" card reads the setting itself — never the day's road.
* **(e)** On the system road, a Marg-sheet line S1027 left off because the medicine rides another card is marked ordered with that card's
  order when it is made — it never comes back as a card of its own.
* Darpan's *Orthotic kam hai* card also leaves a Marg-sheet day while `sysorder.ortho_card` = 0 (braces come in the extras, F-1875).

Switch: `s1033.on` (1). At 0 every screen and door is exactly as after S1027 (walked byte for byte).

## Files

| path | FROM | TO |
|---|---|---|
| /root/finance/order_sheetcheck.py | NEW | see TO_PINS.md5 |
| /root/finance/order_sheet.py | bfc33ae8 | one appended block (`entries`, `_mark_sources`) |
| /root/finance/order_d1053.py | 239e0fda | one appended block (`make_final`) |
| /root/finance/order_today.py | 8a5aeb8d | one block before `main()` (`_rows`, `_payload`, `_count`, `tick`, his section, two doors) |
| /root/finance/order_road.py | b739c780 | one appended block (`mode`: a closed day has no road) |
| /root/finance/darpan_kal.py | 8ae6e0b5 | one appended block (`xs` on the tab; POST `/finance/darpan/kal/api/order/x`; the Orthotic card) |
| /root/finance/darpan_kal.html | 475afff9 | one script block (screens B and C) |
| /root/finance/porders_s454.py | 25d9767d | one line (F-1889) |
| finance.db | — | nothing written by the install; seven tables and four settings made on first use |

## Install (one server line)

```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1033kit && \cp -rp /root/deploy/repo/deploy_kits/S1033_ORDER_SHEET_CHECK /tmp/s1033kit && bash /tmp/s1033kit/install_S1033_ORDER_SHEET_CHECK.sh
```

[1/6] gates · [2/6] FROM pins + reads + compile · [3/6] the walk on a copy of the live db, twice, the control red · [4/6] place, restart,
doors, modules on both pythons, log · [5/6] the live shape on a copy · [6/6] INSTALLED. Undo: `bash undo_s1033.sh`.

## Proof (offline, the 01-Dec bundle + S1027/S1024 kits; the 01-Dec database copy; the 25-Nov spine snapshot)

* walk_s1033.py 47/47 (control red) · the JS walk 17/17 (control red) · rehearsal 10/10 on a made-up root.
* Cold review (v1.0): NOT SAFE — an extra sheet read the first sheet's reprinted lines (the loader moves `last_sheet`); fixed in v1.1-v1.3 (a sheet's lines are the ones it BROUGHT, `first_sheet`), with the second look's MUST (a ticked extra or an older pending line already on today's cards is today's order) and the SHOULDs: no commit inside `order_supplier`, the final's work re-run by the tick if it did not finish, extras never a medicine ordered today or already added, a held line not counted as today's order, a re-check drops stale extras and keeps his ticks, the role worked out live.
* Past data (S576's method), 12 sheet days 02-Oct → 23-Nov: 200 medicine lines; 29 asked "check karo", of which 26 sold less than the
  record's stock in the next 30 days; 224 system lines not on his sheet (~19 a day; v1.1 also leaves out his old pending lines), 66 of them
  bought within 7 days.

* Reviews: cold (v1.0) NOT SAFE → v1.1; second look NOT SAFE (M1) → v1.2; third look SAFE TO INSTALL, its two SHOULDs built in (v1.3: an OK'd extra sheet counts as today's order, an earlier sheet's medicine wins; the tick's re-run of a final never stops the rest).
