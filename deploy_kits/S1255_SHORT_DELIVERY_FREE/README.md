# S1255_SHORT_DELIVERY_FREE — a "short delivery" counts the bill's free strips as received (Sanjeevni session 681, 13-Dec-2026)

His 10:34: Amir's stock page said "CROCAL — short delivery — SHIVAAZ FORMULATIONS se poochhein · Sudhar" (confusing). The 23-11 trace read
Shivaaz bill 4043 (02-Nov) as 48 strips against reception's tap of 40; the bill is 40 paid + 8 free. Nothing was short; the real gap
(2 strips + 1 tab) was written off on 27-11 and is in Amir's STOCK ISSUE voucher. His "make this change" 10:37.

`finance/stock_watch.py` 7a7e68ca → TO: the short-delivery check (one counted edit) reads the bill's PAID strips; the owner's tap-vs-bill
lines drop a tap equal to them; an "ask the dealer" line never reaches Amir's list (it stays on the owner's trace); data step: trace 37
(CROCAL) closed with the reason.
Walk 6 cases; old file 6 red (control); mutants m1 E1 · m2 E3 · m3 E4 · m4 E5. Switch: `/root/finance/_off/S1255_OFF`.
Undo: `bash /root/deploy/repo/deploy_kits/S1255_SHORT_DELIVERY_FREE/undo_s1255.sh`
