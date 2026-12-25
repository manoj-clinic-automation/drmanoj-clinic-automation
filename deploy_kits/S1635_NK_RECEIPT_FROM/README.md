# S1635_NK_RECEIPT_FROM — the Scan App, session 778, 25-Dec-2026

**Why (F-2442).** S1634 (installed 22:42, switch OFF) counted every printed NK receipt book. Read from his login after the install,
the item also holds its prints since April (9201 – 10300), all used: switched on, the button would have offered 9201 – 9300 and
shown 21 books. Nothing was given (the switch was off).

**What it does.** Giving begins at the first book of the prints that came on a challan (stk_numfor / stk_numfor_part): for the NK
receipt book 10301, the first of the 10 books on challan 2990 (25-12). Every book printed before it counts as used. The number is
written ONCE into settings (`stationery.give_from.<item id>` = "10301 <day>") at the scan app's start and never moves. The row
then reads "10 books left"; the history shows one line "Books before 10301 counted as used — 11 books, 9201 – 10300".

**Files.** `/root/assetapp/stk_give.py` 0e785536 → new · `/root/assetapp/stk_history.py` bec4501c → new. stk_numbers.py 197bdc0a
and stationery.py 7cc31178 untouched. Giving books stays OFF until he turns it on (his Switches card).

**Install.** Phone: `publish S1635_NK_RECEIPT_FROM`. PC fallback, after the double-click of PUBLISH_ALL.bat, on the server:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1635_NK_RECEIPT_FROM/install_S1635_NK_RECEIPT_FROM.sh`

**Undo.** `bash /root/deploy/repo/deploy_kits/S1635_NK_RECEIPT_FROM/undo_s1635.sh`.

**Proof.** walk_s1635 84/84 (S1634's 72 + 12 on the live shape: six prints since April, three tied to a challan); the control
(S1634's live files) red, including the fault itself (it offers 9201); 5 of 5 real mutants red (one more is equivalent: the
write-once guard is doubled by INSERT OR IGNORE); walk_s1634 on the new files red only by design (version names, the look's
two new fields); walk_s1630 60/60; the installer rehearsed on a made-up root. check: the give door; the start number is set.
