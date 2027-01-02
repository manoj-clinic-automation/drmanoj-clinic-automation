# S1810_LIVE_SALE — the sale of the day from the bills as they are printed (Sanjeevni S830, 02-Jan-2027; D1786, D1787, D1793; mock-up v1 OK)

`https://followup.dr-manoj.in/finance/live-sale`, the owner's login alone, and one tile "Live sale", right after the Hub in the Sanjeevni Medicos folder of his home.

- The medical PC (S1811) posts each printed bill to the Marg door it already uses (`X-Marg-Note: printed`): Marg's small table of the bill (medicines, units, rate, amount, discount) and the top band of Marg's bill screen. `live_sale.py` keeps the bill in its own table `live_sale_print`; `live_sale_read.py` reads the number and the name from the band with this server's own reader (`/root/xray_ocr/venv`), and the band is thrown away.
- Today: the sale so far, by the hour, every bill, and what wants a look (a number not printed, printed again, changed after printing).
- The last sale day: the printed bills against Marg's bill-wise report, by itself when that is in.
- It writes nothing else. No cash, bank or stock figure is taken from here.

| file | from | to |
|---|---|---|
| finance/live_sale.py, live_sale_read.py | new | see TO_PINS.md5 |
| finance/marg_door.py | 8dd615da | see TO_PINS.md5 |
| portal/portal.py (the parent's; one tile) | ddbb9cc0 | see TO_PINS.md5 |

Proof: walk 21/21 on a copy of the database, control 1/21; the home 8/8, every other login's home byte for byte as before; the 18 bills printed on 1 and 2 January went through it on the owner's PC, the three with a picture read right. Off: `/root/finance/_off/LIVE_SALE_OFF`. Undo: `undo_s1810.sh`.
