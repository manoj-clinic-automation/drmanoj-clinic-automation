# S1633_STATIONERY_HISTORY — the Scan App, session 778, 25-Dec-2026

**What it does.** On Dr Manoj's Stationery page, and on Stationery diya for Shavez (who may sort: the desk switch on), every item's
name opens one panel with that item's whole history, newest first and grouped by month: challan lines received (with the paper,
its rate, who sorted), received without a paper, new prints (ranges, books, the challan they came on), issues (to which place,
by whom; a monthly set marked), counts (found, the book's figure, the difference), the staff sheet's old lines, voided lines
(kept, struck, not counted). For the Booking slip also each book opened and the numbers used each day, read from NK's lab.db
READ ONLY (numbers and days only). Each line shows the stock after it by stationery.stock_book's own rules; the last line equals
the page's stock. English for him, Roman Hinglish for Shavez, rates shown to both (his word 21:52). The mock-up he passed
(v2, 'Mockup ok' 21:52): https://claude.ai/artifact/LD8NphGgkXp6KxqeV9ywJW

**Files.** NEW `/root/assetapp/stk_history.py` · `/root/assetapp/stk_numbers.py` ab137b9e → 8bae7a3b (one guarded mount line
at the end of `mount`). `stationery.py` 7cc31178 untouched. No table, no setting, no crontab line, nothing written.

**Install.** Phone: `publish S1633_STATIONERY_HISTORY`. PC fallback, after the double-click of PUBLISH_ALL.bat, on the server:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1633_STATIONERY_HISTORY/install_S1633_STATIONERY_HISTORY.sh`

**Undo.** `bash /root/deploy/repo/deploy_kits/S1633_STATIONERY_HISTORY/undo_s1633.sh` (stk_numbers.py back from
`.bak_S1633_ab137b9e`, stk_history.py set aside, the scan app restarted).

**Proof.** walk_s1633 43/43 on the real app with made-up data; the control (the live files) 30 red; 6 of 6 mutants red; the
panel's script in jsdom 18/18; walks S1625, S1626, S1628, S1629, S1630 the same as on the live files; the installer rehearsed on
a made-up root. check: stationery history -- the door GET /stationery/history/<id> answers (a 404 means it fell off).
