# S1705_OWNER_ORDER_CLEAN — his order section written clean (Sanjeevni S811, 29-Dec-2026)

Plan v2.1 step 5, file 2 (D1735, `S808_KIT_D_PLAN`). Mock-up FINAL on his "ok" 12:13 IST: https://claude.ai/artifact/DhD6ViNUeWZ1c22kX187Kd

**What changes on his Purchase orders page (/finance/porders → /finance/porders/flow):** section 1, "System medicine order — dated dd-mm-yyyy":
a heading and a table per dealer (Medicine · Marg stock · Lasts · Order − / + · Why · ×), the Marg stock cell with "Marg dd-mm", the shelf's
count day, a scanned bill waiting for its Marg entry, an old pack of the same medicine, and the other strength of the same name beside it
(never joined); the day's road in one line; names to confirm (his Yes / No through porders' own S628 door); "how it came together" folded
below the list. While the system order is held (`sysorder.on` 0, D1240) the section is a read-only preview made on a throw-away copy of the
database — the old `/finance/porders/system-preview` now opens it.

**What does not change:** Darpan's tab, reception's cards, the pushes, every switch. order_today.py is written once from c50b2390 (the six
layers folded into one definition each); the walk proves every answer it gives (Darpan's payload, his acts, the OK, undo, the tick's pushes,
the printed sheets, a closed day) equal to the live file's on the same copy.

| file | from | to |
|---|---|---|
| /root/finance/order_today.py | c50b2390 | TO_PINS.md5 |
| /root/finance/owner_book.py | 6ec96e26 | TO_PINS.md5 (the S1565 mount block out, nothing else) |
| /root/finance/order_owner.py | absent | TO_PINS.md5 (new) |
| /root/finance/sys_preview.py | 6862195c | moved to /root/finance/_archive_S1705/ |

order_flow.py (its S1005 block calls `order_today.init` and puts `order_today.OWNER_HTML` on the page) and purchase_return.py (finds that
section) are not changed: order_today hands both to order_owner. order_road, order_sheetcheck, porders_s454, stock_figure, med_names: read only.

**Proof (VM, 29-Dec bundle + database copy):** equality walk old vs new on 28-Dec and 21/22/23/24/25/26-Dec (reads, owner acts incl. OK /
undo / re-OK, Darpan's acts incl. S1081's last-line drop, the tick, a closed day): EQUAL every key; controls red (S1081 left out; the S1033
closed rule left out). walk_s1705 27/27 green on the kit, 0/27 on the live files. jsdom walk of the script 40/40 (two taps, no dialog, the four
states); mutants red (a wrong figure, a dealer missing, a confirm()). Layout read at 1366 and 375 in the built-in browser.

**Install:** `publish S1705` (Termius). PC fallback after PUBLISH_ALL.bat: `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1705_OWNER_ORDER_CLEAN/install_S1705_OWNER_ORDER_CLEAN.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1705_OWNER_ORDER_CLEAN/undo_s1705.sh` · **check:** crawl (his /finance/porders/flow and the doors).
