# S1370_DARPAN_PENDING_DAYS — Darpan's Kal ka hisaab tells him his own pending days (Sanjeevni S714, 15-Dec-2026)

F-2198 and his 16:44 "start to build 1 2 3". Found by reading the pages from Darpan's own login.

1. **Days not entered.** `api/pending` is the doctors' alone, so Darpan saw an older day only after a doctor tapped Remind. The day answer
   now carries `my_pending` (the same one reader, `_pending_days`, the unlogged days only) and the page lists them on top, each with its date,
   weekday, amount and a button to that day's form. A reminder is a mark on its day. Every form says its own day; "कल" only for yesterday.
2. **Old tiles.** The "din ka card" link is off (the page `/finance/darpan` itself stays). The "Order sheet" tile shows only when the file
   was refused and must be saved again.
3. **Orders.** "Aaj ke order" counted the newest Marg sheet whatever its day: an older sheet, all sent, shows no line; with orders still to
   send, the line names the sheet's day. On the order tab an OK on an empty order and "record nahi hua" are one line.

- `finance/darpan_kal.py` f6a51dc1 → TO, `finance/darpan_kal.html` 51d43115 → TO (TO_PINS.md5). No table, no data change, no cron.
- Server walk 17/17, old files 11 red, mutants m1–m7 each red. Page walk in jsdom (offline) 19/19, old file 13 red, mutants j1–j6 each red.
- Off: `/root/finance/_off/S1370_OFF` (the list and the order line as before).
- Undo: `bash /root/deploy/repo/deploy_kits/S1370_DARPAN_PENDING_DAYS/undo_s1370.sh`
