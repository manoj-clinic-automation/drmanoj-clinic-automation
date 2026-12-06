# S1136_OWNER_BOOK_CACHE — a one-line fix on S1134, found at its live read

**Sanjeevni session 634 · 06-Dec-2026.**

S1134 put today's orders, read from the order book, on his Purchase orders page (https://followup.dr-manoj.in/finance/porders/flow). Its "Stock now" figures come from `darpan_book.Facts`, whose 2-minute cache is shared with Darpan's order tab and keyed by the date it is built for. When he looked at a past day (`?bday=`), the cache was rebuilt for that date, so Darpan's tab had to rebuild it (about 2 seconds) on its next call. Now the stock is always built for **today** (stock is "now" whatever day he views), so the shared cache keeps today's key.

| file | from | to | what |
|---|---|---|---|
| `/root/finance/owner_book.py` | a7ba8ba3 (S1134) | `TO_PINS` | `_Stock` builds `Facts(con, today())`; KIT / VERSION 1.1 |

Nothing he sees changes. No setting changes. Proof: S1134's walk + W21 (the shared cache key stays today's after a past day is viewed) 28/28 on a copy of the 06-Dec database; control 1/28 red (W21, the fix itself); rehearsal on a made-up root.
Undo: `bash /root/deploy/repo/deploy_kits/S1136_OWNER_BOOK_CACHE/undo_s1136.sh` (owner_book.py back to S1134's, restart).
